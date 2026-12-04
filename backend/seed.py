from werkzeug.security import generate_password_hash
from models import db, User, Category, Dish, Order, OrderItem


def seed_database():
    if Category.query.first():
        return

    # 1. Пользователи (админ + обычный пользователь)
    admin = User(
        username="admin",
        email="admin@foodexpress.ru",
        password_hash=generate_password_hash("admin123"),
        role="admin",
    )
    user = User(
        username="ivan_petrov",
        email="ivan@example.ru",
        password_hash=generate_password_hash("user123"),
        role="user",
    )
    db.session.add_all([admin, user])
    db.session.flush()

    # 2. Категории (4 записи)
    cat_pizza = Category(name="Пицца")
    cat_burgers = Category(name="Бургеры")
    cat_rolls = Category(name="Роллы")
    cat_drinks = Category(name="Напитки")
    db.session.add_all([cat_pizza, cat_burgers, cat_rolls, cat_drinks])
    db.session.flush()

    # 3. Блюда (8 записей)
    dishes = [
        Dish(
            name="Пепперони Классик",
            description="Острая пепперони, моцарелла, фирменный томатный соус на тонком тесте.",
            price=590.0,
            image_url="https://images.unsplash.com/photo-1628840042765-356cda07504e?w=600&q=80",
            category_id=cat_pizza.id,
        ),
        Dish(
            name="Четыре сыра",
            description="Моцарелла, пармезан, дорблю и чеддер на сливочной основе.",
            price=650.0,
            image_url="https://images.unsplash.com/photo-1513104890138-7c749659a591?w=600&q=80",
            category_id=cat_pizza.id,
        ),
        Dish(
            name="Двойной Чизбургер",
            description="Две сочные говяжьи котлеты, сыр чеддер, маринованные огурцы и соус гриль.",
            price=420.0,
            image_url="https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=600&q=80",
            category_id=cat_burgers.id,
        ),
        Dish(
            name="Чикен Бургер Криспи",
            description="Хрустящее куриное филе, свежий салат айсберг, томаты и медово-горчичный соус.",
            price=360.0,
            image_url="https://images.unsplash.com/photo-1615297928064-24977384d0da?w=600&q=80",
            category_id=cat_burgers.id,
        ),
        Dish(
            name="Филадельфия Люкс",
            description="Нежный лосось, сливочный сыр, свежий огурец и рис.",
            price=540.0,
            image_url="https://images.unsplash.com/photo-1579871494447-9811cf80d66c?w=600&q=80",
            category_id=cat_rolls.id,
        ),
        Dish(
            name="Калифорния с крабом",
            description="Снежный краб, авокадо, огурец и икра тобико.",
            price=460.0,
            image_url="https://images.unsplash.com/photo-1617196034183-421b4917c92d?w=600&q=80",
            category_id=cat_rolls.id,
        ),
        Dish(
            name="Лимонад Манго-Маракуйя",
            description="Освежающий домашний лимонад с пюре тропических фруктов (0.5 л).",
            price=190.0,
            image_url="https://images.unsplash.com/photo-1513558161293-cdaf765ed2fd?w=600&q=80",
            category_id=cat_drinks.id,
        ),
        Dish(
            name="Морс Клюквенный",
            description="Натуральный ягодный морс собственного приготовления (0.5 л).",
            price=150.0,
            image_url="https://images.unsplash.com/photo-1544145945-f90425340c7e?w=600&q=80",
            category_id=cat_drinks.id,
        ),
    ]
    db.session.add_all(dishes)
    db.session.flush()

    # 4. Тестовый заказ с позициями (итого более 15 записей в БД)
    order = Order(
        user_id=user.id,
        customer_name="Иван Петров",
        phone="+7 (999) 123-45-67",
        address="ул. Ленина, д. 15, кв. 42",
        status="Доставлен",
        total_price=1130.0,
    )
    db.session.add(order)
    db.session.flush()

    db.session.add_all([
        OrderItem(order_id=order.id, dish_id=dishes[0].id, quantity=1, price_at_order=590.0),
        OrderItem(order_id=order.id, dish_id=dishes[4].id, quantity=1, price_at_order=540.0),
    ])
    db.session.commit()