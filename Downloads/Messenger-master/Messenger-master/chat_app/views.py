from chat_app.models import Chat, Message
import datetime
import flask
import werkzeug.security
from chat_app.models import User
import flask_login
from chat_app.mail import send_verification_email, render_verification_email
from chat_app.sockets import remove_from_chat_room, disconnect_deleted_user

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

def get_user_member_chats():
    """Усі чати, учасником (або власником) яких є поточний користувач."""
    user = flask_login.current_user
    
    chats = {chat.id: chat for chat in user.chats}
    
    for chat in Chat.query.filter_by(user_id = user.id).all():
        chats[chat.id] = chat
    
    # Нові чати - зверху
    return sorted(chats.values(), key = lambda chat: chat.id, reverse = True)


def get_own_chat():
    """Власний чат користувача (він може мати лише один)."""
    return Chat.query.filter_by(user_id = flask_login.current_user.id).order_by(Chat.id).first()


def get_chat_container_data():
    """Дані для контейнера чатів: власний чат + чати, де користувач учасник."""
    member_chats = get_user_member_chats()
    own_chat = get_own_chat()
    
    return {
        "own_chat": own_chat,
        "chats": [chat for chat in member_chats if not (own_chat and chat.id == own_chat.id)],
        "member_ids": {chat.id for chat in member_chats},
        "show_empty": True
    }


def render_chat():
    
    if flask_login.current_user.is_authenticated:
        
        data = {
            "can_logout": True,
            **get_chat_container_data()
        }
        
        return flask.render_template("chat.html", **data)
    
    return flask.redirect("/auth")


def search_chats():
    """Пошук чатів за назвою. Повертає HTML-фрагмент зі списком чатів."""
    
    if not flask_login.current_user.is_authenticated:
        return "", 401
    
    query = (flask.request.args.get("q") or "").strip()
    data = get_chat_container_data()
    
    if query:
        # Фільтруємо у Python, бо LIKE в SQLite не враховує регістр для кирилиці
        query = query.casefold()
        own_chat = data["own_chat"]
        
        data["chats"] = sorted(
            [
                chat for chat in Chat.query.all() if (chat.title or "").casefold().startswith(query) and not (own_chat and chat.id == own_chat.id)
            ],
            key = lambda chat: chat.id,
            reverse = True
        )
    
    return flask.render_template("chat_items.html", **data)


def create_chat():
    
    if not flask_login.current_user.is_authenticated:
        return flask.jsonify(error = "Потрібна авторизація"), 401
    
    user = flask_login.current_user._get_current_object()
    
    payload = flask.request.get_json(silent = True) or {}
    title = (payload.get("title") or "").strip()
    
    if not title:
        return flask.jsonify(error = "Введіть назву чату"), 400
    
    if len(title) > 50:
        return flask.jsonify(error = "Назва занадто довга (максимум 50 символів)"), 400
    
    if get_own_chat():
        return flask.jsonify(error = "Ви вже маєте власний чат"), 400
    
    chat = Chat(title = title, user_id = user.id)
    
    # Автор автоматично стає учасником свого чату
    chat.users.append(user)
    
    DATABASE.session.add(chat)
    DATABASE.session.commit()
    
    return flask.jsonify(id = chat.id, title = chat.title)


def delete_chat(chat_id):
    
    if not flask_login.current_user.is_authenticated:
        return flask.jsonify(error = "Потрібна авторизація"), 401
    
    chat = Chat.query.get(chat_id)
    
    if chat is None:
        return flask.jsonify(error = "Чат не знайдено"), 404
    
    # Видалити чат може лише його власник
    if chat.user_id != flask_login.current_user.id:
        return flask.jsonify(error = "Ви не можете видалити цей чат"), 403
    
    # Повʼязані повідомлення видаляються каскадом, а звʼязки з учасниками - разом із чатом
    DATABASE.session.delete(chat)
    DATABASE.session.commit()
    
    return flask.jsonify(ok = True)


def join_chat(chat_id):
    
    if not flask_login.current_user.is_authenticated:
        return flask.jsonify(error = "Потрібна авторизація"), 401
    
    user = flask_login.current_user._get_current_object()
    chat = Chat.query.get(chat_id)
    
    if chat is None:
        return flask.jsonify(error = "Чат не знайдено"), 404
    
    if user not in chat.users:
        chat.users.append(user)
        DATABASE.session.commit()
    
    return flask.jsonify(id = chat.id)


