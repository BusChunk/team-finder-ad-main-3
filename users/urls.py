from django.urls import path, re_path

from users import views

app_name = "users"

# Канонические адреса заканчиваются на «/», но фронтенд в предоставленных
# шаблонах использует ссылки без него, поэтому для каждой страницы есть
# дополнительный маршрут без слеша.
urlpatterns = [
    path("register/", views.register, name="register"),
    re_path(r"^register$", views.register, name="register_no_slash"),
    path("login/", views.login_view, name="login"),
    re_path(r"^login$", views.login_view, name="login_no_slash"),
    path("logout/", views.logout_view, name="logout"),
    re_path(r"^logout$", views.logout_view, name="logout_no_slash"),
    path("list/", views.user_list, name="list"),
    re_path(r"^list$", views.user_list, name="list_no_slash"),
    path("edit-profile/", views.edit_profile, name="edit_profile"),
    re_path(r"^edit-profile$", views.edit_profile, name="edit_profile_no_slash"),
    path("change-password/", views.change_password, name="change_password"),
    re_path(r"^change-password$", views.change_password, name="change_password_no_slash"),
    path("<int:pk>/", views.user_detail, name="detail"),
    re_path(r"^(?P<pk>\d+)$", views.user_detail, name="detail_no_slash"),
]
