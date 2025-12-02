from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    session,
    redirect,
    url_for,
)
from flask_cors import CORS
import bcrypt
import os
from datetime import datetime, timedelta

from common.mongodb_connection import MongoConnection
from common.session_mannager import SessionManager
from common.auth_middleware import auth_required
from common.login_manager import LoginManager
from bson import ObjectId
from werkzeug.utils import secure_filename

from config import MONGODB_CONNECTION_STRING, MONGODB_DATABASE_NAME
from models.stock_model import stock_in, stock_out

# ======================================================
# INIT
# ======================================================
app = Flask(__name__, template_folder="templates", static_folder="Static")
app.secret_key = "webix_demo_secret"
CORS(app, supports_credentials=True)

# GUNAKAN DB YANG SUDAH KAMU PAKAI SEBELUMNYA
# mongo = MongoConnection("mongodb://localhost:27017/", "warehouse_db")
mongo = MongoConnection(MONGODB_CONNECTION_STRING, MONGODB_DATABASE_NAME)
auth_mongo = MongoConnection(MONGODB_CONNECTION_STRING, MONGODB_DATABASE_NAME)

session_manager = SessionManager()
login_manager = LoginManager(mongo, "users")

COLLECTION = "master_product"
CATEGORY_COLLECTION = "master_category"
BRAND_COLLECTION = "master_brand"
STOCK_MOVEMENTS_COLLECTION = "stock_movements"

# ======================================================
# UPLOAD IMAGE CONFIG
# ======================================================
UPLOAD_FOLDER = os.path.join("Static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/api/upload-image", methods=["POST"])
@auth_required()
def upload_image():
    if "file" not in request.files:
        return jsonify({"status": False, "message": "Tidak ada file"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"status": False, "message": "Nama file kosong"}), 400

    if not allowed_file(file.filename):
        return jsonify({"status": False, "message": "Tipe file tidak diizinkan"}), 400

    filename = secure_filename(file.filename)
    save_path = os.path.join(UPLOAD_FOLDER, filename)
    file.save(save_path)

    file_url = url_for("static", filename=f"uploads/{filename}", _external=False)

    return jsonify(
        {
            "status": True,
            "message": "Upload berhasil",
            "url": file_url,
        }
    ), 200


# ======================================================
# LOGIN / LOGOUT
# ======================================================
@app.route("/login", methods=["GET"])
def login_form():
    return render_template("login.html")


@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json() or {}
    username = data.get("username")
    password = data.get("password")

    user_data = login_manager.authenticate_user(username, password)
    if not user_data:
        return jsonify({"success": False, "message": "Username / Password salah"}), 401

    token = session_manager.generate_token(**user_data)

    response = jsonify(
        {
            "success": True,
            "message": "Login berhasil!",
            "token": token,
            "role": user_data["role"],
            "username": user_data["username"],
        }
    )
    response.set_cookie(
        "token",
        token,
        httponly=True,
        samesite="Lax",
        path="/",
    )

    session["username"] = user_data["username"]
    session["role"] = user_data["role"]

    return response, 200


@app.route("/logout")
def logout():
    session.clear()
    response = redirect("/login")
    response.set_cookie("token", "", expires=0)
    return response


# ======================================================
# DASHBOARD PAGE (HTML)
# ======================================================
@app.route("/admin")
def admin_dashboard():
    check = login_manager.check_admin()
    if check:
        return check
    return render_template("index.html", username=session.get("username"))


@app.route("/home")
def user_dashboard():
    check = login_manager.check_login()
    if check:
        return check
    return render_template("dashboard.html", username=session.get("username"))


@app.route("/")
def index():
    return redirect("/login")


# ======================================================
# PRODUCTS API
# ======================================================
@app.route("/api/products", methods=["GET"])
@auth_required()
def get_products():
    data = mongo.find(COLLECTION, {}, multi=True)
    # data: {"status": True/False, "data": [...]}
    return jsonify(data), 200


@app.route("/api/products", methods=["POST"])
@auth_required(role="admin")
def add_product():
    data = request.get_json() or {}
    result = mongo.insert(COLLECTION, data)
    return jsonify(result), 201


