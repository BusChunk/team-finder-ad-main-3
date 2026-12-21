"""Фабрики объектов приложения ``projects``."""

from projects.models import Project, Skill
from users.tests.factories import make_user


def make_project(owner=None, skills=(), participants=(), **kwargs) -> Project:
    """Создаёт проект, при необходимости — с навыками и участниками."""
    owner = owner or make_user()
    defaults = {
        "name": "Тестовый проект",
        "description": "Описание тестового проекта",
    }
    defaults.update(kwargs)
    project = Project.objects.create(owner=owner, **defaults)
    project.participants.add(owner)

    for skill in skills:
        skill_obj, _ = Skill.objects.get_or_create(name=skill)
        project.skills.add(skill_obj)

    for participant in participants:
        project.participants.add(participant)

    return project
