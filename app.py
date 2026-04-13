import os
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret")

DATABASE = os.getenv("DATABASE_PATH", "shop.db")


# -------------------------------
# Database connection
# -------------------------------
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# -------------------------------
# Initialize database
# -------------------------------
# -------------------------------
# Initialize database
# -------------------------------
def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    # users table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            is_admin INTEGER DEFAULT 0
        )
    """)

    # products table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            old_price REAL DEFAULT 0,
            image TEXT,
            category TEXT,
            description TEXT,
            rating REAL DEFAULT 4.0,
            badge TEXT DEFAULT ''
        )
    """)

    # orders table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            customer_name TEXT NOT NULL,
            customer_phone TEXT NOT NULL,
            customer_address TEXT NOT NULL,
            total_amount REAL NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    # order items table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL,
            FOREIGN KEY(order_id) REFERENCES orders(id)
        )
    """)

    # default admin
    cur.execute("SELECT * FROM users WHERE username = ?", ("admin",))
    admin_user = cur.fetchone()

    if not admin_user:
        admin_password = generate_password_hash("admin123")
        cur.execute(
            "INSERT INTO users (username, password, is_admin) VALUES (?, ?, ?)",
            ("admin", admin_password, 1)
        )

    # sample products
    cur.execute("SELECT COUNT(*) FROM products")
    product_count = cur.fetchone()[0]

    if product_count == 0:
        sample_products = [
            ("Notebook Pro", 80, 120, "static/images/notebook.jpg", "Notebook", "Premium ruled notebook for office and college use.", 4.5, "Best Seller"),
            ("Gel Pen Pack(Cello)", 60, 90, "static/images/gelpen.jpg", "Pen", "Smooth writing gel pens pack of 5.", 4.3, "Hot"),
            ("Drawing Pencil Set", 140, 180, "static/images/pencilset.jpg", "Pencil", "Sketching pencils for students and artists.", 4.4, "New"),
            ("Exam Writing Pad(Wooden)", 110, 150, "static/images/pad.jpg", "Board", "Strong writing pad for exams and meetings.", 4.2, ""),
            ("Desk Organizer", 299, 399, "static/images/desk.jpg", "Office", "Keep pens, notes and tools organized.", 4.6, "Trending"),
            ("School Bag", 699, 899, "static/images/bag.jpg", "Bag", "Comfortable lightweight school bag (with USB cable for charging.)", 4.1, "Sale"),
            ("Colour Kit", 549, 699, "static/images/colorkit.jpg", "Art", "For creativity and art related tools", 4.4, "Sale"),
            ("Kangaro Stapler", 69, 99, "static/images/stapler.jpg", "office", "Kangaro staplers are popular, durable office tools in India", 4.4, "Sale"),
            ("Smart Calculator", 359, 400, "static/images/calculator.jpg", "mathematical tools", " Common types include handheld, desktop, scientific, and graphing calculators.", 4.5, "Sale"),
            ("Glue Gun", 249, 300, "static/images/colorkit.jpg", "Glue", ", cylindrical thermoplastic adhesive sticks for quick, strong bonding in crafting, DIY projects, and repair", 4.4, "Sale"),
            ("Mutiple Craft Paper", 129, 199, "static/images/colorpaper.jpg", "Craft", "it is for available in various colors and weights for crafts, printing, and decorations", 4.4, "Sale"),
            ("Colour Markers Kit", 249, 299, "static/images/colorpen.jpg", "Art Box", " versatile writing and artistic instruments designed to add vibrant, precise, or broad lines of color to paper, journals, and art projects.", 4.3, "Sale")
       
        ]

        cur.executemany("""
            INSERT INTO products (name, price, old_price, image, category, description, rating, badge)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_products)

    conn.commit()
    conn.close()


# -------------------------------
# Cart helpers
# -------------------------------
def get_cart():
    return session.get("cart", {})


def save_cart(cart):
    session["cart"] = cart


def cart_summary():
    cart = get_cart()
    items = []
    subtotal = 0
    count = 0

    for product_id, item in cart.items():
        item_total = item["price"] * item["quantity"]
        subtotal += item_total
        count += item["quantity"]

        items.append({
            "id": product_id,
            "name": item["name"],
            "price": item["price"],
            "image": item.get("image", ""),
            "quantity": item["quantity"],
            "item_total": item_total
        })

    shipping = 0 if subtotal >= 499 or subtotal == 0 else 49
    grand_total = subtotal + shipping

    return {
        "items": items,
        "count": count,
        "subtotal": subtotal,
        "shipping": shipping,
        "grand_total": grand_total
    }


