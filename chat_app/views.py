from chat_app.models import Chat
import flask
import werkzeug.security
from chat_app.models import User
import flask_login
from chat_app.mail import send_verification_email, render_verification_email

from app.db import DATABASE
import werkzeug
from chat_app.models import User
from itsdangerous import BadSignature, URLSafeTimedSerializer

VERIFY_SALT = "email-verify"
VERIFY_MAX_AGE = 60 * 10


def verify_serializer():
    return URLSafeTimedSerializer(flask.current_app.secret_key, salt = VERIFY_SALT)


def make_verify_url(user_id):
    token = verify_serializer().dumps(user_id)
    # _external=True - повне посилання (http://хост/verify/...) для листа
    return flask.url_for("verify_email", token = token, _external = True)


def render_chat():
    
    if flask_login.current_user.is_authenticated:
        
        chats = Chat.query.all()
        
        data = {
            "can_logout": True,
            "chats": chats
        }
        
        return flask.render_template("chat.html", **data)
    
    return flask.render_template("chat.html")

WEBMAIL = {
    "gmail.com": "https://mail.google.com/",
    "googlemail.com": "https://mail.google.com/",
    "ukr.net": "https://mail.ukr.net/",
    "meta.ua": "https://webmail.meta.ua/",
    "i.ua": "https://mail.i.ua/",
    "outlook.com": "https://outlook.live.com/mail/",
    "hotmail.com": "https://outlook.live.com/mail/",
    "icloud.com": "https://www.icloud.com/mail",
    "yahoo.com": "https://mail.yahoo.com/",
}


def get_mail_url(email):
    domain = email.rsplit("@", 1)[-1].lower() if email else ""
    return WEBMAIL.get(domain, "mailto:" + (email or ""))


def render_reg():
    
    if flask_login.current_user.is_authenticated: 
        return flask.redirect("/")
        

    if flask.request.method == "POST":
        email = (flask.request.form.get("email") or "").strip().lower()
        password = flask.request.form.get("password")
        
        if not (email and password):
            return flask.render_template(
                "registration.html",
                error = "Заповніть усі поля",
                email = email
            )
        
        if User.query.filter_by(email = email).first():
            return flask.render_template(
                "registration.html",
                error = "Користувач з такою поштою вже існує",
                email = email
            )
        
        password_hash = werkzeug.security.generate_password_hash(password)
        
        user = User(
            email = email, 
            password = password_hash
        )
        
        # Спочатку зберігаємо користувача, щоб мати його id для посилання в листі
        DATABASE.session.add(user)
        DATABASE.session.commit()
        
        try:
            send_verification_email(email, verify_url = make_verify_url(user.id))
        except Exception as error:
            print(f"[mail] Не вдалося надіслати лист: {error}")
            
            # Лист не пішов - прибираємо користувача, щоб можна було спробувати ще раз
            DATABASE.session.delete(user)
            DATABASE.session.commit()
            
            return flask.render_template(
                "registration.html",
                error = "Не вдалося надіслати лист. Перевірте пошту та спробуйте ще раз",
                email = email
            )
        
        flask.session["reg_email"] = email
        
        return flask.redirect("/reg/success")
    
    return flask.render_template("registration.html")


def render_reg_success():
    
    email = flask.session.get("reg_email")
    
    # Без реєстрації сюди потрапити не можна
    if not email:
        return flask.redirect("/reg")
    
    return flask.render_template(
        "registration_success.html",
        mail_url = get_mail_url(email)
    )

def render_verify(token):
    try:
        user_id = verify_serializer().loads(token, max_age = VERIFY_MAX_AGE)
    except BadSignature:
        # BadSignature охоплює і SignatureExpired (посилання застаріло)
        return flask.render_template(
            "auth.html",
            error = "Посилання недійсне або застаріле. Увійдіть за паролем"
        )
    
    user = User.query.get(user_id)
    
    if user is None:
        return flask.redirect("/reg")
    
    # Автоматичний вхід в акаунт
    flask_login.login_user(user = user)
    flask.session.pop("reg_email", None)
    
    # Перекидаємо на головну сторінку
    return flask.redirect("/")


def render_auth():
    
    # flask_login.current_user - объект текущего пользователя
    # flask_login.current_user.is_authenticated - запись о том, есть ли сессия у пользователя
    # is_authenticated - True/False
    
    if flask_login.current_user.is_authenticated:
        return flask.redirect("/")
    
    # flask.redirect() - меняет страницу пользователя
    
    # проверяем тип запроса, получаем почту и пароль
    if flask.request.method == "POST":
        email = flask.request.form.get("email")
        password = flask.request.form.get("password")
        
        if email and password:
            # проверяем совпадает ли почта
            user = User.query.filter_by(email = email)
            
            # Он отправляет запрос, возвращает объект пользователя
            user = user.scalar()
            
            if user:
                # проверяем правильность пароля и хешируем его
                is_correct_password = werkzeug.security.check_password_hash(
                    pwhash=user.password, 
                    password = password
                )
                
                
                if is_correct_password:
                    # проверка пользователя
                    flask_login.login_user(user=user)
                    
                    return flask.redirect('/')
                
                else:
                    # проверка логина и пароля
                    data = {
                        "error": "Логін або пароль введено невірно",
                        "email": email,
                        "password": password
                    }
                    # **data - распаковка словаря
                    return flask.render_template("auth.html", **data)
                
            else:
                data = {
                    "error": "Такого користувача не існує",
                    "email": email,
                    "password": password
                }
                return flask.render_template("auth.html", **data)
        else:
            data = {
                "error": "Заповніть усі поля",
                "email": email,
                "password": password
            }
            return flask.render_template("auth.html", **data)
        
    return flask.render_template("auth.html")


# redirect - обязательный return
# render_template - обязательный return

def render_logout():
    
    flask_login.logout_user()

    return flask.redirect("/auth")

def render_opened_chat(chat_id):
    
    chat = Chat.query.get(chat_id)
    
    all_chats = Chat.query.all()
    # Собрать словарь с чатом
    if chat is None:
        return flask.redirect("/")
    
    context = {
        "id": chat.id,
        "title": chat.title,
        "chats": all_chats
    }
    # Передать словарь на шаблон
    return flask.render_template("opened_chat.html", **context)
