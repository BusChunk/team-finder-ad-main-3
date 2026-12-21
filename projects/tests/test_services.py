import shutil
import tempfile

from django.test import TestCase, override_settings

from projects.forms import ProjectForm
from projects.models import Project, Skill
from projects.services import (
    attach_skill_to_project,
    close_project,
    create_project_for_owner,
    detach_skill_from_project,
    find_skill,
    find_skills_by_prefix,
    get_or_create_skill,
    toggle_favorite_project,
    toggle_participation,
)
from projects.tests.factories import make_project
from users.tests.factories import make_user

TEST_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ProjectServiceTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.user = make_user()
        self.other = make_user()

    def test_create_project_for_owner(self):
        form = ProjectForm(
            data={
                "name": "Новый проект",
                "description": "Описание",
                "status": Project.STATUS_OPEN,
            }
        )
        self.assertTrue(form.is_valid(), form.errors)

        project = create_project_for_owner(form, self.user)

        self.assertEqual(project.owner, self.user)
        self.assertIn(self.user, project.participants.all())

    def test_close_project(self):
        project = make_project(owner=self.user)
        close_project(project)
        project.refresh_from_db()
        self.assertEqual(project.status, Project.STATUS_CLOSED)

    def test_toggle_participation(self):
        project = make_project(owner=self.user)

        self.assertTrue(toggle_participation(project, self.other))
        self.assertIn(self.other, project.participants.all())

        self.assertFalse(toggle_participation(project, self.other))
        self.assertNotIn(self.other, project.participants.all())

    def test_toggle_favorite_project(self):
        project = make_project(owner=self.user)

        self.assertTrue(toggle_favorite_project(self.other, project))
        self.assertIn(project, self.other.favorites.all())

        self.assertFalse(toggle_favorite_project(self.other, project))
        self.assertNotIn(project, self.other.favorites.all())

    def test_get_or_create_skill(self):
        skill, created = get_or_create_skill("Python")
        self.assertTrue(created)
        self.assertEqual(skill.name, "Python")

        same_skill, created = get_or_create_skill("python")
        self.assertFalse(created)
        self.assertEqual(same_skill, skill)
        self.assertEqual(Skill.objects.count(), 1)

    def test_find_skill(self):
        skill = Skill.objects.create(name="Django")
        self.assertEqual(find_skill(skill.pk), skill)
        self.assertIsNone(find_skill(999999))

    def test_attach_and_detach_skill(self):
        project = make_project(owner=self.user)
        skill = Skill.objects.create(name="Docker")

        self.assertTrue(attach_skill_to_project(project, skill))
        self.assertFalse(attach_skill_to_project(project, skill))
        self.assertTrue(detach_skill_from_project(project, skill))
        self.assertFalse(detach_skill_from_project(project, skill))
        self.assertTrue(Skill.objects.filter(pk=skill.pk).exists())

    def test_find_skills_by_prefix(self):
        for name in ("Docker", "Django", "Dart", "Python"):
            Skill.objects.create(name=name)

        names = list(find_skills_by_prefix("D", 2).values_list("name", flat=True))
        self.assertEqual(names, ["Dart", "Django"])

    def test_find_skills_by_empty_prefix(self):
        Skill.objects.create(name="Python")
        self.assertEqual(list(find_skills_by_prefix("", 10)), [])