@app.route("/api/products/<id>", methods=["PUT"])
@auth_required(role="admin")
def update_product(id):
    data = request.get_json() or {}
    try:
        oid = ObjectId(id)
        result = mongo.update(COLLECTION, {"_id": oid}, {"$set": data})
        return jsonify(result), 200
    except Exception as e:
        return jsonify({"status": False, "message": str(e)}), 400


@app.route("/api/products/<id>", methods=["DELETE"])
@auth_required(role="admin")
def delete_product(id):
    try:
        oid = ObjectId(id)
        result = mongo.delete(COLLECTION, {"_id": oid})
        return jsonify(result), 200
    except Exception as e:
        return jsonify({"status": False, "message": str(e)}), 400


# ======================================================
# CATEGORY API
# ======================================================
@app.route("/api/categories", methods=["GET"])
@auth_required()
def get_categories():
    data = mongo.find(CATEGORY_COLLECTION, {}, multi=True)
    return jsonify(data), 200


@app.route("/api/categories", methods=["POST"])
@auth_required(role="admin")
def add_category():
    data = request.get_json() or {}
    result = mongo.insert(CATEGORY_COLLECTION, data)
    return jsonify(result), 201


@app.route("/api/categories/<id>", methods=["PUT"])
@auth_required(role="admin")
def update_category(id):
    data = request.get_json() or {}
    try:
        oid = ObjectId(id)
        result = mongo.update(CATEGORY_COLLECTION, {"_id": oid}, {"$set": data})
        return jsonify(result), 200
    except Exception as e:
        return jsonify({"status": False, "message": str(e)}), 400


@app.route("/api/categories/<id>", methods=["DELETE"])
@auth_required(role="admin")
def delete_category(id):
    try:
        oid = ObjectId(id)
        result = mongo.delete(CATEGORY_COLLECTION, {"_id": oid})
        return jsonify(result), 200
    except Exception as e:
        return jsonify({"status": False, "message": str(e)}), 400


# ======================================================
# BRAND API
# ======================================================
@app.route("/api/brands", methods=["GET"])
@auth_required()
def get_brands():
    data = mongo.find(BRAND_COLLECTION, {}, multi=True)
    return jsonify(data), 200


@app.route("/api/brands/<id>", methods=["GET"])
@auth_required()
def get_brand_by_id(id):
    try:
        oid = ObjectId(id)
        data = mongo.find(BRAND_COLLECTION, {"_id": oid}, multi=False)
        return jsonify(data), 200
    except Exception as e:
        return jsonify({"status": False, "message": str(e)}), 400


@app.route("/api/brands", methods=["POST"])
@auth_required(role="admin")
def add_brand():
    data = request.get_json() or {}
    nama = data.get("nama", "")
    if not nama:
        return jsonify({"status": False, "message": "Nama brand wajib diisi"}), 400

    data["slug"] = nama.lower().replace(" ", "-")
    result = mongo.insert(BRAND_COLLECTION, data)
    return jsonify(result), 201


@app.route("/api/brands/<id>", methods=["PUT"])
@auth_required(role="admin")
def update_brand(id):
    data = request.get_json() or {}
    if "nama" in data:
        data["slug"] = data["nama"].lower().replace(" ", "-")
    try:
        oid = ObjectId(id)
        result = mongo.update(BRAND_COLLECTION, {"_id": oid}, {"$set": data})
        return jsonify(result), 200
    except Exception as e:
        return jsonify({"status": False, "message": str(e)}), 400


@app.route("/api/brands/<id>", methods=["DELETE"])
@auth_required(role="admin")
def delete_brand(id):
    try:
        oid = ObjectId(id)
        result = mongo.delete(BRAND_COLLECTION, {"_id": oid})
        return jsonify(result), 200
    except Exception as e:
        return jsonify({"status": False, "message": str(e)}), 400


