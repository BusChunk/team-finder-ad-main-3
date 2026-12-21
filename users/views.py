from django.contrib import messages
from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from users.forms import ChangePasswordForm, LoginForm, ProfileEditForm, RegisterForm
from users.models import User

USERS_PER_PAGE = 12


def register(request):
    """Регистрация нового пользователя.

    После успешной регистрации пользователь переходит на страницу входа,
    где может авторизоваться со своим email и паролем.
    """
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Регистрация прошла успешно. Войдите в аккаунт.",
            )
            return redirect("users:login")
    else:
        form = RegisterForm()
    return render(request, "users/register.html", {"form": form})


def login_view(request):
    """Вход по email и паролю."""
    if request.user.is_authenticated:
        return redirect("projects:list")

    if request.method == "POST":
        form = LoginForm(request=request, data=request.POST)
        if form.is_valid():
            auth_login(request, form.user)
            return redirect("projects:list")
    else:
        form = LoginForm()
    return render(request, "users/login.html", {"form": form})


def logout_view(request):
    """Выход из аккаунта и возврат на главную страницу."""
    auth_logout(request)
    return redirect("projects:list")


def user_list(request):
    """Список зарегистрированных пользователей с пагинацией по 12 профилей."""
    participants = User.objects.order_by("-id")
    page = Paginator(participants, USERS_PER_PAGE).get_page(request.GET.get("page"))
    return render(
        request,
        "users/participants.html",
        {
            "participants": page,
            "page_obj": page,
            "is_paginated": page.has_other_pages(),
            "query_string": "",
        },
    )


def user_detail(request, pk: int):
    """Публичный профиль участника платформы."""
    profile_user = get_object_or_404(User, pk=pk)
    return render(request, "users/user-details.html", {"user": profile_user})


@login_required
def edit_profile(request):
    """Редактирование собственного профиля."""
    if request.method == "POST":
        form = ProfileEditForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect("users:detail", pk=request.user.pk)
    else:
        form = ProfileEditForm(instance=request.user)
    return render(request, "users/edit_profile.html", {"form": form})


@login_required
def change_password(request):
    """Смена пароля текущего пользователя."""
    if request.method == "POST":
        form = ChangePasswordForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            return redirect("users:detail", pk=request.user.pk)
    else:
        form = ChangePasswordForm(request.user)
    return render(request, "users/change_password.html", {"form": form})
