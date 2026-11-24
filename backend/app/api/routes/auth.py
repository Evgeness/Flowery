from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from jose import jwt, JWTError

from app.db.session import get_db
from app.core import security
from app.core.config import settings
from app.crud import user as crud_user
from app.schemas.token import Token, TokenRefreshRequest
from app.schemas.user import UserCreate, UserResponse, UserLogin
from app.api import deps
from app.models.user import User
from app.core.mailer import send_test_email
from app.core.mailer import send_test_email
from app.schemas.user import UserResponse # На всякий случай
from pydantic import BaseModel
from app.schemas.user import UserCreate, UserResponse, UserLogin, EmailChange

router = APIRouter()

@router.post("/register", response_model=UserResponse)
async def register(user_in: UserCreate, db: AsyncSession = Depends(get_db)):
    user = await crud_user.get_user_by_email(db, email=user_in.email)
    if user:
        raise HTTPException(status_code=400, detail="Email already registered")
    return await crud_user.create_user(db, user_in)

# 1. ЭНДПОИНТ (JSON)
@router.post("/login", response_model=Token)
async def login_json(
    user_in: UserLogin, 
    db: AsyncSession = Depends(get_db)
):
    user = await crud_user.authenticate(db, email=user_in.email, password=user_in.password)
    if not user:
        raise HTTPException(status_code=400, detail="Incorrect email or password")
    elif not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    
    return {
        "access_token": security.create_access_token(user.id),
        "refresh_token": security.create_refresh_token(user.id),
        "token_type": "bearer",
    }

# 2. ПУНКТ 3: ОБНОВЛЕНИЕ ACCESS-ТОКЕНА
@router.post("/refresh", response_model=Token)
async def refresh_access_token(
    token_in: TokenRefreshRequest,
    db: AsyncSession = Depends(get_db)
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate refresh token",
    )
    try:
        # Расшифровываем Refresh-токен
        payload = jwt.decode(
            token_in.refresh_token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        # Проверяем, что это именно refresh-токен, а не access
        if payload.get("type") != "refresh":
            raise credentials_exception
        
        user_id = payload.get("sub")
        if user_id is None:
            raise credentials_exception
            
    except JWTError:
        raise credentials_exception

    # Ищем пользователя в БД
    user = await crud_user.get_user_by_id(db, user_id=user_id)
    if user is None:
        raise credentials_exception

    # Выдаем новые токены
    return {
        "access_token": security.create_access_token(user.id),
        "refresh_token": security.create_refresh_token(user.id),
        "token_type": "bearer",
    }

# 3. ПУНКТ 4: ПОЛУЧЕНИЕ ТЕКУЩЕГО ПОЛЬЗОВАТЕЛЯ (Защищенный маршрут)
@router.get("/me", response_model=UserResponse)
async def read_users_me(current_user: User = Depends(deps.get_current_user)):
    """
    Возвращает данные текущего пользователя.
    Благодаря зависимости get_current_user, этот роут доступен только с валидным Access-токеном.
    """
    return current_user

# 4. ПУНКТ 5: ВЫХОД ИЗ СИСТЕМЫ
@router.post("/logout")
async def logout():
    """
    Выход из системы.
    Так как мы используем JWT (stateless), серверу не нужно удалять сессию.
    Клиент (React) должен сам удалить токены из localStorage.
    """
    return {"message": "Successfully logged out. Please clear tokens on client side."}

@router.post("/test-email")
async def test_email(
    current_user: User = Depends(deps.get_current_user)
):
    """Отправить тестовое письмо на email текущего пользователя."""
    try:
        await send_test_email(current_user.email)
        return {"message": "Тестовое письмо отправлено!"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка отправки: {e}")

# Схема для смены пароля
class PasswordChange(BaseModel):
    old_password: str
    new_password: str

# 1. Отправка тестового письма
@router.post("/test-email")
async def test_email(current_user: User = Depends(deps.get_current_user)):
    try:
        await send_test_email(current_user.email)
        return {"message": "Тестовое письмо отправлено!"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка отправки: {e}")

# 2. Переключатель email-уведомлений
@router.post("/toggle-emails", response_model=UserResponse)
async def toggle_emails(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    current_user.receive_emails = not current_user.receive_emails
    await db.commit()
    await db.refresh(current_user)
    return current_user

# 3. Смена пароля
@router.post("/change-password")
async def change_password(
    data: PasswordChange,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    if not security.verify_password(data.old_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Неверный текущий пароль")
    
    current_user.hashed_password = security.get_password_hash(data.new_password)
    await db.commit()
    return {"message": "Пароль успешно изменен"}


@router.post("/change-email")
async def change_email(
    data: EmailChange,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
):
    # 1. Проверяем, правильный ли пароль ввел пользователь
    if not security.verify_password(data.password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Неверный пароль")
    
    # 2. Проверяем, не занят ли новый email другим пользователем
    existing_user = await crud_user.get_user_by_email(db, email=data.new_email)
    if existing_user and existing_user.id != current_user.id:
        raise HTTPException(status_code=400, detail="Этот email уже используется другим пользователем")
    
    if existing_user and existing_user.id == current_user.id:
         raise HTTPException(status_code=400, detail="Это уже ваш текущий email")

    # 3. Если всё ок, меняем email
    current_user.email = data.new_email
    await db.commit()
    await db.refresh(current_user)
    
    return {"message": "Email успешно изменен"}