#!/bin/sh
# Точка входа контейнера: применяем миграции, собираем статику,
# при необходимости наполняем базу демо-данными и запускаем gunicorn.
set -e

python manage.py migrate --noinput
python manage.py collectstatic --noinput

if [ "${SEED_DEMO_DATA:-True}" = "True" ]; then
    python manage.py seed_demo
fi

exec gunicorn team_finder.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers "${GUNICORN_WORKERS:-3}"
