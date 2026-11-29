import logging
import os
import smtplib
from email.message import EmailMessage
from ssl import create_default_context

logger = logging.getLogger(__name__)


def enviar_recuperacion(destino: str, token: str) -> None:
    host = os.getenv("SMTP_HOST", "")
    if not host:
        logger.warning("SMTP no está configurado para recuperación.")
        return

    sender = os.getenv("SMTP_FROM", "no-reply@example.test")
    mensaje = EmailMessage()
    mensaje["From"] = sender
    mensaje["To"] = destino
    mensaje["Subject"] = "Recuperación de contraseña"
    mensaje.set_content(
        "Usa el siguiente código para restablecer tu contraseña. "
        "Caduca en 15 minutos y se puede usar una vez.\n\n"
        f"{token}\n\nSi no lo pediste, ignora este correo."
    )

    try:
        with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=5) as smtp:
            if os.getenv("SMTP_STARTTLS", "true").lower() == "true":
                smtp.starttls(context=create_default_context())
            if usuario := os.getenv("SMTP_USER"):
                smtp.login(usuario, os.environ["SMTP_PASSWORD"])
            smtp.send_message(mensaje)
    except (OSError, ValueError, KeyError):
        logger.warning("No se pudo entregar un correo de recuperación.")
