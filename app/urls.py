from .settings import main_app
from chat_app.views import render_reg
from chat_app.views import render_opened_chat
# Импортировать функции отображения
from chat_app.views import render_chat
from chat_app.views import search_chats, create_chat, delete_chat, join_chat
from chat_app.views import render_auth, render_logout
from chat_app.views import render_reg_success, render_verify
from chat_app.views import update_profile, delete_account
from chat_app.app import chat_app_blueprint
from chat_app.views import search_chats, create_chat, delete_chat, join_chat, leave_chat


main_app.add_url_rule(
    rule = "/",
    view_func = render_chat

)

main_app.add_url_rule(
    rule = "/reg",
    view_func = render_reg,
    methods = ["GET", "POST"]
)

main_app.add_url_rule(
    rule = "/reg/success",
    view_func = render_reg_success
)

# endpoint = "verify_email" - саме цю назву використовує url_for() у make_verify_url()
main_app.add_url_rule(
    rule = "/verify/<token>",
    endpoint = "verify_email",
    view_func = render_verify
)

main_app.add_url_rule(
    rule = "/auth",
    view_func = render_auth,
    methods = ["GET", "POST"]
)

main_app.add_url_rule(
    rule = "/logout",
    view_func = render_logout,
    methods = ["GET", "POST"]
)


main_app.add_url_rule(
    rule= "/chat/<int:chat_id>",
    view_func= render_opened_chat,
    methods = ["GET", "POST"]
)




main_app.add_url_rule(
    rule = "/chats/search",
    view_func = search_chats
)

main_app.add_url_rule(
    rule = "/chats/create",
    view_func = create_chat,
    methods = ["POST"]
)

main_app.add_url_rule(
    rule = "/chats/<int:chat_id>/delete",
    view_func = delete_chat,
    methods = ["POST"]
)

main_app.add_url_rule(
    rule = "/chats/<int:chat_id>/join",
    view_func = join_chat,
    methods = ["POST"]
)


main_app.add_url_rule(
    rule="/profile", 
    view_func=update_profile, 
    methods=["POST"])

main_app.add_url_rule(
    rule = "/chats/<int:chat_id>/leave",
    view_func = leave_chat,
    methods = ["POST"]
)

main_app.add_url_rule(
    rule = "/profile/delete",
    view_func = delete_account,
    methods = ["POST"]
)

main_app.register_blueprint(blueprint = chat_app_blueprint)
