from django.contrib import messages
from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from team_finder.pagination import paginate_queryset
from users.constants import USERS_PER_PAGE
from users.forms import ChangePasswordForm, LoginForm, ProfileEditForm, RegisterForm
from users.models import User


def register(request):
    form = RegisterForm(request.POST or None)
    if not form.is_valid():
        return render(request, "users/register.html", {"form": form})

    form.save()
    messages.success(request, "Регистрация прошла успешно. Войдите в аккаунт.")
    return redirect("users:login")


def login_view(request):
    if request.user.is_authenticated:
        return redirect("projects:list")

    form = LoginForm(request=request, data=request.POST or None)
    if not form.is_valid():
        return render(request, "users/login.html", {"form": form})

    auth_login(request, form.user)
    return redirect("projects:list")


def logout_view(request):
    auth_logout(request)
    return redirect("projects:list")


def user_list(request):
    participants = User.objects.all()
    page = paginate_queryset(request, participants, USERS_PER_PAGE)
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
    profile_user = get_object_or_404(User, pk=pk)
    return render(request, "users/user-details.html", {"user": profile_user})


@login_required
def edit_profile(request):
    form = ProfileEditForm(
        request.POST or None,
        request.FILES or None,
        instance=request.user,
    )
    if not form.is_valid():
        return render(request, "users/edit_profile.html", {"form": form})

    form.save()
    return redirect("users:detail", pk=request.user.pk)


@login_required
def change_password(request):
    form = ChangePasswordForm(request.user, request.POST or None)
    if not form.is_valid():
        return render(request, "users/change_password.html", {"form": form})

    user = form.save()
    update_session_auth_hash(request, user)
    return redirect("users:detail", pk=request.user.pk)
