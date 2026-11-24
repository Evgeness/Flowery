from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType
from pydantic import EmailStr
from app.core.config import settings


conf = ConnectionConfig(
    MAIL_USERNAME=settings.MAIL_USERNAME,
    MAIL_PASSWORD=settings.MAIL_PASSWORD,
    MAIL_FROM=settings.MAIL_FROM,
    MAIL_PORT=settings.MAIL_PORT,
    MAIL_SERVER=settings.MAIL_SERVER,
    MAIL_STARTTLS=settings.MAIL_STARTTLS,
    MAIL_SSL_TLS=settings.MAIL_SSL_TLS,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True
)

async def send_watering_email(email_to: EmailStr, plant_name: str):
    html = f"""
    <h3>🌱 Пора полить ваше растение!</h3>
    <p>Ваше растение <b>{plant_name}</b> нуждается в поливе.</p>
    <p>Пожалуйста, зайдите в приложение Flowery и нажмите «Полить».</p>
    """
    
    message = MessageSchema(
        subject="Flowery: Напоминание о поливе",
        recipients=[email_to],
        body=html,
        subtype=MessageType.html
    )
    
    fm = FastMail(conf)
    await fm.send_message(message)

async def send_test_email(email_to: EmailStr):
    html = """
    <h3>🌱 Привет из Flowery!</h3>
    <p>Это тестовое письмо. Значит, уведомления настроены правильно и будут приходить вам вовремя.</p>
    """
    
    message = MessageSchema(
        subject="Flowery: Проверка связи",
        recipients=[email_to],
        body=html,
        subtype=MessageType.html
    )
    
    fm = FastMail(conf)
    await fm.send_message(message)
