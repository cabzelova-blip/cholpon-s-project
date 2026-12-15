const CONFIG = {
  whatsappNumber: "996700000000",
  freeShippingThresholdUSD: 50,
  shippingFeeUSD: 5,
  exchangeRateKGS: 87,
  promoCodes: {
    CHOLPON10: 0.10,
    WELCOME15: 0.15
  }
};

const products = [
  {
    id: 1,
    name: "Organic Cotton Crewneck Tee",
    category: "clothing",
    price: 18.00,
    oldPrice: 24.00,
    rating: 4.8,
    badge: "Sale",
    image: "https://placehold.co",
    description: "Ultra-soft 100% organic cotton t-shirt with reinforced collar stitching. Breathable and tailored for everyday wear."
  },
  {
    id: 2,
    name: "Studio ANC Wireless Headphones",
    category: "electronics",
    price: 65.00,
    oldPrice: null,
    rating: 4.9,
    badge: "Bestseller",
    image: "https://placehold.co",
    description: "Active noise-canceling over-ear headphones with 35-hour battery life, USB-C fast charging, and crystal-clear call mic."
  },
  {
    id: 3,
    name: "Waterproof Urban Backpack",
    category: "accessories",
    price: 45.00,
    oldPrice: 55.00,
    rating: 4.7,
    badge: "Sale",
    image: "https://placehold.co",
    description: "Weather-sealed 22L commuter backpack with padded 16-inch laptop compartment and luggage pass-through strap."
  },
  {
    id: 4,
    name: "Pulse Pro Fitness Smartwatch",
    category: "electronics",
    price: 55.00,
    oldPrice: null,
    rating: 4.8,
    badge: "New",
    image: "https://placehold.co",
    description: "AMOLED display smartwatch featuring 24/7 heart-rate monitoring, GPS workout tracking, and 10-day battery life."
  },
  {
    id: 5,
    name: "Heavyweight Fleece Zip Hoodie",
    category: "clothing",
    price: 36.00,
    oldPrice: null,
    rating: 4.9,
    badge: "Bestseller",
    image: "https://placehold.co",
    description: "420gsm brushed fleece zip hoodie built for crisp Issyk-Kul evenings. Features metal zippers and deep pockets."
  },
  {
    id: 6,
    name: "Polarized Aviator Sunglasses",
    category: "accessories",
    price: 22.00,
    oldPrice: 30.00,
    rating: 4.6,
    badge: "Sale",
    image: "https://placehold.co",
    description: "Lightweight titanium alloy frame with UV400 polarized anti-glare lenses and hard protective travel case."
  }
];

const state = {
  cart: JSON.parse(localStorage.getItem("cholpon_cart")) || [],
  wishlist: JSON.parse(localStorage.getItem("cholpon_wishlist")) || [],
  orders: JSON.parse(localStorage.getItem("cholpon_orders")) || [],
  currency: localStorage.getItem("cholpon_currency") || "USD",
  theme: localStorage.getItem("cholpon_theme") || "light",
  category: "all",
  search: "",
  sort: "featured",
  discountRate: 0,
  appliedCode: ""
};

function formatMoney(amountUSD) {
  if (state.currency === "KGS") {
    const kgs = Math.round(amountUSD * CONFIG.exchangeRateKGS);
    return `${kgs.toLocaleString()} сом`;
  }
  return `$${amountUSD.toFixed(2)}`;
}

function showToast(message) {
  const container = document.getElementById("toast-container");
  const toast = document.createElement("div");
  toast.className = "toast";
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 3000);
}

function saveState() {
  localStorage.setItem("cholpon_cart", JSON.stringify(state.cart));
  localStorage.setItem("cholpon_wishlist", JSON.stringify(state.wishlist));
  localStorage.setItem("cholpon_orders", JSON.stringify(state.orders));
  localStorage.setItem("cholpon_currency", state.currency);
  localStorage.setItem("cholpon_theme", state.theme);
}

