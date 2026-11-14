# Foodgram

Сервис для публикации рецептов. Пользователи могут создавать и редактировать
рецепты, подписываться на авторов, сохранять рецепты в избранное и скачивать
список покупок с суммарным количеством ингредиентов.

- Сайт: https://foodgram.prohomework.ru/
- Документация API: https://foodgram.prohomework.ru/api/docs/

## Что реализовано мной

- Модели данных и REST API: рецепты, подписки, избранное, корзина покупок,
  аватары пользователей и короткие ссылки на рецепты.
- Скачивание списка покупок с суммированием одинаковых ингредиентов.
- Авторизация, права доступа и проверка входных данных.
- Автоматические тесты бэкенда.
- Контейнеризация, развёртывание на сервере и настройка HTTPS.
- CI/CD: проверка стиля и тесты, сборка Docker-образа и автоматический деплой.

## Технологии

Python 3.12, Django 5.2, Django REST Framework, Djoser, PostgreSQL 17,
Gunicorn, Nginx, Docker Compose, GitHub Actions.

Фронтенд на React предоставлен в рамках учебного проекта.

## Локальный запуск

Необходимы Git и запущенный Docker с Docker Compose. Команды выполняются
из корня проекта.

```bash
git clone git@github.com:VyacheslavPetrukovich/foodgram.git
cd foodgram
```

Создайте файл `infra/.env`:

```dotenv
SECRET_KEY=replace_with_a_random_secret_key
DEBUG=False
ALLOWED_HOSTS=localhost,127.0.0.1
FRONTEND_URL=http://localhost
POSTGRES_DB=foodgram
POSTGRES_USER=foodgram
POSTGRES_PASSWORD=replace_with_a_strong_password
DB_HOST=127.0.0.1
DB_PORT=5432
```

Замените значения `SECRET_KEY` и `POSTGRES_PASSWORD` собственными.
В контейнере бэкенда Compose переопределяет `DB_HOST` значением `db`.

Соберите и запустите контейнеры:

```bash
docker compose -p foodgram -f infra/docker-compose.yml up -d --build
```

После запуска PostgreSQL примените миграции, соберите статику,
загрузите ингредиенты и создайте администратора:

```bash
docker compose -p foodgram -f infra/docker-compose.yml exec backend python manage.py migrate
docker compose -p foodgram -f infra/docker-compose.yml exec backend python manage.py collectstatic --noinput
docker compose -p foodgram -f infra/docker-compose.yml exec backend python manage.py import_ingredients
docker compose -p foodgram -f infra/docker-compose.yml exec backend python manage.py createsuperuser
```

Откройте http://localhost/admin/ и создайте теги, например
«Завтрак» (`breakfast`), «Обед» (`lunch`), «Ужин» (`dinner`).

- Приложение: http://localhost/
- Документация API: http://localhost/api/docs/

Контейнер `frontend` завершается после копирования собранных файлов —
статус `Exited (0)` для него нормален.
Данные PostgreSQL хранятся в томе `pg_data`, изображения — в `backend/media/`.

## Проверки

Запуск тестов при работающих контейнерах:

```bash
docker compose -p foodgram -f infra/docker-compose.yml exec backend python manage.py test --noinput
```

Проверка стиля из корня проекта в локальном Python-окружении:

```bash
python -m pip install flake8==7.5.0
python -m flake8 backend
```

## Автоматический деплой

Workflow `.github/workflows/main.yml` запускает Flake8 и тесты при push
и pull request в `main`. После успешных проверок при push в `main`
собираются образы `petruker/foodgram_backend` и `petruker/foodgram_frontend`
с тегами `latest` и SHA коммита. Затем workflow копирует конфигурацию на сервер,
скачивает оба образа, выполняет миграции, собирает статику, копирует сборку
фронтенда в каталог сайта, обновляет бэкенд и Nginx и проверяет API.

Для workflow нужны GitHub Secrets: `DOCKER_USERNAME`, `DOCKER_PASSWORD`
(токен Docker Hub), `HOST`, `USER`, `SSH_KEY`, `SSH_FINGERPRINT`
и `SSH_PASSPHRASE`, если SSH-ключ защищён паролем.

Деплой рассчитан на подготовленный сервер с проектом в `/home/deploy/foodgram/`,
файлом `infra/.env` и запущенной базой.
Используется `infra/docker-compose.production.yml`.
Внешний Nginx принимает HTTPS и передаёт запросы на `127.0.0.1:8080`.

## Автор

[Вячеслав Петрукович](https://github.com/VyacheslavPetrukovich)