# -------------------------------
# Home page + search
# -------------------------------
@app.route("/")
def index():
    conn = get_db_connection()
    products = conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("index.html", products=products, cart_count=cart_summary()["count"])


# -------------------------------
# Register
# -------------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()

        if username == "" or password == "":
            flash("Username and password are required.")
            return redirect(url_for("register"))

        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("SELECT * FROM users WHERE username = ?", (username,))
        existing_user = cur.fetchone()

        if existing_user:
            conn.close()
            flash("Username already exists.")
            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)

        cur.execute(
            "INSERT INTO users (username, password, is_admin) VALUES (?, ?, ?)",
            (username, hashed_password, 0)
        )

        conn.commit()
        conn.close()

        flash("Registration successful. Please login.")
        return redirect(url_for("login"))

    return render_template("register.html")


# -------------------------------
# Login
# -------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()

        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["is_admin"] = user["is_admin"]

            flash("Login successful.")
            return redirect(url_for("index"))
        else:
            flash("Invalid username or password.")
            return redirect(url_for("login"))

    return render_template("login.html")


# -------------------------------
# Logout
# -------------------------------
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("index"))


# -------------------------------
# Admin panel
# -------------------------------
@app.route("/admin", methods=["GET", "POST"])
def admin():
    if not session.get("user_id"):
        flash("Please login first.")
        return redirect(url_for("login"))

    if session.get("is_admin") != 1:
        flash("Access denied. Admin only.")
        return redirect(url_for("index"))

    conn = get_db_connection()

    if request.method == "POST":
        name = request.form["name"].strip()
        price = request.form["price"].strip()
        old_price = request.form["old_price"].strip()
        image = request.form["image"].strip()
        category = request.form["category"].strip()
        description = request.form["description"].strip()
        rating = request.form["rating"].strip()
        badge = request.form["badge"].strip()

        conn.execute("""
            INSERT INTO products (name, price, old_price, image, category, description, rating, badge)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            name,
            float(price or 0),
            float(old_price or 0),
            image,
            category,
            description,
            float(rating or 4.0),
            badge
        ))
        conn.commit()
        flash("Product added successfully.")

    products = conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("admin.html", products=products, cart_count=cart_summary()["count"])


# -------------------------------
# Edit product
# -------------------------------
@app.route("/edit_product/<int:product_id>", methods=["GET", "POST"])
def edit_product(product_id):
    if not session.get("user_id"):
        flash("Please login first.")
        return redirect(url_for("login"))

    if session.get("is_admin") != 1:
        flash("Access denied. Admin only.")
        return redirect(url_for("index"))

    conn = get_db_connection()
    product = conn.execute(
        "SELECT * FROM products WHERE id = ?",
        (product_id,)
    ).fetchone()

    if not product:
        conn.close()
        flash("Product not found.")
        return redirect(url_for("admin"))

    if request.method == "POST":
        name = request.form["name"].strip()
        price = request.form["price"].strip()
        old_price = request.form["old_price"].strip()
        image = request.form["image"].strip()
        category = request.form["category"].strip()
        description = request.form["description"].strip()
        rating = request.form["rating"].strip()
        badge = request.form["badge"].strip()

        conn.execute("""
            UPDATE products
            SET name = ?, price = ?, old_price = ?, image = ?, category = ?, description = ?, rating = ?, badge = ?
            WHERE id = ?
        """, (
            name,
            float(price or 0),
            float(old_price or 0),
            image,
            category,
            description,
            float(rating or 4.0),
            badge,
            product_id
        ))
        conn.commit()
        conn.close()

        flash("Product updated successfully.")
        return redirect(url_for("admin"))

    conn.close()
    return render_template("edit_product.html", product=product, cart_count=cart_summary()["count"])


# -------------------------------
# Delete product
# -------------------------------
@app.route("/delete_product/<int:product_id>")
def delete_product(product_id):
    if not session.get("user_id"):
        flash("Please login first.")
        return redirect(url_for("login"))

    if session.get("is_admin") != 1:
        flash("Access denied. Admin only.")
        return redirect(url_for("index"))

    conn = get_db_connection()
    conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    conn.commit()
    conn.close()

    flash("Product deleted successfully.")
    return redirect(url_for("admin"))


# -------------------------------
# Add to cart
# -------------------------------
@app.route("/add_to_cart/<int:product_id>")
def add_to_cart(product_id):
    conn = get_db_connection()
    product = conn.execute(
        "SELECT * FROM products WHERE id = ?",
        (product_id,)
    ).fetchone()
    conn.close()

    if not product:
        flash("Product not found.")
        return redirect(url_for("index"))

    cart = session.get("cart", {})
    pid = str(product_id)

    if pid in cart:
        cart[pid]["quantity"] += 1
    else:
        cart[pid] = {
            "name": product["name"],
            "price": product["price"],
            "image": product["image"],
            "quantity": 1
        }

    session["cart"] = cart
    flash(f'{product["name"]} added to cart.')
    return redirect(url_for("index"))


# -------------------------------
# View cart
# -------------------------------
@app.route("/cart")
def cart():
    return render_template("cart.html", cart_count=cart_summary()["count"])


# -------------------------------
# Remove from cart
# -------------------------------
@app.route("/remove_from_cart/<product_id>")
def remove_from_cart(product_id):
    cart = session.get("cart", {})

    if product_id in cart:
        del cart[product_id]
        session["cart"] = cart
        flash("Item removed from cart.")

    return redirect(url_for("cart"))


# -------------------------------
# Checkout
# -------------------------------
@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    if not session.get("user_id"):
        flash("Please login before checkout.")
        return redirect(url_for("login"))

    summary = cart_summary()

    if summary["count"] == 0:
        flash("Your cart is empty.")
        return redirect(url_for("index"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        payment_ref = request.form.get("payment_ref", "").strip()

        if not name or not phone or not address or not payment_ref:
            flash("All checkout fields are required.")
            return redirect(url_for("checkout"))

        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO orders (
                user_id,
                customer_name,
                customer_phone,
                customer_address,
                total_amount,
                payment_ref,
                payment_status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            session["user_id"],
            name,
            phone,
            address,
            summary["grand_total"],
            payment_ref,
            "paid"
        ))

        order_id = cur.lastrowid

        for item in summary["items"]:
            cur.execute("""
                INSERT INTO order_items (order_id, product_name, price, quantity)
                VALUES (?, ?, ?, ?)
            """, (
                order_id,
                item["name"],
                item["price"],
                item["quantity"]
            ))

        conn.commit()
        conn.close()

        session.pop("cart", None)
        flash("Order placed successfully.")
        return redirect(url_for("orders"))

    return render_template(
        "checkout.html",
        summary=summary,
        total=summary["grand_total"],
        cart_count=summary["count"]
    )

 
  

   
       

      


# -------------------------------
# Order history
# -------------------------------
@app.route("/orders")
def orders():
    if not session.get("user_id"):
        flash("Please login first.")
        return redirect(url_for("login"))

    conn = get_db_connection()

    order_rows = conn.execute(
        "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC",
        (session["user_id"],)
    ).fetchall()

    all_orders = []

    for order in order_rows:
        items = conn.execute(
            "SELECT * FROM order_items WHERE order_id = ?",
            (order["id"],)
        ).fetchall()

        all_orders.append({
            "order": order,
            "items": items
        })

    conn.close()
    return render_template("orders.html", all_orders=all_orders)

@app.route("/api/cart")
def api_cart():
    return jsonify(cart_summary())


@app.route("/api/cart/add", methods=["POST"])
def api_cart_add():
    data = request.get_json(silent=True) or {}
    product_id = int(data.get("product_id", 0))

    conn = get_db_connection()
    product = conn.execute(
        "SELECT * FROM products WHERE id = ?",
        (product_id,)
    ).fetchone()
    conn.close()

    if not product:
        return jsonify({"ok": False, "message": "Product not found"}), 404

    cart = get_cart()
    pid = str(product_id)

    if pid in cart:
        cart[pid]["quantity"] += 1
    else:
        cart[pid] = {
            "name": product["name"],
            "price": product["price"],
            "image": product["image"],
            "quantity": 1
        }

    save_cart(cart)

    summary = cart_summary()
    summary["ok"] = True
    summary["message"] = f'{product["name"]} added to cart'
    return jsonify(summary)


@app.route("/api/cart/update", methods=["POST"])
def api_cart_update():
    data = request.get_json(silent=True) or {}
    product_id = str(data.get("product_id", ""))
    quantity = int(data.get("quantity", 1))

    cart = get_cart()

    if product_id not in cart:
        return jsonify({"ok": False, "message": "Item not found in cart"}), 404

    if quantity <= 0:
        del cart[product_id]
    else:
        cart[product_id]["quantity"] = quantity

    save_cart(cart)

    summary = cart_summary()
    summary["ok"] = True
    summary["message"] = "Cart updated"
    return jsonify(summary)


@app.route("/api/cart/remove", methods=["POST"])
def api_cart_remove():
    data = request.get_json(silent=True) or {}
    product_id = str(data.get("product_id", ""))

    cart = get_cart()

    if product_id in cart:
        del cart[product_id]
        save_cart(cart)

    summary = cart_summary()
    summary["ok"] = True
    summary["message"] = "Item removed"
    return jsonify(summary)
if __name__ == "__main__":
    init_db()
    app.run(debug=True)