# FoodExpress — Сервис доставки еды

Full-Stack веб-приложение для просмотра меню, фильтрации блюд, оформления заказов в корзине и управления рестораном через панель администратора.

## Используемые технологии
- **Frontend:** HTML5, CSS3 (Flexbox/Grid, адаптивная вёрстка), Vanilla JavaScript (Fetch API, LocalStorage)
- **Backend:** Python 3.12, Flask, Flask-SQLAlchemy, Flask-CORS, PyJWT
- **База данных:** SQLite (5 связанных таблиц: `users`, `categories`, `dishes`, `orders`, `order_items`)
- **DevOps / Дополнительно:** Docker, Docker Compose, Pytest, GitHub Actions CI/CD, GitHub Pages

## Функциональные возможности
- Регистрация и авторизация пользователей (JWT), разграничение ролей (`user` и `admin`).
- Поиск блюд по названию/описанию и фильтрация по категориям.
- Корзина покупок с подсчётом суммы и валидацией формы заказа.
- Личный кабинет с историей заказов, изменением адреса и отменой заказа.
- Админ-панель: добавление блюд с загрузкой изображений, изменение цен, удаление блюд, смена статусов заказов.

## Локальный запуск проекта
1. Перейдите в папку `backend`:
   ```bash
   cd backend
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   python app.py