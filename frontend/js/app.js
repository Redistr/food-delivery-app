// Автоматическое переключение между локальным сервером и продакшн API
const API_URL =
  window.location.hostname === "127.0.0.1" || window.location.hostname === "localhost"
    ? "http://127.0.0.1:5000"
    : "https://ВАШ-СЕРВЕР.onrender.com";

// Состояние авторизации и корзины
let cart = JSON.parse(localStorage.getItem("food_cart") || "[]");

function getToken() {
  return localStorage.getItem("food_token");
}

function getUser() {
  const raw = localStorage.getItem("food_user");
  return raw ? JSON.parse(raw) : null;
}

function showAlert(message, type = "success") {
  const el = document.getElementById("globalAlert");
  if (!el) return;
  el.textContent = message;
  el.className = `alert show alert-${type}`;
  setTimeout(() => el.classList.remove("show"), 4500);
}

function updateNavbar() {
  const user = getUser();
  const authStatus = document.getElementById("authStatus");
  const adminLink = document.getElementById("adminNavLink");

  if (user) {
    if (authStatus) authStatus.innerHTML = `👤 <b>${user.username}</b> (${user.role})`;
    if (adminLink) adminLink.style.display = user.role === "admin" ? "inline" : "none";
  } else {
    if (authStatus) authStatus.innerHTML = `<a href="./orders.html" class="btn btn-sm">Войти</a>`;
    if (adminLink) adminLink.style.display = "none";
  }
}

// --- Работа с корзиной ---
function saveCart() {
  localStorage.setItem("food_cart", JSON.stringify(cart));
  renderCart();
}

function addToCart(dish) {
  const existing = cart.find((item) => item.dish_id === dish.id);
  if (existing) {
    existing.quantity += 1;
  } else {
    cart.push({ dish_id: dish.id, name: dish.name, price: dish.price, quantity: 1 });
  }
  saveCart();
  showAlert(`«${dish.name}» добавлено в корзину`);
}

function changeQty(dishId, delta) {
  const item = cart.find((i) => i.dish_id === dishId);
  if (!item) return;
  item.quantity += delta;
  if (item.quantity <= 0) {
    cart = cart.filter((i) => i.dish_id !== dishId);
  }
  saveCart();
}

function renderCart() {
  const container = document.getElementById("cartItems");
  const totalEl = document.getElementById("cartTotal");
  if (!container || !totalEl) return;

  if (cart.length === 0) {
    container.innerHTML = "<p style='color:var(--muted)'>Корзина пуста</p>";
    totalEl.textContent = "0";
    return;
  }

  let total = 0;
  container.innerHTML = cart
    .map((item) => {
      total += item.price * item.quantity;
      return `
        <div class="cart-item">
          <div>
            <strong>${item.name}</strong><br/>
            <small>${item.price} ₽ × ${item.quantity}</small>
          </div>
          <div>
            <button class="btn btn-sm btn-outline" onclick="changeQty(${item.dish_id}, -1)">-</button>
            <button class="btn btn-sm" onclick="changeQty(${item.dish_id}, 1)">+</button>
          </div>
        </div>
      `;
    })
    .join("");
  totalEl.textContent = total.toFixed(0);
}

// --- Загрузка блюд и категорий ---
async function loadCategories(selectId) {
  const select = document.getElementById(selectId);
  if (!select) return;
  try {
    const res = await fetch(`${API_URL}/api/categories`);
    const categories = await res.json();
    categories.forEach((cat) => {
      const opt = document.createElement("option");
      opt.value = cat.id;
      opt.textContent = cat.name;
      select.appendChild(opt);
    });
  } catch (err) {
    console.error("Ошибка загрузки категорий:", err);
  }
}

async function loadDishes(containerId, limit = null) {
  const grid = document.getElementById(containerId);
  if (!grid) return;

  const search = document.getElementById("searchInput")?.value || "";
  const categoryId = document.getElementById("categoryFilter")?.value || "";
  const params = new URLSearchParams();
  if (search) params.append("search", search);
  if (categoryId) params.append("category_id", categoryId);

  try {
    const res = await fetch(`${API_URL}/api/dishes?${params.toString()}`);
    if (!res.ok) throw new Error("Не удалось загрузить блюда");
    let dishes = await res.json();
    if (limit) dishes = dishes.slice(0, limit);

    if (dishes.length === 0) {
      grid.innerHTML = "<p>По вашему запросу ничего не найдено.</p>";
      return;
    }

    grid.innerHTML = dishes
      .map(
        (d) => `
        <article class="card">
          <img src="${d.image_url}" alt="${d.name}" />
          <div class="card-body">
            <span class="badge">${d.category_name}</span>
            <h3 class="card-title">${d.name}</h3>
            <p class="card-desc">${d.description}</p>
            <div class="card-footer">
              <span class="price">${d.price} ₽</span>
              <button class="btn btn-sm" onclick='addToCart(${JSON.stringify({
                id: d.id,
                name: d.name,
                price: d.price,
              })})'>В корзину</button>
            </div>
          </div>
        </article>
      `
      )
      .join("");
  } catch (err) {
    grid.innerHTML = `<p style="color:var(--danger)">Ошибка подключения к серверу: ${err.message}</p>`;
  }
}