def leave_chat(chat_id):
    
    if not flask_login.current_user.is_authenticated:
        return flask.jsonify(error = "Потрібна авторизація"), 401
    
    user = flask_login.current_user._get_current_object()
    chat = Chat.query.get(chat_id)
    
    if chat is None:
        return flask.jsonify(error = "Чат не знайдено"), 404
    
    # Власник не може вийти зі свого чату, лише видалити його
    if chat.user_id == user.id:
        return flask.jsonify(error = "Власник не може вийти зі свого чату"), 400
    
    if user not in chat.users:
        return flask.jsonify(error = "Ви не є учасником цього чату"), 400
    
    chat.users.remove(user)
    DATABASE.session.commit()
    
    # Відключаємо всі вкладки користувача від кімнати та оновлюємо список учасників
    remove_from_chat_room(user.id, chat)
    
    return flask.jsonify(ok = True)


def get_mail_url(email):
    domain = email.rsplit("@", 1)[-1].lower() if email else ""
    return WEBMAIL.get(domain, "mailto:" + (email or ""))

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
        
        verify_url = make_verify_url(user.id)
        
        try:
            send_verification_email(email, verify_url = verify_url)
        except Exception as error:
            print(f"[mail] Не вдалося надіслати лист: {error}")
            
            if flask.current_app.debug:
                # Під час розробки не блокуємо реєстрацію: посилання виводимо в консоль
                print(f"[mail] Посилання для підтвердження: {verify_url}")
            else:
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
        # Пошту нормалізуємо так само, як під час реєстрації
        email = (flask.request.form.get("email") or "").strip().lower()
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
    
    if not flask_login.current_user.is_authenticated:
        return flask.redirect("/auth")
    
    chat = Chat.query.get(chat_id)
    
    # Відкрити можна лише чат, учасником якого є користувач
    if chat is None or chat.id not in {item.id for item in get_user_member_chats()}:
        return flask.redirect("/")
    
    messages = Message.query.filter_by(chat_id = chat_id)
    
    context = {
        "can_logout": True,
        "id": chat.id,
        "title": chat.title,
        "is_owner": chat.user_id == flask_login.current_user.id,
        "messages": messages,
        **get_chat_container_data()
    }
    
    return flask.render_template("opened_chat.html", **context)


def update_profile():
    """Валідація та збереження налаштувань користувача."""
    if not flask_login.current_user.is_authenticated:
        return flask.jsonify(errors={"form": "Потрібна авторизація"}), 401

    user = flask_login.current_user._get_current_object()
    fields = ("first_name", "last_name", "username", "gender", "birth_date")
    data = {name: flask.request.form.get(name, "").strip() for name in fields}
    data["username"] = data["username"].lstrip("@")
    errors = {name: "Заповніть це поле" for name in fields if not data[name]}

    username = data["username"]
    if username and any((other.username or "").casefold() == username.casefold()
                        for other in User.query.filter(User.id != user.id)):
        errors["username"] = "Це імʼя користувача вже зайняте"

    if data["gender"] and data["gender"] not in ("male", "female"):
        errors["gender"] = "Оберіть стать зі списку"

    birth_date = None
    if data["birth_date"]:
        try:
            birth_date = datetime.datetime.strptime(data["birth_date"], "%Y-%m-%d")
            if birth_date.date() > datetime.date.today():
                errors["birth_date"] = "Дата народження не може бути в майбутньому"
        except ValueError:
            errors["birth_date"] = "Некоректна дата"

    if errors:
        return flask.jsonify(errors=errors), 400

    user.first_name = data["first_name"]
    user.last_name = data["last_name"]
    user.username = username
    user.gender = data["gender"] == "male"  # True - чоловіча, False - жіноча
    user.birth_date = birth_date
    DATABASE.session.commit()
    return flask.jsonify(ok=True)


def delete_account():
    """Видаляє акаунт поточного користувача разом з його власним чатом."""
    if not flask_login.current_user.is_authenticated:
        return flask.jsonify(error = "Потрібна авторизація"), 401

    # Приймаємо лише JSON-запит: звичайна форма з чужого сайту так не може
    if not flask.request.is_json:
        return flask.jsonify(error = "Некоректний запит"), 400

    user = flask_login.current_user._get_current_object()
    user_id = user.id
    # Чужі чати, де користувач був учасником
    joined_chats = [chat for chat in user.chats if chat.user_id != user_id]

    # Власні чати видаляються разом з повідомленнями
    for chat in list(user.own_chats):
        DATABASE.session.delete(chat)

    flask_login.logout_user()
    # Повідомлення в інших чатах лишаються (user_id стає NULL), участь у чатах прибирається
    DATABASE.session.delete(user)
    DATABASE.session.commit()

    disconnect_deleted_user(user_id, joined_chats)

    return flask.jsonify(ok = True)