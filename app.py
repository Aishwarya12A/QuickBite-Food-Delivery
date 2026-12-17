import os, sqlite3, secrets
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, abort
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "quickbite-demo-change-this-secret")
DB_PATH = os.environ.get("DB_PATH", "quickbite.db")

STATUSES = ["Pending", "Accepted", "Preparing", "Out for delivery", "Delivered", "Cancelled"]

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con

def init_db():
    con = db()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS users(
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
      password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'user', created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS foods(
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, category TEXT NOT NULL,
      description TEXT DEFAULT '', price REAL NOT NULL, image TEXT DEFAULT '', available INTEGER DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS orders(
      id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, customer_name TEXT NOT NULL,
      phone TEXT NOT NULL, address TEXT NOT NULL, total REAL NOT NULL,
      status TEXT NOT NULL DEFAULT 'Pending', created_at TEXT DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(user_id) REFERENCES users(id)
    );
    CREATE TABLE IF NOT EXISTS order_items(
      id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER NOT NULL, food_id INTEGER,
      food_name TEXT NOT NULL, price REAL NOT NULL, quantity INTEGER NOT NULL,
      FOREIGN KEY(order_id) REFERENCES orders(id) ON DELETE CASCADE
    );
    """)
    if not con.execute("SELECT id FROM users WHERE role='admin'").fetchone():
        con.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                    ("QuickBite Admin", "admin@quickbite.com", generate_password_hash("Admin@123"), "admin"))
    if con.execute("SELECT COUNT(*) FROM foods").fetchone()[0] == 0:
        samples = [
          ("Classic Veg Burger","Burgers","Crispy patty, fresh lettuce and house sauce.",129,"https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=700"),
          ("Paneer Tikka Wrap","Wraps","Smoky paneer with mint yogurt and crunchy salad.",159,"https://images.unsplash.com/photo-1626700051175-6818013e1d4f?w=700"),
          ("Margherita Pizza","Pizza","Mozzarella, basil and rich tomato sauce.",249,"https://images.unsplash.com/photo-1574071318508-1cdbab80d002?w=700"),
          ("Masala Dosa","South Indian","Golden dosa served with chutney and sambar.",99,"https://images.unsplash.com/photo-1589301760014-d929f3979dbc?w=700"),
          ("Chicken Biryani","Rice bowls","Fragrant rice with spiced chicken.",199,"https://images.unsplash.com/photo-1563379091339-03246963d96c?w=700"),
          ("Chocolate Brownie","Desserts","Rich chocolate brownie.",89,"https://images.unsplash.com/photo-1606313564200-e75d5e30476c?w=700")
        ]
        con.executemany("INSERT INTO foods(name,category,description,price,image) VALUES(?,?,?,?,?)", samples)
    con.commit()
    con.close()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Admin access is required.", "error")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def index():
    con = db()
    foods = con.execute("SELECT * FROM foods WHERE available=1 ORDER BY id DESC").fetchall()
    con.close()
    return render_template("index.html", foods=foods)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name, email, password = request.form["name"].strip(), request.form["email"].strip().lower(), request.form["password"]
        if len(password) < 6:
            flash("Password must contain at least 6 characters.", "error")
        else:
            con = db()
            try:
                con.execute("INSERT INTO users(name,email,password) VALUES(?,?,?)",
                            (name,email,generate_password_hash(password)))
                con.commit()
                flash("Account created. Please log in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("That email is already registered.", "error")
            finally:
                con.close()
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        email, password = request.form["email"].strip().lower(), request.form["password"]
        con = db()
        user = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        con.close()
        if user and check_password_hash(user["password"], password):
            session.clear()
            session.update(user_id=user["id"], name=user["name"], role=user["role"])
            return redirect(url_for("admin") if user["role"] == "admin" else url_for("index"))
        flash("Invalid email or password.", "error")
    return render_template("auth.html", mode="login")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))

@app.route("/checkout", methods=["POST"])
@login_required
def checkout():
    data = request.get_json(silent=True) or {}
    items = data.get("items", [])
    phone, address = str(data.get("phone","")).strip(), str(data.get("address","")).strip()
    if not items or not phone or not address:
        return jsonify(ok=False, message="Add items and enter phone number and delivery address."), 400
    con = db()
    valid_items, total = [], 0
    for item in items:
        try:
            food_id, qty = int(item["id"]), int(item["quantity"])
        except (KeyError, ValueError, TypeError):
            continue
        food = con.execute("SELECT * FROM foods WHERE id=? AND available=1", (food_id,)).fetchone()
        if food and 1 <= qty <= 50:
            valid_items.append((food, qty))
            total += food["price"] * qty
    if not valid_items:
        con.close()
        return jsonify(ok=False, message="No valid available items in the cart."), 400
    cur = con.execute("INSERT INTO orders(user_id,customer_name,phone,address,total) VALUES(?,?,?,?,?)",
                      (session["user_id"],session["name"],phone,address,total))
    order_id = cur.lastrowid
    con.executemany("INSERT INTO order_items(order_id,food_id,food_name,price,quantity) VALUES(?,?,?,?,?)",
                    [(order_id, f["id"], f["name"], f["price"], q) for f,q in valid_items])
    con.commit()
    con.close()
    return jsonify(ok=True, order_id=order_id, total=round(total,2))

@app.route("/my-orders")
@login_required
def my_orders():
    con = db()
    orders = con.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC",(session["user_id"],)).fetchall()
    details = {}
    for order in orders:
        details[order["id"]] = con.execute("SELECT * FROM order_items WHERE order_id=?",(order["id"],)).fetchall()
    con.close()
    return render_template("my_orders.html", orders=orders, details=details)

@app.route("/admin")
@admin_required
def admin():
    con = db()
    stats = {
      "orders": con.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
      "users": con.execute("SELECT COUNT(*) FROM users WHERE role='user'").fetchone()[0],
      "foods": con.execute("SELECT COUNT(*) FROM foods").fetchone()[0],
      "sales": con.execute("SELECT COALESCE(SUM(total),0) FROM orders WHERE status!='Cancelled'").fetchone()[0]
    }
    orders = con.execute("""SELECT o.*, u.email FROM orders o JOIN users u ON u.id=o.user_id
                            ORDER BY o.id DESC LIMIT 100""").fetchall()
    foods = con.execute("SELECT * FROM foods ORDER BY id DESC").fetchall()
    users = con.execute("SELECT id,name,email,role,created_at FROM users ORDER BY id DESC").fetchall()
    items = {o["id"]: con.execute("SELECT * FROM order_items WHERE order_id=?",(o["id"],)).fetchall() for o in orders}
    con.close()
    return render_template("admin.html", stats=stats, orders=orders, foods=foods, users=users, items=items, statuses=STATUSES)

@app.route("/admin/food", methods=["POST"])
@admin_required
def add_food():
    f = request.form
    try:
        price = float(f["price"])
        if price <= 0: raise ValueError()
        con = db()
        con.execute("INSERT INTO foods(name,category,description,price,image,available) VALUES(?,?,?,?,?,?)",
                    (f["name"].strip(),f["category"].strip(),f.get("description","").strip(),price,f.get("image","").strip(),1))
        con.commit(); con.close()
        flash("Food item added.", "success")
    except (ValueError, KeyError):
        flash("Enter a valid food name, category and positive price.", "error")
    return redirect(url_for("admin")+"#foods")

@app.route("/admin/food/<int:food_id>/edit", methods=["POST"])
@admin_required
def edit_food(food_id):
    f=request.form
    try:
        price=float(f["price"])
        if price <= 0: raise ValueError()
        con=db()
        con.execute("UPDATE foods SET name=?,category=?,description=?,price=?,image=?,available=? WHERE id=?",
                    (f["name"].strip(),f["category"].strip(),f.get("description","").strip(),price,
                     f.get("image","").strip(),1 if f.get("available")=="on" else 0,food_id))
        con.commit(); con.close()
        flash("Food item updated.", "success")
    except (ValueError, KeyError):
        flash("Please enter valid food details.", "error")
    return redirect(url_for("admin")+"#foods")

@app.route("/admin/food/<int:food_id>/delete", methods=["POST"])
@admin_required
def delete_food(food_id):
    con=db()
    con.execute("DELETE FROM foods WHERE id=?",(food_id,))
    con.commit(); con.close()
    flash("Food item deleted.", "success")
    return redirect(url_for("admin")+"#foods")

@app.route("/admin/order/<int:order_id>/status", methods=["POST"])
@admin_required
def update_status(order_id):
    status=request.form.get("status")
    if status not in STATUSES:
        abort(400)
    con=db()
    con.execute("UPDATE orders SET status=? WHERE id=?",(status,order_id))
    con.commit(); con.close()
    flash("Order status updated.", "success")
    return redirect(url_for("admin")+"#orders")

@app.route("/admin/user/<int:user_id>/delete", methods=["POST"])
@admin_required
def delete_user(user_id):
    con=db()
    user=con.execute("SELECT role FROM users WHERE id=?",(user_id,)).fetchone()
    if user and user["role"] != "admin":
        con.execute("DELETE FROM order_items WHERE order_id IN (SELECT id FROM orders WHERE user_id=?)",(user_id,))
        con.execute("DELETE FROM orders WHERE user_id=?",(user_id,))
        con.execute("DELETE FROM users WHERE id=?",(user_id,))
        con.commit()
        flash("User and their order records deleted.", "success")
    con.close()
    return redirect(url_for("admin")+"#users")

@app.route("/health")
def health():
    return jsonify(status="healthy")

@app.route("/metrics")
def metrics():
    con=db()
    users=con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    orders=con.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    con.close()
    return f"quickbite_users {users}\nquickbite_orders {orders}\n", 200, {"Content-Type":"text/plain; version=0.0.4"}

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)))
