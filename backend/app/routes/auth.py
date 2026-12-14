"""Accounts: registration, login, logout, profile, export and deletion."""
import secrets
from datetime import timedelta
from functools import wraps

import jwt
from bson import ObjectId
from flask import Blueprint, current_app, g, jsonify, request
from pymongo.errors import DuplicateKeyError
from werkzeug.security import check_password_hash, generate_password_hash

from .. import validate as v
from ..db import now, too_many
from ..engine.assess import HISTORY

PREFIX = "/auth"
bp = Blueprint("auth", __name__)
COOKIE = "sh_session"
# Checked when the email is unknown, so response time does not reveal who has an account.
DUMMY_HASH = generate_password_hash(secrets.token_hex(8))


def body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise v.Invalid("form", "invalid")
    return data


@bp.app_errorhandler(v.Invalid)
def invalid(e):
    return jsonify(error="invalid", field=e.field, code=e.code), 422


def current_user():
    if "user" in g:
        return g.user
    g.user = None
    token = request.cookies.get(COOKIE)
    if token:
        try:
            claims = jwt.decode(token, current_app.config["SECRET_KEY"], algorithms=["HS256"], options={"require": ["exp", "sub", "jti"]})
        except jwt.InvalidTokenError:
            return None
        user = current_app.db.users.find_one({"_id": ObjectId(claims["sub"])})
        if user and not user.get("disabled") and user.get("tokenVersion", 0) == claims.get("ver") \
                and not current_app.db.revoked.find_one({"_id": claims["jti"]}):
            g.user, g.claims = user, claims
    return g.user


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            return jsonify(error="login_required"), 401
        return fn(*args, **kwargs)
    return wrapper


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user:
            return jsonify(error="login_required"), 401
        if user["role"] != "admin":
            return jsonify(error="forbidden"), 403
        return fn(*args, **kwargs)
    return wrapper


def public_user(u):
    return {"id": str(u["_id"]), "name": u["name"], "email": u["email"], "age": u["age"], "role": u["role"], "history": u.get("history", []),
            "historyNote": u.get("historyNote", ""), "emergencyName": u.get("emergencyName", ""), "emergencyPhone": u.get("emergencyPhone", "")}


def with_session(user, status=200):
    hours = current_app.config["TOKEN_HOURS"]
    token = jwt.encode({"sub": str(user["_id"]), "ver": user.get("tokenVersion", 0), "jti": secrets.token_hex(16),
                        "iat": now(), "exp": now() + timedelta(hours=hours)}, current_app.config["SECRET_KEY"], algorithm="HS256")
    resp = jsonify(user=public_user(user))
    # httponly keeps the token away from page scripts; Strict keeps it off cross-site requests.
    resp.set_cookie(COOKIE, token, max_age=hours * 3600, httponly=True, samesite="Strict", secure=current_app.config["COOKIE_SECURE"])
    return resp, status


def create_user(db, name, email, age, password, role="user"):
    user = {"name": name, "email": email, "age": age, "passwordHash": generate_password_hash(password), "role": role,
            "disabled": False, "tokenVersion": 0, "history": [], "historyNote": "", "createdAt": now()}
    user["_id"] = db.users.insert_one(user).inserted_id
    return user


@bp.post("/register")
def register():
    data = body()
    name, email = v.text(data, "name", 2, 80), v.email(data)
    age, password = v.whole(data, "age", 13, 120, "account_age"), v.password(data)
    if data.get("consent") is not True:
        raise v.Invalid("consent", "consent")
    if too_many(current_app.db, f"register:{request.remote_addr}", 20, 60):
        return jsonify(error="too_many"), 429
    try:
        user = create_user(current_app.db, name, email, age, password)
    except DuplicateKeyError:
        raise v.Invalid("email", "email_taken")
    return with_session(user, 201)


