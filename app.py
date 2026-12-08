import os
import datetime
import re
import secrets
from hmac import compare_digest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.security import check_password_hash, generate_password_hash
import database
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, g, jsonify, abort
)

app = Flask(__name__)

# Runtime configuration; Compose requires a separate session secret.
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("SESSION_COOKIE_SECURE") == "1"

# Configurable database backend; defaults to a local SQLite file.
DATABASE = database.database_url
PASSWORD_HASH_METHOD = "scrypt:32768:8:1"
PASSWORD_HASH_PATTERN = re.compile(rf"{PASSWORD_HASH_METHOD}\$[A-Za-z0-9]{{16}}\$[0-9a-f]{{128}}")

# Debug is opt-in, including when running through Gunicorn.
app.config["DEBUG"] = os.environ.get("FLASK_DEBUG", "0") == "1"
app.config["TESTING"] = False
app.config["ENV"] = "development"

# ─────────────────────────────────────────────
#  Database helpers
# ─────────────────────────────────────────────

def get_db():
    db = getattr(g, "_database", None)
    if db is None:
        db = g._database = database.engine.connect()
    return db


def execute_db(query, args=None):
    return get_db().execute(text(query), args or {})


def query_db(query, args=None, one=False):
    cur = execute_db(query, args)
    rv = cur.mappings().all()
    cur.close()
    return (rv[0] if rv else None) if one else rv


def init_db():
    database.init_db()


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, "_database", None)
    if db is not None:
        db.close()


@app.before_request
def before_request():
    password = os.environ.get("ADMIN_PASSWORD")
    g.admin_enabled = bool(password)
    if request.endpoint and request.endpoint.startswith("admin"):
        if not password:
            abort(404)
        credentials = request.authorization
        if (not credentials or credentials.type != "basic" or credentials.username != "admin"
                or not compare_digest((credentials.password or "").encode(), password.encode())):
            return "Authentication required", 401, {"WWW-Authenticate": 'Basic realm="TechStyle Admin"'}
        if request.method == "POST":
            token = session.get("admin_csrf")
            submitted = request.form.get("csrf_token", "").encode()
            if not token or not compare_digest(token.encode(), submitted):
                abort(400)
        elif "admin_csrf" not in session:
            session["admin_csrf"] = secrets.token_urlsafe(32)
    if "cart" not in session:
        session["cart"] = {}


# ─────────────────────────────────────────────
#  Product routes
# ─────────────────────────────────────────────

@app.route("/")
def index():
    category = request.args.get("category", "")
    search = request.args.get("search", "")

    # Direct string concatenation — classic
    if search:
        query = "SELECT * FROM products WHERE name LIKE :search OR description LIKE :search"
        products = query_db(query, {"search": f"%{search}%"})
    elif category:
        query = "SELECT * FROM products WHERE category = :category"
        products = query_db(query, {"category": category})
    else:
        products = query_db("SELECT * FROM products ORDER BY id")

    categories = query_db("SELECT DISTINCT category FROM products")
    return render_template(
        "index.html",
        products=products,
        categories=categories,
        current_category=category,
        search=search,
    )


@app.route("/product/<int:product_id>")
def product_detail(product_id):
    product = query_db(
        "SELECT * FROM products WHERE id = :id", {"id": product_id}, one=True
    )
    if not product:
        flash("Product not found.", "danger")
        return redirect(url_for("index"))
    return render_template("product.html", product=product)


# ─────────────────────────────────────────────
#  Cart routes
# ─────────────────────────────────────────────

@app.route("/cart")
def cart():
    cart_items = []
    total = 0.0
    for product_id, quantity in session.get("cart", {}).items():
        product = query_db(
            "SELECT * FROM products WHERE id = :id", {"id": int(product_id)}, one=True
        )
        if product:
            subtotal = product["price"] * quantity
            total += subtotal
            cart_items.append({
                "product": product,
                "quantity": quantity,
                "subtotal": subtotal,
            })
    return render_template("cart.html", cart_items=cart_items, total=total)


