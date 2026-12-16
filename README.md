# Foodgram — рецепты и общий список покупок

Foodgram помогает выбрать блюда и собрать покупки для них в одном месте. Пользователь добавляет рецепты в список покупок, а сервис объединяет одинаковые ингредиенты и суммирует их количество. На сайте также можно публиковать свои рецепты, сохранять чужие в избранное и подписываться на авторов.

[Попробовать Foodgram](https://foodgram.prohomework.ru/) · [Документация API](https://foodgram.prohomework.ru/api/docs/)

## Мой вклад — REST API и развёртывание

Я, Вячеслав Петрукович, разработал бэкенд дипломного проекта Яндекс Практикума и подключил его к предоставленному интерфейсу на React.

- Спроектировал модели рецептов, ингредиентов, тегов, подписок, избранного и списка покупок. Реализовал API и проверку прав на изменение рецептов.
- Добавил выгрузку списка покупок в текстовый файл. Количество каждого ингредиента суммируется запросом к базе по всем выбранным рецептам.
- Написал команду импорта справочника из 2 186 ингредиентов и автотесты для API. В тестах есть сценарии создания и редактирования рецептов, подписок и выгрузки покупок.
- Настроил контейнеры, запуск на VPS за Nginx и HTTPS. В GitHub Actions настроил проверку стиля и тесты перед сборкой образов и обновлением приложения на сервере.

[Модели](backend/recipes/models.py) · [API](backend/api/views.py) · [Тесты списка покупок](backend/api/tests/test_shopping_cart_download.py) · [Workflow](.github/workflows/main.yml)

## Стек

| Компонент | Технологии |
| --- | --- |
| Бэкенд и API | Python 3.12, Django 5.2, Django REST Framework, Djoser |
| Данные | PostgreSQL 17, Django ORM |
| Интерфейс | React из стартового проекта |
| Запуск и доставка | Docker Compose, Gunicorn, Nginx, GitHub Actions |

## Локальный запуск

Понадобятся Git, Docker с плагином Compose и свободные порты 80 и 5432. На Windows запустите Docker Desktop в режиме Linux-контейнеров.

```sh
git clone https://github.com/VyacheslavPetrukovich/foodgram.git
cd foodgram
```

Создайте файл `infra/.env` со следующими настройками. Замените `your_secret_key` и `your_db_password` своими значениями.

```dotenv
SECRET_KEY=your_secret_key
DEBUG=False
ALLOWED_HOSTS=localhost,127.0.0.1
FRONTEND_URL=http://localhost
POSTGRES_DB=foodgram
POSTGRES_USER=foodgram
POSTGRES_PASSWORD=your_db_password
DB_HOST=db
DB_PORT=5432
```

Соберите контейнеры и проверьте готовность PostgreSQL. Когда `pg_isready` вернёт `accepting connections`, можно применять миграции.

```sh
docker compose -p foodgram -f infra/docker-compose.yml up -d --build
docker compose -p foodgram -f infra/docker-compose.yml exec db pg_isready -h db -U foodgram -d foodgram
```

```sh
docker compose -p foodgram -f infra/docker-compose.yml exec backend python manage.py migrate
docker compose -p foodgram -f infra/docker-compose.yml exec backend python manage.py collectstatic --noinput
docker compose -p foodgram -f infra/docker-compose.yml exec backend python manage.py import_ingredients
docker compose -p foodgram -f infra/docker-compose.yml exec backend python manage.py createsuperuser
```

Контейнер `frontend` завершается с кодом 0 после копирования сборки. Откройте админку и добавьте хотя бы один тег, например «Завтрак» со значением `breakfast` в поле slug. [Админка](http://localhost/admin/) · [Документация API](http://localhost/api/docs/)

## Как попробовать

1. Зарегистрируйтесь или войдите на главной странице. Создайте два рецепта, в которых используется один и тот же ингредиент, и укажите разное количество.
2. Добавьте оба рецепта в список покупок и скачайте файл. Общий ингредиент появится одной строкой. Например, 200 г муки из одного рецепта и 300 г из другого дадут 500 г в списке.

[Открыть локальный Foodgram](http://localhost/)

## Тесты

При работающих контейнерах выполните команду из корня проекта.

```sh
docker compose -p foodgram -f infra/docker-compose.yml exec backend python manage.py test --noinput
```

[Вячеслав Петрукович](https://github.com/VyacheslavPetrukovich) · [Лицензия MIT](LICENSE)
