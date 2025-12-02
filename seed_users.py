from pymongo import MongoClient
import bcrypt

# === KONEKSI ATLAS ===
client = MongoClient("mongodb+srv://672023059:Timang2809@kapita-selekta.qcyjgk2.mongodb.net/")
db = client["warehouse_db"]
users = db["users"]

print("🔗 Menghubungkan ke MongoDB Atlas...")

# Hapus user lama jika ada
print("🗑  Menghapus user lama...")
users.delete_many({})

# Hash password baru
password = "admin"
hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())

# Insert user admin
print("➕ Menambahkan user admin baru...")
users.insert_one({
    "username": "admin",
    "password": hashed,
    "role": "admin"
})

print("✅ User admin berhasil dibuat!")
print("➡ Username: admin")
print("➡ Password: admin")
