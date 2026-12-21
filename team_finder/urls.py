from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.generic import RedirectView
from django.views.static import serve

from projects import views as project_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("users/", include("users.urls")),
    path("projects/", include("projects.urls")),
    # В ТЗ главная страница упоминается и как /project/list/ — оставляем
    # синоним, чтобы обе ссылки работали.
    re_path(r"^project/list/?$", project_views.project_list, name="project_list_alias"),
    path("", RedirectView.as_view(pattern_name="projects:list", permanent=False)),
    # Аватары пользователей отдаёт Django: в контейнере DEBUG=False, а
    # отдельного веб-сервера для media в рамках диплома нет.
    re_path(
        r"^media/(?P<path>.*)$",
        serve,
        {"document_root": settings.MEDIA_ROOT},
    ),
]
