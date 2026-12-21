import shutil
import tempfile

from django.test import TestCase, override_settings
from PIL import Image

from users.models import User
from users.tests.factories import make_user

TEST_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class UserModelTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def test_email_is_identifier(self):
        self.assertEqual(User.USERNAME_FIELD, "email")
        self.assertEqual(User.EMAIL_FIELD, "email")

    def test_user_manager_creates_user(self):
        user = User.objects.create_user(
            email="Test@Example.com",
            password="StrongPass123",
            name="Мария",
            surname="Иванова",
            phone="+79001112233",
        )
        self.assertEqual(user.email, "Test@example.com")
        self.assertTrue(user.check_password("StrongPass123"))
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)

    def test_create_user_without_email_fails(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(email="", password="x", name="А", surname="Б", phone="+7900")

    def test_superuser_flags(self):
        admin = User.objects.create_superuser(
            email="admin@example.com",
            password="StrongPass123",
            name="Админ",
            surname="Админов",
            phone="+79001119999",
        )
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)

    def test_avatar_is_generated_on_creation(self):
        user = make_user(name="Мария")
        self.assertTrue(user.avatar)
        self.assertTrue(user.avatar.name.endswith(".png"))

        with Image.open(user.avatar.path) as image:
            self.assertEqual(image.size, (300, 300))

    def test_phone_is_normalized(self):
        user = make_user(phone="89001112233")
        self.assertEqual(user.phone, "+79001112233")

    def test_str_returns_full_name(self):
        user = make_user(name="Мария", surname="Иванова")
        self.assertEqual(str(user), "Мария Иванова")

    def test_get_absolute_url(self):
        user = make_user()
        self.assertEqual(user.get_absolute_url(), f"/users/{user.pk}/")

    def test_related_names(self):
        user = make_user()
        self.assertEqual(list(user.owned_projects.all()), [])
        self.assertEqual(list(user.participated_projects.all()), [])
        self.assertEqual(list(user.favorites.all()), [])