# ======================================================
# STOCK MOVEMENT API (IN / OUT)
# ======================================================
@app.route("/api/stock-in", methods=["POST"])
@auth_required(role="admin")
def api_stock_in():
    data = request.get_json() or {}
    product_id = data.get("product_id")
    qty = data.get("qty")
    note = data.get("note", "")

    if not product_id or qty is None:
        return jsonify({"status": False, "message": "product_id dan qty wajib diisi"}), 400

    try:
        qty = int(qty)
        if qty <= 0:
            raise ValueError()
    except Exception:
        return jsonify({"status": False, "message": "qty harus angka dan > 0"}), 400

    result = stock_in(product_id, qty, note)
    status_code = 200 if result.get("status") else 400
    return jsonify(result), status_code


@app.route("/api/stock-out", methods=["POST"])
@auth_required(role="admin")
def api_stock_out():
    data = request.get_json() or {}
    product_id = data.get("product_id")
    qty = data.get("qty")
    note = data.get("note", "")

    if not product_id or qty is None:
        return jsonify({"status": False, "message": "product_id dan qty wajib diisi"}), 400

    try:
        qty = int(qty)
        if qty <= 0:
            raise ValueError()
    except Exception:
        return jsonify({"status": False, "message": "qty harus angka dan > 0"}), 400

    result = stock_out(product_id, qty, note)
    status_code = 200 if result.get("status") else 400
    return jsonify(result), status_code


# ======================================================
# STOCK HISTORY API
# ======================================================
@app.route("/api/stock-history", methods=["GET"])
@auth_required()
def stock_history():
    """
    ?type=IN / OUT / (kosong = semua)
    ?limit=5 (opsional, untuk dashboard)
    """
    movement_type = request.args.get("type", "").upper()
    limit = request.args.get("limit", type=int)

    query = {}
    if movement_type in ("IN", "OUT"):
        query["movement_type"] = movement_type

    res = mongo.find(STOCK_MOVEMENTS_COLLECTION, query, multi=True)
    if not res.get("status"):
        return jsonify({"status": False, "message": "Gagal mengambil data"}), 500

    movements = res.get("data", []) or []

    # sort by created_at desc
    def sort_key(doc):
        val = doc.get("created_at")
        if isinstance(val, datetime):
            return val
        return datetime.min

    movements.sort(key=sort_key, reverse=True)

    if limit:
        movements = movements[:limit]

    # ambil semua produk untuk mapping nama
    prod_res = mongo.find(COLLECTION, {}, multi=True)
    products = prod_res.get("data", []) if prod_res.get("status") else []
    product_lookup = {str(p["_id"]): p for p in products if "_id" in p}

    cleaned_rows = []
    for doc in movements:
        row = dict(doc)

        pid_obj = row.get("product_id")
        pid_str = str(pid_obj) if pid_obj else ""
        prod = product_lookup.get(pid_str)

        if prod:
            row["product_name"] = (
                prod.get("nama_produk")
                or prod.get("name")
                or prod.get("product_name")
                or prod.get("nama")
                or prod.get("kode_produk")
                or "-"
            )
            row["kode_produk"] = prod.get("kode_produk", "")
        else:
            row["product_name"] = "-"
            row["kode_produk"] = ""

        if isinstance(row.get("_id"), ObjectId):
            row["_id"] = str(row["_id"])
        row["product_id"] = pid_str

        created_at = row.get("created_at")
        if isinstance(created_at, datetime):
            row["created_at"] = created_at.isoformat()
        elif created_at:
            row["created_at"] = str(created_at)
        else:
            row["created_at"] = ""

        cleaned_rows.append(row)

    return jsonify({"status": True, "data": cleaned_rows}), 200


# ======================================================
# LAPORAN STOK (PER PRODUK)
# ======================================================
@app.route("/api/stock-report", methods=["GET"])
@auth_required()
def stock_report():
    res = mongo.find(COLLECTION, {}, multi=True)
    if not res.get("status"):
        return jsonify({"status": False, "message": "Gagal mengambil data produk"}), 500

    rows = res.get("data", []) or []
    report = []

    for p in rows:
        try:
            stok = int(p.get("stok", 0) or 0)
        except Exception:
            stok = 0
        try:
            stok_min = int(p.get("stok_minimum", 0) or 0)
        except Exception:
            stok_min = 0

        if stok <= 0:
            status = "HABIS"
        elif stok_min > 0 and stok < stok_min:
            status = "RENDAH"
        else:
            status = "AMAN"

        report.append(
            {
                "_id": str(p.get("_id")),
                "kode_produk": p.get("kode_produk", ""),
                "nama_produk": p.get("nama_produk", ""),
                "kategori": p.get("kategori", ""),
                "brand": p.get("brand", ""),
                "stok": stok,
                "stok_minimum": stok_min,
                "status": status,
                "harga": p.get("harga", 0),
            }
        )

    return jsonify({"status": True, "data": report}), 200


