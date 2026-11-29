"""Sistem Informasi Toko Hewan Peliharaan (Flask + SQLite)
Role: admin, karyawan, pelanggan  |  RBAC via decorator role_required
"""
import os, sqlite3, secrets, random
from datetime import datetime
from functools import wraps
from flask import (Flask, g, render_template, request, redirect, url_for,
                   session, flash, abort, send_from_directory)
from werkzeug.security import generate_password_hash, check_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get(
    "DB_PATH",
    "/tmp/petshop.db" if os.environ.get("VERCEL") else os.path.join(BASE, "petshop.db"),
)
app = Flask(__name__, static_folder=None)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

@app.route("/static/<path:filename>")
def static_assets(filename):
    return send_from_directory(os.path.join(BASE, "public", "static"), filename)

HEWAN = ["Kucing", "Anjing", "Ikan", "Burung", "Hamster", "Kelinci", "Reptil"]
STATUS = ["Menunggu", "Dikonfirmasi", "Selesai", "Dibatalkan"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 username TEXT UNIQUE NOT NULL,
 password_hash TEXT NOT NULL,
 nama TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('admin','karyawan','pelanggan')),
 created_at TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE IF NOT EXISTS employees(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 user_id INTEGER UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 nip TEXT UNIQUE NOT NULL, jabatan TEXT, telepon TEXT, alamat TEXT);
CREATE TABLE IF NOT EXISTS products(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 kode TEXT UNIQUE NOT NULL, nama TEXT NOT NULL, merek TEXT,
 hewan TEXT NOT NULL, berat TEXT,
 harga INTEGER NOT NULL CHECK(harga>=0),
 stok INTEGER NOT NULL CHECK(stok>=0), deskripsi TEXT);
