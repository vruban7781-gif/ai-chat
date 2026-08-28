from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required

import requests

from .models import UserProfile, ChatSession, ChatMessage


# =========================================================
# OLLAMA SETTINGS
# =========================================================

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"

# You have this model installed
OLLAMA_MODEL = "qwen2.5:0.5b"


# =========================================================
# HOME
# =========================================================

def home(request):

    if request.user.is_authenticated:
        return redirect("dashboard")

    return render(
        request,
        "index.html"
    )


# =========================================================
# SIGNUP
# =========================================================

def signup(request):

    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":

        username = request.POST.get(
            "username",
            ""
        ).strip()

        email = request.POST.get(
            "email",
            ""
        ).strip()

        password = request.POST.get(
            "password",
            ""
        )

        confirm_password = request.POST.get(
            "confirm_password",
            ""
        )

        # -----------------------------------------
        # VALIDATION
        # -----------------------------------------

        if not username:

            messages.error(
                request,
                "Please enter username."
            )

            return render(
                request,
                "signup.html"
            )

        if not email:

            messages.error(
                request,
                "Please enter email."
            )

            return render(
                request,
                "signup.html"
            )

        if not password:

            messages.error(
                request,
                "Please enter password."
            )

            return render(
                request,
                "signup.html"
            )

        if len(password) < 6:

            messages.error(
                request,
                "Password must contain at least 6 characters."
            )

            return render(
                request,
                "signup.html"
            )

        if password != confirm_password:

            messages.error(
                request,
                "Passwords do not match."
            )

            return render(
                request,
                "signup.html"
            )

        # -----------------------------------------
        # CHECK USERNAME
        # -----------------------------------------

        if User.objects.filter(
            username=username
        ).exists():

            messages.error(
                request,
                "Username already exists."
            )

            return render(
                request,
                "signup.html"
            )

        # -----------------------------------------
        # CHECK EMAIL
        # -----------------------------------------

        if User.objects.filter(
            email__iexact=email
        ).exists():

            messages.error(
                request,
                "Email already exists."
            )

            return render(
                request,
                "signup.html"
            )

        # -----------------------------------------
        # CREATE USER
        #
        # create_user() automatically hashes
        # the password.
        # -----------------------------------------

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        # -----------------------------------------
        # CREATE PROFILE
        # -----------------------------------------

        UserProfile.objects.get_or_create(
            user=user
        )

        messages.success(
            request,
            "Account created successfully. Please sign in."
        )

        return redirect("signin")

    return render(
        request,
        "signup.html"
    )


# =========================================================
# SIGNIN
# =========================================================

def signin(request):

    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":

        email = request.POST.get(
            "email",
            ""
        ).strip()

        password = request.POST.get(
            "password",
            ""
        )

        if not email or not password:

            messages.error(
                request,
                "Please enter email and password."
            )

            return render(
                request,
                "signin.html"
            )

        # -----------------------------------------
        # FIND USER USING EMAIL
        # -----------------------------------------

        try:

            user_obj = User.objects.get(
                email__iexact=email
            )

        except User.DoesNotExist:

            messages.error(
                request,
                "Invalid email or password."
            )

            return render(
                request,
                "signin.html"
            )

        # -----------------------------------------
        # AUTHENTICATE
        # -----------------------------------------

        user = authenticate(
            request,
            username=user_obj.username,
            password=password
        )

        if user is None:

            messages.error(
                request,
                "Invalid email or password."
            )

            return render(
                request,
                "signin.html"
            )

        # -----------------------------------------
        # LOGIN
        # -----------------------------------------

        login(
            request,
            user
        )

        # -----------------------------------------
        # PROFILE
        # -----------------------------------------

        UserProfile.objects.get_or_create(
            user=user
        )

        return redirect("dashboard")

    return render(
        request,
        "signin.html"
    )


# =========================================================
# LOGOUT
# =========================================================

def logout_view(request):

    logout(request)

    return redirect("home")


# =========================================================
# DASHBOARD
# =========================================================

@login_required(login_url="signin")
def dashboard(request):

    sessions = ChatSession.objects.filter(
        user=request.user
    ).order_by(
        "-updated_at"
    )

    return render(
        request,
        "dashboard.html",
        {
            "sessions": sessions
        }
    )


# =========================================================
# PROFILE
# =========================================================

@login_required(login_url="signin")
def profile(request):

    profile_obj, created = (
        UserProfile.objects.get_or_create(
            user=request.user
        )
    )

    if request.method == "POST":

        phone = request.POST.get(
            "phone",
            ""
        ).strip()

        profile_obj.phone = phone

        profile_obj.save()

        messages.success(
            request,
            "Profile updated successfully."
        )

        return redirect("profile")

    return render(
        request,
        "profile.html",
        {
            "profile": profile_obj
        }
    )


# =========================================================
# GUEST PAGE
# =========================================================

def guest(request):

    return render(
        request,
        "guest.html"
    )


# =========================================================
# CREATE NEW CHAT
# =========================================================

