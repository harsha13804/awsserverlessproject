
// Temporary products for frontend testing.
// Later, products will come from API Gateway and Lambda.

const products = [
    { id: 1, name: "Laptop", price: 55000 },
    { id: 2, name: "Headphones", price: 2000 },
    { id: 3, name: "Smart Watch", price: 3500 },
    { id: 4, name: "Keyboard", price: 1500 }
];

let cart = [];

function displayProducts() {
    const productList = document.getElementById("product-list");

    productList.innerHTML = products.map(product => `
        <div class="product">
            <h3>${product.name}</h3>
            <p>Price: ₹${product.price}</p>
            <button onclick="addToCart(${product.id})">
                Add to Cart
            </button>
        </div>
    `).join("");
}

function addToCart(id) {
    const product = products.find(p => p.id === id);
    cart.push(product);

    document.getElementById("cart-count").textContent = cart.length;

    document.getElementById("cart-items").innerHTML =
        cart.map(item => `<p>${item.name} - ₹${item.price}</p>`).join("");
}

displayProducts();
