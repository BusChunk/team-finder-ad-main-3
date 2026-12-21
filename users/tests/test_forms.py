import shutil
import tempfile

from django.test import TestCase, override_settings

from users.forms import LoginForm, ProfileEditForm, RegisterForm
from users.tests.factories import make_user

TEST_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class RegisterFormTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def test_valid_form_creates_user(self):
        form = RegisterForm(
            data={
                "name": "Мария",
                "surname": "Иванова",
                "email": "maria@yandex.ru",
                "password": "StrongPass123",
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertEqual(user.email, "maria@yandex.ru")
        self.assertTrue(user.check_password("StrongPass123"))
        self.assertTrue(user.avatar)

    def test_duplicate_email_is_rejected(self):
        make_user(email="maria@yandex.ru")
        form = RegisterForm(
            data={
                "name": "Мария",
                "surname": "Иванова",
                "email": "maria@yandex.ru",
                "password": "StrongPass123",
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ProfileEditFormTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.user = make_user(phone="+79001112233")

    def test_eight_phone_is_converted_to_plus_seven(self):
        form = ProfileEditForm(
            data={
                "name": "Иван",
                "surname": "Петров",
                "phone": "89001112244",
                "about": "О себе",
                "github_url": "",
            },
            instance=self.user,
        )
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        self.user.refresh_from_db()
        self.assertEqual(self.user.phone, "+79001112244")

    def test_invalid_phone_format(self):
        for phone in ("12345", "99001112233", "8-900-111-22-44", "+7900111223344"):
            form = ProfileEditForm(
                data={"name": "Иван", "surname": "Петров", "phone": phone},
                instance=self.user,
            )
            self.assertFalse(form.is_valid(), phone)
            self.assertIn("phone", form.errors)

    def test_duplicate_phone_with_different_format(self):
        make_user(phone="+79005556677")
        form = ProfileEditForm(
            data={"name": "Иван", "surname": "Петров", "phone": "89005556677"},
            instance=self.user,
        )
        self.assertFalse(form.is_valid())
        self.assertIn("phone", form.errors)

    def test_same_phone_of_current_user_is_allowed(self):
        form = ProfileEditForm(
            data={"name": "Иван", "surname": "Петров", "phone": "89001112233"},
            instance=self.user,
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_github_url_validation(self):
        invalid_urls = (
            "not-a-url",
            "https://gitlab.com/username",
            "https://github.com.evil.com/username",
        )
        for url in invalid_urls:
            form = ProfileEditForm(
                data={
                    "name": "Иван",
                    "surname": "Петров",
                    "phone": "+79001112233",
                    "github_url": url,
                },
                instance=self.user,
            )
            self.assertFalse(form.is_valid(), url)
            self.assertIn("github_url", form.errors)

        form = ProfileEditForm(
            data={
                "name": "Иван",
                "surname": "Петров",
                "phone": "+79001112233",
                "github_url": "https://github.com/username",
            },
            instance=self.user,
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_avatar_is_optional(self):
        form = ProfileEditForm(
            data={"name": "Иван", "surname": "Петров", "phone": "+79001112233"},
            instance=self.user,
        )
        self.assertTrue(form.is_valid(), form.errors)
        avatar_name = self.user.avatar.name
        form.save()
        self.user.refresh_from_db()
        self.assertEqual(self.user.avatar.name, avatar_name)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class LoginFormTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.user = make_user(email="maria@yandex.ru", password="StrongPass123")

    def test_successful_authentication(self):
        form = LoginForm(data={"email": "maria@yandex.ru", "password": "StrongPass123"})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.user, self.user)

    def test_wrong_password(self):
        form = LoginForm(data={"email": "maria@yandex.ru", "password": "wrong"})
        self.assertFalse(form.is_valid())
        self.assertIn("Неверный имейл или пароль", str(form.non_field_errors()))
