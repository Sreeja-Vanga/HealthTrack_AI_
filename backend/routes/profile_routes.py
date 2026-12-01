from flask import Blueprint, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash
from database.db import connection, iso
from services.auth import EMAIL_RE, login_required, valid_password

bp = Blueprint("profile", __name__, url_prefix="/api/profile")

def _get(c):
    u = c.q("SELECT user_id, full_name, email, created_at FROM users WHERE user_id = %s", (g.user_id,), one=True)
    n = c.q("SELECT COUNT(*) AS n FROM predictions WHERE user_id = %s", (g.user_id,), one=True)["n"]
    return {"id": u["user_id"], "full_name": u["full_name"], "email": u["email"],
            "created_at": iso(u["created_at"]), "assessment_count": n}

@bp.get("")
@login_required
def get_profile():
    with connection() as c:
        return jsonify(_get(c))

@bp.put("")
@login_required
def update_profile():
    d = request.get_json(silent=True) or {}
    with connection() as c:
        user = c.q("SELECT * FROM users WHERE user_id = %s", (g.user_id,), one=True)
        name = str(d.get("full_name", user["full_name"])).strip()
        email = str(d.get("email", user["email"])).strip().lower()
        if not name or not EMAIL_RE.match(email):
            return jsonify(error="Enter a name and a valid email address."), 400
        if c.q("SELECT user_id FROM users WHERE email = %s AND user_id <> %s", (email, g.user_id), one=True):
            return jsonify(error="That email address cannot be used."), 409
        pw_hash = user["password_hash"]
        if d.get("new_password"):
            if not check_password_hash(user["password_hash"], str(d.get("current_password", ""))):
                return jsonify(error="Current password is incorrect."), 400
            if not valid_password(d["new_password"]):
                return jsonify(error="New password must be at least 8 characters."), 400
            pw_hash = generate_password_hash(d["new_password"])
        c.x("UPDATE users SET full_name = %s, email = %s, password_hash = %s WHERE user_id = %s",
            (name, email, pw_hash, g.user_id))
        return jsonify(_get(c))
