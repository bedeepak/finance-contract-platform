"""
Email service for OTP delivery.
Works with Gmail SMTP (App Password required).
"""
import logging
import random
import string
from app.core.config import settings

logger = logging.getLogger(__name__)


# =========================
# 🔢 OTP Generator
# =========================
def generate_otp(length: int = 6) -> str:
    return "".join(random.choices(string.digits, k=length))


# =========================
# 📧 Send OTP Email
# =========================
async def send_otp_email(email: str, otp: str) -> bool:
    """
    Sends OTP email using SMTP.
    Falls back to console if email fails.
    """

    # ✅ Debug (remove later if needed)
    logger.info(f"SMTP_USER: {settings.SMTP_USER}")
    logger.info(f"FROM_EMAIL: {settings.FROM_EMAIL}")

    if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
        logger.warning("⚠️ SMTP not configured. Falling back to console.")
        print(f"\n{'='*50}\n📧 OTP for {email}: {otp}\n{'='*50}\n")
        return True

    try:
        import aiosmtplib
        from email.mime.multipart import MIMEMultipart
        from email.mime.text import MIMEText

        # =========================
        # 📩 Email Message
        # =========================
        msg = MIMEMultipart("alternative")
        msg["Subject"] = "Your OTP - Contract Clause Analyzer"
        msg["From"] = settings.FROM_EMAIL
        msg["To"] = email

        html_body = f"""
        <html>
          <body style="font-family: Arial, sans-serif;">
            <h2>Contract Clause Analyzer</h2>
            <p>Your OTP is:</p>
            <h1 style="color:#2563eb;">{otp}</h1>
            <p>This OTP expires in 5 minutes.</p>
          </body>
        </html>
        """

        msg.attach(MIMEText(html_body, "html"))

        # =========================
        # 🚀 Send Email
        # =========================
        await aiosmtplib.send(
            msg,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER,
            password=settings.SMTP_PASSWORD,
            use_tls=True,  # ✅ For port 465
        )

        logger.info(f"✅ Email sent successfully to {email}")
        return True

    except Exception as e:
        logger.error(f"❌ Failed to send email: {e}")

        # 🔁 Fallback (still allow testing)
        print(f"\n{'='*50}\n📧 OTP for {email}: {otp}\n{'='*50}\n")
        return True