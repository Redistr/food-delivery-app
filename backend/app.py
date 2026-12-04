import os
import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from models import Category, Dish, Order, OrderItem, User, db
from seed import seed_database

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def create_app(test_config=None):
    app = Flask(__name__)
    app.config["abc123pp22cc33dd55nn28j1k3"] = os.environ.get("abc123pp22cc33dd55nn28j1k3") or "super-secret-food-key-2026"
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'food_delivery.db')}"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
    app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB

    if test_config:
        app.config.update(test_config)

    CORS(app, resources={r"/api/*": {"origins": "*"}})
    db.init_app(app)

    with app.app_context():
        db.create_all()
        if not app.config.get("TESTING"):
            seed_database()

    # --- Декораторы авторизации и проверки прав доступа ---
    def token_required(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            auth_header = request.headers.get("Authorization", "")
            if not auth_header.startswith("Bearer "):
                return jsonify({"error": "Требуется авторизация (отсутствует токен)"}), 401
            token = auth_header.split(" ", 1)[1]
            try:
                payload = jwt.decode(token, app.config["SECRET_KEY"], algorithms=["HS256"])
                current_user = db.session.get(User, payload["user_id"])
                if not current_user:
                    return jsonify({"error": "Пользователь не найден"}), 401
            except jwt.ExpiredSignatureError:
                return jsonify({"error": "Срок действия токена истёк"}), 401
            except jwt.InvalidTokenError:
                return jsonify({"error": "Недействительный токен"}), 401
            return f(current_user, *args, **kwargs)

        return decorated

    def admin_required(f):
        @wraps(f)
        @token_required
        def decorated(current_user, *args, **kwargs):
            if current_user.role != "admin":
                return jsonify({"error": "Доступ запрещён: требуются права администратора"}), 403
            return f(current_user, *args, **kwargs)

        return decorated

    # --- Раздача загруженных изображений ---
    @app.route("/uploads/<path:filename>")
    def uploaded_file(filename):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok", "service": "FoodExpress API"})

    # --- Аутентификация и регистрация ---
    @app.route("/api/auth/register", methods=["POST"])
    def register():
        data = request.get_json(silent=True) or {}
        username = (data.get("username") or "").strip()
        email = (data.get("email") or "").strip().lower()
        password = data.get("password") or ""

        if len(username) < 3 or "@" not in email or len(password) < 4:
            return jsonify({"error": "Проверьте корректность логина (мин. 3), email и пароля (мин. 4)"}), 400

        if User.query.filter((User.username == username) | (User.email == email)).first():
            return jsonify({"error": "Пользователь с таким именем или email уже существует"}), 409

        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            role="user",
        )
        db.session.add(user)
        db.session.commit()

        token = jwt.encode(
            {"user_id": user.id, "exp": datetime.now(timezone.utc) + timedelta(hours=24)},
            app.config["SECRET_KEY"],
            algorithm="HS256",
        )
        return jsonify({
            "token": token,
            "user": {"id": user.id, "username": user.username, "email": user.email, "role": user.role},
        }), 201

    @app.route("/api/auth/login", methods=["POST"])
    def login():
        data = request.get_json(silent=True) or {}
        username = (data.get("username") or "").strip()
        password = data.get("password") or ""

        user = User.query.filter_by(username=username).first()
        if not user or not check_password_hash(user.password_hash, password):
            return jsonify({"error": "Неверный логин или пароль"}), 401

        token = jwt.encode(
            {"user_id": user.id, "exp": datetime.now(timezone.utc) + timedelta(hours=24)},
            app.config["SECRET_KEY"],
            algorithm="HS256",
        )
        return jsonify({
            "token": token,
            "user": {"id": user.id, "username": user.username, "email": user.email, "role": user.role},
        })

    # --- Категории ---
    @app.route("/api/categories", methods=["GET"])
    def get_categories():
        categories = Category.query.all()
        return jsonify([{"id": c.id, "name": c.name} for c in categories])

    # --- CRUD для блюд (/api/dishes) ---
    @app.route("/api/dishes", methods=["GET"])
    def get_dishes():
        search = (request.args.get("search") or "").strip().lower()
        category_id = request.args.get("category_id", type=int)

        query = Dish.query
        if category_id:
            query = query.filter_by(category_id=category_id)
        dishes = query.all()

        if search:
            dishes = [
                d for d in dishes
                if search in d.name.lower() or search in d.description.lower()
            ]
        return jsonify([d.to_dict() for d in dishes])

    @app.route("/api/dishes/<int:dish_id>", methods=["GET"])
    def get_dish(dish_id):
        dish = db.session.get(Dish, dish_id)
        if not dish:
            return jsonify({"error": "Блюдо не найдено"}), 404
        return jsonify(dish.to_dict())

    @app.route("/api/dishes", methods=["POST"])
    @admin_required
    def create_dish(current_user):
        # Поддержка как multipart/form-data (с файлом), так и JSON
        if request.content_type and "multipart/form-data" in request.content_type:
            name = (request.form.get("name") or "").strip()
            description = (request.form.get("description") or "").strip()
            price_raw = request.form.get("price")
            category_id = request.form.get("category_id", type=int)
            image_url = (request.form.get("image_url") or "").strip()

            file = request.files.get("image")
            if file and file.filename:
                ext = os.path.splitext(secure_filename(file.filename))[1].lower()
                if ext not in {".jpg", ".jpeg", ".png", ".webp"}:
                    return jsonify({"error": "Разрешены только изображения jpg, png, webp"}), 400
                unique_name = f"{uuid.uuid4().hex}{ext}"
                file.save(os.path.join(app.config["UPLOAD_FOLDER"], unique_name))
                image_url = f"{request.host_url.rstrip('/')}/uploads/{unique_name}"
        else:
            data = request.get_json(silent=True) or {}
            name = (data.get("name") or "").strip()
            description = (data.get("description") or "").strip()
            price_raw = data.get("price")
            category_id = data.get("category_id")
            image_url = (data.get("image_url") or "").strip()

        try:
            price = float(price_raw)
        except (TypeError, ValueError):
            return jsonify({"error": "Цена должна быть положительным числом"}), 400

        if not name or not description or price <= 0 or not category_id:
            return jsonify({"error": "Заполните название, описание, цену (>0) и категорию"}), 400

        if not db.session.get(Category, category_id):
            return jsonify({"error": "Указанная категория не существует"}), 404

        dish = Dish(
            name=name,
            description=description,
            price=price,
            image_url=image_url or None,
            category_id=category_id,
        )
        db.session.add(dish)
        db.session.commit()
        return jsonify(dish.to_dict()), 201

    @app.route("/api/dishes/<int:dish_id>", methods=["PUT"])
    @admin_required
    def update_dish(current_user, dish_id):
        dish = db.session.get(Dish, dish_id)
        if not dish:
            return jsonify({"error": "Блюдо не найдено"}), 404

        data = request.get_json(silent=True) or {}
        if "name" in data and data["name"].strip():
            dish.name = data["name"].strip()
        if "description" in data and data["description"].strip():
            dish.description = data["description"].strip()
        if "price" in data:
            try:
                price = float(data["price"])
                if price <= 0:
                    raise ValueError
                dish.price = price
            except (TypeError, ValueError):
                return jsonify({"error": "Цена должна быть больше 0"}), 400
        if "category_id" in data:
            if not db.session.get(Category, data["category_id"]):
                return jsonify({"error": "Категория не найдена"}), 404
            dish.category_id = data["category_id"]
        if "image_url" in data and data["image_url"].strip():
            dish.image_url = data["image_url"].strip()

        db.session.commit()
        return jsonify(dish.to_dict())

    @app.route("/api/dishes/<int:dish_id>", methods=["DELETE"])
    @admin_required
    def delete_dish(current_user, dish_id):
        dish = db.session.get(Dish, dish_id)
        if not dish:
            return jsonify({"error": "Блюдо не найдено"}), 404
        db.session.delete(dish)
        db.session.commit()
        return jsonify({"message": "Блюдо успешно удалено"})

    # --- CRUD для заказов (/api/orders) ---
    @app.route("/api/orders", methods=["GET"])
    @token_required
    def get_orders(current_user):
        if current_user.role == "admin":
            orders = Order.query.order_by(Order.created_at.desc()).all()
        else:
            orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
        return jsonify([o.to_dict() for o in orders])

    @app.route("/api/orders", methods=["POST"])
    @token_required
    def create_order(current_user):
        data = request.get_json(silent=True) or {}
        customer_name = (data.get("customer_name") or "").strip()
        phone = (data.get("phone") or "").strip()
        address = (data.get("address") or "").strip()
        items = data.get("items") or []

        if len(customer_name) < 2 or len(phone) < 6 or len(address) < 5:
            return jsonify({"error": "Заполните корректно имя, телефон и адрес доставки"}), 400
        if not items:
            return jsonify({"error": "Корзина пуста"}), 400

        total_price = 0.0
        order_items = []
        for entry in items:
            dish = db.session.get(Dish, entry.get("dish_id"))
            qty = int(entry.get("quantity", 0))
            if not dish or qty <= 0:
                return jsonify({"error": "Некорректная позиция в заказе"}), 400
            total_price += dish.price * qty
            order_items.append(OrderItem(dish_id=dish.id, quantity=qty, price_at_order=dish.price))

        order = Order(
            user_id=current_user.id,
            customer_name=customer_name,
            phone=phone,
            address=address,
            status="Принят",
            total_price=round(total_price, 2),
            items=order_items,
        )
        db.session.add(order)
        db.session.commit()
        return jsonify(order.to_dict()), 201

    @app.route("/api/orders/<int:order_id>", methods=["PUT"])
    @token_required
    def update_order(current_user, order_id):
        order = db.session.get(Order, order_id)
        if not order:
            return jsonify({"error": "Заказ не найден"}), 404

        if current_user.role != "admin" and order.user_id != current_user.id:
            return jsonify({"error": "Нет доступа к этому заказу"}), 403

        data = request.get_json(silent=True) or {}
        if "address" in data and len(data["address"].strip()) >= 5:
            order.address = data["address"].strip()
        if "phone" in data and len(data["phone"].strip()) >= 6:
            order.phone = data["phone"].strip()
        if "status" in data and current_user.role == "admin":
            if data["status"] in {"Принят", "Готовится", "В пути", "Доставлен", "Отменён"}:
                order.status = data["status"]

        db.session.commit()
        return jsonify(order.to_dict())

    @app.route("/api/orders/<int:order_id>", methods=["DELETE"])
    @token_required
    def delete_order(current_user, order_id):
        order = db.session.get(Order, order_id)
        if not order:
            return jsonify({"error": "Заказ не найден"}), 404

        if current_user.role != "admin" and order.user_id != current_user.id:
            return jsonify({"error": "Нет доступа к удалению заказа"}), 403

        db.session.delete(order)
        db.session.commit()
        return jsonify({"message": "Заказ удалён"})

    @app.errorhandler(404)
    def not_found(_):
        return jsonify({"error": "Маршрут не найден"}), 404

    @app.errorhandler(500)
    def server_error(_):
        return jsonify({"error": "Внутренняя ошибка сервера"}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)