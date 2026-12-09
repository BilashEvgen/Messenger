import datetime
import flask_login
from sqlalchemy import Constraint
from app.db import DATABASE as DB

# uq_user_email
# uq - unique - названіе ограніченія
# user - табліца
# email - поле

class User(DB.Model, flask_login.UserMixin):
    __table_args__ = (DB.UniqueConstraint("username", name="uq_user_username"),)
    
    # Тип поля указываем первым
    id = DB.Column(DB.Integer, primary_key = True)
    email = DB.Column(DB.String, unique = True)
    
    # password
    password = DB.Column(DB.String)

    first_name = DB.Column(DB.String)
    last_name = DB.Column(DB.String)
    username = DB.Column(DB.String)
    gender = DB.Column(DB.Boolean)
    birth_date = DB.Column(DB.DateTime)
    avatar_path = DB.Column(DB.String)
    
    # Чати, які створив користувач
    own_chats = DB.relationship("Chat", back_populates="owner")

    @property
    def full_name(self):
        return " ".join(filter(None, [self.first_name, self.last_name])) or self.username or self.email.split("@")[0]

    @property
    def initials(self):
        return "".join(w[0] for w in self.full_name.split()[:2]).upper()

    @property
    def age(self):
        if not self.birth_date:
            return None
        today, born = datetime.date.today(), self.birth_date
        return today.year - born.year - ((today.month, today.day) < (born.month, born.day))

    chats = DB.relationship(
        "Chat",
        back_populates = "users",
        secondary = "user_chat"
    )
    
    # Кирилл
    # One-to-Many
    messages = DB.relationship(
        "Message",
        back_populates = "user",
        uselist = True
    )
    
    # Со сколькими объектами будет связи
    # uselist=True - множество объектов
    # uselist=False - один объект


class Chat(DB.Model):
    id = DB.Column(DB.Integer, primary_key = True)
    title = DB.Column(DB.String)
    
    # user_id
    user_id = DB.Column(
        DB.Integer, 
        DB.ForeignKey("user.id", name="fk_chat_user_id")
    )
    
    owner = DB.relationship("User", back_populates="own_chats")
    
    users = DB.relationship(
        "User",
        back_populates = "chats",
        secondary = "user_chat"
    )
    
    messages = DB.relationship(
        "Message",
        back_populates="chat",
        cascade="all, delete-orphan"
    )


class Message(DB.Model):
    id = DB.Column(DB.Integer, primary_key = True)
    content = DB.Column(DB.String)
    created_at = DB.Column(DB.DateTime, default=datetime.datetime.now)
    
    user_id = DB.Column(
        DB.Integer, 
        DB.ForeignKey("user.id", name="fk_message_user_id")
    )
    
    chat_id = DB.Column(
        DB.Integer, 
        DB.ForeignKey("chat.id", ondelete="CASCADE"), 
        nullable = False
    )
    
    # Егор
    # Настроить связь с моделью User
    user = DB.relationship(
        "User",
        back_populates = "messages"
    )
    
    chat = DB.relationship("Chat", back_populates="messages")

class UserChat(DB.Model):
    
    id = DB.Column(
        
        DB.Integer,
        primary_key = True
    )
    
    user_id = DB.Column(
        DB.Integer,
        DB.ForeignKey("user.id"),
        nullable= False
    )
    
    chat_id = DB.Column(
        DB.Integer,
        DB.ForeignKey("chat.id"),
        nullable= False
    )
