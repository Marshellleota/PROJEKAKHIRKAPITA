from pymongo import MongoClient

uri = "mongodb+srv://672023059:Timang2809@kapita-selekta.qcyjgk2.mongodb.net/?retryWrites=true&w=majority&appName=kapita-selekta"
client = MongoClient(uri)

try:
    client.admin.command('ping')
    print("✅ Koneksi MongoDB Atlas berhasil!")
except Exception as e:
    print("❌ Gagal konek:", e)


# from pymongo import MongoClient

# client = MongoClient("mongodb+srv://672023059:Timang2809@kapita-selekta.qcyjgk2.mongodb.net/")
# print(client.list_database_names())
