import shutil
import tempfile

from django.test import TestCase, override_settings

from projects.models import Project, Skill
from projects.tests.factories import make_project
from users.tests.factories import make_user

TEST_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ProjectModelTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def test_defaults(self):
        project = make_project(name="TeamFinder")
        self.assertEqual(project.status, Project.STATUS_OPEN)
        self.assertTrue(project.created_at)
        self.assertTrue(project.is_open)
        self.assertEqual(str(project), "TeamFinder")
        self.assertEqual(project.get_absolute_url(), f"/projects/{project.pk}/")

    def test_status_choices(self):
        self.assertEqual(
            Project.STATUS_CHOICES,
            [("open", "Open"), ("closed", "Closed")],
        )

    def test_related_names(self):
        owner = make_user()
        participant = make_user()
        project = make_project(owner=owner, participants=[participant])

        self.assertIn(project, owner.owned_projects.all())
        self.assertIn(project, participant.participated_projects.all())

    def test_close_changes_status(self):
        project = make_project()
        project.close()
        project.refresh_from_db()
        self.assertEqual(project.status, Project.STATUS_CLOSED)
        self.assertFalse(project.is_open)

    def test_skills_relations(self):
        project = make_project(skills=["Python", "Django"])
        python = Skill.objects.get(name="Python")

        self.assertIn(python, project.skills.all())
        self.assertIn(project, python.projects.all())

    def test_deleting_owner_deletes_project(self):
        project = make_project()
        owner = project.owner
        owner.delete()
        self.assertFalse(Project.objects.filter(pk=project.pk).exists())

    def test_deleting_project_keeps_skill(self):
        project = make_project(skills=["Python"])
        project.delete()
        self.assertTrue(Skill.objects.filter(name="Python").exists())

    def test_projects_are_sorted_newest_first(self):
        first = make_project(name="Первый")
        second = make_project(name="Второй")
        self.assertEqual(list(Project.objects.all()), [second, first])
