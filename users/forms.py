from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from users.models import User
from users.validators import phone_variants, validate_github_url, validate_phone


class RegisterForm(forms.Form):
    """Форма регистрации нового пользователя."""

    name = forms.CharField(label="Имя", max_length=124)
    surname = forms.CharField(label="Фамилия", max_length=124)
    email = forms.EmailField(label="Адрес электронной почты")
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)

    def clean_email(self) -> str:
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Пользователь с таким email уже зарегистрирован.")
        return email

    def clean_password(self) -> str:
        password = self.cleaned_data["password"]
        validate_password(password)
        return password

    def save(self) -> User:
        """Создаёт пользователя с автоматически сгенерированным аватаром."""
        return User.objects.create_user(
            email=self.cleaned_data["email"],
            password=self.cleaned_data["password"],
            name=self.cleaned_data["name"],
            surname=self.cleaned_data["surname"],
            phone=self._build_default_phone(self.cleaned_data["email"]),
        )

    @staticmethod
    def _build_default_phone(email: str) -> str:
        """Подбирает свободный номер-заглушку.

        Телефон обязателен в модели, но при регистрации по заданию
        запрашиваются только имя, фамилия, email и пароль. Пользователь
        указывает настоящий номер на странице редактирования профиля.
        """
        digits = "".join(char for char in email if char.isdigit())[:10].ljust(10, "0")
        candidate = validate_phone(f"+7{digits}")
        suffix = 0
        while User.objects.filter(phone__in=phone_variants(candidate)).exists():
            suffix += 1
            candidate = f"+7{(digits[:6] + str(suffix).zfill(4))[-10:]}"
        return candidate


class LoginForm(forms.Form):
    """Форма входа по email и паролю."""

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
    """Форма редактирования публичного профиля."""

    class Meta:
        model = User
        fields = ["name", "surname", "avatar", "about", "phone", "github_url"]
        widgets = {"about": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["avatar"].required = False

    def clean_phone(self) -> str:
        phone = validate_phone(self.cleaned_data["phone"])
        duplicates = User.objects.filter(phone__in=phone_variants(phone))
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
    """Смена пароля: старый пароль и два новых (стандартная форма Django)."""
