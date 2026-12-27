# Блогикум · лента публикаций на Django

[![Проверки Django](https://github.com/FDGOD1337/django-sprint4/actions/workflows/tests.yml/badge.svg)](https://github.com/FDGOD1337/django-sprint4/actions/workflows/tests.yml)

Учебный проект Практикума. Автор может запланировать публикацию и посмотреть её до выхода. Гости видят запись с назначенного момента, если и запись, и категория опубликованы. За оформление отвечают готовые шаблоны курса.

[Правила видимости и ORM](blogicum/blog/views.py) · [Модели](blogicum/blog/models.py) · [Проверки ленты и прав](tests/test_feed.py)

## Как устроена лента

Сколько SQL-запросов нужно, чтобы отрисовать страницу с десятью публикациями, авторами, категориями, местами и числом комментариев к каждой записи?

**В гостевой ленте нужны два запроса и для одной, и для десяти публикаций.** Первый считает записи для пагинации. Второй использует `select_related` для связанных объектов и `annotate(Count(...))` для числа комментариев. [Тест](tests/test_feed.py#L30-L45) измеряет запросы во время HTTP-запроса с отрисовкой шаблона и проверяет сами счётчики.

При совпадении дат порядок определяет идентификатор записи. На примере 11 публикаций тест проверяет обе страницы и отсутствие повторов. Ещё три сценария проверяют доступ в момент публикации, сохранение доступа автора при удалении категории и запрет автору поста менять чужой комментарий.

## Локальный запуск на Windows

Из корня проекта с Python 3.12 выполните команды в PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe blogicum/manage.py migrate
.\.venv\Scripts\python.exe blogicum/manage.py runserver
```

Откройте [локальный блог](http://127.0.0.1:8000/). Чтобы загрузить демонстрационные записи после миграций, выполните `.\.venv\Scripts\python.exe blogicum/manage.py loaddata db.json`. Для работы через админку создайте своего пользователя командой `.\.venv\Scripts\python.exe blogicum/manage.py createsuperuser`.

Загруженные изображения сохраняются в `blogicum/media/`, письма для сброса пароля — в `blogicum/sent_emails/`. Для разработки используется SQLite.

## Как повторить проверку

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_feed.py -v
.\.venv\Scripts\python.exe -m pytest
```

Первая команда запускает шесть дополнительных проверок, вторая — весь набор вместе с 26 тестами учебного задания. [GitHub Actions](.github/workflows/tests.yml) также проверяет настройки Django и соответствие моделей миграциям.
