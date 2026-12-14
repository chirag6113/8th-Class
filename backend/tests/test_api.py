"""API tests against a throwaway database on the local MongoDB server."""
import io
import os
import uuid
from datetime import timedelta

import pytest

from app import create_app
from app.db import connect, now
from app.routes.auth import create_user

HEAD = {"X-Requested-With": "SmartHealth"}
USER = {"name": "Test Person", "email": "person@example.test", "age": 30, "password": "correct-horse-1", "consent": True}
CASE = {"symptoms": ["cold", "sneezing"], "duration": "1-2", "severity": "mild", "age": 30, "save": True}


@pytest.fixture()
def app():
    uri, name = os.getenv("TEST_MONGO_URI", "mongodb://localhost:27017"), f"smarthealth_test_{uuid.uuid4().hex[:10]}"
    db = connect(uri, name)
    yield create_app({"SECRET_KEY": "t" * 40, "TESTING": True, "PROPAGATE_EXCEPTIONS": False}, db)
    db.client.drop_database(name)


class Client:
    def __init__(self, app):
        self.c = app.test_client()

    def __call__(self, method, path, data=None, **kw):
        return self.c.open("/api" + path, method=method, json=data, headers=HEAD, **kw)


@pytest.fixture()
def api(app):
    return Client(app)


@pytest.fixture()
def user(api):
    assert api("POST", "/auth/register", USER).status_code == 201
    return api


@pytest.fixture()
def admin(app):
    create_user(app.db, "Admin", "admin@example.test", 40, "admin-horse-22", role="admin")
    c = Client(app)
    assert c("POST", "/auth/login", {"email": "admin@example.test", "password": "admin-horse-22"}).status_code == 200
    return c


def test_password_is_hashed_and_cookie_is_protected(app, api):
    r = api("POST", "/auth/register", USER)
    cookie = r.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Strict" in cookie
    doc = app.db.users.find_one()
    assert "correct-horse-1" not in str(doc) and doc["passwordHash"].startswith("scrypt:") and doc["role"] == "user"


def test_registration_validation(api):
    for change, field in [({"email": "nope"}, "email"), ({"password": "short1"}, "password"), ({"password": "onlyletters"}, "password"), ({"age": 5}, "age"),
                          ({"name": ""}, "name"), ({"consent": False}, "consent"), ({"email": {"$ne": ""}}, "email")]:
        r = api("POST", "/auth/register", {**USER, **change})
        assert r.status_code == 422 and r.json["field"] == field
    assert api("POST", "/auth/register", {**USER, "role": "admin"}).json["user"]["role"] == "user"
    assert api("POST", "/auth/register", {**USER, "email": "PERSON@example.test"}).json["code"] == "email_taken"


def test_logout_revokes_the_token(app, user):
    stolen = app.test_client()
    stolen.set_cookie("sh_session", user.c.get_cookie("sh_session").value)
    assert stolen.get("/api/my/assessments").status_code == 200
    user("POST", "/auth/logout")
    assert stolen.get("/api/my/assessments").status_code == 401 and user("GET", "/my/assessments").status_code == 401


def test_login_limits_guessing(app, user):
    c = Client(app)
    codes = [c("POST", "/auth/login", {"email": USER["email"], "password": "wrong"}).status_code for _ in range(10)]
    assert codes[0] == 401 and codes[-1] == 429


def test_forged_requests_are_blocked(user):
    assert user.c.post("/api/auth/logout", json={}).status_code == 400


def test_assessment_saved_only_for_members_who_ask(app, api):
    assert api("POST", "/assess", CASE).json["saved"] is None
    assert app.db.assessments.count_documents({}) == 0
    api("POST", "/auth/register", USER)
    assert api("POST", "/assess", {**CASE, "save": False}).json["saved"] is None
    assert api("POST", "/assess", CASE).json["saved"]
    assert len(api("GET", "/my/assessments").json["assessments"]) == 1


def test_emergency_does_not_wait_for_other_answers(api):
    r = api("POST", "/assess", {"text": "I have chest pain"})
    assert r.status_code == 200 and r.json["result"]["type"] == "emergency"
    assert api("POST", "/assess", {"redFlags": ["breathing"]}).json["result"]["type"] == "emergency"


def test_assessment_validation(api):
    for change, field in [({"symptoms": []}, "symptoms"), ({"symptoms": ["nope"]}, "symptoms"), ({"duration": ""}, "duration"), ({"severity": "x"}, "severity"), ({"age": 150}, "age"),
                          ({"age": ""}, "age"), ({"temperature": "abc"}, "temperature"), ({"temperature": 98.6}, "temperature"), ({"temperature": "nan"}, "temperature"), ({"text": "x" * 1001}, "text")]:
        r = api("POST", "/assess", {**CASE, **change})
        assert r.status_code == 422 and r.json["field"] == field, change
    assert api("POST", "/assess", {**CASE, "temperature": 98.6, "unit": "F"}).status_code == 200
    assert api("POST", "/assess", {**CASE, "symptoms": [], "text": "blue elephants"}).json["code"] == "symptoms_unclear"


