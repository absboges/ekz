# Электронная библиотека

АИС «Электронная библиотека» — учебный проект.  
Группа 241-3211, Сергиенко Павел Андреевич. Вариант 2.

## Технологический стек

- Python 3.10+, Flask 3
- SQLAlchemy + SQLite (по умолчанию) / MySQL
- Flask-Login
- Bleach (санитайзер HTML)
- Markdown (рендеринг описаний и рецензий)
- Bootstrap 5, EasyMDE

## Установка и запуск

```bash
pip install -r requirements.txt
python run.py
```

Приложение будет доступно по адресу http://localhost:5000

## Тестовые учётные данные

| Логин  | Пароль   | Роль          |
|--------|----------|---------------|
| admin  | admin123 | Администратор |
| moder  | moder123 | Модератор     |
| user1  | user123  | Пользователь  |

## Переменные окружения

| Переменная      | Описание                                      | По умолчанию              |
|-----------------|-----------------------------------------------|---------------------------|
| `SECRET_KEY`    | Секретный ключ Flask                          | dev-secret-key-241-3211   |
| `DATABASE_URL`  | URI базы данных                               | sqlite:///library.db      |

Пример для MySQL:
```
DATABASE_URL=mysql+pymysql://user:password@localhost/library_db
```

## Структура проекта

```
library_app/
├── app/
│   ├── __init__.py          # Фабрика приложения, seed данных
│   ├── models.py            # Модели SQLAlchemy
│   ├── blueprints/
│   │   ├── auth.py          # Авторизация
│   │   ├── books.py         # CRUD книг
│   │   ├── reviews.py       # Рецензии
│   │   └── collections.py   # Подборки (Вариант 2)
│   ├── templates/
│   │   ├── base.html
│   │   ├── books/
│   │   ├── auth/
│   │   ├── reviews/
│   │   └── collections/
│   └── static/
│       ├── css/style.css
│       └── uploads/         # Загружаемые обложки
├── config.py
├── run.py
└── requirements.txt
```

## Вариант 2: Подборки книг

- Авторизованные пользователи с ролью «Пользователь» могут создавать именные подборки книг
- Страница «Мои подборки» доступна через навигацию
- На странице книги есть кнопка «Добавить в подборку»
- Реализована таблица `collections` (id, name, user_id) и связующая `book_collections` (book_id, collection_id)