// --- Оформление заказа ---
function initOrderForm() {
  const form = document.getElementById("orderForm");
  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!getToken()) {
      showAlert("Для оформления заказа войдите в аккаунт на странице «Мои заказы»", "error");
      return;
    }
    if (cart.length === 0) {
      showAlert("Добавьте хотя бы одно блюдо в корзину", "error");
      return;
    }

    const payload = {
      customer_name: document.getElementById("customerName").value.trim(),
      phone: document.getElementById("customerPhone").value.trim(),
      address: document.getElementById("customerAddress").value.trim(),
      items: cart.map((i) => ({ dish_id: i.dish_id, quantity: i.quantity })),
    };

    try {
      const res = await fetch(`${API_URL}/api/orders`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${getToken()}`,
        },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Ошибка оформления заказа");

      cart = [];
      saveCart();
      form.reset();
      showAlert(`Заказ №${data.id} успешно оформлен!`);
    } catch (err) {
      showAlert(err.message, "error");
    }
  });
}

// --- Авторизация и история заказов ---
function initAuthAndOrders() {
  const loginForm = document.getElementById("loginForm");
  const registerForm = document.getElementById("registerForm");
  const logoutBtn = document.getElementById("logoutBtn");
  const authSection = document.getElementById("authSection");

  if (getUser() && authSection && logoutBtn) {
    authSection.style.display = "none";
    logoutBtn.style.display = "inline-block";
    logoutBtn.onclick = () => {
      localStorage.removeItem("food_token");
      localStorage.removeItem("food_user");
      window.location.reload();
    };
  }

  if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        const res = await fetch(`${API_URL}/api/auth/login`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            username: document.getElementById("loginUsername").value,
            password: document.getElementById("loginPassword").value,
          }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error);
        localStorage.setItem("food_token", data.token);
        localStorage.setItem("food_user", JSON.stringify(data.user));
        window.location.reload();
      } catch (err) {
        showAlert(err.message, "error");
      }
    });
  }

  if (registerForm) {
    registerForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        const res = await fetch(`${API_URL}/api/auth/register`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            username: document.getElementById("regUsername").value,
            email: document.getElementById("regEmail").value,
            password: document.getElementById("regPassword").value,
          }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error);
        localStorage.setItem("food_token", data.token);
        localStorage.setItem("food_user", JSON.stringify(data.user));
        window.location.reload();
      } catch (err) {
        showAlert(err.message, "error");
      }
    });
  }

  if (document.getElementById("ordersList") && getToken()) {
    loadUserOrders();
  }
}

async function loadUserOrders() {
  const list = document.getElementById("ordersList");
  try {
    const res = await fetch(`${API_URL}/api/orders`, {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    const orders = await res.json();
    if (!res.ok) throw new Error(orders.error);

    if (orders.length === 0) {
      list.innerHTML = "<p>У вас пока нет оформленных заказов.</p>";
      return;
    }

    list.innerHTML = orders
      .map(
        (o) => `
        <div class="panel">
          <div style="display:flex; justify-content:space-between; margin-bottom:0.5rem;">
            <strong>Заказ №${o.id}</strong>
            <span class="badge">${o.status}</span>
          </div>
          <p><small>${o.created_at} • Адрес: ${o.address}</small></p>
          <ul style="margin: 0.75rem 0 0.75rem 1.25rem;">
            ${o.items.map((i) => `<li>${i.dish_name} × ${i.quantity} (${i.price_at_order} ₽)</li>`).join("")}
          </ul>
          <p><strong>Итого: ${o.total_price} ₽</strong></p>
          <div style="margin-top:0.75rem; display:flex; gap:0.5rem;">
            <button class="btn btn-sm btn-outline" onclick="editOrderAddress(${o.id}, '${o.address}')">Изменить адрес</button>
            <button class="btn btn-sm btn-danger" onclick="deleteOrder(${o.id})">Отменить/Удалить</button>
          </div>
        </div>
      `
      )
      .join("");
  } catch (err) {
    showAlert(err.message, "error");
  }
}

async function editOrderAddress(orderId, currentAddress) {
  const newAddress = prompt("Введите новый адрес доставки:", currentAddress);
  if (!newAddress || newAddress.trim().length < 5) return;

  const res = await fetch(`${API_URL}/api/orders/${orderId}`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${getToken()}`,
    },
    body: JSON.stringify({ address: newAddress.trim() }),
  });
  if (res.ok) {
    showAlert("Адрес заказа обновлён");
    loadUserOrders();
  }
}

