"""Admin panel. Admins manage accounts and wording. They cannot see anyone's
health records, change matching rules or emergency signs, or add doses."""
import re
import secrets
from datetime import timedelta

from flask import Blueprint, current_app, g, jsonify, request

from .. import validate as v
from ..content import CAN_CREATE, EDITABLE, LANGS, contains_dose
from ..db import now
from .auth import admin_required, body, remove_user
from .health import oid

PREFIX = "/admin"
bp = Blueprint("admin", __name__)
TIP_CATEGORIES = ("hygiene", "prevention", "nutrition", "fitness", "wellbeing")


@bp.get("/overview")
@admin_required
def overview():
    db = current_app.db
    started = now()
    db.command("ping")
    ping = (now() - started).total_seconds() * 1000
    days = [(now() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(13, -1, -1)]
    daily = {m["_id"]: m for m in db.metrics.find({"_id": {"$in": days}})}
    names = ("assessments", "emergencies", "chats", "chatsUnanswered", "reports")
    return jsonify(
        databaseMs=round(ping, 1),
        users=db.users.count_documents({}),
        newUsers=db.users.count_documents({"createdAt": {"$gte": now() - timedelta(days=7)}}),
        unread=db.messages.count_documents({"done": False}),
        unreviewed=db.content.count_documents({"reviewedBy": None, "type": {"$ne": "tip"}}),
        daily=[{"date": d, **{n: daily.get(d, {}).get(n, 0) for n in names}} for d in days],
        errors=[{"path": e["path"], "kind": e["kind"], "at": e["at"].isoformat()} for e in db.events.find().sort("at", -1).limit(10)],
    )


# ---------- users ----------
@bp.get("/users")
@admin_required
def users():
    query = {}
    q = (request.args.get("q") or "").strip()[:80]
    if q:
        rx = {"$regex": re.escape(q), "$options": "i"}
        query = {"$or": [{"name": rx}, {"email": rx}]}
    fields = {"name": 1, "email": 1, "role": 1, "disabled": 1, "createdAt": 1}     # no age, history or assessments
    return jsonify(users=[{"id": str(u["_id"]), "name": u["name"], "email": u["email"], "role": u["role"], "disabled": u.get("disabled", False), "createdAt": u["createdAt"].isoformat()}
                          for u in current_app.db.users.find(query, fields).sort("createdAt", -1).limit(200)])


def _target(id_):
    user = current_app.db.users.find_one({"_id": oid(id_)})
    if user and user["_id"] == g.user["_id"]:
        raise v.Invalid("user", "not_yourself")
    return user


@bp.put("/users/<id_>")
@admin_required
def edit_user(id_):
    user = _target(id_)
    if not user:
        return jsonify(error="not_found"), 404
    disabled = body().get("disabled") is True
    current_app.db.users.update_one({"_id": user["_id"]}, {"$set": {"disabled": disabled}, "$inc": {"tokenVersion": 1}})
    return jsonify(ok=True)


@bp.delete("/users/<id_>")
@admin_required
def delete_user(id_):
    user = _target(id_)
    if not user:
        return jsonify(error="not_found"), 404
    remove_user(current_app.db, user["_id"])
    return jsonify(ok=True)


# ---------- content ----------
def content_out(d):
    data = d["data"]
    return {"type": d["type"], "key": d["key"], "fields": {f: data.get(f, {}) for f in EDITABLE[d["type"]]}, "reviewedBy": d.get("reviewedBy"),
            "questions": data.get("questions"), "show": data.get("show"), "category": data.get("category"), "source": data.get("source"), "updatedAt": d["updatedAt"].isoformat()}


@bp.get("/content/<type_>")
@admin_required
def list_content(type_):
    if type_ not in EDITABLE:
        return jsonify(error="not_found"), 404
    return jsonify(items=[content_out(d) for d in current_app.db.content.find({"type": type_}).sort("order", 1)], canCreate=type_ in CAN_CREATE)


def clean_content(type_, data):
    out, fields = {}, data.get("fields")
    if not isinstance(fields, dict):
        raise v.Invalid("fields", "invalid")
    for f in EDITABLE[type_]:
        value = fields.get(f)
        if not isinstance(value, dict):
            raise v.Invalid(f, "required")
        out[f] = {}
        for lang in LANGS:
            try:
                out[f][lang] = v.text(value, lang, 2, 1500)
            except v.Invalid as e:
                raise v.Invalid(f"{f}.{lang}", e.code)
            if contains_dose(out[f][lang]):
                raise v.Invalid(f"{f}.{lang}", "no_doses")
    if type_ == "faq":
        q = data.get("questions")
        if not isinstance(q, dict):
            raise v.Invalid("questions", "required")
        out["questions"] = {}
        for lang in LANGS:
            lines = [s.strip()[:200] for s in q.get(lang) or [] if isinstance(s, str) and s.strip()][:15]
            if not lines:
                raise v.Invalid(f"questions.{lang}", "required")
            out["questions"][lang] = lines
        out["show"] = data.get("show") is True
    if type_ == "tip":
        out["category"] = v.choice(data, "category", TIP_CATEGORIES)
    return out


@bp.put("/content/<type_>/<key>")
@admin_required
def save_content(type_, key):
    db, data = current_app.db, body()
    if type_ not in EDITABLE:
        return jsonify(error="not_found"), 404
    clean, id_ = clean_content(type_, data), f"{type_}:{key}"
    changes = {f"data.{k}": x for k, x in clean.items()}
    changes |= {"reviewedBy": v.text(data, "reviewedBy", 0, 120) or None, "updatedAt": now(), "updatedBy": g.user["_id"]}
    if not db.content.update_one({"_id": id_}, {"$set": changes}).matched_count:
        return jsonify(error="not_found"), 404
    current_app.content.refresh()
    return jsonify(item=content_out(db.content.find_one({"_id": id_})))


@bp.post("/content/<type_>")
@admin_required
def add_content(type_):
    if type_ not in CAN_CREATE:
        return jsonify(error="not_found"), 404
    data = body()
    clean, key = clean_content(type_, data), "c" + secrets.token_hex(6)
    clean |= {"source": None} if type_ == "faq" else {"for": {}, "only": False}
    doc = {"_id": f"{type_}:{key}", "type": type_, "key": key, "data": clean, "reviewedBy": v.text(data, "reviewedBy", 0, 120) or None, "updatedAt": now(), "updatedBy": g.user["_id"], "order": 1000}
    current_app.db.content.insert_one(doc)
    current_app.content.refresh()
    return jsonify(item=content_out(doc)), 201


@bp.delete("/content/<type_>/<key>")
@admin_required
def delete_content(type_, key):
    if type_ not in CAN_CREATE:
        return jsonify(error="not_found"), 404
    id_ = f"{type_}:{key}"
    if not current_app.db.content.delete_one({"_id": id_}).deleted_count:
        return jsonify(error="not_found"), 404
    current_app.db.removed_content.replace_one({"_id": id_}, {"_id": id_}, upsert=True)      # so seeding does not bring it back
    current_app.content.refresh()
    return jsonify(ok=True)


# ---------- contact messages ----------
@bp.get("/messages")
@admin_required
def messages():
    return jsonify(messages=[{"id": str(m["_id"]), "name": m["name"], "email": m["email"], "message": m["message"], "done": m["done"], "createdAt": m["createdAt"].isoformat()}
                             for m in current_app.db.messages.find().sort("createdAt", -1).limit(200)])


@bp.put("/messages/<id_>")
@admin_required
def edit_message(id_):
    current_app.db.messages.update_one({"_id": oid(id_)}, {"$set": {"done": body().get("done") is True}})
    return jsonify(ok=True)
