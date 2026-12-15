// ==========================================
// 1. STORE CONFIGURATION & PRODUCT CATALOG
// ==========================================
// Replace with your WhatsApp number (country code + number, no '+' or spaces)
const WHATSAPP_NUMBER = "996700000000";

// Delivery settings (Free shipping over $50, otherwise $5 flat fee)
const FREE_SHIPPING_THRESHOLD = 50;
const SHIPPING_FEE = 5.00;

// Edit your products below
const products = [
  {
    id: 1,
    name: "Classic Cotton T-Shirt",
    category: "clothing",
    price: 18.00,
    image: "https://placehold.co",
    description: "100% breathable organic cotton t-shirt with a comfortable relaxed fit. Available in multiple sizes."
  },
  {
    id: 2,
    name: "Wireless Noise-Canceling Headphones",
    category: "electronics",
    price: 65.00,
    image: "https://placehold.co",
    description: "Over-ear Bluetooth headphones with 30-hour battery life, deep bass, and built-in microphone."
  },
  {
    id: 3,
    name: "Everyday Minimalist Backpack",
    category: "accessories",
    price: 45.00,
    image: "https://placehold.co",
    description: "Water-resistant daily backpack with a padded 15-inch laptop sleeve and hidden anti-theft pocket."
  },
  {
    id: 4,
    name: "Smart Fitness Watch",
    category: "electronics",
    price: 55.00,
    image: "https://placehold.co",
    description: "Tracks heart rate, steps, and sleep with a crisp OLED display and 7-day battery life."
  },
  {
    id: 5,
    name: "Lightweight Zip Hoodie",
    category: "clothing",
    price: 34.00,
    image: "https://placehold.co",
    description: "Soft fleece-lined zip-up hoodie ideal for cool evenings and outdoor walks."
  },
  {
    id: 6,
    name: "Polarized Sunglasses",
    category: "accessories",
    price: 22.00,
    image: "https://placehold.co",
    description: "UV400 polarized lenses with a lightweight matte frame and protective carrying case."
  }
];

// ==========================================
// 2. STATE & DOM ELEMENTS
// ==========================================
let cart = JSON.parse(localStorage.getItem("myshop_cart")) || [];
let currentCategory = "all";
let searchQuery = "";
let sortOrder = "default";

const productListEl = document.getElementById("product-list");
const noResultsEl = document.getElementById("no-results");
const searchInput = document.getElementById("search-input");
const sortSelect = document.getElementById("sort-select");
const filterButtons = document.querySelectorAll(".filter-btn");

const cartDrawer = document.getElementById("cart-drawer");
const cartOverlay = document.getElementById("cart-overlay");
const cartItemsEl = document.getElementById("cart-items");
const cartCountEl = document.getElementById("cart-count");
const cartSubtotalEl = document.getElementById("cart-subtotal");
const cartShippingEl = document.getElementById("cart-shipping");
const cartTotalEl = document.getElementById("cart-total");

const productModal = document.getElementById("product-modal");
const modalBody = document.getElementById("modal-body");

// ==========================================
// 3. RENDER, FILTER & SORT PRODUCTS
// ==========================================
function renderProducts() {
  // Filter by category and search keyword
  let filtered = products.filter((product) => {
    const matchesCategory = currentCategory === "all" || product.category === currentCategory;
    const matchesSearch =
      product.name.toLowerCase().includes(searchQuery) ||
      product.description.toLowerCase().includes(searchQuery);
    return matchesCategory && matchesSearch;
  });

  // Sort products
  if (sortOrder === "price-asc") {
    filtered.sort((a, b) => a.price - b.price);
  } else if (sortOrder === "price-desc") {
    filtered.sort((a, b) => b.price - a.price);
  }

  // Toggle "No results" message
  if (filtered.length === 0) {
    productListEl.innerHTML = "";
    noResultsEl.classList.remove("hidden");
    return;
  } else {
    noResultsEl.classList.add("hidden");
  }

  // Build product cards
  productListEl.innerHTML = filtered
    .map(
      (product) => `
      <div class="card">
        <div>
          <img src="${product.image}" alt="${product.name}" onclick="openModal(${product.id})" />
          <div class="card-category">${product.category}</div>
          <h3 onclick="openModal(${product.id})">${product.name}</h3>
        </div>
        <div>
          <div class="card-price">$${product.price.toFixed(2)}</div>
          <div class="card-actions">
            <button class="btn-add" onclick="addToCart(${product.id})">Add to Cart</button>
            <button class="btn-view" onclick="openModal(${product.id})" title="Quick View">View</button>
          </div>
        </div>
      </div>
    `
    )
    .join("");
}

// Search Input Event
searchInput.addEventListener("input", (e) => {
  searchQuery = e.target.value.trim().toLowerCase();
  renderProducts();
});

