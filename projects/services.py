from django.db.models import QuerySet

from projects.models import Project, Skill


def create_project_for_owner(form, owner) -> Project:
    """Сохраняет проект из формы и делает автора его участником."""
    project = form.save(commit=False)
    project.owner = owner
    project.save()
    project.participants.add(owner)
    return project


def close_project(project: Project) -> Project:
    project.status = Project.STATUS_CLOSED
    project.save(update_fields=["status"])
    return project


def toggle_participation(project: Project, user) -> bool:
    """Добавляет или убирает участника и возвращает новое состояние."""
    is_participant = project.participants.filter(pk=user.pk).exists()

    if is_participant:
        project.participants.remove(user)
    else:
        project.participants.add(user)

    return not is_participant


def toggle_favorite_project(user, project: Project) -> bool:
    """Добавляет или убирает проект из избранного и возвращает новое состояние."""
    favorites = user.favorites
    is_favorite = favorites.filter(pk=project.pk).exists()

    if is_favorite:
        favorites.remove(project)
    else:
        favorites.add(project)

    return not is_favorite


def find_skill(skill_id: int | str) -> Skill | None:
    return Skill.objects.filter(pk=skill_id).first()


def get_or_create_skill(name: str) -> tuple[Skill, bool]:
    """Возвращает навык по названию (без учёта регистра) и признак создания."""
    skill = Skill.objects.filter(name__iexact=name).first()
    if skill is not None:
        return skill, False

    return Skill.objects.create(name=name), True


def attach_skill_to_project(project: Project, skill: Skill) -> bool:
    """Добавляет навык проекту; ``False``, если навык уже был добавлен."""
    if project.skills.filter(pk=skill.pk).exists():
        return False

    project.skills.add(skill)
    return True


def detach_skill_from_project(project: Project, skill: Skill) -> bool:
    """Убирает навык из проекта; ``False``, если навыка в проекте не было."""
    if not project.skills.filter(pk=skill.pk).exists():
        return False

    project.skills.remove(skill)
    return True


def find_skills_by_prefix(prefix: str, limit: int) -> QuerySet[Skill]:
    if not prefix:
        return Skill.objects.none()

    return Skill.objects.filter(name__istartswith=prefix)[:limit]
