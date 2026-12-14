"""A signed-in person's own records. Every query is limited to their user id."""
import re
from datetime import date

from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, current_app, g, jsonify

from .. import validate as v
from ..data.redflags import RED_FLAGS
from ..db import now
from ..engine.assess import FOLLOW_UP, emergency_payload
from .auth import body, login_required

PREFIX = "/my"
bp = Blueprint("health", __name__)


def oid(value):
    try:
        return ObjectId(value)
    except InvalidId:
        raise v.Invalid("id", "invalid")


def mine(id_):
    return {"_id": oid(id_), "userId": g.user["_id"]}


def summary(a):
    f = a["followUp"]
    return {"id": str(a["_id"]), "createdAt": a["createdAt"].isoformat(), "level": a["result"]["level"], "title": a["result"]["title"],
            "symptoms": [s["label"] for s in a["result"]["symptoms"]], "conditions": [c["name"] for c in a["result"]["conditions"]],
            "severity": a["input"]["severity"], "temperatureC": a["input"]["temperatureC"],
            "followUp": {"dueAt": f["dueAt"].isoformat(), "due": f["status"] is None and f["dueAt"] <= now(), "status": f["status"]}}


@bp.get("/assessments")
@login_required
def list_assessments():
    return jsonify(assessments=[summary(a) for a in current_app.db.assessments.find({"userId": g.user["_id"]}).sort("createdAt", -1).limit(200)])


@bp.get("/assessments/<id_>")
@login_required
def one_assessment(id_):
    a = current_app.db.assessments.find_one(mine(id_))
    if not a:
        return jsonify(error="not_found"), 404
    return jsonify(result=a["result"], summary=summary(a))


@bp.delete("/assessments/<id_>")
@login_required
def delete_assessment(id_):
    if not current_app.db.assessments.delete_one(mine(id_)).deleted_count:
        return jsonify(error="not_found"), 404
    return jsonify(ok=True)


@bp.post("/assessments/<id_>/follow-up")
@login_required
def follow_up(id_):
    data, db = body(), current_app.db
    flags = v.many(data, "redFlags", RED_FLAGS)
    a = db.assessments.find_one(mine(id_))
    if not a:
        return jsonify(error="not_found"), 404
    status = "worse" if flags else v.choice(data, "status", ("better", "same", "worse"))
    db.assessments.update_one({"_id": a["_id"]}, {"$set": {"followUp.status": status, "followUp.answeredAt": now()}})
    if flags:
        return jsonify(emergency=emergency_payload(flags))
    key = "same_urgent" if status == "same" and a["result"]["level"] != "self" else status
    return jsonify(advice=FOLLOW_UP[key], status=status)


# ---------- medicine reminders ----------
def reminder_out(r):
    return {"id": str(r["_id"]), **{k: r[k] for k in ("medicine", "note", "times", "startDate", "endDate", "active", "taken")}}


def clean_reminder(data):
    times = data.get("times")
    if not isinstance(times, list) or not 1 <= len(times) <= 8 or any(not isinstance(t, str) or not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", t) for t in times):
        raise v.Invalid("times", "times")
    dates = {}
    for field in ("startDate", "endDate"):
        value = v.text(data, field, 1 if field == "startDate" else 0, 10)
        try:
            dates[field] = date.fromisoformat(value).isoformat() if value else ""
        except ValueError:
            raise v.Invalid(field, "invalid")
    if dates["endDate"] and dates["endDate"] < dates["startDate"]:
        raise v.Invalid("endDate", "end_before_start")
    if data.get("prescribed") is not True:
        raise v.Invalid("prescribed", "prescribed")
    return {"medicine": v.text(data, "medicine", 2, 100), "note": v.text(data, "note", 0, 200), "times": sorted(set(times)), **dates, "active": data.get("active", True) is not False}


@bp.get("/reminders")
@login_required
def list_reminders():
    return jsonify(reminders=[reminder_out(r) for r in current_app.db.reminders.find({"userId": g.user["_id"]}).sort("_id", -1)])


@bp.post("/reminders")
@login_required
def add_reminder():
    doc = {**clean_reminder(body()), "userId": g.user["_id"], "taken": []}
    if current_app.db.reminders.count_documents({"userId": g.user["_id"]}) >= 50:
        raise v.Invalid("medicine", "too_many_items")
    doc["_id"] = current_app.db.reminders.insert_one(doc).inserted_id
    return jsonify(reminder=reminder_out(doc)), 201


@bp.put("/reminders/<id_>")
@login_required
def edit_reminder(id_):
    changes = clean_reminder(body())
    if not current_app.db.reminders.update_one(mine(id_), {"$set": changes}).matched_count:
        return jsonify(error="not_found"), 404
    return jsonify(reminder=reminder_out(current_app.db.reminders.find_one(mine(id_))))


@bp.post("/reminders/<id_>/taken")
@login_required
def mark_taken(id_):
    data = body()
    slot = v.text(data, "slot", 16, 16)       # "2026-01-31 08:00", in the user's own time
    if not re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d", slot):
        raise v.Invalid("slot", "invalid")
    change = {"$push": {"taken": {"$each": [slot], "$slice": -200}}} if data.get("taken", True) else {"$pull": {"taken": slot}}
    query = {**mine(id_), "taken": {"$ne": slot}} if data.get("taken", True) else mine(id_)
    current_app.db.reminders.update_one(query, change)
    r = current_app.db.reminders.find_one(mine(id_))
    if not r:
        return jsonify(error="not_found"), 404
    return jsonify(reminder=reminder_out(r))


@bp.delete("/reminders/<id_>")
@login_required
def delete_reminder(id_):
    if not current_app.db.reminders.delete_one(mine(id_)).deleted_count:
        return jsonify(error="not_found"), 404
    return jsonify(ok=True)