@app.route("/cart/add/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    quantity = int(request.form.get("quantity", 1))
    cart = session.get("cart", {})
    key = str(product_id)
    cart[key] = cart.get(key, 0) + quantity
    session["cart"] = cart
    session.modified = True
    flash("Item added to cart!", "success")
    return redirect(request.referrer or url_for("index"))


@app.route("/cart/remove/<int:product_id>", methods=["POST"])
def remove_from_cart(product_id):
    cart = session.get("cart", {})
    key = str(product_id)
    if key in cart:
        del cart[key]
    session["cart"] = cart
    session.modified = True
    flash("Item removed from cart.", "info")
    return redirect(url_for("cart"))


@app.route("/cart/update", methods=["POST"])
def update_cart():
    cart = session.get("cart", {})
    for key in list(cart.keys()):
        qty = request.form.get("qty_" + key, 0)
        try:
            qty = int(qty)
        except ValueError:
            qty = 0
        if qty <= 0:
            del cart[key]
        else:
            cart[key] = qty
    session["cart"] = cart
    session.modified = True
    flash("Cart updated.", "success")
    return redirect(url_for("cart"))


@app.route("/cart/clear", methods=["POST"])
def clear_cart():
    session["cart"] = {}
    session.modified = True
    flash("Cart cleared.", "info")
    return redirect(url_for("cart"))


# ─────────────────────────────────────────────
#  Checkout routes
# ─────────────────────────────────────────────

@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    cart = session.get("cart", {})
    if not cart:
        flash("Your cart is empty.", "warning")
        return redirect(url_for("cart"))

    cart_items = []
    total = 0.0
    for product_id, quantity in cart.items():
        product = query_db(
            "SELECT * FROM products WHERE id = :id", {"id": int(product_id)}, one=True
        )
        if product:
            subtotal = product["price"] * quantity
            total += subtotal
            cart_items.append({
                "product": product,
                "quantity": quantity,
                "subtotal": subtotal,
            })

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()

        if not name or not email or not address:
            flash("Please fill in all fields.", "danger")
            return render_template(
                "checkout.html", cart_items=cart_items, total=total
            )

        db = get_db()

        order_id = execute_db(
            "INSERT INTO orders (customer_name, customer_email, customer_address, total, status) "
            "VALUES (:name, :email, :address, :total, 'confirmed') RETURNING id",
            {"name": name, "email": email, "address": address, "total": total},
        ).scalar_one()

        for product_id, quantity in cart.items():
            product = query_db(
                "SELECT * FROM products WHERE id = :id", {"id": int(product_id)}, one=True
            )
            if product:
                execute_db(
                    "INSERT INTO order_items (order_id, product_id, quantity, price) "
                    "VALUES (:order_id, :product_id, :quantity, :price)",
                    {"order_id": order_id, "product_id": int(product_id),
                     "quantity": quantity, "price": product["price"]},
                )
        db.commit()

        session["cart"] = {}
        session["recent_orders"] = (session.get("recent_orders", []) + [order_id])[-20:]

        flash("Order placed successfully! Order #" + str(order_id), "success")
        return redirect(url_for("order_confirmation", order_id=order_id))

    return render_template("checkout.html", cart_items=cart_items, total=total)


@app.route("/order/<int:order_id>")
def order_confirmation(order_id):
    if order_id not in session.get("recent_orders", []):
        abort(404)
    order = query_db(
        "SELECT * FROM orders WHERE id = :id", {"id": order_id}, one=True
    )
    if not order:
        flash("Order not found.", "danger")
        return redirect(url_for("index"))

    items = query_db(
        "SELECT oi.*, p.name, p.image_url FROM order_items oi "
        "JOIN products p ON oi.product_id = p.id "
        "WHERE oi.order_id = :id", {"id": order_id}
    )
    return render_template("order_confirmation.html", order=order, items=items)


# ─────────────────────────────────────────────
#  Admin routes
# ─────────────────────────────────────────────

@app.route("/admin")
def admin():
    products = query_db("SELECT * FROM products ORDER BY id")
    orders = query_db("SELECT * FROM orders ORDER BY created_at DESC")
    users = query_db("SELECT id, username, email, created_at FROM users ORDER BY id")
    total_revenue = query_db(
        "SELECT SUM(total) as revenue FROM orders WHERE status = 'confirmed'",
        one=True,
    )
    revenue = total_revenue["revenue"] if total_revenue["revenue"] else 0.0
    return render_template(
        "admin.html",
        products=products,
        orders=orders,
        users=users,
        revenue=revenue,
    )


@app.route("/admin/products/delete/<int:product_id>", methods=["POST"])
def admin_delete_product(product_id):
    db = get_db()
    execute_db("DELETE FROM products WHERE id = :id", {"id": product_id})
    db.commit()
    flash("Product deleted.", "success")
    return redirect(url_for("admin"))


@app.route("/admin/products/add", methods=["POST"])
def admin_add_product():
    name = request.form.get("name", "")
    description = request.form.get("description", "")
    price = request.form.get("price", "0")
    category = request.form.get("category", "")
    image_url = request.form.get("image_url", "")
    stock = request.form.get("stock", "100")

    db = get_db()
    execute_db(
        "INSERT INTO products (name, description, price, category, image_url, stock) "
        "VALUES (:name, :description, :price, :category, :image_url, :stock)",
        {"name": name, "description": description, "price": float(price),
         "category": category, "image_url": image_url, "stock": int(stock)},
    )
    db.commit()
    flash("Product added.", "success")
    return redirect(url_for("admin"))


@app.route("/admin/orders/update/<int:order_id>", methods=["POST"])
def admin_update_order(order_id):
    status = request.form.get("status", "pending")
    db = get_db()
    execute_db("UPDATE orders SET status = :status WHERE id = :id",
               {"status": status, "id": order_id})
    db.commit()
    flash("Order updated.", "success")
    return redirect(url_for("admin"))


@app.route("/admin/seed", methods=["POST"])
def admin_seed():
    """Reset the product catalogue to the demonstration data."""
    import seed_data
    seed_data.seed()
    flash("Database seeded successfully.", "success")
    return redirect(url_for("admin"))


# ─────────────────────────────────────────────
#  User auth routes
# ─────────────────────────────────────────────

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        user = query_db(
            "SELECT id, username, password FROM users WHERE username = :username",
            {"username": username},
            one=True,
        )
        if user:
            stored = user["password"]
            if PASSWORD_HASH_PATTERN.fullmatch(stored):
                user = user if check_password_hash(stored, password) else None
            elif compare_digest(stored.encode(), password.encode()):
                execute_db("UPDATE users SET password = :hash WHERE id = :id AND password = :old",
                           {"hash": generate_password_hash(password, method=PASSWORD_HASH_METHOD),
                            "id": user["id"], "old": stored})
                get_db().commit()
            else:
                user = None
        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            flash("Welcome back, " + username + "!", "success")
            return redirect(url_for("index"))
        else:
            flash("Invalid credentials.", "danger")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()

        if not username or not email or not password:
            flash("All fields required.", "danger")
            return render_template("register.html")

        try:
            db = get_db()
            execute_db(
                "INSERT INTO users (username, email, password) "
                "VALUES (:username, :email, :password)",
                {"username": username, "email": email,
                 "password": generate_password_hash(password, method=PASSWORD_HASH_METHOD)},
            )
            db.commit()
            flash("Account created! Please log in.", "success")
            return redirect(url_for("login"))
        except IntegrityError:
            get_db().rollback()
            flash("Username or email already taken.", "danger")
    return render_template("register.html")


@app.route("/logout")
def logout():
    session.pop("user_id", None)
    session.pop("username", None)
    flash("Logged out.", "info")
    return redirect(url_for("index"))


# ─────────────────────────────────────────────
#  Misc / utility routes
# ─────────────────────────────────────────────

@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/api/products")
def api_products():
    """Quick JSON endpoint — no auth, no rate limiting."""
    products = query_db("SELECT * FROM products")
    result = []
    for p in products:
        result.append({
            "id": p["id"],
            "name": p["name"],
            "price": p["price"],
            "category": p["category"],
            "stock": p["stock"],
        })
    return jsonify(result)


@app.route("/healthz")
def healthz():
    """Readiness check: the app must be able to query its actual database."""
    try:
        query_db("SELECT id FROM products LIMIT 1")
    except SQLAlchemyError:
        return jsonify({"status": "unavailable"}), 503
    return jsonify({"status": "ok"})


@app.route("/api/cart/count")
def api_cart_count():
    cart = session.get("cart", {})
    count = sum(cart.values())
    return jsonify({"count": count})


@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


@app.errorhandler(500)
def server_error(e):
    # Print full traceback to logs (fine in dev, terrible in prod)
    import traceback
    traceback.print_exc()
    return render_template("500.html"), 500


# ─────────────────────────────────────────────
#  Context processors
# ─────────────────────────────────────────────

@app.context_processor
def inject_cart_count():
    cart = session.get("cart", {})
    count = sum(cart.values())
    return {"cart_count": count}


@app.context_processor
def inject_now():
    return {"now": datetime.datetime.now(datetime.timezone.utc)}


# ─────────────────────────────────────────────
#  Main
# ─────────────────────────────────────────────

def main():
    """Entry point for the `run-techstyle` console script (see pyproject.toml)."""
    init_db()
    app.run(host="0.0.0.0", port=5001, debug=app.config["DEBUG"])


if __name__ == "__main__":
    main()