async function deleteOrder(orderId) {
  if (!confirm("Удалить этот заказ?")) return;
  const res = await fetch(`${API_URL}/api/orders/${orderId}`, {
    method: "DELETE",
    headers: { Authorization: `Bearer ${getToken()}` },
  });
  if (res.ok) {
    showAlert("Заказ удалён");
    loadUserOrders();
  }
}

// --- Админ-панель ---
async function initAdminPanel() {
  const addForm = document.getElementById("addDishForm");
  if (!addForm) return;

  const user = getUser();
  if (!user || user.role !== "admin") {
    showAlert("Доступ запрещён! Войдите под учётной записью администратора (admin / admin123).", "error");
    return;
  }

  await loadCategories("adminCategorySelect");
  loadAdminDishes();
  loadAdminOrders();

  addForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const formData = new FormData(addForm);
    try {
      const res = await fetch(`${API_URL}/api/dishes`, {
        method: "POST",
        headers: { Authorization: `Bearer ${getToken()}` },
        body: formData,
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error);
      addForm.reset();
      showAlert("Блюдо успешно добавлено!");
      loadAdminDishes();
    } catch (err) {
      showAlert(err.message, "error");
    }
  });
}

async function loadAdminDishes() {
  const tbody = document.getElementById("adminDishesTable");
  if (!tbody) return;
  const res = await fetch(`${API_URL}/api/dishes`);
  const dishes = await res.json();
  tbody.innerHTML = dishes
    .map(
      (d) => `
      <tr>
        <td>${d.id}</td>
        <td>${d.name}</td>
        <td>${d.category_name}</td>
        <td>${d.price} ₽</td>
        <td>
          <button class="btn btn-sm btn-outline" onclick="adminEditPrice(${d.id}, ${d.price})">Цена</button>
          <button class="btn btn-sm btn-danger" onclick="adminDeleteDish(${d.id})">Удалить</button>
        </td>
      </tr>
    `
    )
    .join("");
}

async function adminEditPrice(id, oldPrice) {
  const val = prompt("Новая цена блюда (₽):", oldPrice);
  if (!val || isNaN(val) || Number(val) <= 0) return;
  const res = await fetch(`${API_URL}/api/dishes/${id}`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${getToken()}`,
    },
    body: JSON.stringify({ price: Number(val) }),
  });
  if (res.ok) {
    showAlert("Цена обновлена");
    loadAdminDishes();
  }
}

async function adminDeleteDish(id) {
  if (!confirm("Удалить блюдо из меню?")) return;
  const res = await fetch(`${API_URL}/api/dishes/${id}`, {
    method: "DELETE",
    headers: { Authorization: `Bearer ${getToken()}` },
  });
  if (res.ok) {
    showAlert("Блюдо удалено");
    loadAdminDishes();
  }
}

async function loadAdminOrders() {
  const tbody = document.getElementById("adminOrdersTable");
  if (!tbody) return;
  const res = await fetch(`${API_URL}/api/orders`, {
    headers: { Authorization: `Bearer ${getToken()}` },
  });
  const orders = await res.json();
  const statuses = ["Принят", "Готовится", "В пути", "Доставлен", "Отменён"];

  tbody.innerHTML = orders
    .map(
      (o) => `
      <tr>
        <td>#${o.id}</td>
        <td>${o.customer_name}</td>
        <td>${o.phone}<br/><small>${o.address}</small></td>
        <td>${o.total_price} ₽</td>
        <td>
          <select onchange="adminChangeOrderStatus(${o.id}, this.value)">
            ${statuses
              .map((s) => `<option value="${s}" ${o.status === s ? "selected" : ""}>${s}</option>`)
              .join("")}
          </select>
        </td>
      </tr>
    `
    )
    .join("");
}

async function adminChangeOrderStatus(orderId, status) {
  const res = await fetch(`${API_URL}/api/orders/${orderId}`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${getToken()}`,
    },
    body: JSON.stringify({ status }),
  });
  if (res.ok) showAlert(`Статус заказа #${orderId} изменён на «${status}»`);
}

// --- Инициализация при загрузке страницы ---
document.addEventListener("DOMContentLoaded", () => {
  updateNavbar();
  renderCart();

  if (document.getElementById("featuredDishes")) {
    loadDishes("featuredDishes", 4);
  }
  if (document.getElementById("menuGrid")) {
    loadCategories("categoryFilter");
    loadDishes("menuGrid");
    document.getElementById("searchInput").addEventListener("input", () => loadDishes("menuGrid"));
    document.getElementById("categoryFilter").addEventListener("change", () => loadDishes("menuGrid"));
    initOrderForm();
  }
  initAuthAndOrders();
  initAdminPanel();
});