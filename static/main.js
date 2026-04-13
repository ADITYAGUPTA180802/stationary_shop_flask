document.addEventListener("DOMContentLoaded", () => {
    const productGrid = document.getElementById("productGrid");
    const liveSearch = document.getElementById("liveSearch");
    const categoryFilter = document.getElementById("categoryFilter");
    const sortProducts = document.getElementById("sortProducts");

    const miniCart = document.getElementById("miniCart");
    const cartOverlay = document.getElementById("cartOverlay");
    const closeMiniCart = document.getElementById("closeMiniCart");

    const cartPageItems = document.getElementById("cartPageItems");
    const cartCount = document.getElementById("cartCount");
    const miniCartItems = document.getElementById("miniCartItems");
    const miniCartSubtotal = document.getElementById("miniCartSubtotal");
    const cartSubtotal = document.getElementById("cartSubtotal");
    const cartShipping = document.getElementById("cartShipping");
    const cartGrandTotal = document.getElementById("cartGrandTotal");
    const toastBox = document.getElementById("toastBox");

    function showToast(message) {
        const toast = document.createElement("div");
        toast.className = "toast";
        toast.textContent = message;
        toastBox.appendChild(toast);

        setTimeout(() => toast.classList.add("show"), 50);
        setTimeout(() => {
            toast.classList.remove("show");
            setTimeout(() => toast.remove(), 300);
        }, 2200);
    }

    async function fetchJSON(url, options = {}) {
        const response = await fetch(url, {
            headers: { "Content-Type": "application/json" },
            ...options
        });
        return response.json();
    }

    function openMiniCart() {
        miniCart?.classList.add("open");
        cartOverlay?.classList.add("show");
    }

    function closeCartDrawer() {
        miniCart?.classList.remove("open");
        cartOverlay?.classList.remove("show");
    }

    closeMiniCart?.addEventListener("click", closeCartDrawer);
    cartOverlay?.addEventListener("click", closeCartDrawer);

    function updateCartUI(data) {
        if (cartCount) cartCount.textContent = data.count || 0;
        if (miniCartSubtotal) miniCartSubtotal.textContent = data.subtotal || 0;
        if (cartSubtotal) cartSubtotal.textContent = data.subtotal || 0;
        if (cartShipping) cartShipping.textContent = data.shipping || 0;
        if (cartGrandTotal) cartGrandTotal.textContent = data.grand_total || 0;

        if (miniCartItems) {
            if (!data.items.length) {
                miniCartItems.innerHTML = `<p class="empty-text">Your cart is empty.</p>`;
            } else {
                miniCartItems.innerHTML = data.items.map(item => `
                    <div class="mini-cart-item">
                        <img src="${item.image}" alt="${item.name}">
                        <div>
                            <h4>${item.name}</h4>
                            <p>₹${item.price} × ${item.quantity}</p>
                        </div>
                    </div>
                `).join("");
            }
        }

        if (cartPageItems) {
            if (!data.items.length) {
                cartPageItems.innerHTML = `<div class="empty-cart-card">Your cart is empty.</div>`;
            } else {
                cartPageItems.innerHTML = data.items.map(item => `
                    <div class="cart-row">
                        <img src="${item.image}" alt="${item.name}">
                        <div class="cart-row-info">
                            <h3>${item.name}</h3>
                            <p>₹${item.price}</p>
                            <div class="qty-box">
                                <button class="qty-btn" data-action="decrease" data-id="${item.id}">-</button>
                                <span>${item.quantity}</span>
                                <button class="qty-btn" data-action="increase" data-id="${item.id}">+</button>
                            </div>
                        </div>
                        <div class="cart-row-right">
                            <p>₹${item.item_total}</p>
                            <button class="remove-item-btn" data-id="${item.id}">Remove</button>
                        </div>
                    </div>
                `).join("");
            }
        }
    }

    async function loadCart() {
        const data = await fetchJSON("/api/cart");
        updateCartUI(data);
    }

    document.addEventListener("click", async (e) => {
        const addBtn = e.target.closest(".add-to-cart-btn");
        const qtyBtn = e.target.closest(".qty-btn");
        const removeBtn = e.target.closest(".remove-item-btn");

        if (addBtn) {
            const productId = addBtn.dataset.productId;
            addBtn.disabled = true;
            addBtn.textContent = "Adding...";

            const data = await fetchJSON("/api/cart/add", {
                method: "POST",
                body: JSON.stringify({ product_id: productId })
            });

            updateCartUI(data);
            showToast(data.message || "Added to cart");
            openMiniCart();

            addBtn.disabled = false;
            addBtn.textContent = "Add to Cart";
        }

        if (qtyBtn) {
            const id = qtyBtn.dataset.id;
            const action = qtyBtn.dataset.action;
            const currentRow = qtyBtn.closest(".cart-row");
            const currentQty = parseInt(currentRow.querySelector(".qty-box span").textContent, 10);
            const newQty = action === "increase" ? currentQty + 1 : currentQty - 1;

            const data = await fetchJSON("/api/cart/update", {
                method: "POST",
                body: JSON.stringify({ product_id: id, quantity: newQty })
            });

            updateCartUI(data);
        }

        if (removeBtn) {
            const id = removeBtn.dataset.id;

            const data = await fetchJSON("/api/cart/remove", {
                method: "POST",
                body: JSON.stringify({ product_id: id })
            });

            updateCartUI(data);
            showToast(data.message || "Item removed");
        }
    });

    function filterAndSortProducts() {
        if (!productGrid) return;

        const searchValue = (liveSearch?.value || "").toLowerCase().trim();
        const categoryValue = categoryFilter?.value || "";
        const sortValue = sortProducts?.value || "";

        const cards = [...productGrid.querySelectorAll(".product-card")];

        cards.forEach(card => {
            const name = card.dataset.name || "";
            const category = card.dataset.category || "";

            const matchesSearch = name.includes(searchValue);
            const matchesCategory = !categoryValue || category === categoryValue;

            card.style.display = matchesSearch && matchesCategory ? "" : "none";
        });

        const visibleCards = cards.filter(card => card.style.display !== "none");

        visibleCards.sort((a, b) => {
            const aPrice = parseFloat(a.dataset.price || "0");
            const bPrice = parseFloat(b.dataset.price || "0");
            const aName = a.dataset.name || "";
            const bName = b.dataset.name || "";

            if (sortValue === "price_low") return aPrice - bPrice;
            if (sortValue === "price_high") return bPrice - aPrice;
            if (sortValue === "name_asc") return aName.localeCompare(bName);
            return 0;
        });

        visibleCards.forEach(card => productGrid.appendChild(card));
    }

    liveSearch?.addEventListener("input", filterAndSortProducts);
    categoryFilter?.addEventListener("change", filterAndSortProducts);
    sortProducts?.addEventListener("change", filterAndSortProducts);

    loadCart();
});

async function fetchJSON(url, options = {}) {
    const response = await fetch(url, {
        headers: { "Content-Type": "application/json" },
        ...options
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.message || "Request failed");
    }

    return data;
}


