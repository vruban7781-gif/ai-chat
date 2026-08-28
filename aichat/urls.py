from django.urls import path
from . import views


urlpatterns = [

    # Home
    path(
        "",
        views.home,
        name="home"
    ),

    # Authentication
    path(
        "signin/",
        views.signin,
        name="signin"
    ),

    path(
        "signup/",
        views.signup,
        name="signup"
    ),

    path(
        "logout/",
        views.logout_view,
        name="logout"
    ),

    # Dashboard
    path(
        "dashboard/",
        views.dashboard,
        name="dashboard"
    ),

    # Profile
    path(
        "profile/",
        views.profile,
        name="profile"
    ),

    # Guest
    path(
        "guest/",
        views.guest,
        name="guest"
    ),

    # New logged-in chat
    path(
        "new-chat/",
        views.new_chat,
        name="new_chat"
    ),

    # Logged-in chat room
    path(
        "chat/<int:session_id>/",
        views.chat_room_session,
        name="chat_room_session"
    ),

    # Logged-in send message
    path(
        "send-message/<int:session_id>/",
        views.send_message,
        name="send_message"
    ),

    # Guest AI chat
    path(
        "ai-chat/",
        views.ai_chat,
        name="ai_chat"
    ),
]