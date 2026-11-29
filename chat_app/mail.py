import os
import smtplib
import ssl
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr

import dotenv
import flask

# Ілюстрація для листа (PNG, бо Gmail не показує SVG)
ART_PATH = os.path.join(os.path.dirname(__file__), "static", "media", "email_art.png")

SUBJECT = "Перевірка пошти"

# Налаштування пошти, з якої йдуть листи
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465
# Логін і пароль застосунку Gmail беремо з файлу .env (SMTP_USER, SMTP_PASSWORD)
dotenv.load_dotenv()
MAIL_FROM_NAME = "World IT"

PLAIN_TEXT = (
    "Вас вітає команда World IT !\n\n"
    "Щоб завершити реєстрацію та переконатися, що саме ви є власником цієї "
    "електронної адреси, будь ласка, підтвердіть свою пошту:\n{url}\n\n"
    "Якщо у вас виникнуть питання — ми завжди раді допомогти!\n"
    "З найкращими побажаннями, команда World IT Academy"
)


def render_verification_email(verify_url="#", art_src="cid:art"):
    return flask.render_template(
        "emails/verify_email.html",
        verify_url=verify_url,
        art_src=art_src,
    )


def send_verification_email(to_email, verify_url="#"):
    host = SMTP_HOST
    port = SMTP_PORT
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    
    if not (user and password):
        raise RuntimeError("У файлі .env не задано SMTP_USER і SMTP_PASSWORD")
    
    from_email = user
    from_name = MAIL_FROM_NAME

    message = MIMEMultipart("related")
    message["Subject"] = SUBJECT
    message["From"] = formataddr((from_name, from_email))
    message["To"] = to_email

    alternative = MIMEMultipart("alternative")
    alternative.attach(MIMEText(PLAIN_TEXT.format(url=verify_url), "plain", "utf-8"))
    alternative.attach(
        MIMEText(render_verification_email(verify_url, "cid:art"), "html", "utf-8")
    )
    message.attach(alternative)

    with open(ART_PATH, "rb") as file:
        image = MIMEImage(file.read(), subtype="png")
    image.add_header("Content-ID", "<art>")
    image.add_header("Content-Disposition", "inline", filename="world-it.png")
    message.attach(image)

    context = ssl.create_default_context()

    if port == 465:
        with smtplib.SMTP_SSL(host, port, context=context, timeout=15) as server:
            server.login(user, password)
            server.send_message(message)
    else:
        with smtplib.SMTP(host, port, timeout=15) as server:
            server.starttls(context=context)
            server.login(user, password)
            server.send_message(message)

    return True
