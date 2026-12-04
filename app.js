const API_BASE_URL = "https://rztsdst9r2.execute-api.us-east-1.amazonaws.com";
const CART_KEY = "hvrSessionId";
let sessionId = localStorage.getItem(CART_KEY);
if (!sessionId) {
  sessionId = "HVR-" + Date.now() + "-" + Math.random().toString(36).slice(2, 10);
  localStorage.setItem(CART_KEY, sessionId);
}
let products = [];
let cartItemsCache = [];
let currentCategory = "All";

const money = value => "₹" + Number(value || 0).toLocaleString("en-IN");
const productIcons = {Laptop:"💻", Headphones:"🎧", "Smart Watch":"⌚", Keyboard:"⌨️"};

async function apiRequest(path, method = "GET", data = null) {
  const options = {method, headers: {"Content-Type":"application/json"}};
  if (data !== null) options.body = JSON.stringify(data);
  const response = await fetch(API_BASE_URL + path, options);
  let result;
  try { result = await response.json(); }
  catch { throw new Error("Invalid response from the API."); }
  if (!response.ok) throw new Error(result.message || result.error || "Request failed.");
  return result;
}
function toast(message) {
  const el = document.getElementById("toast");
  if (!el) return;
  el.textContent = message; el.classList.add("show");
  clearTimeout(window.hvrToastTimer);
  window.hvrToastTimer = setTimeout(() => el.classList.remove("show"), 2600);
}
function getItems(result) {
  if (Array.isArray(result.items)) return result.items;
  if (result.items && typeof result.items === "object") return Object.values(result.items);
  if (Array.isArray(result.cartItems)) return result.cartItems;
  return [];
}
function productCard(product) {
  const id = String(product.productId || "");
  const name = product.name || product.productName || "Product";
  const price = Number(product.price || product.unitPrice || 0);
  const stock = Number(product.stock || 0);
  const icon = productIcons[name] || "🛍️";
  return `<article class="product">
    <div class="product-art" aria-hidden="true">${icon}</div>
    <h3>${escapeHtml(name)}</h3>
    <p class="product-desc">${escapeHtml(product.description || product.category || "Quality product from HVR Store.")}</p>
    <div class="product-price">${money(price)}</div>
    <p class="stock">${stock > 0 ? `${stock} available` : "Out of stock"}</p>
    <button class="button button-primary" data-add="${escapeHtml(id)}" ${stock <= 0 ? "disabled" : ""}>Add to cart</button>
  </article>`;
}
function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, ch => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch]));
}
async function displayProducts() {
  const list = document.getElementById("product-list");
  const status = document.getElementById("product-status");
  if (!list) return;
  try {
    if (status) status.textContent = "Loading products...";
    const result = await apiRequest("/products");
    products = Array.isArray(result) ? result : (result.products || result.items || []);
    renderProducts();
  } catch (error) {
    console.error("Products:", error);
    list.innerHTML = `<p class="status-message">Unable to load products: ${escapeHtml(error.message)}</p>`;
    if (status) status.textContent = "Please try again";
  }
}
function renderProducts() {
  const list = document.getElementById("product-list");
  const status = document.getElementById("product-status");
  if (!list) return;
  const query = (document.getElementById("search-input")?.value || "").trim().toLowerCase();
  const filtered = products.filter(p => {
    const name = (p.name || p.productName || "").toLowerCase();
    const category = (p.category || "").toLowerCase();
    const desc = (p.description || "").toLowerCase();
    const categoryMatch = currentCategory === "All" || currentCategory === "More" ||
      category.includes(currentCategory.toLowerCase());
    return categoryMatch && (!query || `${name} ${category} ${desc}`.includes(query));
  });
  list.innerHTML = filtered.length ? filtered.map(productCard).join("") :
    `<p class="status-message">No matching products found.</p>`;
  if (status) status.textContent = `${filtered.length} product${filtered.length === 1 ? "" : "s"}`;
}
async function addToCart(productId) {
  try {
    const result = await apiRequest("/cart/add", "POST", {sessionId, productId, quantity:1});
    toast(result.message || "Added to your cart");
    await loadCart();
  } catch (error) { toast(error.message); }
}
async function removeFromCart(productId) {
  try {
    const result = await apiRequest("/cart/remove", "POST", {sessionId, productId});
    toast(result.message || "Item removed");
    await loadCart();
  } catch (error) { toast(error.message); }
}
async function loadCart() {
  const container = document.getElementById("cart-items");
  if (!container) return;
  try {
    const result = await apiRequest("/cart/get", "POST", {sessionId});
    cartItemsCache = getItems(result);
    const count = cartItemsCache.reduce((sum, item) => sum + Number(item.quantity || 0), 0);
    document.getElementById("cart-count").textContent = count;
    const total = Number(result.totalAmount ?? result.total ?? cartItemsCache.reduce((sum, item) =>
      sum + Number(item.price || item.unitPrice || 0) * Number(item.quantity || 0), 0));
    document.getElementById("cart-subtotal").textContent = money(total);
    document.getElementById("cart-total").textContent = money(total);
    document.getElementById("place-order-btn").disabled = cartItemsCache.length === 0;
    if (!cartItemsCache.length) {
      container.innerHTML = `<div class="empty-cart"><div style="font-size:38px">🛒</div><p>Your cart is empty.</p><a class="button button-primary" href="#products">Start shopping</a></div>`;
      return;
    }
    container.innerHTML = cartItemsCache.map(item => {
      const name = item.name || item.productName || item.productId;
      const price = Number(item.price || item.unitPrice || 0);
      return `<div class="cart-row">
        <div><strong>${escapeHtml(name)}</strong><small>${money(price)} × ${Number(item.quantity || 0)}</small></div>
        <button class="remove-btn" data-remove="${escapeHtml(item.productId)}">Remove</button>
      </div>`;
    }).join("");
  } catch (error) {
    console.error("Cart:", error);
    container.innerHTML = `<p class="status-message">Unable to load cart: ${escapeHtml(error.message)}</p>`;
  }
}
async function placeOrder() {
  const customerId = localStorage.getItem("hvrCustomerId");
  const message = document.getElementById("order-message");
  const button = document.getElementById("place-order-btn");
  if (!customerId) {
    toast("Please login before placing your order.");
    window.location.href = "login.html?next=index.html%23cart";
    return;
  }
  button.disabled = true;
  message.textContent = "Placing your order...";
  try {
    const result = await apiRequest("/orders/place", "POST", {sessionId, customerId});
    message.style.color = "var(--green)";
    message.textContent = `Order placed successfully. Order ID: ${result.orderId || "Created"}`;
    toast("Your order has been placed!");
    await loadCart();
    await displayProducts();
  } catch (error) {
    message.style.color = "#c03939";
    message.textContent = error.message;
    button.disabled = cartItemsCache.length === 0;
  }
}
function setupEvents() {
  document.getElementById("product-list")?.addEventListener("click", event => {
    const button = event.target.closest("[data-add]");
    if (button) addToCart(button.dataset.add);
  });
  document.getElementById("cart-items")?.addEventListener("click", event => {
    const button = event.target.closest("[data-remove]");
    if (button) removeFromCart(button.dataset.remove);
  });
  document.getElementById("place-order-btn")?.addEventListener("click", placeOrder);
  document.getElementById("search-form")?.addEventListener("submit", event => {
    event.preventDefault(); renderProducts();
    document.getElementById("products").scrollIntoView({behavior:"smooth"});
  });
  document.getElementById("search-input")?.addEventListener("input", renderProducts);
  document.querySelectorAll("[data-category]").forEach(link => link.addEventListener("click", () => {
    currentCategory = link.dataset.category; renderProducts();
  }));
  const customerId = localStorage.getItem("hvrCustomerId");
  const accountLink = document.getElementById("account-link");
  if (customerId && accountLink) {
    accountLink.textContent = "My Account";
    accountLink.href = "orders.html";
  }
}
document.addEventListener("DOMContentLoaded", async () => {
  setupEvents();
  await displayProducts();
  await loadCart();
});