function renderProducts() {
  const gridEl = document.getElementById("product-list");
  const emptyEl = document.getElementById("no-results");
  const countEl = document.getElementById("results-count");
  const resetBtn = document.getElementById("reset-filters-btn");

  let filtered = products.filter((item) => {
    const matchesSearch =
      item.name.toLowerCase().includes(state.search) ||
      item.description.toLowerCase().includes(state.search);

    if (state.category === "wishlist") {
      return matchesSearch && state.wishlist.includes(item.id);
    }
    const matchesCategory = state.category === "all" || item.category === state.category;
    return matchesSearch && matchesCategory;
  });

  if (state.sort === "price-asc") {
    filtered.sort((a, b) => a.price - b.price);
  } else if (state.sort === "price-desc") {
    filtered.sort((a, b) => b.price - a.price);
  } else if (state.sort === "rating") {
    filtered.sort((a, b) => b.rating - a.rating);
  }

  countEl.textContent = `Showing ${filtered.length} of ${products.length} products`;
  const hasFilters = state.category !== "all" || state.search !== "" || state.sort !== "featured";
  resetBtn.classList.toggle("hidden", !hasFilters);

  if (filtered.length === 0) {
    gridEl.innerHTML = "";
    emptyEl.classList.remove("hidden");
    return;
  }
  emptyEl.classList.add("hidden");

  gridEl.innerHTML = filtered
    .map((p) => {
      const isLiked = state.wishlist.includes(p.id);
      const badgeClass = p.badge ? p.badge.toLowerCase() : "";
      return `
        <article class="card">
          ${p.badge ? `<span class="badge ${badgeClass}">${p.badge}</span>` : ""}
          <button class="wish-icon-btn" onclick="toggleWishlist(${p.id})" title="Save to Wishlist">
            ${isLiked ? "❤️" : "🤍"}
          </button>
          <div>
            <img src="${p.image}" alt="${p.name}" onclick="openProductModal(${p.id})" />
            <div class="card-meta">
              <span class="card-category">${p.category}</span>
              <span class="card-rating">★ ${p.rating}</span>
            </div>
            <h3 onclick="openProductModal(${p.id})">${p.name}</h3>
          </div>
          <div>
            <div class="price-row">
              <span class="card-price">${formatMoney(p.price)}</span>
              ${p.oldPrice ? `<span class="old-price">${formatMoney(p.oldPrice)}</span>` : ""}
            </div>
            <div class="card-actions">
              <button class="btn-add" onclick="addToCart(${p.id})">Add to Cart</button>
              <button class="btn-view" onclick="openProductModal(${p.id})">Details</button>
            </div>
          </div>
        </article>
      `;
    })
    .join("");
}

function toggleWishlist(id) {
  const index = state.wishlist.indexOf(id);
  const product = products.find((p) => p.id === id);

  if (index > -1) {
    state.wishlist.splice(index, 1);
    showToast(`Removed "${product.name}" from wishlist`);
  } else {
    state.wishlist.push(id);
    showToast(`Saved "${product.name}" to wishlist ❤️`);
  }

  saveState();
  updateWishlistBadge();
  renderProducts();
}

function updateWishlistBadge() {
  document.getElementById("wishlist-count").textContent = state.wishlist.length;
}

function openProductModal(id) {
  const p = products.find((item) => item.id === id);
  if (!p) return;

  const modal = document.getElementById("product-modal");
  const body = document.getElementById("modal-body");

  body.innerHTML = `
    <div class="modal-grid">
      <img src="${p.image}" alt="${p.name}" />
      <div>
        <div class="card-meta">
          <span class="card-category">${p.category}</span>
          <span class="card-rating">★ ${p.rating} (Verified)</span>
        </div>
        <h2 style="margin: 0.4rem 0;">${p.name}</h2>
        <div class="price-row">
          <span class="card-price">${formatMoney(p.price)}</span>
          ${p.oldPrice ? `<span class="old-price">${formatMoney(p.oldPrice)}</span>` : ""}
        </div>
        <p style="color: var(--text-secondary); margin-bottom: 1.25rem; font-size: 0.95rem;">
          ${p.description}
        </p>
        <div style="display: flex; gap: 0.5rem;">
          <button class="btn-add" onclick="addToCart(${p.id}); closeModals();">Add to Cart</button>
          <button class="btn-view" onclick="toggleWishlist(${p.id}); openProductModal(${p.id});">
            ${state.wishlist.includes(p.id) ? "❤️ Saved" : "🤍 Save"}
          </button>
        </div>
      </div>
    </div>
  `;
  modal.classList.remove("hidden");
}

function closeModals() {
  document.getElementById("product-modal").classList.add("hidden");
  document.getElementById("orders-modal").classList.add("hidden");
}

function addToCart(id) {
  const existing = state.cart.find((item) => item.id === id);
  const product = products.find((p) => p.id === id);

  if (existing) {
    existing.qty += 1;
  } else {
    state.cart.push({ ...product, qty: 1 });
  }

  saveState();
  updateCartUI();
  showToast(`Added "${product.name}" to cart 🛒`);
}

function changeQty(id, delta) {
  const item = state.cart.find((i) => i.id === id);
  if (!item) return;

  item.qty += delta;
  if (item.qty <= 0) {
    state.cart = state.cart.filter((i) => i.id !== id);
  }
  saveState();
  updateCartUI();
}

function removeFromCart(id) {
  state.cart = state.cart.filter((i) => i.id !== id);
  saveState();
  updateCartUI();
}

function updateCartUI() {
  const itemsEl = document.getElementById("cart-items");
  const countEl = document.getElementById("cart-count");
  const subtotalEl = document.getElementById("cart-subtotal");
  const discountRow = document.getElementById("discount-row");
  const discountEl = document.getElementById("cart-discount");
  const shippingEl = document.getElementById("cart-shipping");
  const totalEl = document.getElementById("cart-total");
  const shippingMsg = document.getElementById("free-shipping-msg");
  const shippingBar = document.getElementById("shipping-bar");

  const totalQty = state.cart.reduce((sum, item) => sum + item.qty, 0);
  const subtotal = state.cart.reduce((sum, item) => sum + item.price * item.qty, 0);
  const discountAmount = subtotal * state.discountRate;
