const products = [
  { id: 1, name: "Sculptural Ceramic Vase", category: "Lifestyle", price: 38, tag: "BESTSELLER", image: "https://images.unsplash.com/photo-1578500494198-246f612d3b3d?auto=format&fit=crop&w=800&q=85", description: "A quiet statement piece" },
  { id: 2, name: "Everyday Wireless Headphones", category: "Technology", price: 89, tag: "NEW", image: "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=800&q=85", description: "Sound, beautifully simple" },
  { id: 3, name: "Minimal Leather Tote", category: "Accessories", price: 64, tag: "CURATED", image: "https://images.unsplash.com/photo-1590874103328-eac38a683ce7?auto=format&fit=crop&w=800&q=85", description: "Your everyday companion" },
  { id: 4, name: "Soft Knit Throw", category: "Lifestyle", price: 52, tag: "FAVORITE", image: "https://images.unsplash.com/photo-1600210492486-724fe5c67fb0?auto=format&fit=crop&w=800&q=85", description: "Comfort for slow days" },
  { id: 5, name: "Classic Wrist Watch", category: "Accessories", price: 115, tag: "TIMELESS", image: "https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=800&q=85", description: "A detail that matters" },
  { id: 6, name: "Portable Desk Speaker", category: "Technology", price: 72, tag: "NEW", image: "https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?auto=format&fit=crop&w=800&q=85", description: "Bring your space to life" }
];

let cart = [];
let activeFilter = "All";

const productGrid = document.getElementById("product-grid");
const cartDrawer = document.getElementById("cart-drawer");
const overlay = document.getElementById("overlay");
const toast = document.getElementById("toast");

function renderProducts() {
  const visible = activeFilter === "All" ? products : products.filter(p => p.category === activeFilter);
  document.getElementById("product-count").textContent = `${visible.length} PRODUCTS`;
  productGrid.innerHTML = visible.map(product => `
    <article class="product-card">
      <div class="product-image">
        <img src="${product.image}" alt="${product.name}" loading="lazy">
        <span class="product-tag">${product.tag}</span>
        <button class="add-button" data-add="${product.id}">ADD TO BAG ＋</button>
      </div>
      <div class="product-info">
        <div><h3>${product.name}</h3><p>${product.description}</p></div>
        <span class="product-price">$${product.price.toFixed(2)}</span>
      </div>
    </article>`).join("");
}

function addToCart(id) {
  const item = cart.find(product => product.id === id);
  if (item) item.quantity += 1;
  else cart.push({ ...products.find(product => product.id === id), quantity: 1 });
  renderCart();
  showToast("Added to your bag");
}

function renderCart() {
  const count = cart.reduce((sum, item) => sum + item.quantity, 0);
  const subtotal = cart.reduce((sum, item) => sum + item.price * item.quantity, 0);
  document.getElementById("cart-count").textContent = count;
  document.getElementById("drawer-count").textContent = `(${count})`;
  document.getElementById("cart-subtotal").textContent = `$${subtotal.toFixed(2)}`;
  const container = document.getElementById("cart-items");
  if (!cart.length) {
    container.innerHTML = '<p class="empty-cart">Your bag is waiting for something lovely.</p>';
    return;
  }
  container.innerHTML = cart.map(item => `
    <div class="cart-item">
      <img src="${item.image}" alt="${item.name}">
      <div><h3>${item.name}</h3><p>$${item.price.toFixed(2)}</p>
        <div class="quantity">
          <button data-quantity="-1" data-id="${item.id}" aria-label="Decrease quantity">−</button>
          <span>${item.quantity}</span>
          <button data-quantity="1" data-id="${item.id}" aria-label="Increase quantity">+</button>
        </div>
      </div>
      <button class="remove" data-remove="${item.id}">Remove</button>
    </div>`).join("");
}

function openCart() {
  cartDrawer.classList.add("open");
  overlay.classList.add("open");
  cartDrawer.setAttribute("aria-hidden", "false");
}
function closeCart() {
  cartDrawer.classList.remove("open");
  overlay.classList.remove("open");
  cartDrawer.setAttribute("aria-hidden", "true");
}
let toastTimer;
function showToast(message) {
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("show"), 1800);
}

productGrid.addEventListener("click", event => {
  const button = event.target.closest("[data-add]");
  if (button) addToCart(Number(button.dataset.add));
});
document.getElementById("filters").addEventListener("click", event => {
  const button = event.target.closest("[data-filter]");
  if (!button) return;
  activeFilter = button.dataset.filter;
  document.querySelectorAll(".filter").forEach(item => item.classList.toggle("active", item.dataset.filter === activeFilter));
  renderProducts();
});
document.querySelectorAll(".category-strip a").forEach(link => {
  link.addEventListener("click", () => {
    activeFilter = link.dataset.category;
    document.querySelectorAll(".filter").forEach(item => item.classList.toggle("active", item.dataset.filter === activeFilter));
    renderProducts();
  });
});
document.getElementById("cart-open").addEventListener("click", openCart);
document.getElementById("cart-close").addEventListener("click", closeCart);
overlay.addEventListener("click", closeCart);
document.getElementById("cart-items").addEventListener("click", event => {
  const quantityButton = event.target.closest("[data-quantity]");
  const removeButton = event.target.closest("[data-remove]");
  if (quantityButton) {
    const item = cart.find(product => product.id === Number(quantityButton.dataset.id));
    item.quantity += Number(quantityButton.dataset.quantity);
    if (item.quantity <= 0) cart = cart.filter(product => product.id !== item.id);
    renderCart();
  }
  if (removeButton) {
    cart = cart.filter(product => product.id !== Number(removeButton.dataset.remove));
    renderCart();
  }
});
document.getElementById("checkout-button").addEventListener("click", () => {
  showToast(cart.length ? "Demo checkout — no payment is processed." : "Your bag is empty.");
});
document.getElementById("newsletter-form").addEventListener("submit", event => {
  event.preventDefault();
  document.getElementById("newsletter-message").textContent = "Thank you for subscribing! (Demo form)";
  event.target.reset();
});

renderProducts();
renderCart();
window.getCartSnapshot = () => cart.map(item => ({ product_id: item.id, quantity: item.quantity }));