# ======================================================
# DASHBOARD SUMMARY (UNTUK KARTU)
# ======================================================
@app.route("/api/dashboard-summary", methods=["GET"])
@auth_required()
def dashboard_summary():
    """
    Ringkasan untuk dashboard:
    - total_products
    - total_stock
    - total_in (qty barang masuk dalam range)
    - total_out (qty barang keluar dalam range)
    - low_stock
    - out_of_stock
    """
    range_param = request.args.get("range", "today")
    start = request.args.get("start")
    end = request.args.get("end")

    now = datetime.utcnow()

    # Hitung range tanggal
    if range_param == "today":
        date_from = now.replace(hour=0, minute=0, second=0, microsecond=0)
        date_to = now
    elif range_param == "7":
        date_from = now - timedelta(days=7)
        date_to = now
    elif range_param == "30":
        date_from = now - timedelta(days=30)
        date_to = now
    elif range_param == "all":
        date_from = datetime(1970, 1, 1)
        date_to = now
    elif range_param == "custom" and start and end:
        try:
            date_from = datetime.fromisoformat(start)
            date_to = datetime.fromisoformat(end) + timedelta(days=1)
        except Exception:
            date_from = datetime(1970, 1, 1)
            date_to = now
    else:
        date_from = now.replace(hour=0, minute=0, second=0, microsecond=0)
        date_to = now

    # Data produk
    prod_res = mongo.find(COLLECTION, {}, multi=True)
    if not prod_res.get("status"):
        return jsonify({"status": False, "message": "Gagal ambil data produk"}), 500

    products = prod_res.get("data", []) or []
    total_products = len(products)

    total_stock = 0
    low_stock_count = 0
    out_of_stock_count = 0

    for p in products:
        try:
            stok = int(p.get("stok", 0) or 0)
        except Exception:
            stok = 0
        try:
            stok_min = int(p.get("stok_minimum", 0) or 0)
        except Exception:
            stok_min = 0

        total_stock += stok

        if stok <= 0:
            out_of_stock_count += 1
        elif stok_min > 0 and stok < stok_min:
            low_stock_count += 1

    # Data pergerakan stok
    query = {
        "created_at": {"$gte": date_from, "$lte": date_to}
    }
    mov_res = mongo.find(STOCK_MOVEMENTS_COLLECTION, query, multi=True)
    total_in_tx = 0
    total_out_tx = 0

    if mov_res.get("status"):
        for m in mov_res.get("data", []) or []:
            mtype = (m.get("movement_type") or "").upper()
            if mtype == "IN":
                total_in_tx += 1
            elif mtype == "OUT":
                total_out_tx += 1

    return (
        jsonify(
            {
                "status": True,
                "data": {
                    "total_products": total_products,
                    "total_stock": total_stock,
                    "total_in": total_in_tx,      # jumlah transaksi IN
                    "total_out": total_out_tx,    # jumlah transaksi OUT
                    "low_stock": low_stock_count,
                    "out_of_stock": out_of_stock_count,
                },
            }
        ),
        200,
    )

    return (
        jsonify(
            {
                "status": True,
                "data": {
                    "total_products": total_products,
                    "total_stock": total_stock,
                    "total_in": total_in_qty,
                    "total_out": total_out_qty,
                    "low_stock": low_stock_count,
                    "out_of_stock": out_of_stock_count,
                },
            }
        ),
        200,
    )


# ======================================================
# MAIN
# ======================================================
if __name__ == "__main__":
    app.run(debug=True)
