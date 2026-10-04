"""Email service for PacketFive LMS."""

from app.core.config import settings
from app.utils.logger import get_logger

log = get_logger(__name__)


async def send_verification_email(email: str, code: str) -> None:
    """Send a 6-digit verification code. In dev mode, logs it."""
    if settings.email_dev_mode:
        log.info("DEV MODE – verification code for %s: %s", email, code)
        return
    await _send_smtp(
        to=email,
        subject="Verify your PacketFive LMS email",
        body=f"Your PacketFive LMS verification code is: {code}\n\nThis code expires in 30 minutes.",
    )


async def send_welcome_email(email: str, username: str) -> None:
    if settings.email_dev_mode:
        log.info("DEV MODE – welcome email skipped for %s", email)
        return
    await _send_smtp(
        to=email,
        subject="Welcome to PacketFive LMS!",
        body=f"Hi {username},\n\nWelcome to PacketFive LMS - your AI/HPC learning platform.\n\nVisit {settings.site_url}/learn to get started.",
    )


async def _send_smtp(to: str, subject: str, body: str) -> None:
    try:
        from email.mime.text import MIMEText

        import aiosmtplib
        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = settings.email_from
        msg["To"] = to
        await aiosmtplib.send(msg, hostname=settings.smtp_host, port=settings.smtp_port, username=settings.smtp_user, password=settings.smtp_password, start_tls=settings.smtp_tls)
        log.info("Email sent to %s: %s", to, subject)
    except Exception as exc:
        log.error("Failed to send email to %s: %s", to, exc)
