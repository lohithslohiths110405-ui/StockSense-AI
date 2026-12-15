"""SMTP email delivery for authentication messages."""

from email.message import EmailMessage
import smtplib
import ssl

from app.core.config import settings


class EmailDeliveryError(RuntimeError):
    """Raised when an authentication email cannot be delivered."""


def send_password_reset_email(to_email: str, reset_url: str) -> None:
    """Send a password reset link using configured SMTP settings."""

    if not settings.smtp_host or not settings.smtp_from_email:
        raise EmailDeliveryError("SMTP_HOST and SMTP_FROM_EMAIL must be configured.")

    message = EmailMessage()
    message["Subject"] = "Reset your StockSense AI password"
    message["From"] = settings.smtp_from_email
    message["To"] = to_email
    message.set_content(
        "We received a request to reset your StockSense AI password.\n\n"
        f"Use this link within {settings.password_reset_token_expire_minutes} minutes:\n"
        f"{reset_url}\n\n"
        "If you did not request this, you can ignore this email."
    )

    try:
        if settings.smtp_use_ssl:
            with smtplib.SMTP_SSL(
                settings.smtp_host,
                settings.smtp_port,
                timeout=settings.smtp_timeout_seconds,
                context=ssl.create_default_context(),
            ) as smtp:
                _send_message(smtp, message)
        else:
            with smtplib.SMTP(
                settings.smtp_host,
                settings.smtp_port,
                timeout=settings.smtp_timeout_seconds,
            ) as smtp:
                if settings.smtp_starttls:
                    smtp.starttls(context=ssl.create_default_context())
                _send_message(smtp, message)
    except (OSError, smtplib.SMTPException, ValueError) as error:
        raise EmailDeliveryError("Unable to deliver the password reset email.") from error


def _send_message(smtp: smtplib.SMTP, message: EmailMessage) -> None:
    if settings.smtp_username:
        smtp.login(settings.smtp_username, settings.smtp_password or "")
    smtp.send_message(message)
