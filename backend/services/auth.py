import datetime, functools, os, re
import jwt
from flask import g, jsonify, request

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

def _secret():
    return os.getenv("SECRET_KEY", "dev-only-change-me")

def make_token(user_id):
    exp = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=8)
    return jwt.encode({"sub": str(user_id), "exp": exp}, _secret(), algorithm="HS256")

def login_required(fn):
    @functools.wraps(fn)
    def wrapper(*a, **kw):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return jsonify(error="Authentication required"), 401
        try:
            g.user_id = int(jwt.decode(header[7:], _secret(), algorithms=["HS256"])["sub"])
        except Exception:
            return jsonify(error="Session expired. Please log in again."), 401
        return fn(*a, **kw)
    return wrapper

def valid_password(pw):
    return isinstance(pw, str) and len(pw) >= 8


def optional_user():
    """Returns the user id from a valid Bearer token, or None (never raises)."""
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "): return None
    try: return int(jwt.decode(header[7:], _secret(), algorithms=["HS256"])["sub"])
    except Exception: return None
