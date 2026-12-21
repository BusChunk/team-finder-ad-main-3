import json
import shutil
import tempfile

from django.test import TestCase, override_settings

from projects.models import Project, Skill
from projects.tests.factories import make_project
from users.tests.factories import make_user

TEST_MEDIA_ROOT = tempfile.mkdtemp()


class BaseProjectTestCase(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.user = make_user(email="maria@yandex.ru", name="Мария", surname="Иванова")
        self.other = make_user(email="other@yandex.ru", name="Пётр", surname="Сидоров")


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ProjectListTests(BaseProjectTestCase):
    def test_root_redirects_to_project_list(self):
        response = self.client.get("/")
        self.assertRedirects(response, "/projects/list/")

    def test_project_list_is_public(self):
        make_project(name="TeamFinder")
        for url in ("/projects/list/", "/projects/list", "/project/list/"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)
            self.assertContains(response, "TeamFinder")

    def test_projects_sorted_newest_first(self):
        make_project(name="Старый проект")
        make_project(name="Новый проект")
        response = self.client.get("/projects/list/")
        projects = list(response.context["projects"])
        self.assertEqual(projects[0].name, "Новый проект")

    def test_pagination_twelve_per_page(self):
        for index in range(13):
            make_project(name=f"Проект {index}")

        first_page = self.client.get("/projects/list/")
        self.assertEqual(len(first_page.context["projects"]), 12)
        self.assertTrue(first_page.context["is_paginated"])

        second_page = self.client.get("/projects/list/?page=2")
        self.assertEqual(len(second_page.context["projects"]), 1)

    def test_filter_by_skill(self):
        make_project(name="Django-проект", skills=["Django"])
        make_project(name="React-проект", skills=["React"])

        response = self.client.get("/projects/list/", {"skill": "Django"})
        self.assertEqual(response.status_code, 200)
        names = [project.name for project in response.context["projects"]]
        self.assertEqual(names, ["Django-проект"])
        self.assertEqual(response.context["active_skill"], "Django")
        self.assertIn(
            "Django",
            [skill.name for skill in response.context["all_skills"]],
        )

    def test_filter_is_case_insensitive(self):
        make_project(name="Django-проект", skills=["Django"])
        response = self.client.get("/projects/list/", {"skill": "django"})
        self.assertEqual(len(response.context["projects"]), 1)

    def test_unknown_skill_returns_empty_list(self):
        make_project(name="Django-проект", skills=["Django"])
        response = self.client.get("/projects/list/", {"skill": "Rust"})
        self.assertEqual(len(response.context["projects"]), 0)

    def test_all_skills_sorted_alphabetically(self):
        Skill.objects.create(name="Python")
        Skill.objects.create(name="Docker")
        Skill.objects.create(name="Figma")
        response = self.client.get("/projects/list/")
        names = [skill.name for skill in response.context["all_skills"]]
        self.assertEqual(names, sorted(names))

    def test_create_button_only_for_authenticated(self):
        make_project()
        response = self.client.get("/projects/list/")
        self.assertNotContains(response, "Создать проект")

        self.client.force_login(self.user)
        response = self.client.get("/projects/list/")
        self.assertContains(response, "Создать проект")

    def test_favorite_icon_only_for_authenticated(self):
        project = make_project()
        marker = f'data-project-id="{project.pk}"'

        response = self.client.get("/projects/list/")
        self.assertNotContains(response, marker)

        self.client.force_login(self.user)
        response = self.client.get("/projects/list/")
        self.assertContains(response, marker)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ProjectDetailTests(BaseProjectTestCase):
    def test_detail_is_public(self):
        project = make_project(name="TeamFinder", skills=["Python"])
        response = self.client.get(f"/projects/{project.pk}/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "projects/project-details.html")
        self.assertContains(response, "TeamFinder")
        self.assertContains(response, "Python")
        self.assertEqual(response.context["project"], project)

    def test_detail_without_trailing_slash(self):
        project = make_project()
        response = self.client.get(f"/projects/{project.pk}")
        self.assertEqual(response.status_code, 200)

    def test_detail_404(self):
        self.assertEqual(self.client.get("/projects/999999/").status_code, 404)

    def test_owner_sees_management_buttons(self):
        project = make_project(owner=self.user)
        self.client.force_login(self.user)
        response = self.client.get(f"/projects/{project.pk}/")
        self.assertContains(response, "Редактировать")
        self.assertContains(response, "Завершить проект")

    def test_other_user_sees_participate_button(self):
        project = make_project(owner=self.user)
        self.client.force_login(self.other)
        response = self.client.get(f"/projects/{project.pk}/")
        self.assertContains(response, "Участвовать")
        self.assertNotContains(response, "Завершить проект")

    def test_guest_does_not_see_participate_button(self):
        project = make_project(owner=self.user)
        response = self.client.get(f"/projects/{project.pk}/")
        self.assertNotContains(response, "Участвовать")


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ProjectFormTests(BaseProjectTestCase):
    def test_create_project_requires_login(self):
        response = self.client.get("/projects/create-project/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/users/login/", response.url)

    def test_get_create_form(self):
        self.client.force_login(self.user)
        response = self.client.get("/projects/create-project/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "projects/create-project.html")
        self.assertFalse(response.context["is_edit"])

    def test_create_project_sets_owner_and_participant(self):
        self.client.force_login(self.user)
        response = self.client.post(
            "/projects/create-project/",
            {
                "name": "Новый проект",
                "description": "Описание",
                "github_url": "https://github.com/maria/project",
                "status": "open",
            },
        )
        project = Project.objects.get(name="Новый проект")
        self.assertRedirects(response, f"/projects/{project.pk}/")
        self.assertEqual(project.owner, self.user)
        self.assertIn(self.user, project.participants.all())
        self.assertEqual(project.status, Project.STATUS_OPEN)

    def test_create_project_without_name(self):
        self.client.force_login(self.user)
        response = self.client.post(
            "/projects/create-project/",
            {"name": "", "description": "Описание", "status": "open"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)
        self.assertFalse(Project.objects.exists())

    def test_create_project_with_invalid_github_url(self):
        self.client.force_login(self.user)
        response = self.client.post(
            "/projects/create-project/",
            {
                "name": "Проект",
                "description": "",
                "github_url": "https://gitlab.com/user/repo",
                "status": "open",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("github_url", response.context["form"].errors)

    def test_create_closed_project(self):
        self.client.force_login(self.user)
        self.client.post(
            "/projects/create-project/",
            {"name": "Закрытый", "description": "", "status": "closed"},
        )
        project = Project.objects.get(name="Закрытый")
        self.assertEqual(project.status, Project.STATUS_CLOSED)

    def test_edit_project_prefills_form(self):
        project = make_project(owner=self.user, name="Старое имя")
        self.client.force_login(self.user)
        response = self.client.get(f"/projects/{project.pk}/edit/")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["is_edit"])
        self.assertContains(response, "Старое имя")

    def test_edit_project_updates_data(self):
        project = make_project(owner=self.user, name="Старое имя")
        self.client.force_login(self.user)
        response = self.client.post(
            f"/projects/{project.pk}/edit/",
            {"name": "Новое имя", "description": "Описание", "status": "closed"},
        )
        self.assertRedirects(response, f"/projects/{project.pk}/")
        project.refresh_from_db()
        self.assertEqual(project.name, "Новое имя")
        self.assertEqual(project.status, Project.STATUS_CLOSED)

    def test_edit_project_forbidden_for_non_owner(self):
        project = make_project(owner=self.user)
        self.client.force_login(self.other)
        response = self.client.get(f"/projects/{project.pk}/edit/")
        self.assertEqual(response.status_code, 403)

        response = self.client.post(
            f"/projects/{project.pk}/edit/",
            {"name": "Взлом", "description": "", "status": "open"},
        )
        self.assertEqual(response.status_code, 403)
        project.refresh_from_db()
        self.assertNotEqual(project.name, "Взлом")


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class CompleteProjectApiTests(BaseProjectTestCase):
    def test_owner_closes_project(self):
        project = make_project(owner=self.user)
        self.client.force_login(self.user)
        response = self.client.post(f"/projects/{project.pk}/complete/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "project_status": "closed"})
        project.refresh_from_db()
        self.assertEqual(project.status, Project.STATUS_CLOSED)

    def test_non_owner_cannot_close(self):
        project = make_project(owner=self.user)
        self.client.force_login(self.other)
        response = self.client.post(f"/projects/{project.pk}/complete/")
        self.assertEqual(response.status_code, 403)
        project.refresh_from_db()
        self.assertEqual(project.status, Project.STATUS_OPEN)

    def test_closed_project_cannot_be_closed_again(self):
        project = make_project(owner=self.user, status=Project.STATUS_CLOSED)
        self.client.force_login(self.user)
        response = self.client.post(f"/projects/{project.pk}/complete/")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["status"], "error")

    def test_anonymous_is_redirected(self):
        project = make_project(owner=self.user)
        response = self.client.post(f"/projects/{project.pk}/complete/")
        self.assertEqual(response.status_code, 302)

    def test_get_method_not_allowed(self):
        project = make_project(owner=self.user)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(f"/projects/{project.pk}/complete/").status_code, 405)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ToggleParticipateApiTests(BaseProjectTestCase):
    def test_join_and_leave_project(self):
        project = make_project(owner=self.user)
        self.client.force_login(self.other)

        response = self.client.post(f"/projects/{project.pk}/toggle-participate/")
        self.assertEqual(response.json(), {"status": "ok", "participant": True})
        self.assertIn(self.other, project.participants.all())

        response = self.client.post(f"/projects/{project.pk}/toggle-participate/")
        self.assertEqual(response.json(), {"status": "ok", "participant": False})
        self.assertNotIn(self.other, project.participants.all())

    def test_trailing_slash_is_optional(self):
        project = make_project(owner=self.user)
        self.client.force_login(self.other)
        response = self.client.post(f"/projects/{project.pk}/toggle-participate")
        self.assertEqual(response.status_code, 200)

    def test_anonymous_is_redirected(self):
        project = make_project(owner=self.user)
        response = self.client.post(f"/projects/{project.pk}/toggle-participate/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/users/login/", response.url)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class FavoriteProjectTests(BaseProjectTestCase):
    def test_toggle_favorite(self):
        project = make_project(owner=self.user)
        self.client.force_login(self.other)

        response = self.client.post(f"/projects/{project.pk}/toggle-favorite/")
        self.assertEqual(response.json(), {"status": "ok", "favorited": True})
        self.assertIn(project, self.other.favorites.all())

        response = self.client.post(f"/projects/{project.pk}/toggle-favorite/")
        self.assertEqual(response.json(), {"status": "ok", "favorited": False})
        self.assertNotIn(project, self.other.favorites.all())

    def test_anonymous_cannot_toggle_favorite(self):
        project = make_project(owner=self.user)
        response = self.client.post(f"/projects/{project.pk}/toggle-favorite/")
        self.assertEqual(response.status_code, 302)

    def test_favorites_page_requires_login(self):
        response = self.client.get("/projects/favorites/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/users/login/", response.url)

    def test_favorites_page_shows_only_own_projects(self):
        favorite = make_project(name="Любимый проект", owner=self.user)
        foreign = make_project(name="Чужой избранный проект", owner=self.other)
        self.other.favorites.add(foreign)
        self.user.favorites.add(favorite)

        self.client.force_login(self.user)
        response = self.client.get("/projects/favorites/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "projects/favorite_projects.html")
        self.assertEqual(list(response.context["projects"]), [favorite])


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class SkillAutocompleteTests(BaseProjectTestCase):
    def setUp(self):
        super().setUp()
        for name in ["Django", "Docker", "Dart", "FastAPI", "Python", "PostgreSQL"]:
            Skill.objects.create(name=name)

    def test_returns_matching_skills_sorted(self):
        response = self.client.get("/projects/skills/", {"q": "D"})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual([item["name"] for item in data], ["Dart", "Django", "Docker"])
        self.assertEqual(set(data[0]), {"id", "name"})

    def test_returns_no_more_than_ten_items(self):
        for index in range(15):
            Skill.objects.create(name=f"Tool{index:02d}")
        response = self.client.get("/projects/skills/", {"q": "Tool"})
        self.assertEqual(len(response.json()), 10)

    def test_empty_query_returns_empty_list(self):
        response = self.client.get("/projects/skills/", {"q": ""})
        self.assertEqual(response.json(), [])

    def test_unknown_prefix_returns_empty_list(self):
        response = self.client.get("/projects/skills/", {"q": "Rust"})
        self.assertEqual(response.json(), [])


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ProjectSkillsApiTests(BaseProjectTestCase):
    def setUp(self):
        super().setUp()
        self.project = make_project(owner=self.user)
        self.skill = Skill.objects.create(name="Python")

    def _post_json(self, url, payload):
        return self.client.post(
            url,
            data=json.dumps(payload),
            content_type="application/json",
        )

    def test_add_existing_skill(self):
        self.client.force_login(self.user)
        response = self._post_json(
            f"/projects/{self.project.pk}/skills/add/",
            {"skill_id": self.skill.pk},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["skill_id"], self.skill.pk)
        self.assertFalse(data["created"])
        self.assertTrue(data["added"])
        self.assertIn(self.skill, self.project.skills.all())

    def test_add_existing_skill_twice_does_not_duplicate(self):
        self.client.force_login(self.user)
        self.project.skills.add(self.skill)
        response = self._post_json(
            f"/projects/{self.project.pk}/skills/add/",
            {"skill_id": self.skill.pk},
        )
        data = response.json()
        self.assertFalse(data["created"])
        self.assertFalse(data["added"])
        self.assertEqual(self.project.skills.filter(pk=self.skill.pk).count(), 1)

    def test_add_new_skill_by_name(self):
        self.client.force_login(self.user)
        response = self._post_json(
            f"/projects/{self.project.pk}/skills/add/",
            {"name": "Kubernetes"},
        )
        data = response.json()
        self.assertTrue(data["created"])
        self.assertTrue(data["added"])
        self.assertTrue(Skill.objects.filter(name="Kubernetes").exists())
        self.assertEqual(data["name"], "Kubernetes")

    def test_add_existing_skill_by_name_is_not_duplicated(self):
        self.client.force_login(self.user)
        response = self._post_json(
            f"/projects/{self.project.pk}/skills/add/",
            {"name": "python"},
        )
        data = response.json()
        self.assertFalse(data["created"])
        self.assertEqual(data["skill_id"], self.skill.pk)
        self.assertEqual(Skill.objects.filter(name__iexact="python").count(), 1)

    def test_add_skill_without_payload(self):
        self.client.force_login(self.user)
        response = self._post_json(f"/projects/{self.project.pk}/skills/add/", {})
        self.assertEqual(response.status_code, 400)

    def test_add_unknown_skill_id(self):
        self.client.force_login(self.user)
        response = self._post_json(
            f"/projects/{self.project.pk}/skills/add/",
            {"skill_id": 999999},
        )
        self.assertEqual(response.status_code, 404)

    def test_only_owner_can_add_skills(self):
        self.client.force_login(self.other)
        response = self._post_json(
            f"/projects/{self.project.pk}/skills/add/",
            {"skill_id": self.skill.pk},
        )
        self.assertEqual(response.status_code, 403)
        self.assertNotIn(self.skill, self.project.skills.all())

    def test_anonymous_cannot_add_skills(self):
        response = self._post_json(
            f"/projects/{self.project.pk}/skills/add/",
            {"skill_id": self.skill.pk},
        )
        self.assertEqual(response.status_code, 302)

    def test_remove_skill_keeps_skill_in_database(self):
        self.project.skills.add(self.skill)
        self.client.force_login(self.user)
        response = self.client.post(
            f"/projects/{self.project.pk}/skills/{self.skill.pk}/remove/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        self.assertNotIn(self.skill, self.project.skills.all())
        self.assertTrue(Skill.objects.filter(pk=self.skill.pk).exists())

    def test_remove_skill_not_added_to_project(self):
        self.client.force_login(self.user)
        response = self.client.post(
            f"/projects/{self.project.pk}/skills/{self.skill.pk}/remove/"
        )
        self.assertEqual(response.status_code, 400)

    def test_remove_unknown_skill(self):
        self.client.force_login(self.user)
        response = self.client.post(f"/projects/{self.project.pk}/skills/999999/remove/")
        self.assertEqual(response.status_code, 404)

    def test_only_owner_can_remove_skill(self):
        self.project.skills.add(self.skill)
        self.client.force_login(self.other)
        response = self.client.post(
            f"/projects/{self.project.pk}/skills/{self.skill.pk}/remove/"
        )
        self.assertEqual(response.status_code, 403)
        self.assertIn(self.skill, self.project.skills.all())
