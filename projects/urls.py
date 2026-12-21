from django.urls import path, re_path

from projects import views

app_name = "projects"

# Канонические адреса заканчиваются на «/», но фронтенд в предоставленных
# шаблонах использует ссылки без него, поэтому для каждой страницы есть
# дополнительный маршрут без слеша.
urlpatterns = [
    path("list/", views.project_list, name="list"),
    re_path(r"^list$", views.project_list, name="list_no_slash"),
    path("create-project/", views.create_project, name="create"),
    re_path(r"^create-project$", views.create_project, name="create_no_slash"),
    path("favorites/", views.favorite_projects, name="favorites"),
    re_path(r"^favorites$", views.favorite_projects, name="favorites_no_slash"),
    path("skills/", views.skill_autocomplete, name="skill_search"),
    re_path(r"^skills$", views.skill_autocomplete, name="skill_search_no_slash"),
    path("<int:pk>/", views.project_detail, name="detail"),
    re_path(r"^(?P<pk>\d+)$", views.project_detail, name="detail_no_slash"),
    path("<int:pk>/edit/", views.edit_project, name="edit"),
    re_path(r"^(?P<pk>\d+)/edit$", views.edit_project, name="edit_no_slash"),
    path("<int:pk>/complete/", views.complete_project, name="complete"),
    re_path(r"^(?P<pk>\d+)/complete$", views.complete_project, name="complete_no_slash"),
    path(
        "<int:pk>/toggle-participate/",
        views.toggle_participate,
        name="toggle_participate",
    ),
    re_path(
        r"^(?P<pk>\d+)/toggle-participate$",
        views.toggle_participate,
        name="toggle_participate_no_slash",
    ),
    path(
        "<int:pk>/toggle-favorite/",
        views.toggle_favorite,
        name="toggle_favorite",
    ),
    re_path(
        r"^(?P<pk>\d+)/toggle-favorite$",
        views.toggle_favorite,
        name="toggle_favorite_no_slash",
    ),
    path("<int:pk>/skills/add/", views.add_skill, name="skill_add"),
    re_path(r"^(?P<pk>\d+)/skills/add$", views.add_skill, name="skill_add_no_slash"),
    path(
        "<int:pk>/skills/<int:skill_id>/remove/",
        views.remove_skill,
        name="skill_remove",
    ),
    re_path(
        r"^(?P<pk>\d+)/skills/(?P<skill_id>\d+)/remove$",
        views.remove_skill,
        name="skill_remove_no_slash",
    ),
]
