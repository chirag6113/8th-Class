"""Open to everyone: content, symptom checker, chatbot, report explainer, contact."""
import io
from datetime import timedelta

from flask import Blueprint, current_app, jsonify, request
from pypdf import PdfReader

from .. import validate as v
from ..data.redflags import EMERGENCY_CONTACTS, RED_FLAGS
from ..db import count_metric, now, too_many
from ..engine.assess import DISCLAIMER, EMERGENCY_STEPS, assess, check_emergency, emergency_payload
from ..engine.reports import SOURCE, explain
from .auth import body, current_user

PREFIX = ""
bp = Blueprint("public", __name__)


@bp.get("/catalog")
def catalog():
    """Everything the website needs to draw the symptom checker and SOS screens."""
    content = current_app.content.get()
    return jsonify(
        symptoms=[{"id": k, "label": s["label"], "group": s["group"], "common": s["common"]} for k, s in content["symptom"].items()],
        redFlags=[{"id": k, "label": f["label"]} for k, f in RED_FLAGS.items()],
        emergency=emergency_payload([]) | {"steps": EMERGENCY_STEPS},
        contacts=EMERGENCY_CONTACTS,
        disclaimer=DISCLAIMER,
    )


@bp.get("/faqs")
def faqs():
    return jsonify(faqs=[{"id": k, "question": {lang: q[0] for lang, q in f["questions"].items() if q}, "answer": f["answer"], "source": f.get("source"),
                          "reviewedBy": f.get("reviewedBy")} for k, f in current_app.content.get()["faq"].items() if f.get("show")])


def rank_tips(content, age=None, history=(), symptoms=()):
    """Tips that fit the person come first, with the reason they were chosen."""
    ranked = []
    for key, t in content["tip"].items():
        rule = t.get("for") or {}
        why = ("history" if set(rule.get("history", [])) & set(history) else "symptoms" if set(rule.get("symptoms", [])) & set(symptoms)
               else "age" if age is not None and age >= rule.get("min_age", 999) else None)
        if why or not t.get("only"):
            ranked.append({"id": key, "category": t["category"], "title": t["title"], "body": t["body"], "why": why})
    return sorted(ranked, key=lambda t: ("history", "symptoms", "age", None).index(t["why"]))


@bp.get("/tips")
def tips():
    user, history, symptoms, age = current_user(), [], [], None
    if user:
        age, history = user["age"], user.get("history", [])
        for a in current_app.db.assessments.find({"userId": user["_id"]}, {"input.symptoms": 1}).sort("createdAt", -1).limit(3):
            symptoms += a["input"]["symptoms"]
    return jsonify(tips=rank_tips(current_app.content.get(), age, history, symptoms), personal=bool(user))


@bp.post("/extract")
def extract():
    """Finds symptoms and warning signs in typed or spoken text."""
    from ..engine.text import find_red_flags
    words = v.text(body(), "text", 1, 1000)
    return jsonify(symptoms=current_app.content.bot().symptoms.find(words), redFlags=find_red_flags(words))


@bp.post("/assess")
def run_assessment():
    db, data = current_app.db, body()
    content = current_app.content.get()
    clean = v.assessment(data, content["symptom"], current_app.content.bot().symptoms.find)
    flags = check_emergency(clean)
    if flags:
        count_metric(db, "emergencies")
        return jsonify(result=emergency_payload(flags), saved=None)
    clean = v.assessment_details(data, clean)
    result = assess(clean, content)
    result["fromText"] = [content["symptom"][s]["label"] for s in clean["fromText"]]
    count_metric(db, "assessments")
    saved, user = None, current_user()
    if user and data.get("save") is True:
        doc = {"userId": user["_id"], "createdAt": now(), "input": clean, "result": result,
               "followUp": {"dueAt": now() + timedelta(hours=24), "status": None, "answeredAt": None}}
        saved = str(db.assessments.insert_one(doc).inserted_id)
    return jsonify(result=result, saved=saved)


@bp.post("/chat")
def chat():
    message = v.text(body(), "message", 1, 500)
    reply = current_app.content.bot().reply(message)
    # Only the count is kept. Messages are never stored.
    count_metric(current_app.db, "chats")
    if reply["type"] == "fallback":
        count_metric(current_app.db, "chatsUnanswered")
    return jsonify(reply=reply)


@bp.post("/report")
def report():
    """Reads the file in memory, explains it, and forgets it."""
    file = request.files.get("file")
    if file:
        data = file.read()
        if data[:5] == b"%PDF-":
            try:
                reader = PdfReader(io.BytesIO(data))
                if reader.is_encrypted and not reader.decrypt(""):
                    raise v.Invalid("file", "pdf_locked")
                words = "\n".join(p.extract_text() or "" for p in reader.pages[:20])
            except v.Invalid:
                raise
            except Exception:
                raise v.Invalid("file", "pdf_unreadable")
            if len(words.strip()) < 20:
                raise v.Invalid("file", "pdf_scanned")
        else:
            try:
                words = data.decode("utf-8")
            except UnicodeDecodeError:
                raise v.Invalid("file", "file_type")
            if "\x00" in words:
                raise v.Invalid("file", "file_type")
    else:
        words = v.text(request.form, "text", 1, 20000)
    count_metric(current_app.db, "reports")
    return jsonify(results=explain(words), source=SOURCE, disclaimer=DISCLAIMER)


@bp.post("/contact")
def contact():
    data = body()
    doc = {"name": v.text(data, "name", 2, 80), "email": v.email(data), "message": v.text(data, "message", 10, 2000), "createdAt": now(), "done": False}
    if too_many(current_app.db, f"contact:{request.remote_addr}", 5, 60):
        return jsonify(error="too_many"), 429
    current_app.db.messages.insert_one(doc)
    return jsonify(ok=True), 201
