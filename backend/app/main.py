from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select
from datetime import datetime, timedelta
import logging

from app.core.config import settings
from app.api.routes import auth, plants
from app.db.session import AsyncSessionLocal
from app.models.user import User
from app.models.plant import Plant, UserPlant
from app.core.minio_client import init_minio
from app.core.mailer import send_watering_email

# Используем логгер Uvicorn, чтобы сообщения точно были видны в docker compose logs
logger = logging.getLogger("uvicorn.error")

app = FastAPI(title=settings.PROJECT_NAME)

# --- НАСТРОЙКА CORS ---
origins = [
    "http://localhost",
    "http://localhost:80",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- ФОНОВАЯ ЗАДАЧА: ОТПРАВКА EMAIL ---
async def check_and_send_emails():
    logger.info("🔍 Проверка растений...")
    async with AsyncSessionLocal() as db:
        now = datetime.utcnow()
        
        # Ищем растения, у которых дата полива прошла
        result = await db.execute(
            select(UserPlant, User, Plant)
            .join(User, UserPlant.user_id == User.id)
            .join(Plant, UserPlant.plant_id == Plant.id)
            .where(UserPlant.next_watering_at <= now)
        )
        
        plants_to_water = result.all()
        
        for user_plant, user, plant in plants_to_water:
            # Проверяем, не отправляли ли уже письмо за последние 24 часа
            if user_plant.last_notified_at is None or (now - user_plant.last_notified_at) > timedelta(hours=24):
                plant_name = user_plant.custom_name or plant.name
                try:
                    await send_watering_email(user.email, plant_name)
                    logger.info(f"✅ Уведомление отправлено на {user.email} (растение: {plant_name})")
                    
                    # ЗАПОМИНАЕМ время отправки, но ДАТУ ПОЛИВА НЕ ТРОГАЕМ!
                    user_plant.last_notified_at = now
                    
                except Exception as e:
                    logger.error(f"❌ Ошибка отправки письма для {user.email}: {e}")
        
        await db.commit()


# --- ЗАПУСК ПРИЛОЖЕНИЯ ---
scheduler = AsyncIOScheduler()

@app.on_event("startup")
async def startup():
    # Инициализация MinIO
    try:
        init_minio()
    except Exception as e:
        logger.error(f"⚠️ Не удалось инициализировать MinIO: {e}")
    
    # ЗАПУСК ПЛАНИРОВЩИКА
    # minutes=1 и next_run_time=datetime.now() — ТОЛЬКО ДЛЯ ТЕСТА!
    # После проверки поменяй на minutes=60 и убери next_run_time.
    scheduler.add_job(
        check_and_send_emails,
        'interval',
        minutes=1,
        next_run_time=datetime.now()  # <-- Запуск сразу при старте
    )
    scheduler.start()
    logger.info("⏰ Планировщик email-уведомлений запущен (интервал: 1 минута).")

@app.on_event("shutdown")
async def shutdown():
    scheduler.shutdown()

# Подключаем роутеры
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(plants.router, prefix="/api", tags=["Plants"])

@app.get("/")
def read_root():
    return {"message": f"Добро пожаловать в {settings.PROJECT_NAME} API!"}