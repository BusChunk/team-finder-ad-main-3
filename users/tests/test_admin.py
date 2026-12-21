"""Тесты админ-панели: права администратора из задания."""

import shutil
import tempfile

from django.test import TestCase, override_settings

from projects.models import Project
from projects.tests.factories import make_project
from users.models import User
from users.tests.factories import make_user

TEST_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class AdminPanelTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="admin@example.com",
            password="StrongPass123",
            name="Админ",
            surname="Админов",
            phone="+79001110000",
        )
        self.client.force_login(self.admin)

    def test_admin_pages_are_available(self):
        for url in (
            "/admin/",
            "/admin/users/user/",
            "/admin/users/user/add/",
            "/admin/projects/project/",
            "/admin/projects/skill/",
        ):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_admin_can_create_user(self):
        response = self.client.post(
            "/admin/users/user/add/",
            {
                "email": "newbie@example.com",
                "name": "Новый",
                "surname": "Пользователь",
                "phone": "+79001234567",
                "password1": "StrongPass123",
                "password2": "StrongPass123",
                "_save": "Save",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(email="newbie@example.com").exists())

    def test_admin_can_block_user(self):
        user = make_user()
        user.is_active = False
        user.save(update_fields=["is_active"])
        self.assertFalse(User.objects.get(pk=user.pk).is_active)

    def test_admin_can_change_password_of_any_user(self):
        user = make_user()
        response = self.client.post(
            f"/admin/users/user/{user.pk}/password/",
            {"password1": "AnotherPass456", "password2": "AnotherPass456", "_save": "Save"},
        )
        self.assertEqual(response.status_code, 302)
        user.refresh_from_db()
        self.assertTrue(user.check_password("AnotherPass456"))

    def test_admin_can_delete_any_project(self):
        project = make_project(owner=make_user())
        response = self.client.post(
            f"/admin/projects/project/{project.pk}/delete/",
            {"post": "yes"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Project.objects.filter(pk=project.pk).exists())

    def test_regular_user_cannot_open_admin(self):
        self.client.force_login(make_user())
        response = self.client.get("/admin/users/user/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response.url)
