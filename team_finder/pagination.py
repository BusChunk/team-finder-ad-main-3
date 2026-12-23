"""Общая пагинация для списочных страниц проекта."""

from django.core.paginator import Page, Paginator
from django.db.models import QuerySet
from django.http import HttpRequest

from team_finder.constants import DEFAULT_PAGE_NUMBER, PAGE_NUMBER_PARAM


def paginate_queryset(
    request: HttpRequest,
    queryset: QuerySet,
    per_page: int,
) -> Page:
    """Возвращает запрошенную страницу или первую, если номер некорректен."""
    page_number = request.GET.get(PAGE_NUMBER_PARAM, DEFAULT_PAGE_NUMBER)
    return Paginator(queryset, per_page).get_page(page_number)
