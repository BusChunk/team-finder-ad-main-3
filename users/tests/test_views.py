import shutil
import tempfile

from django.test import TestCase, override_settings
from django.urls import reverse

from users.models import User
from users.tests.factories import make_user

TEST_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class RegistrationViewTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def test_get_renders_form(self):
        response = self.client.get("/users/register/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/register.html")
        form_fields = set(response.context["form"].fields)
        self.assertEqual(form_fields, {"name", "surname", "email", "password"})

    def test_post_creates_user_and_redirects_to_login(self):
        response = self.client.post(
            "/users/register/",
            {
                "name": "Мария",
                "surname": "Иванова",
                "email": "maria@yandex.ru",
                "password": "StrongPass123",
            },
        )
        self.assertRedirects(response, "/users/login/")
        user = User.objects.get(email="maria@yandex.ru")
        self.assertTrue(user.avatar)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_new_user_can_log_in_after_registration(self):
        self.client.post(
            "/users/register/",
            {
                "name": "Мария",
                "surname": "Иванова",
                "email": "maria@yandex.ru",
                "password": "StrongPass123",
            },
        )
        login_page = self.client.get("/users/login/")
        self.assertContains(login_page, "Регистрация прошла успешно")

        response = self.client.post(
            "/users/login/",
            {"email": "maria@yandex.ru", "password": "StrongPass123"},
        )
        self.assertRedirects(response, "/projects/list/")

    def test_post_with_invalid_data_renders_errors(self):
        response = self.client.post(
            "/users/register/",
            {"name": "Мария", "surname": "Иванова", "email": "bad", "password": ""},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
        self.assertFalse(User.objects.exists())


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class LoginLogoutViewTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.user = make_user(email="maria@yandex.ru", password="StrongPass123")

    def test_get_renders_form(self):
        response = self.client.get("/users/login/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/login.html")

    def test_login_success(self):
        response = self.client.post(
            "/users/login/",
            {"email": "maria@yandex.ru", "password": "StrongPass123"},
        )
        self.assertRedirects(response, "/projects/list/")
        self.assertEqual(self.client.session["_auth_user_id"], str(self.user.pk))

    def test_login_failure_shows_error(self):
        response = self.client.post(
            "/users/login/",
            {"email": "maria@yandex.ru", "password": "wrong"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Неверный имейл или пароль")

    def test_logout(self):
        self.client.force_login(self.user)
        response = self.client.get("/users/logout/")
        self.assertRedirects(response, "/projects/list/")
        self.assertNotIn("_auth_user_id", self.client.session)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class UserProfileViewTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.user = make_user(email="maria@yandex.ru", name="Мария", surname="Иванова")
        self.other = make_user(email="other@yandex.ru", name="Пётр", surname="Сидоров")

    def test_profile_page_is_public(self):
        response = self.client.get(f"/users/{self.user.pk}/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/user-details.html")
        self.assertContains(response, "Мария")
        self.assertContains(response, "maria@yandex.ru")

    def test_profile_page_404(self):
        response = self.client.get("/users/999999/")
        self.assertEqual(response.status_code, 404)

    def test_profile_url_without_trailing_slash(self):
        response = self.client.get(f"/users/{self.user.pk}")
        self.assertEqual(response.status_code, 200)

    def test_owner_sees_controls(self):
        self.client.force_login(self.user)
        response = self.client.get(f"/users/{self.user.pk}/")
        self.assertContains(response, "Редактировать")

    def test_guest_does_not_see_controls(self):
        response = self.client.get(f"/users/{self.user.pk}/")
        self.assertNotContains(response, "Редактировать профиль")

    def test_participants_list_sorted_by_registration_desc(self):
        response = self.client.get("/users/list/")
        self.assertEqual(response.status_code, 200)
        participants = list(response.context["participants"])
        self.assertEqual(participants[0], self.other)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ParticipantsPaginationTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def test_pagination_twelve_per_page(self):
        for _ in range(13):
            make_user()

        first_page = self.client.get("/users/list/")
        self.assertEqual(len(first_page.context["participants"]), 12)
        self.assertTrue(first_page.context["is_paginated"])

        second_page = self.client.get("/users/list/?page=2")
        self.assertEqual(len(second_page.context["participants"]), 1)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class EditProfileViewTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.user = make_user(email="maria@yandex.ru", phone="+79001112233")

    def test_login_required(self):
        response = self.client.get("/users/edit-profile/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/users/login/", response.url)

    def test_get_prefills_form(self):
        self.client.force_login(self.user)
        response = self.client.get("/users/edit-profile/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/edit_profile.html")
        self.assertEqual(response.context["form"].instance, self.user)

    def test_post_updates_profile(self):
        self.client.force_login(self.user)
        response = self.client.post(
            "/users/edit-profile/",
            {
                "name": "Мария",
                "surname": "Иванова",
                "phone": "89001112233",
                "about": "Новое описание",
                "github_url": "https://github.com/maria",
            },
        )
        self.assertRedirects(response, f"/users/{self.user.pk}/")
        self.user.refresh_from_db()
        self.assertEqual(self.user.about, "Новое описание")
        self.assertEqual(self.user.github_url, "https://github.com/maria")

    def test_post_with_invalid_phone(self):
        self.client.force_login(self.user)
        response = self.client.post(
            "/users/edit-profile/",
            {"name": "Мария", "surname": "Иванова", "phone": "12345"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("phone", response.context["form"].errors)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ChangePasswordViewTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.user = make_user(email="maria@yandex.ru", password="StrongPass123")

    def test_login_required(self):
        response = self.client.get("/users/change-password/")
        self.assertEqual(response.status_code, 302)

    def test_get_renders_form(self):
        self.client.force_login(self.user)
        response = self.client.get("/users/change-password/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "users/change_password.html")

    def test_change_password_success(self):
        self.client.force_login(self.user)
        response = self.client.post(
            "/users/change-password/",
            {
                "old_password": "StrongPass123",
                "new_password1": "NewStrongPass456",
                "new_password2": "NewStrongPass456",
            },
        )
        self.assertRedirects(response, f"/users/{self.user.pk}/")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewStrongPass456"))

    def test_change_password_wrong_old_password(self):
        self.client.force_login(self.user)
        response = self.client.post(
            "/users/change-password/",
            {
                "old_password": "wrong",
                "new_password1": "NewStrongPass456",
                "new_password2": "NewStrongPass456",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("StrongPass123"))

    def test_change_password_mismatch(self):
        self.client.force_login(self.user)
        response = self.client.post(
            "/users/change-password/",
            {
                "old_password": "StrongPass123",
                "new_password1": "NewStrongPass456",
                "new_password2": "DifferentPass789",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class AuthenticationPagesTests(TestCase):
    """Проверяем, что защищённые страницы недоступны гостям."""

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def test_protected_urls_redirect_to_login(self):
        for name in ("users:edit_profile", "users:change_password"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302)