// Category Filter Buttons Event
filterButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    filterButtons.forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    currentCategory = btn.dataset.category;
    renderProducts();
  });
});

// Sort Dropdown Event
sortSelect.addEventListener("change", (e) => {
  sortOrder = e.target.value;
  renderProducts();
});

// ==========================================
// 4. PRODUCT QUICK-VIEW MODAL
// ==========================================
function openModal(id) {
  const product = products.find((p) => p.id === id);
  if (!product) return;

  modalBody.innerHTML = `
    <div class="modal-grid">
      <img src="${product.image}" alt="${product.name}" />
      <div>
        <div class="card-category">${product.category}</div>
        <h2 style="margin-bottom: 0.5rem;">${product.name}</h2>
        <div class="card-price">$${product.price.toFixed(2)}</div>
        <p style="color: #4b5563; margin-bottom: 1.25rem; font-size: 0.95rem;">
          ${product.description}
        </p>
        <button class="btn-add" style="width: 100%;" onclick="addToCart(${product.id}); closeModal();">
          Add to Cart
        </button>
      </div>
    </div>
  `;
  productModal.classList.remove("hidden");
}

function closeModal() {
  productModal.classList.add("hidden");
}

document.getElementById("close-modal").addEventListener("click", closeModal);
productModal.addEventListener("click", (e) => {
  if (e.target === productModal) closeModal();
});

// ==========================================
// 5. SHOPPING CART LOGIC
// ==========================================
function addToCart(id) {
  const existingItem = cart.find((item) => item.id === id);
  if (existingItem) {
    existingItem.qty += 1;
  } else {
    const product = products.find((p) => p.id === id);
    if (product) {
      cart.push({ ...product, qty: 1 });
    }
  }
  updateCart();
  openCart();
}

function changeQuantity(id, delta) {
  const item = cart.find((item) => item.id === id);
  if (!item) return;

  item.qty += delta;
  if (item.qty <= 0) {
    removeFromCart(id);
  } else {
    updateCart();
  }
}

function removeFromCart(id) {
  cart = cart.filter((item) => item.id !== id);
  updateCart();
}

function updateCart() {
  localStorage.setItem("myshop_cart", JSON.stringify(cart));

  const totalItems = cart.reduce((sum, item) => sum + item.qty, 0);
  const subtotal = cart.reduce((sum, item) => sum + item.price * item.qty, 0);

  // Calculate delivery fee
  let shipping = 0;
  if (subtotal > 0 && subtotal < FREE_SHIPPING_THRESHOLD) {
    shipping = SHIPPING_FEE;
  }

  const total = subtotal + shipping;

  // Update UI counters and totals
  cartCountEl.textContent = totalItems;
  cartSubtotalEl.textContent = subtotal.toFixed(2);
  cartShippingEl.textContent = subtotal >= FREE_SHIPPING_THRESHOLD && subtotal > 0 ? "FREE" : `$${shipping.toFixed(2)}`;
  cartTotalEl.textContent = total.toFixed(2);

  // Render cart items
  if (cart.length === 0) {
    cartItemsEl.innerHTML = `<li style="justify-content: center; color: #6b7280; padding: 2rem 0;">Your cart is currently empty.</li>`;
    return;
  }

  cartItemsEl.innerHTML = cart
    .map(
      (item) => `
      <li>
        <div class="item-info">
          <strong>${item.name}</strong>
          <span>$${item.price.toFixed(2)} each</span>
        </div>
        <div class="qty-controls">
          <button class="qty-btn" onclick="changeQuantity(${item.id}, -1)">-</button>
          <span>${item.qty}</span>
          <button class="qty-btn" onclick="changeQuantity(${item.id}, 1)">+</button>
          <button class="remove-btn" onclick="removeFromCart(${item.id})" title="Remove">✕</button>
        </div>
      </li>
    `
    )
    .join("");
}

// Open & Close Cart Drawer
function openCart() {
  cartDrawer.classList.remove("hidden");
  cartOverlay.classList.remove("hidden");
}

function closeCart() {
  cartDrawer.classList.add("hidden");
  cartOverlay.classList.add("hidden");
}

document.getElementById("cart-btn").addEventListener("click", openCart);
document.getElementById("close-cart").addEventListener("click", closeCart);
cartOverlay.addEventListener("click", closeCart);

// Clear Cart Button
document.getElementById("clear-cart-btn").addEventListener("click", () => {
  if (cart.length === 0) return;
  if (confirm("Are you sure you want to empty your cart?")) {
    cart = [];
    updateCart();
  }
});

// ==========================================
// 6. WHATSAPP CHECKOUT WITH CUSTOMER DETAILS
// ==========================================
document.getElementById("checkout-btn").addEventListener("click", () => {
  if (cart.length === 0) {
    alert("Your cart is empty! Please add items before ordering.");
    return;
  }

  const name = document.getElementById("customer-name").value.trim();