def test_people_cannot_reach_each_others_records(app, user):
    id_ = user("POST", "/assess", CASE).json["saved"]
    other = Client(app)
    other("POST", "/auth/register", {**USER, "email": "other@example.test"})
    assert other("GET", f"/my/assessments/{id_}").status_code == 404
    assert other("DELETE", f"/my/assessments/{id_}").status_code == 404
    assert other("POST", f"/my/assessments/{id_}/follow-up", {"status": "better"}).status_code == 404
    assert user("GET", f"/my/assessments/{id_}").status_code == 200


def test_follow_up_after_24_hours(app, user):
    id_ = user("POST", "/assess", CASE).json["saved"]
    assert user("GET", "/my/assessments").json["assessments"][0]["followUp"]["due"] is False
    app.db.assessments.update_one({}, {"$set": {"followUp.dueAt": now() - timedelta(minutes=1)}})
    assert user("GET", "/my/assessments").json["assessments"][0]["followUp"]["due"] is True
    assert user("POST", f"/my/assessments/{id_}/follow-up", {"redFlags": ["breathing"]}).json["emergency"]["type"] == "emergency"
    assert "today" in user("POST", f"/my/assessments/{id_}/follow-up", {"status": "worse"}).json["advice"]["en"]
    assert user("GET", "/my/assessments").json["assessments"][0]["followUp"]["due"] is False


def test_reminders(user):
    r = {"medicine": "Example medicine", "note": "after food", "times": ["20:00", "08:00"], "startDate": "2026-01-01", "endDate": "", "prescribed": True}
    made = user("POST", "/my/reminders", r)
    assert made.status_code == 201 and made.json["reminder"]["times"] == ["08:00", "20:00"]
    id_ = made.json["reminder"]["id"]
    for _ in range(2):
        taken = user("POST", f"/my/reminders/{id_}/taken", {"slot": "2026-01-01 08:00"}).json["reminder"]["taken"]
    assert taken == ["2026-01-01 08:00"]
    assert user("POST", f"/my/reminders/{id_}/taken", {"slot": "2026-01-01 08:00", "taken": False}).json["reminder"]["taken"] == []
    for change, field in [({"times": ["25:00"]}, "times"), ({"times": []}, "times"), ({"endDate": "2025-01-01"}, "endDate"), ({"prescribed": False}, "prescribed")]:
        assert user("POST", "/my/reminders", {**r, **change}).json["field"] == field
    assert user("DELETE", f"/my/reminders/{id_}").status_code == 200


def test_profile_export_and_delete(app, user):
    user("POST", "/assess", CASE)
    assert user("PUT", "/auth/me", {"name": "New Name", "age": 31, "history": ["asthma"]}).json["user"]["history"] == ["asthma"]
    data = user("GET", "/auth/export").json
    assert data["profile"]["name"] == "New Name" and len(data["assessments"]) == 1 and "passwordHash" not in str(data)
    assert user("GET", "/tips").json["tips"][0]["why"] == "history"
    assert user("DELETE", "/auth/me", {"password": "wrong"}).status_code == 422
    assert user("DELETE", "/auth/me", {"password": USER["password"]}).status_code == 200
    assert app.db.users.count_documents({}) == 0 and app.db.assessments.count_documents({}) == 0


def test_password_change_signs_out_other_devices(app, user):
    other = Client(app)
    other("POST", "/auth/login", USER)
    assert user("POST", "/auth/password", {"current": "bad", "password": "another-pass-9"}).json["field"] == "current"
    assert user("POST", "/auth/password", {"current": USER["password"], "password": "another-pass-9"}).status_code == 200
    assert other("GET", "/my/assessments").status_code == 401 and user("GET", "/my/assessments").status_code == 200


def test_admin_area_is_closed_to_others(api, user):
    for path in ("/admin/overview", "/admin/users", "/admin/content/faq", "/admin/messages"):
        assert user("GET", path).status_code == 403


def test_admin_manages_users_without_seeing_health_data(app, user, admin):
    user("POST", "/assess", CASE)
    people = {u["email"]: u for u in admin("GET", "/admin/users").json["users"]}
    assert set(people[USER["email"]]) == {"id", "name", "email", "role", "disabled", "createdAt"}
    id_ = people[USER["email"]]["id"]
    admin("PUT", f"/admin/users/{id_}", {"disabled": True})
    assert user("GET", "/my/assessments").status_code == 401
    assert user("POST", "/auth/login", USER).status_code == 403
    assert admin("DELETE", f"/admin/users/{people['admin@example.test']['id']}").json["code"] == "not_yourself"
    assert admin("DELETE", f"/admin/users/{id_}").status_code == 200 and app.db.assessments.count_documents({}) == 0
    assert admin("GET", "/admin/overview").json["daily"][-1]["assessments"] == 1


