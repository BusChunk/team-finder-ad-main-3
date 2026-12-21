import shutil
import tempfile

from django.test import TestCase, override_settings

from users.services import build_placeholder_phone
from users.tests.factories import make_user

TEST_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class PlaceholderPhoneTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def test_phone_is_built_from_email_digits(self):
        phone = build_placeholder_phone("maria123456@yandex.ru")
        self.assertEqual(phone, "+71234560000")

    def test_phone_without_digits_is_filled_with_zeros(self):
        self.assertEqual(build_placeholder_phone("maria@yandex.ru"), "+70000000000")

    def test_phone_is_unique(self):
        make_user(phone="+70000000000")
        self.assertNotEqual(build_placeholder_phone("maria@yandex.ru"), "+70000000000")
