import pytest
from app import create_app
from models import Category, User, db
from werkzeug.security import generate_password_hash


@pytest.fixture
def client():
    app = create_app({"TESTING": True, "SECRET_KEY": "abc123pp22cc33dd55nn28j1k3", "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    with app.app_context():
        db.create_all()
        admin = User(
            username="admin",
            email="admin@test.ru",
            password_hash=generate_password_hash("admin123"),
            role="admin",
        )
        cat = Category(name="Пицца")
        db.session.add_all([admin, cat])
        db.session.commit()
    with app.test_client() as client:
        yield client


def test_health_and_dishes_crud(client):
    # Проверка доступности API
    res = client.get("/api/health")
    assert res.status_code == 200

    # Авторизация админа
    login_res = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    token = login_res.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Создание блюда (POST)
    create_res = client.post(
        "/api/dishes",
        json={"name": "Маргарита", "description": "Томаты и сыр", "price": 450, "category_id": 1},
        headers=headers,
    )
    assert create_res.status_code == 201
    dish_id = create_res.get_json()["id"]

    # Получение блюда (GET)
    get_res = client.get(f"/api/dishes/{dish_id}")
    assert get_res.status_code == 200
    assert get_res.get_json()["name"] == "Маргарита"

    # Обновление блюда (PUT)
    put_res = client.put(f"/api/dishes/{dish_id}", json={"price": 490}, headers=headers)
    assert put_res.status_code == 200
    assert put_res.get_json()["price"] == 490.0

    # Удаление блюда (DELETE)
    del_res = client.delete(f"/api/dishes/{dish_id}", headers=headers)
    assert del_res.status_code == 200