@login_required(login_url="signin")
def new_chat(request):

    session = ChatSession.objects.create(
        user=request.user,
        title="New Chat"
    )

    return redirect(
        "chat_room_session",
        session_id=session.id
    )


# =========================================================
# CHAT ROOM
# =========================================================

@login_required(login_url="signin")
def chat_room_session(
    request,
    session_id
):

    session = get_object_or_404(
        ChatSession,
        id=session_id,
        user=request.user
    )

    chat_messages = ChatMessage.objects.filter(
        session=session
    ).order_by(
        "created_at"
    )

    return render(
        request,
        "chat.html",
        {
            "session": session,
            "chat_messages": chat_messages
        }
    )


# =========================================================
# OLLAMA FUNCTION
# =========================================================

def get_ollama_response(message):

    payload = {

        "model": OLLAMA_MODEL,

        "prompt": message,

        "stream": False

    }

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=120
    )

    response.raise_for_status()

    data = response.json()

    answer = data.get(
        "response",
        ""
    ).strip()

    if not answer:

        raise Exception(
            "Ollama returned an empty response."
        )

    return answer


# =========================================================
# LOGGED-IN USER CHAT
# =========================================================

@login_required(login_url="signin")
def send_message(
    request,
    session_id
):

    # -----------------------------------------
    # ONLY POST
    # -----------------------------------------

    if request.method != "POST":

        return JsonResponse(
            {
                "success": False,
                "error": "POST request required."
            },
            status=405
        )

    # -----------------------------------------
    # GET SESSION
    # -----------------------------------------

    session = get_object_or_404(
        ChatSession,
        id=session_id,
        user=request.user
    )

    # -----------------------------------------
    # GET MESSAGE
    # -----------------------------------------

    message = request.POST.get(
        "message",
        ""
    ).strip()

    if not message:

        return JsonResponse(
            {
                "success": False,
                "error": "Please enter a message."
            },
            status=400
        )

    # -----------------------------------------
    # ASK OLLAMA
    # -----------------------------------------

    try:

        answer = get_ollama_response(
            message
        )

    except requests.exceptions.ConnectionError:

        return JsonResponse(
            {
                "success": False,
                "error": (
                    "Cannot connect to Ollama. "
                    "Make sure Ollama is running."
                )
            },
            status=503
        )

    except requests.exceptions.Timeout:

        return JsonResponse(
            {
                "success": False,
                "error": (
                    "Ollama response timed out."
                )
            },
            status=504
        )

    except requests.exceptions.HTTPError as e:

        return JsonResponse(
            {
                "success": False,
                "error": (
                    "Ollama HTTP error: "
                    + str(e)
                )
            },
            status=500
        )

    except Exception as e:

        return JsonResponse(
            {
                "success": False,
                "error": (
                    "AI Error: "
                    + str(e)
                )
            },
            status=500
        )

    # -----------------------------------------
    # SAVE USER + AI MESSAGE
    # -----------------------------------------

    try:

        ChatMessage.objects.create(
            session=session,
            role="user",
            content=message
        )

        ChatMessage.objects.create(
            session=session,
            role="assistant",
            content=answer
        )

        # Update session timestamp
        session.save()

    except Exception as e:

        return JsonResponse(
            {
                "success": False,
                "error": (
                    "Database Error: "
                    + str(e)
                )
            },
            status=500
        )

    # -----------------------------------------
    # RETURN RESPONSE
    # -----------------------------------------

    return JsonResponse(
        {
            "success": True,
            "response": answer
        }
    )


# =========================================================
# GUEST AI CHAT
# =========================================================

def ai_chat(request):

    if request.method != "POST":

        return JsonResponse(
            {
                "success": False,
                "error": "POST request required."
            },
            status=405
        )

    message = request.POST.get(
        "message",
        ""
    ).strip()

    if not message:

        return JsonResponse(
            {
                "success": False,
                "error": "Please enter a message."
            },
            status=400
        )

    # -----------------------------------------
    # OLLAMA
    # -----------------------------------------

    try:

        answer = get_ollama_response(
            message
        )

    except requests.exceptions.ConnectionError:

        return JsonResponse(
            {
                "success": False,
                "error": (
                    "Cannot connect to Ollama. "
                    "Make sure Ollama is running."
                )
            },
            status=503
        )

    except requests.exceptions.Timeout:

        return JsonResponse(
            {
                "success": False,
                "error": (
                    "Ollama response timed out."
                )
            },
            status=504
        )

    except requests.exceptions.HTTPError as e:

        return JsonResponse(
            {
                "success": False,
                "error": (
                    "Ollama HTTP error: "
                    + str(e)
                )
            },
            status=500
        )

    except Exception as e:

        return JsonResponse(
            {
                "success": False,
                "error": (
                    "AI Error: "
                    + str(e)
                )
            },
            status=500
        )

    # -----------------------------------------
    # RESPONSE
    # -----------------------------------------

    return JsonResponse(
        {
            "success": True,
            "response": answer
        }
    )