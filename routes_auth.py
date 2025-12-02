from flask import Blueprint, request, jsonify
from common.mongodb_connection import MongoConnection
from config import MONGODB_CONNECTION_STRING, MONGODB_DATABASE_NAME
from common.session_mannager import SessionManager
import bcrypt

auth_bp = Blueprint('auth', __name__)
mongo = MongoConnection(MONGODB_CONNECTION_STRING, MONGODB_DATABASE_NAME)
session_manager = SessionManager()

COLLECTION = "users"

@auth_bp.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get("username")
    password = data.get("password")

    user = mongo.find_one(COLLECTION, {"username": username})
    if not user:
        return jsonify({"success": False, "message": "User tidak ditemukan"}), 404

    if not bcrypt.checkpw(password.encode('utf-8'), user['password']):
        return jsonify({"success": False, "message": "Password salah"}), 401

    token = session_manager.generate_token(username=username, role=user.get("role", "user"))

    return jsonify({
        "success": True,
        "message": "Login berhasil",
        "token": token,
        "role": user.get("role", "user"),
        "username": username
    })