def test_admin_edits_wording_but_never_doses_or_rules(app, admin, api):
    item = next(i for i in admin("GET", "/admin/content/condition").json["items"] if i["key"] == "common_cold")
    item["fields"]["summary"]["en"] = "Edited summary."
    assert admin("PUT", "/admin/content/condition/common_cold", {**item, "reviewedBy": "Dr Example"}).status_code == 200
    c = api("POST", "/assess", CASE).json["result"]["conditions"][0]
    assert c["summary"]["en"] == "Edited summary." and c["reviewedBy"] == "Dr Example"
    for bad in ("Take 500 mg daily", "Take two tablets at night", "दो गोली लें"):
        item["fields"]["summary"]["en"] = bad
        assert admin("PUT", "/admin/content/condition/common_cold", item).json["code"] == "no_doses"
    assert admin("POST", "/admin/content/condition", item).status_code == 404
    assert admin("DELETE", "/admin/content/symptom/fever").status_code == 404


def test_admin_faq_reaches_the_chatbot_and_stays_deleted(app, admin, api):
    from app.content import seed_database
    L = lambda s: {"en": s, "hi": s, "mr": s}
    q = {"en": ["How do I protect my eyes from the sun?"], "hi": ["धूप से आँखें कैसे बचाएं"], "mr": ["उन्हापासून डोळे कसे वाचवावे"]}
    key = admin("POST", "/admin/content/faq", {"fields": {"answer": L("Wear sunglasses.")}, "questions": q, "show": True}).json["item"]["key"]
    assert api("POST", "/chat", {"message": "how to protect eyes from sun"}).json["reply"]["text"]["en"] == "Wear sunglasses."
    assert admin("DELETE", f"/admin/content/faq/{key}").status_code == 200
    admin("DELETE", "/admin/content/faq/stress")
    assert seed_database(app.db) == 0 and "stress" not in app.content.get()["faq"]


def test_contact_messages(admin, api):
    assert api("POST", "/contact", {"name": "Asha", "email": "a@b.test", "message": "short"}).json["field"] == "message"
    assert api("POST", "/contact", {"name": "Asha", "email": "a@b.test", "message": "This is a long enough message."}).status_code == 201
    assert admin("GET", "/admin/messages").json["messages"][0]["name"] == "Asha"


def test_report_upload(app, api):
    def send(data, name="r.txt"):
        return api.c.post("/api/report", data={"file": (io.BytesIO(data), name)}, headers=HEAD)
    r = send("Hemoglobin 10.2 g/dL 13.0 - 17.0".encode())
    assert r.json["results"][0]["status"] == "low"
    assert send(b"\x89PNG\r\n\x1a\n\x00\xff").json["code"] == "file_type"
    assert send(b"%PDF-1.4 broken").json["code"] in ("pdf_unreadable", "pdf_scanned")
    assert send(b"x" * (6 * 1024 * 1024)).status_code == 413
    assert "10.2" not in str([list(app.db[c].find()) for c in app.db.list_collection_names() if c != "content"])


def test_public_content(api):
    c = api("GET", "/catalog").json
    assert len(c["symptoms"]) > 25 and len(c["redFlags"]) == 10 and c["contacts"][0]["number"] == "112"
    assert api("GET", "/faqs").json["faqs"] and api("GET", "/tips").json["personal"] is False
    assert set(api("POST", "/extract", {"text": "bukhar and cough"}).json["symptoms"]) == {"fever", "cough"}
    assert api("GET", "/nope").status_code == 404


def tiny_pdf(lines):
    text = "BT /F1 12 Tf 50 750 Td 16 TL " + " ".join(f"({s}) Tj T*" for s in lines) + " ET"
    objs = ["<</Type/Catalog/Pages 2 0 R>>", "<</Type/Pages/Kids[3 0 R]/Count 1>>", "<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
            f"<</Length {len(text)}>>stream\n{text}\nendstream", "<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    out, offsets = "%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj{o}endobj\n"
    start = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n" + "".join(f"{o:010d} 00000 n \n" for o in offsets) + f"trailer<</Size {len(objs) + 1}/Root 1 0 R>>\nstartxref\n{start}\n%%EOF"
    return out.encode()


def test_real_pdf_is_read(api):
    pdf = tiny_pdf(["City Lab", "Haemoglobin 10.2 g/dL 13.0 - 17.0", "Platelet Count 45000 /cumm 150000 - 450000"])
    r = api.c.post("/api/report", data={"file": (io.BytesIO(pdf), "lab.pdf")}, headers=HEAD).json["results"]
    assert [(x["id"], x["status"]) for x in r] == [("platelets", "urgent"), ("haemoglobin", "low")]
    blank = api.c.post("/api/report", data={"file": (io.BytesIO(tiny_pdf([""])), "scan.pdf")}, headers=HEAD)
    assert blank.json["code"] == "pdf_scanned"