@bp.post("/login")
def login():
    data, db = body(), current_app.db
    email, password = v.email(data), data.get("password")
    if not isinstance(password, str) or not password:
        raise v.Invalid("password", "required")
    key = f"login:{request.remote_addr}:{email}"
    if too_many(db, key, 8, 15):
        return jsonify(error="too_many"), 429
    user = db.users.find_one({"email": email})
    ok = check_password_hash(user["passwordHash"] if user else DUMMY_HASH, password[:128])
    if not user or not ok:
        return jsonify(error="bad_login"), 401
    if user.get("disabled"):
        return jsonify(error="disabled"), 403
    db.attempts.delete_one({"_id": key})
    return with_session(user)


@bp.post("/logout")
def logout():
    if current_user():
        current_app.db.revoked.replace_one({"_id": g.claims["jti"]}, {"_id": g.claims["jti"], "expiresAt": now() + timedelta(hours=current_app.config["TOKEN_HOURS"])}, upsert=True)
    resp = jsonify(ok=True)
    resp.delete_cookie(COOKIE, httponly=True, samesite="Strict", secure=current_app.config["COOKIE_SECURE"])
    return resp


@bp.get("/me")
def me():
    user = current_user()
    return jsonify(user=public_user(user) if user else None)


@bp.put("/me")
@login_required
def update_profile():
    data = body()
    phone = v.text(data, "emergencyPhone", 0, 20)
    if phone and not all(c.isdigit() or c in "+ -()" for c in phone):
        raise v.Invalid("emergencyPhone", "phone")
    changes = {"name": v.text(data, "name", 2, 80), "age": v.whole(data, "age", 13, 120, "account_age"), "history": v.many(data, "history", HISTORY),
               "historyNote": v.text(data, "historyNote", 0, 500), "emergencyName": v.text(data, "emergencyName", 0, 80), "emergencyPhone": phone}
    current_app.db.users.update_one({"_id": g.user["_id"]}, {"$set": changes})
    return jsonify(user=public_user({**g.user, **changes}))


@bp.post("/password")
@login_required
def change_password():
    data = body()
    if too_many(current_app.db, f"password:{g.user['_id']}", 8, 15):
        return jsonify(error="too_many"), 429
    if not check_password_hash(g.user["passwordHash"], str(data.get("current") or "")[:128]):
        raise v.Invalid("current", "wrong_password")
    new = v.password(data, "password")
    version = g.user.get("tokenVersion", 0) + 1        # signs out every other device
    current_app.db.users.update_one({"_id": g.user["_id"]}, {"$set": {"passwordHash": generate_password_hash(new), "tokenVersion": version}})
    return with_session({**g.user, "tokenVersion": version})


@bp.get("/export")
@login_required
def export():
    db, uid = current_app.db, g.user["_id"]
    strip = lambda docs: [{k: (str(x) if isinstance(x, ObjectId) else x.isoformat() if hasattr(x, "isoformat") else x) for k, x in d.items() if k != "userId"} for d in docs]
    assessments = [{**a, "followUp": {k: (x.isoformat() if hasattr(x, "isoformat") else x) for k, x in a["followUp"].items()}} for a in db.assessments.find({"userId": uid})]
    return jsonify(profile=public_user(g.user), assessments=strip(assessments), reminders=strip(db.reminders.find({"userId": uid})))


@bp.delete("/me")
@login_required
def delete_account():
    db = current_app.db
    if not check_password_hash(g.user["passwordHash"], str(body().get("password") or "")[:128]):
        raise v.Invalid("password", "wrong_password")
    if g.user["role"] == "admin" and db.users.count_documents({"role": "admin"}) == 1:
        return jsonify(error="last_admin"), 409
    remove_user(db, g.user["_id"])
    resp = jsonify(ok=True)
    resp.delete_cookie(COOKIE, httponly=True, samesite="Strict", secure=current_app.config["COOKIE_SECURE"])
    return resp


def remove_user(db, uid):
    db.assessments.delete_many({"userId": uid})
    db.reminders.delete_many({"userId": uid})
    db.users.delete_one({"_id": uid})
