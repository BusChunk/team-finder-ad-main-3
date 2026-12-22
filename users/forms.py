from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from users.avatars import assign_default_avatar
from users.models import User
from users.services import build_placeholder_phone
from users.validators import get_phone_variants, validate_github_url, validate_phone


class RegisterForm(forms.ModelForm):
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ("name", "surname", "email")

    def clean_password(self) -> str:
        password = self.cleaned_data["password"]
        validate_password(password)
        return password

    def save(self, commit: bool = True) -> User:
        user = super().save(commit=False)
        user.phone = build_placeholder_phone(user.email)
        user.set_password(self.cleaned_data["password"])
        assign_default_avatar(user)

        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    email = forms.EmailField(label="Адрес электронной почты")
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)

    error_messages = {
        "invalid_login": "Неверный имейл или пароль.",
    }

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user = None
        super().__init__(*args, **kwargs)

    def clean(self) -> dict:
        cleaned_data = super().clean()
        email = cleaned_data.get("email")
        password = cleaned_data.get("password")

        if email and password:
            self.user = authenticate(
                self.request,
                username=email.lower(),
                password=password,
            )
            if self.user is None:
                raise ValidationError(self.error_messages["invalid_login"])
            if not self.user.is_active:
                raise ValidationError("Аккаунт заблокирован.")
        return cleaned_data


class ProfileEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("name", "surname", "avatar", "about", "phone", "github_url")
        widgets = {"about": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["avatar"].required = False

    def clean_phone(self) -> str:
        phone = validate_phone(self.cleaned_data["phone"])
        duplicates = User.objects.filter(phone__in=get_phone_variants(phone))
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise ValidationError("Пользователь с таким телефоном уже зарегистрирован.")
        return phone

    def clean_github_url(self) -> str:
        github_url = self.cleaned_data.get("github_url", "")
        validate_github_url(github_url)
        return github_url


class ChangePasswordForm(PasswordChangeForm):
    pass
