import json
from http import HTTPStatus
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import QuerySet
from django.http import HttpRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from projects import services
from projects.constants import PROJECTS_PER_PAGE, SKILL_SUGGESTIONS_LIMIT
from projects.forms import ProjectForm
from projects.models import Project, Skill
from team_finder.constants import DEFAULT_PAGE_NUMBER


def get_favorite_project_ids(user) -> set[int]:
    if not user.is_authenticated:
        return set()
    return set(user.favorites.values_list("id", flat=True))


def paginate_queryset(request: HttpRequest, queryset: QuerySet, per_page: int):
    page_number = request.GET.get("page", DEFAULT_PAGE_NUMBER)
    return Paginator(queryset, per_page).get_page(page_number)


def parse_request_payload(request: HttpRequest) -> dict:
    """Читает тело запроса как JSON или как обычные form-data."""
    if request.content_type != "application/json":
        return request.POST.dict()

    try:
        payload = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return {}

    return payload if isinstance(payload, dict) else {}


def build_error_response(
    message: str,
    status: HTTPStatus = HTTPStatus.BAD_REQUEST,
) -> JsonResponse:
    return JsonResponse({"status": "error", "message": message}, status=status)


@ensure_csrf_cookie
def project_list(request: HttpRequest):
    active_skill = request.GET.get("skill", "").strip()

    projects = Project.objects.select_related("owner").prefetch_related("participants")
    if active_skill:
        projects = projects.filter(skills__name__iexact=active_skill).distinct()

    page = paginate_queryset(request, projects, PROJECTS_PER_PAGE)
    context = {
        "projects": page,
        "page_obj": page,
        "is_paginated": page.has_other_pages(),
        "all_skills": Skill.objects.all(),
        "active_skill": active_skill,
        "favorite_project_ids": get_favorite_project_ids(request.user),
        "query_string": urlencode({"skill": active_skill}) if active_skill else "",
    }
    return render(request, "projects/project_list.html", context)


@ensure_csrf_cookie
def project_detail(request: HttpRequest, pk: int):
    project = get_object_or_404(
        Project.objects.select_related("owner").prefetch_related("participants", "skills"),
        pk=pk,
    )
    context = {
        "project": project,
        "favorite_project_ids": get_favorite_project_ids(request.user),
    }
    return render(request, "projects/project-details.html", context)


@login_required
def create_project(request: HttpRequest):
    form = ProjectForm(request.POST or None)

    if form.is_valid():
        project = services.create_project_for_owner(form, request.user)
        return redirect("projects:detail", pk=project.pk)

    return render(
        request,
        "projects/create-project.html",
        {"form": form, "is_edit": False},
    )


@login_required
def edit_project(request: HttpRequest, pk: int):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.pk:
        raise PermissionDenied("Редактировать проект может только его автор.")

    form = ProjectForm(request.POST or None, instance=project)

    if form.is_valid():
        form.save()
        return redirect("projects:detail", pk=project.pk)

    return render(
        request,
        "projects/create-project.html",
        {"form": form, "is_edit": True, "project": project},
    )


@require_POST
@login_required
def complete_project(request: HttpRequest, pk: int):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.pk:
        return build_error_response(
            "Завершить проект может только его автор.",
            HTTPStatus.FORBIDDEN,
        )
    if project.status == Project.STATUS_CLOSED:
        return build_error_response("Проект уже завершён.")

    services.close_project(project)
    return JsonResponse({"status": "ok", "project_status": project.status})


@require_POST
@login_required
def toggle_participate(request: HttpRequest, pk: int):
    project = get_object_or_404(Project, pk=pk)
    is_participant = services.toggle_participation(project, request.user)
    return JsonResponse({"status": "ok", "participant": is_participant})


@require_POST
@login_required
def toggle_favorite(request: HttpRequest, pk: int):
    project = get_object_or_404(Project, pk=pk)
    is_favorite = services.toggle_favorite_project(request.user, project)
    return JsonResponse({"status": "ok", "favorited": is_favorite})


@login_required
def favorite_projects(request: HttpRequest):
    projects = request.user.favorites.select_related("owner").prefetch_related(
        "participants"
    )
    page = paginate_queryset(request, projects, PROJECTS_PER_PAGE)
    context = {
        "projects": page,
        "page_obj": page,
        "is_paginated": page.has_other_pages(),
        "favorite_project_ids": get_favorite_project_ids(request.user),
        "query_string": "",
    }
    return render(request, "projects/favorite_projects.html", context)


def skill_autocomplete(request: HttpRequest):
    query = request.GET.get("q", "").strip()
    skills = services.find_skills_by_prefix(query, SKILL_SUGGESTIONS_LIMIT)
    return JsonResponse(list(skills.values("id", "name")), safe=False)


@require_POST
@login_required
def add_skill(request: HttpRequest, pk: int):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.pk:
        return build_error_response(
            "Управлять навыками проекта может только его автор.",
            HTTPStatus.FORBIDDEN,
        )

    payload = parse_request_payload(request)
    skill_id = payload.get("skill_id")
    name = (payload.get("name") or "").strip()

    created = False
    if skill_id:
        skill = services.find_skill(skill_id)
        if skill is None:
            return build_error_response("Навык не найден.", HTTPStatus.NOT_FOUND)
    elif name:
        skill, created = services.get_or_create_skill(name)
    else:
        return build_error_response("Не передан skill_id или name.")

    added = services.attach_skill_to_project(project, skill)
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
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.pk:
        return build_error_response(
            "Управлять навыками проекта может только его автор.",
            HTTPStatus.FORBIDDEN,
        )

    skill = services.find_skill(skill_id)
    if skill is None:
        return build_error_response("Навык не найден.", HTTPStatus.NOT_FOUND)
    if not services.detach_skill_from_project(project, skill):
        return build_error_response("Этот навык не добавлен в проект.")

    return JsonResponse({"status": "ok", "skill_id": skill.pk})
