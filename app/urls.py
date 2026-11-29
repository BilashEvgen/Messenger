from .settings import main_app
from chat_app.views import render_reg, render_reg_success, render_verify
from chat_app.views import render_opened_chat
from chat_app.views import render_chat
from chat_app.views import render_auth, render_logout
from chat_app.app import chat_app_blueprint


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


main_app.register_blueprint(blueprint = chat_app_blueprint)
