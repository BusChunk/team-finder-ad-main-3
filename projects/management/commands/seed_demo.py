"""Команда для наполнения базы демонстрационными данными.

Создаёт нескольких пользователей (у каждого есть проект), набор навыков
и примеры проектов с участниками. Команда идемпотентна: повторный запуск
не создаёт дубликатов.

Пример запуска::

    python manage.py seed_demo
"""

from django.core.management.base import BaseCommand
from django.db import transaction

from projects.models import Project, Skill
from users.models import User

DEMO_PASSWORD = "password"

SKILLS = [
    "Python",
    "Django",
    "FastAPI",
    "PostgreSQL",
    "Docker",
    "JavaScript",
    "React",
    "Figma",
    "UI/UX",
    "Machine Learning",
    "SQL",
    "Linux",
]

USERS = [
    {
        "email": "maria@yandex.ru",
        "name": "Мария",
        "surname": "Иванова",
        "phone": "+79001112233",
        "about": "Бэкенд-разработчица, люблю Django и чистую архитектуру.",
        "github_url": "https://github.com/maria-ivanova",
    },
    {
        "email": "alexey@yandex.ru",
        "name": "Алексей",
        "surname": "Смирнов",
        "phone": "+79002223344",
        "about": "Фронтенд и дизайн-системы. Ищу команду для pet-проектов.",
        "github_url": "https://github.com/alexey-smirnov",
    },
    {
        "email": "olga@yandex.ru",
        "name": "Ольга",
        "surname": "Кузнецова",
        "phone": "+79003334455",
        "about": "Продуктовый дизайнер: Figma, исследования, прототипы.",
        "github_url": "https://github.com/olga-kuznetsova",
    },
    {
        "email": "dmitry@yandex.ru",
        "name": "Дмитрий",
        "surname": "Попов",
        "phone": "+79004445566",
        "about": "Data engineer. Обожаю PostgreSQL и аналитику.",
        "github_url": "https://github.com/dmitry-popov",
    },
    {
        "email": "anna@yandex.ru",
        "name": "Анна",
        "surname": "Соколова",
        "phone": "+79005556677",
        "about": "Изучаю ML, хочу собрать команду для сервиса рекомендаций.",
        "github_url": "https://github.com/anna-sokolova",
    },
]

PROJECTS = [
    {
        "name": "TeamFinder",
        "description": (
            "Платформа для поиска единомышленников: профили, проекты, "
            "навыки и отклики на участие."
        ),
        "owner": "maria@yandex.ru",
        "github_url": "https://github.com/maria-ivanova/team-finder",
        "status": Project.STATUS_OPEN,
        "skills": ["Python", "Django", "PostgreSQL", "Docker"],
        "participants": ["alexey@yandex.ru", "dmitry@yandex.ru"],
    },
    {
        "name": "Дизайн-система для стартапов",
        "description": "Готовые UI-компоненты и гайдлайны для быстрого запуска MVP.",
        "owner": "olga@yandex.ru",
        "github_url": "https://github.com/olga-kuznetsova/design-system",
        "status": Project.STATUS_OPEN,
        "skills": ["Figma", "UI/UX", "JavaScript"],
        "participants": ["alexey@yandex.ru"],
    },
    {
        "name": "Агрегатор pet-проектов",
        "description": (
            "Сервис, который собирает открытые pet-проекты и помогает "
            "найти команду по навыкам."
        ),
        "owner": "alexey@yandex.ru",
        "github_url": "https://github.com/alexey-smirnov/pet-aggregator",
        "status": Project.STATUS_OPEN,
        "skills": ["React", "FastAPI", "Docker"],
        "participants": ["maria@yandex.ru", "anna@yandex.ru"],
    },
    {
        "name": "Аналитика обучающих курсов",
        "description": "Дашборды по прогрессу студентов: SQL-витрины и отчёты.",
        "owner": "dmitry@yandex.ru",
        "github_url": "",
        "status": Project.STATUS_OPEN,
        "skills": ["SQL", "PostgreSQL", "Python"],
        "participants": [],
    },
    {
        "name": "Рекомендации книг",
        "description": (
            "ML-сервис, который подбирает книги по интересам пользователя "
            "и истории прочтений."
        ),
        "owner": "anna@yandex.ru",
        "github_url": "https://github.com/anna-sokolova/book-recs",
        "status": Project.STATUS_OPEN,
        "skills": ["Python", "Machine Learning", "FastAPI"],
        "participants": ["dmitry@yandex.ru"],
    },
    {
        "name": "Бот для учёта задач",
        "description": "Телеграм-бот с напоминаниями и синхронизацией календаря.",
        "owner": "maria@yandex.ru",
        "github_url": "",
        "status": Project.STATUS_CLOSED,
        "skills": ["Python", "Linux"],
        "participants": ["anna@yandex.ru"],
    },
]


class Command(BaseCommand):
    help = "Создаёт демонстрационных пользователей, навыки и проекты"

    def add_arguments(self, parser):
        parser.add_argument(
            "--with-superuser",
            action="store_true",
            help="Дополнительно создать администратора admin@teamfinder.ru / admin",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        skills = {name: Skill.objects.get_or_create(name=name)[0] for name in SKILLS}
        self.stdout.write(self.style.SUCCESS(f"Навыки: {len(skills)}"))

        users = {}
        for data in USERS:
            user, created = User.objects.get_or_create(
                email=data["email"],
                defaults={
                    "name": data["name"],
                    "surname": data["surname"],
                    "phone": data["phone"],
                    "about": data["about"],
                    "github_url": data["github_url"],
                },
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save(update_fields=["password"])
            users[user.email] = user
        self.stdout.write(self.style.SUCCESS(f"Пользователи: {len(users)}"))

        for data in PROJECTS:
            owner = users[data["owner"]]
            project, created = Project.objects.get_or_create(
                name=data["name"],
                owner=owner,
                defaults={
                    "description": data["description"],
                    "github_url": data["github_url"],
                    "status": data["status"],
                },
            )
            if not created:
                continue

            project.participants.add(owner)
            for email in data["participants"]:
                project.participants.add(users[email])
            project.skills.set([skills[name] for name in data["skills"]])

        if options["with_superuser"]:
            admin, created = User.objects.get_or_create(
                email="admin@teamfinder.ru",
                defaults={
                    "name": "Админ",
                    "surname": "TeamFinder",
                    "phone": "+79009999999",
                    "is_staff": True,
                    "is_superuser": True,
                },
            )
            if created:
                admin.set_password("admin")
                admin.save(update_fields=["password"])
            self.stdout.write(
                self.style.SUCCESS("Администратор: admin@teamfinder.ru / admin")
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Проекты: {Project.objects.count()}. "
                f"Пароль демо-пользователей: {DEMO_PASSWORD}"
            )
        )
