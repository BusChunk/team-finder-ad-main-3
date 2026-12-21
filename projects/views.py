import json
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import QuerySet
from django.http import HttpRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from projects.forms import ProjectForm
from projects.models import Project, Skill

PROJECTS_PER_PAGE = 12
SKILL_SUGGESTIONS_LIMIT = 10


def _favorite_project_ids(user) -> set[int]:
    """Идентификаторы проектов, добавленных пользователем в избранное."""
    if not user.is_authenticated:
        return set()
    return set(user.favorites.values_list("id", flat=True))


def _paginate(request: HttpRequest, queryset: QuerySet, per_page: int = PROJECTS_PER_PAGE):
    return Paginator(queryset, per_page).get_page(request.GET.get("page"))


def _request_payload(request: HttpRequest) -> dict:
    """Возвращает данные POST-запроса в виде словаря.

    Фронтенд присылает JSON, но эндпоинты остаются удобными и для
    обычных form-data запросов (например, при отладке через Postman).
    """
    if request.content_type == "application/json":
        try:
            payload = json.loads(request.body or b"{}")
        except json.JSONDecodeError:
            return {}
        return payload if isinstance(payload, dict) else {}
    return request.POST.dict()


def _error(message: str, status: int = 400) -> JsonResponse:
    return JsonResponse({"status": "error", "message": message}, status=status)


@ensure_csrf_cookie
def project_list(request: HttpRequest):
    """Главная страница: все проекты с фильтром по необходимым навыкам."""
    active_skill = request.GET.get("skill", "").strip()

    projects = (
        Project.objects.select_related("owner")
        .prefetch_related("participants")
        .order_by("-created_at", "-id")
    )
    if active_skill:
        projects = projects.filter(skills__name__iexact=active_skill).distinct()

    page = _paginate(request, projects)
    context = {
        "projects": page,
        "page_obj": page,
        "is_paginated": page.has_other_pages(),
        "all_skills": Skill.objects.order_by("name"),
        "active_skill": active_skill,
        "favorite_project_ids": _favorite_project_ids(request.user),
        # Сохраняем фильтр при переходе между страницами пагинации.
        "query_string": urlencode({"skill": active_skill}) if active_skill else "",
    }
    return render(request, "projects/project_list.html", context)


@ensure_csrf_cookie
def project_detail(request: HttpRequest, pk: int):
    """Страница проекта: вся информация, навыки и участники."""
    project = get_object_or_404(
        Project.objects.select_related("owner").prefetch_related(
            "participants", "skills"
        ),
        pk=pk,
    )
    context = {
        "project": project,
        "favorite_project_ids": _favorite_project_ids(request.user),
    }
    return render(request, "projects/project-details.html", context)


@login_required
def create_project(request: HttpRequest):
    """Создание проекта: автор автоматически становится участником."""
    if request.method == "POST":
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.owner = request.user
            project.save()
            project.participants.add(request.user)
            return redirect("projects:detail", pk=project.pk)
    else:
        form = ProjectForm()
    return render(
        request,
        "projects/create-project.html",
        {"form": form, "is_edit": False},
    )


@login_required
def edit_project(request: HttpRequest, pk: int):
    """Редактирование проекта доступно только его автору."""
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.pk:
        raise PermissionDenied("Редактировать проект может только его автор.")

    if request.method == "POST":
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            return redirect("projects:detail", pk=project.pk)
    else:
        form = ProjectForm(instance=project)
    return render(
        request,
        "projects/create-project.html",
        {"form": form, "is_edit": True, "project": project},
    )


@require_POST
@login_required
def complete_project(request: HttpRequest, pk: int):
    """Завершение проекта автором: статус меняется на ``closed``."""
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.pk:
        return _error("Завершить проект может только его автор.", status=403)
    if not project.is_open:
        return _error("Проект уже завершён.")

    project.close()
    return JsonResponse({"status": "ok", "project_status": project.status})


@require_POST
@login_required
def toggle_participate(request: HttpRequest, pk: int):
    """Участие в проекте: добавляет или убирает текущего пользователя."""
    project = get_object_or_404(Project, pk=pk)
    is_participant = project.participants.filter(pk=request.user.pk).exists()

    if is_participant:
        project.participants.remove(request.user)
    else:
        project.participants.add(request.user)

    return JsonResponse({"status": "ok", "participant": not is_participant})


@require_POST
@login_required
def toggle_favorite(request: HttpRequest, pk: int):
    """Добавляет проект в избранное или удаляет его оттуда."""
    project = get_object_or_404(Project, pk=pk)
    favorites = request.user.favorites
    is_favorite = favorites.filter(pk=project.pk).exists()

    if is_favorite:
        favorites.remove(project)
    else:
        favorites.add(project)

    return JsonResponse({"status": "ok", "favorited": not is_favorite})


@login_required
def favorite_projects(request: HttpRequest):
    """Страница избранных проектов текущего пользователя."""
    projects = (
        request.user.favorites.select_related("owner")
        .prefetch_related("participants")
        .order_by("-created_at", "-id")
    )
    page = _paginate(request, projects)
    context = {
        "projects": page,
        "page_obj": page,
        "is_paginated": page.has_other_pages(),
        "favorite_project_ids": _favorite_project_ids(request.user),
        "query_string": "",
    }
    return render(request, "projects/favorite_projects.html", context)


def skill_autocomplete(request: HttpRequest):
    """Автодополнение навыков: до 10 совпадений, отсортированных по алфавиту."""
    query = request.GET.get("q", "").strip()
    if not query:
        return JsonResponse([], safe=False)

    skills = (
        Skill.objects.filter(name__istartswith=query)
        .order_by("name")
        .values("id", "name")[:SKILL_SUGGESTIONS_LIMIT]
    )
    return JsonResponse(list(skills), safe=False)


@require_POST
@login_required
def add_skill(request: HttpRequest, pk: int):
    """Добавляет навык проекту: существующий по ``skill_id`` или новый по ``name``."""
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.pk:
        return _error("Управлять навыками проекта может только его автор.", status=403)

    payload = _request_payload(request)
    skill_id = payload.get("skill_id")
    name = (payload.get("name") or "").strip()

    created = False
    if skill_id:
        skill = Skill.objects.filter(pk=skill_id).first()
        if skill is None:
            return _error("Навык не найден.", status=404)
    elif name:
        skill = Skill.objects.filter(name__iexact=name).first()
        if skill is None:
            skill = Skill.objects.create(name=name)
            created = True
    else:
        return _error("Не передан skill_id или name.")

    added = False
    if not project.skills.filter(pk=skill.pk).exists():
        project.skills.add(skill)
        added = True

    return JsonResponse(
        {
            "status": "ok",
            "skill_id": skill.pk,
            "id": skill.pk,
            "name": skill.name,
            "created": created,
            "added": added,
        }
    )


@require_POST
@login_required
def remove_skill(request: HttpRequest, pk: int, skill_id: int):
    """Удаляет навык из проекта, оставляя сам навык в базе."""
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.pk:
        return _error("Управлять навыками проекта может только его автор.", status=403)

    skill = Skill.objects.filter(pk=skill_id).first()
    if skill is None:
        return _error("Навык не найден.", status=404)
    if not project.skills.filter(pk=skill.pk).exists():
        return _error("Этот навык не добавлен в проект.")

    project.skills.remove(skill)
    return JsonResponse({"status": "ok", "skill_id": skill.pk})
