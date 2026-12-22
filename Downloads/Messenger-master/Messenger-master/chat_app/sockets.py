import flask
import flask_login
from flask_socketio import join_room, leave_room
from app.settings import socketio_server
from chat_app.models import Message
from .app import online_users
from app.db import DATABASE as DB
from .models import Chat

def get_member_chat(chat_id):
    """Чат, лише якщо поточний користувач є його учасником."""
    chat = Chat.query.get(chat_id) if chat_id else None
    user = flask_login.current_user
    if chat and user.is_authenticated and (chat.user_id == user.id or user in chat.users):
        return chat


def send_members(chat):
    members = [{
        "id": u.id,
        "name": u.full_name,
        "initials": u.initials,
        "username": u.username,
        "birth_date": u.birth_date.strftime("%Y-%m-%d") if u.birth_date else None,
        "age": u.age,
        "gender": None if u.gender is None else ("Чоловік" if u.gender else "Жінка"),
        "is_online": u.id in online_users,
    } for u in chat.users]
    socketio_server.emit("display_status", {"chat_id": chat.id, "members": members},
                        to=f"room_of_group_{chat.id}")

def remove_from_chat_room(user_id, chat):
    """Прибирає користувача з кімнати чату і повідомляє тих, хто залишився."""
    for sid in online_users.get(user_id, set()):
        socketio_server.server.leave_room(sid, f"room_of_group_{chat.id}", namespace="/")
    send_members(chat)

def disconnect_deleted_user(user_id, chats):
    """Прибирає видаленого користувача з кімнат та оновлює списки учасників."""
    for sid in online_users.pop(user_id, set()):
        for chat in chats:
            socketio_server.server.leave_room(sid, f"room_of_group_{chat.id}", namespace="/")
    for chat in chats:
        send_members(chat)

@socketio_server.on("message")
def handle_message_send(data):
    chat = get_member_chat(data.get("chat_id"))
    text = (data.get("message") or "").strip()
    if not chat or not text:
        return
    user = flask_login.current_user
    message = Message(user_id=user.id, content=text, chat_id=chat.id)
    DB.session.add(message)
    DB.session.commit()
    socketio_server.emit("message", {
        "message": text, "user_id": user.id, "name": user.full_name,
        "initials": user.initials, "time": message.created_at.strftime("%H:%M"),
    }, to=f"room_of_group_{chat.id}")


@socketio_server.on("join_group_room")
def handle_join_group_room(data):
    if get_member_chat(data.get("chat_id")):
        join_room(f"room_of_group_{data['chat_id']}")


@socketio_server.on("user_connect")
def handle_user_connect(data: dict):
    if not flask_login.current_user.is_authenticated:
        return
    online_users.setdefault(flask_login.current_user.id, set()).add(flask.request.sid)
    chat = get_member_chat(data.get("chatId"))
    if chat:
        join_room(f"room_of_group_{chat.id}")
        send_members(chat)


@socketio_server.on("disconnect")
def handle_disconnect():
    user = flask_login.current_user
    if not user.is_authenticated:
        return
    sids = online_users.get(user.id, set())
    sids.discard(flask.request.sid)
    if not sids:
        online_users.pop(user.id, None)
    for chat in user.chats:
        send_members(chat)
