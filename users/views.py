from django.contrib import messages
from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from team_finder.constants import DEFAULT_PAGE_NUMBER
from users.constants import USERS_PER_PAGE
from users.forms import ChangePasswordForm, LoginForm, ProfileEditForm, RegisterForm
from users.models import User


def register(request):
    form = RegisterForm(request.POST or None)

    if form.is_valid():
        form.save()
        messages.success(request, "Регистрация прошла успешно. Войдите в аккаунт.")
        return redirect("users:login")

    return render(request, "users/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("projects:list")

    form = LoginForm(request=request, data=request.POST or None)

    if form.is_valid():
        auth_login(request, form.user)
        return redirect("projects:list")

    return render(request, "users/login.html", {"form": form})


def logout_view(request):
    auth_logout(request)
    return redirect("projects:list")


def user_list(request):
    participants = User.objects.all()
    page = Paginator(participants, USERS_PER_PAGE).get_page(
        request.GET.get("page", DEFAULT_PAGE_NUMBER)
    )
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

    if form.is_valid():
        form.save()
        return redirect("users:detail", pk=request.user.pk)

    return render(request, "users/edit_profile.html", {"form": form})


@login_required
def change_password(request):
    form = ChangePasswordForm(request.user, request.POST or None)

    if form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        return redirect("users:detail", pk=request.user.pk)

    return render(request, "users/change_password.html", {"form": form})
