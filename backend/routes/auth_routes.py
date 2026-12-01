from flask import Blueprint, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash
from database.db import connection
from services.auth import EMAIL_RE, make_token, valid_password

bp = Blueprint("auth", __name__, url_prefix="/api/auth")

def _user_json(u):
    return {"id": u["user_id"], "full_name": u["full_name"], "email": u["email"]}

@bp.post("/register")
def register():
    d = request.get_json(silent=True) or {}
    name, email = str(d.get("full_name", "")).strip(), str(d.get("email", "")).strip().lower()
    pw, confirm = d.get("password"), d.get("confirm_password")
    if not name or not EMAIL_RE.match(email):
        return jsonify(error="Enter your full name and a valid email address."), 400
    if not valid_password(pw):
        return jsonify(error="Password must be at least 8 characters."), 400
    if pw != confirm:
        return jsonify(error="Passwords do not match."), 400
    with connection() as c:
        if c.q("SELECT user_id FROM users WHERE email = %s", (email,), one=True):
            return jsonify(error="Could not create the account. Try logging in instead."), 409
        uid = c.x("INSERT INTO users (full_name, email, password_hash) VALUES (%s, %s, %s)",
                  (name, email, generate_password_hash(pw)))
        user = c.q("SELECT * FROM users WHERE user_id = %s", (uid,), one=True)
    return jsonify(token=make_token(uid), user=_user_json(user)), 201

@bp.post("/login")
def login():
    d = request.get_json(silent=True) or {}
    email, pw = str(d.get("email", "")).strip().lower(), d.get("password")
    if not email or not isinstance(pw, str) or not pw:
        return jsonify(error="Enter your email and password."), 400
    with connection() as c:
        user = c.q("SELECT * FROM users WHERE email = %s", (email,), one=True)
    if not user or not check_password_hash(user["password_hash"], pw):
        return jsonify(error="Email or password is incorrect."), 401
    return jsonify(token=make_token(user["user_id"]), user=_user_json(user))