CREATE TABLE IF NOT EXISTS orders(
 id INTEGER PRIMARY KEY AUTOINCREMENT, kode TEXT UNIQUE NOT NULL,
 user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 total INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'Menunggu',
 dicek_oleh INTEGER REFERENCES users(id) ON DELETE SET NULL,
 created_at TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE IF NOT EXISTS order_items(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
 product_id INTEGER REFERENCES products(id) ON DELETE SET NULL,
 nama TEXT NOT NULL, harga INTEGER NOT NULL, qty INTEGER NOT NULL);
"""

# kode, nama, merek, hewan, berat, harga, stok, deskripsi
SEED_PRODUCTS = [
 ("KC001","Whiskas Adult Tuna","Whiskas","Kucing","1.2 kg",62000,40,"Makanan kering kucing dewasa rasa tuna"),
 ("KC002","Whiskas Adult Mackerel","Whiskas","Kucing","1.2 kg",62000,35,"Makanan kering kucing dewasa rasa makerel"),
 ("KC003","Whiskas Junior Ocean Fish","Whiskas","Kucing","1.1 kg",65000,30,"Untuk anak kucing 2-12 bulan"),
 ("KC004","Me-O Adult Tuna","Me-O","Kucing","1.2 kg",58000,45,"Makanan kering kucing dewasa rasa tuna"),
 ("KC005","Me-O Kitten Ocean Fish","Me-O","Kucing","1.1 kg",60000,25,"Nutrisi untuk anak kucing"),
 ("KC006","Royal Canin Kitten","Royal Canin","Kucing","2 kg",285000,12,"Pakan premium anak kucing 4-12 bulan"),
 ("KC007","Royal Canin Persian Adult","Royal Canin","Kucing","2 kg",295000,10,"Khusus kucing Persia dewasa"),
 ("KC008","Pro Plan Adult Chicken","Pro Plan","Kucing","1.5 kg",210000,14,"Pakan premium kucing dewasa ayam"),
 ("KC009","Bolt Tuna Cat Food","Bolt","Kucing","800 g",32000,50,"Pakan kucing ekonomis rasa tuna"),
 ("KC010","Cuties Adult Cat Tuna","Cuties","Kucing","1 kg",38000,28,"Pakan kucing dewasa rasa tuna"),
 ("AN001","Pedigree Adult Beef","Pedigree","Anjing","1.5 kg",72000,30,"Makanan kering anjing dewasa rasa daging sapi"),
 ("AN002","Pedigree Puppy Chicken","Pedigree","Anjing","1.5 kg",75000,22,"Makanan anak anjing rasa ayam"),
 ("AN003","Royal Canin Mini Adult","Royal Canin","Anjing","2 kg",270000,10,"Ras kecil dewasa"),
 ("AN004","Royal Canin Maxi Adult","Royal Canin","Anjing","4 kg",480000,8,"Ras besar dewasa"),
 ("AN005","Beneful Original","Beneful","Anjing","1.4 kg",95000,15,"Makanan anjing dewasa dengan sayuran"),
 ("AN006","Pro Plan Puppy Chicken","Pro Plan","Anjing","3 kg",390000,9,"Pakan premium anak anjing"),
 ("IK001","Tetra Min Flakes","Tetra","Ikan","52 g",48000,25,"Pakan serpihan ikan hias tropis"),
 ("IK002","Tetra Bits Complete","Tetra","Ikan","93 g",85000,18,"Pakan butiran ikan hias"),
 ("IK003","Hikari Cichlid Gold","Hikari","Ikan","250 g",165000,12,"Pakan apung ikan cichlid"),
 ("IK004","Taiyo Pluss Arowana","Taiyo","Ikan","100 g",35000,30,"Pakan pelet ikan arwana dan predator"),
 ("IK005","Pokka Fish Food Koi","Pokka","Ikan","500 g",55000,20,"Pelet ikan koi dan mas koki"),
 ("BR001","Biji Kenari Premium","Vitapet","Burung","500 g",42000,25,"Pakan biji-bijian burung kenari"),
 ("BR002","Pakan Lovebird Mix","Vitapet","Burung","500 g",45000,20,"Campuran biji untuk lovebird"),
 ("BR003","Pakan Burung Parkit","Vitakraft","Burung","500 g",68000,14,"Menu lengkap burung parkit"),
 ("HM001","Hamster Food Mix","Vitakraft","Hamster","400 g",52000,18,"Campuran biji dan sayuran kering untuk hamster"),
 ("HM002","Hamster Pellet Complete","Kaytee","Hamster","500 g",74000,12,"Pelet lengkap hamster dan tikus kecil"),
 ("KL001","Pellet Kelinci Rabbit Food","Vitapet","Kelinci","1 kg",55000,22,"Pelet harian kelinci"),
 ("KL002","Oxbow Timothy Hay","Oxbow","Kelinci","500 g",125000,10,"Rumput timothy kering untuk kelinci"),
 ("RP001","Repto Min Turtle Food","Tetra","Reptil","100 g",58000,15,"Pakan kura-kura dan reptil air"),
 ("RP002","Zoo Med Box Turtle Food","Zoo Med","Reptil","255 g",98000,9,"Pakan kura-kura darat/box turtle"),
]

# ---------------------------------------------------------------- DB
def get_db():
    if "db" not in g:
        os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db

@app.teardown_appcontext
def close_db(_):
    db = g.pop("db", None)
    if db:
        db.close()

def q(sql, args=(), one=False):
    cur = get_db().execute(sql, args)
    rows = cur.fetchall()
    return (rows[0] if rows else None) if one else rows

def init_db():
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(SCHEMA)
    if not db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
        users = [("admin", os.environ.get("ADMIN_PASSWORD", "admin123"), "Administrator", "admin"),
                 ("karyawan", os.environ.get("STAFF_PASSWORD", "karyawan123"), "Budi Karyawan", "karyawan"),
                 ("pelanggan","pelanggan123","Siti Pelanggan","pelanggan")]
        for u, p, n, r in users:
            db.execute("INSERT INTO users(username,password_hash,nama,role) VALUES(?,?,?,?)",
                       (u, generate_password_hash(p), n, r))
        uid = db.execute("SELECT id FROM users WHERE username='karyawan'").fetchone()[0]
        db.execute("INSERT INTO employees(user_id,nip,jabatan,telepon,alamat) VALUES(?,?,?,?,?)",
                   (uid, "EMP001", "Kasir & Staf Gudang", "081234567890", "Pamulang, Tangerang Selatan"))
        db.executemany("INSERT INTO products(kode,nama,merek,hewan,berat,harga,stok,deskripsi) VALUES(?,?,?,?,?,?,?,?)",
                       SEED_PRODUCTS)
    db.commit()
    db.close()

# ---------------------------------------------------------------- auth / RBAC / CSRF
@app.before_request
def load_user():
    g.user = None
    if "uid" in session:
        g.user = q("SELECT * FROM users WHERE id=?", (session["uid"],), one=True)
        if not g.user:
            session.clear()
    if request.method == "POST":
        if not secrets.compare_digest(request.form.get("csrf_token", ""), session.get("csrf", "x")):
            abort(400, "Token CSRF tidak valid. Muat ulang halaman.")

def role_required(*roles):
    def deco(f):
        @wraps(f)
        def wrapper(*a, **kw):
            if not g.user:
                flash("Silakan login terlebih dahulu.", "warn")
                return redirect(url_for("login"))
            if g.user["role"] not in roles:
                abort(403)
            return f(*a, **kw)
        return wrapper
    return deco

@app.context_processor
def inject():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    cart_n = sum(session.get("cart", {}).values())
    return dict(csrf_token=lambda: session["csrf"], me=g.get("user"), cart_n=cart_n,
                HEWAN=HEWAN, STATUS=STATUS)

@app.template_filter("rp")
def rp(v):
    return "Rp " + f"{int(v):,}".replace(",", ".")

@app.errorhandler(403)
def e403(e):
    return render_template("error.html", code=403, msg="Anda tidak punya hak akses ke halaman ini (RBAC)."), 403

@app.errorhandler(404)
def e404(e):
    return render_template("error.html", code=404, msg="Halaman tidak ditemukan."), 404

@app.errorhandler(400)
def e400(e):
    return render_template("error.html", code=400, msg=getattr(e, "description", "Permintaan tidak valid.")), 400

HOME = {"admin": "admin_dashboard", "karyawan": "staff_dashboard", "pelanggan": "shop"}

@app.route("/")
def index():
    if g.user:
        return redirect(url_for(HOME[g.user["role"]]))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("index"))
    if request.method == "POST":
        u = q("SELECT * FROM users WHERE username=?", (request.form["username"].strip(),), one=True)
        if u and check_password_hash(u["password_hash"], request.form["password"]):
            session.clear()
            session["uid"] = u["id"]
            session["csrf"] = secrets.token_hex(16)
            flash(f"Selamat datang, {u['nama']}!", "ok")
            return redirect(url_for("index"))
        flash("Username atau password salah.", "err")
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("index"))
    if request.method == "POST":
        f = request.form
        username, nama, pw = f["username"].strip(), f["nama"].strip(), f["password"]
        if not username or not nama or len(pw) < 6:
            flash("Semua kolom wajib diisi dan password minimal 6 karakter.", "err")
        elif q("SELECT 1 FROM users WHERE username=?", (username,), one=True):
            flash("Username sudah dipakai.", "err")
        else:
            get_db().execute("INSERT INTO users(username,password_hash,nama,role) VALUES(?,?,?,'pelanggan')",
                             (username, generate_password_hash(pw), nama))
            get_db().commit()
            flash("Registrasi berhasil, silakan login.", "ok")
            return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))

# ---------------------------------------------------------------- ADMIN : kelola user (CRUD #1)
@app.route("/admin")
@role_required("admin")
def admin_dashboard():
    stats = {r["role"]: r["n"] for r in q("SELECT role, COUNT(*) n FROM users GROUP BY role")}
    return render_template("admin/dashboard.html", stats=stats,
                           n_products=q("SELECT COUNT(*) n FROM products", one=True)["n"],
                           n_orders=q("SELECT COUNT(*) n FROM orders", one=True)["n"])

@app.route("/admin/users")
@role_required("admin")
def users_list():
    kw = request.args.get("q", "").strip()
    rows = q("SELECT * FROM users WHERE username LIKE ? OR nama LIKE ? ORDER BY id",
             (f"%{kw}%", f"%{kw}%"))
    return render_template("admin/users.html", rows=rows, kw=kw)

@app.route("/admin/users/new", methods=["GET", "POST"])
@app.route("/admin/users/<int:uid>/edit", methods=["GET", "POST"])
@role_required("admin")
def user_form(uid=None):
    u = q("SELECT * FROM users WHERE id=?", (uid,), one=True) if uid else None
    if uid and not u:
        abort(404)
    if request.method == "POST":
        f = request.form
        username, nama, pw = f["username"].strip(), f["nama"].strip(), f.get("password", "")
        role = u["role"] if (u and u["role"] == "karyawan") else f.get("role", "pelanggan")
        if role not in ("admin", "pelanggan", "karyawan"):
            abort(400)
        if u and u["id"] == g.user["id"]:
            role = "admin"  # admin tidak bisa menurunkan dirinya sendiri
        err = None
        if not username or not nama:
            err = "Username dan nama wajib diisi."
        elif not u and len(pw) < 6:
            err = "Password minimal 6 karakter."
        elif u is None and role == "karyawan":
            err = "Akun karyawan dibuat lewat menu Data Karyawan."
        elif q("SELECT 1 FROM users WHERE username=? AND id IS NOT ?", (username, uid), one=True):
            err = "Username sudah dipakai."
        if err:
            flash(err, "err")
        else:
            db = get_db()
            if u:
                db.execute("UPDATE users SET username=?, nama=?, role=? WHERE id=?", (username, nama, role, uid))
                if pw:
                    db.execute("UPDATE users SET password_hash=? WHERE id=?", (generate_password_hash(pw), uid))
            else:
                db.execute("INSERT INTO users(username,password_hash,nama,role) VALUES(?,?,?,?)",
                           (username, generate_password_hash(pw), nama, role))
            db.commit()
            flash("Data user disimpan.", "ok")
            return redirect(url_for("users_list"))
    return render_template("admin/user_form.html", u=u)

@app.route("/admin/users/<int:uid>/delete", methods=["POST"])
@role_required("admin")
def user_delete(uid):
    if uid == g.user["id"]:
        flash("Anda tidak bisa menghapus akun sendiri.", "err")
    else:
        get_db().execute("DELETE FROM users WHERE id=?", (uid,))
        get_db().commit()
        flash("User dihapus.", "ok")
    return redirect(url_for("users_list"))

# ---------------------------------------------------------------- ADMIN : data karyawan (CRUD #2)
@app.route("/admin/employees")
@role_required("admin")
def emp_list():
    rows = q("""SELECT e.*, u.username, u.nama FROM employees e
                JOIN users u ON u.id=e.user_id ORDER BY e.id""")
    return render_template("admin/employees.html", rows=rows)

@app.route("/admin/employees/new", methods=["GET", "POST"])
@app.route("/admin/employees/<int:eid>/edit", methods=["GET", "POST"])
@role_required("admin")
def emp_form(eid=None):
    e = q("SELECT e.*, u.username, u.nama FROM employees e JOIN users u ON u.id=e.user_id WHERE e.id=?",
          (eid,), one=True) if eid else None
    if eid and not e:
        abort(404)
    if request.method == "POST":
        f = request.form
        username, nama, pw = f["username"].strip(), f["nama"].strip(), f.get("password", "")
        nip = f["nip"].strip()
        err = None
        if not (username and nama and nip):
            err = "Username, nama, dan NIP wajib diisi."
        elif not e and len(pw) < 6:
            err = "Password minimal 6 karakter."
        elif q("SELECT 1 FROM users WHERE username=? AND id IS NOT ?", (username, e["user_id"] if e else None), one=True):
            err = "Username sudah dipakai."
        elif q("SELECT 1 FROM employees WHERE nip=? AND id IS NOT ?", (nip, eid), one=True):
            err = "NIP sudah terdaftar."
        if err:
            flash(err, "err")
        else:
            db = get_db()
            if e:
                db.execute("UPDATE users SET username=?, nama=? WHERE id=?", (username, nama, e["user_id"]))
                if pw:
                    db.execute("UPDATE users SET password_hash=? WHERE id=?", (generate_password_hash(pw), e["user_id"]))
                db.execute("UPDATE employees SET nip=?, jabatan=?, telepon=?, alamat=? WHERE id=?",
                           (nip, f["jabatan"], f["telepon"], f["alamat"], eid))
            else:
                cur = db.execute("INSERT INTO users(username,password_hash,nama,role) VALUES(?,?,?,'karyawan')",
                                 (username, generate_password_hash(pw), nama))
                db.execute("INSERT INTO employees(user_id,nip,jabatan,telepon,alamat) VALUES(?,?,?,?,?)",
                           (cur.lastrowid, nip, f["jabatan"], f["telepon"], f["alamat"]))
            db.commit()
            flash("Data karyawan disimpan.", "ok")
            return redirect(url_for("emp_list"))
    return render_template("admin/employee_form.html", e=e)

@app.route("/admin/employees/<int:eid>/delete", methods=["POST"])
@role_required("admin")
def emp_delete(eid):
    e = q("SELECT user_id FROM employees WHERE id=?", (eid,), one=True)
    if e:
        get_db().execute("DELETE FROM users WHERE id=?", (e["user_id"],))  # cascade ke employees
        get_db().commit()
        flash("Karyawan dan akunnya dihapus.", "ok")
    return redirect(url_for("emp_list"))

# ---------------------------------------------------------------- KARYAWAN : barang (CRUD #3) & pesanan
@app.route("/staff")
@role_required("karyawan")
def staff_dashboard():
    return render_template("staff/dashboard.html",
        n_products=q("SELECT COUNT(*) n FROM products", one=True)["n"],
        n_pending=q("SELECT COUNT(*) n FROM orders WHERE status='Menunggu'", one=True)["n"],
        low=q("SELECT * FROM products WHERE stok<=10 ORDER BY stok LIMIT 8"))

@app.route("/staff/products")
@role_required("karyawan")
def products_list():
    kw, hw = request.args.get("q", "").strip(), request.args.get("hewan", "")
    sql, args = "SELECT * FROM products WHERE (nama LIKE ? OR kode LIKE ? OR merek LIKE ?)", [f"%{kw}%"] * 3
    if hw:
        sql += " AND hewan=?"; args.append(hw)
    return render_template("staff/products.html", rows=q(sql + " ORDER BY hewan, nama", args), kw=kw, hw=hw)

@app.route("/staff/products/new", methods=["GET", "POST"])
@app.route("/staff/products/<int:pid>/edit", methods=["GET", "POST"])
@role_required("karyawan")
def product_form(pid=None):
    p = q("SELECT * FROM products WHERE id=?", (pid,), one=True) if pid else None
    if pid and not p:
        abort(404)
    if request.method == "POST":
        f = request.form
        try:
            harga, stok = int(f["harga"]), int(f["stok"])
            assert harga >= 0 and stok >= 0 and f["hewan"] in HEWAN
            kode, nama = f["kode"].strip(), f["nama"].strip()
            assert kode and nama
        except (ValueError, AssertionError, KeyError):
            flash("Input tidak valid: periksa kode, nama, harga, dan stok.", "err")
            return render_template("staff/product_form.html", p=p or f)
        if q("SELECT 1 FROM products WHERE kode=? AND id IS NOT ?", (kode, pid), one=True):
            flash("Kode barang sudah dipakai.", "err")
            return render_template("staff/product_form.html", p=p or f)
        vals = (kode, nama, f["merek"], f["hewan"], f["berat"], harga, stok, f["deskripsi"])
        db = get_db()
        if p:
            db.execute("UPDATE products SET kode=?,nama=?,merek=?,hewan=?,berat=?,harga=?,stok=?,deskripsi=? WHERE id=?",
                       vals + (pid,))
        else:
            db.execute("INSERT INTO products(kode,nama,merek,hewan,berat,harga,stok,deskripsi) VALUES(?,?,?,?,?,?,?,?)", vals)
        db.commit()
        flash("Data barang disimpan.", "ok")
        return redirect(url_for("products_list"))
    return render_template("staff/product_form.html", p=p)

@app.route("/staff/products/<int:pid>/delete", methods=["POST"])
@role_required("karyawan")
def product_delete(pid):
    get_db().execute("DELETE FROM products WHERE id=?", (pid,))
    get_db().commit()
    flash("Barang dihapus.", "ok")
    return redirect(url_for("products_list"))

@app.route("/staff/orders")
@role_required("karyawan")
def staff_orders():
    st = request.args.get("status", "")
    sql = "SELECT o.*, u.nama pelanggan FROM orders o JOIN users u ON u.id=o.user_id"
    args = []
    if st in STATUS:
        sql += " WHERE o.status=?"; args.append(st)
    return render_template("staff/orders.html", rows=q(sql + " ORDER BY o.id DESC", args), st=st)

def order_or_404(oid, owner=None):
    o = q("SELECT o.*, u.nama pelanggan, c.nama pengecek FROM orders o JOIN users u ON u.id=o.user_id "
          "LEFT JOIN users c ON c.id=o.dicek_oleh WHERE o.id=?", (oid,), one=True)
    if not o or (owner and o["user_id"] != owner):
        abort(404)
    return o, q("SELECT * FROM order_items WHERE order_id=?", (oid,))

@app.route("/staff/orders/<int:oid>")
@role_required("karyawan")
def staff_order_detail(oid):
    o, items = order_or_404(oid)
    return render_template("staff/order_detail.html", o=o, items=items)

@app.route("/staff/orders/<int:oid>/status", methods=["POST"])
@role_required("karyawan")
def staff_order_status(oid):
    o, items = order_or_404(oid)
    new = request.form["status"]
    allowed = {"Menunggu": ["Dikonfirmasi", "Dibatalkan"],
               "Dikonfirmasi": ["Selesai", "Dibatalkan"]}
    if new not in allowed.get(o["status"], []):
        flash("Perubahan status tidak diizinkan.", "err")
    else:
        db = get_db()
        if new == "Dibatalkan":  # kembalikan stok
            for it in items:
                if it["product_id"]:
                    db.execute("UPDATE products SET stok=stok+? WHERE id=?", (it["qty"], it["product_id"]))
        db.execute("UPDATE orders SET status=?, dicek_oleh=? WHERE id=?", (new, g.user["id"], oid))
        db.commit()
        flash(f"Status pesanan menjadi {new}.", "ok")
    return redirect(url_for("staff_order_detail", oid=oid))

@app.route("/staff/orders/<int:oid>/receipt")
@role_required("karyawan")
def receipt(oid):
    o, items = order_or_404(oid)
    if o["status"] == "Dibatalkan":
        flash("Struk tidak tersedia untuk pesanan dibatalkan.", "err")
        return redirect(url_for("staff_order_detail", oid=oid))
    return render_template("staff/receipt.html", o=o, items=items)

# ---------------------------------------------------------------- PELANGGAN : cari, keranjang, checkout
@app.route("/shop")
@role_required("pelanggan")
def shop():
    kw, hw = request.args.get("q", "").strip(), request.args.get("hewan", "")
    sql, args = "SELECT * FROM products WHERE (nama LIKE ? OR merek LIKE ?)", [f"%{kw}%"] * 2
    if hw in HEWAN:
        sql += " AND hewan=?"; args.append(hw)
    return render_template("shop/shop.html", rows=q(sql + " ORDER BY hewan, nama", args), kw=kw, hw=hw)

def cart_items():
    cart, items, total = session.get("cart", {}), [], 0
    for pid, qty in cart.items():
        p = q("SELECT * FROM products WHERE id=?", (int(pid),), one=True)
        if p:
            items.append((p, qty)); total += p["harga"] * qty
    return items, total

@app.route("/cart")
@role_required("pelanggan")
def cart():
    items, total = cart_items()
    return render_template("shop/cart.html", items=items, total=total)

@app.route("/cart/add/<int:pid>", methods=["POST"])
@role_required("pelanggan")
def cart_add(pid):
    p = q("SELECT * FROM products WHERE id=?", (pid,), one=True)
    if not p:
        abort(404)
    try:
        n = max(1, int(request.form.get("qty", 1)))
    except ValueError:
        n = 1
    cart = session.get("cart", {})
    cart[str(pid)] = min(cart.get(str(pid), 0) + n, p["stok"])
    if p["stok"] == 0:
        cart.pop(str(pid), None); flash("Stok habis.", "err")
    else:
        flash(f"{p['nama']} masuk keranjang.", "ok")
    session["cart"] = cart
    return redirect(request.referrer or url_for("shop"))

@app.route("/cart/update/<int:pid>", methods=["POST"])
@role_required("pelanggan")
def cart_update(pid):
    p = q("SELECT stok FROM products WHERE id=?", (pid,), one=True)
    cart = session.get("cart", {})
    try:
        n = int(request.form["qty"])
    except ValueError:
        n = 1
    if p and n > 0:
        cart[str(pid)] = min(n, p["stok"])
    else:
        cart.pop(str(pid), None)
    session["cart"] = cart
    return redirect(url_for("cart"))

@app.route("/cart/remove/<int:pid>", methods=["POST"])
@role_required("pelanggan")
def cart_remove(pid):
    cart = session.get("cart", {}); cart.pop(str(pid), None); session["cart"] = cart
    return redirect(url_for("cart"))

@app.route("/checkout", methods=["POST"])
@role_required("pelanggan")
def checkout():
    items, total = cart_items()
    if not items:
        flash("Keranjang kosong.", "err")
        return redirect(url_for("shop"))
    db = get_db()
    try:
        for p, qty in items:  # kurangi stok secara atomik
            cur = db.execute("UPDATE products SET stok=stok-? WHERE id=? AND stok>=?", (qty, p["id"], qty))
            if cur.rowcount == 0:
                raise ValueError(f"Stok {p['nama']} tidak mencukupi.")
        kode = "TRX" + datetime.now().strftime("%y%m%d%H%M%S") + str(random.randint(10, 99))
        cur = db.execute("INSERT INTO orders(kode,user_id,total) VALUES(?,?,?)", (kode, g.user["id"], total))
        for p, qty in items:
            db.execute("INSERT INTO order_items(order_id,product_id,nama,harga,qty) VALUES(?,?,?,?,?)",
                       (cur.lastrowid, p["id"], p["nama"], p["harga"], qty))
        db.commit()
    except ValueError as ex:
        db.rollback()
        flash(str(ex), "err")
        return redirect(url_for("cart"))
    session["cart"] = {}
    flash(f"Checkout berhasil! Kode pesanan {kode}.", "ok")
    return redirect(url_for("my_order_detail", oid=cur.lastrowid))

@app.route("/my-orders")
@role_required("pelanggan")
def my_orders():
    return render_template("shop/orders.html",
        rows=q("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC", (g.user["id"],)))

@app.route("/my-orders/<int:oid>")
@role_required("pelanggan")
def my_order_detail(oid):
    o, items = order_or_404(oid, owner=g.user["id"])
    return render_template("shop/order_detail.html", o=o, items=items)

init_db()
if __name__ == "__main__":
    app.run(debug=False, port=int(os.environ.get("PORT", 5000)))
