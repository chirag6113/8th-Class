import pytest

from app.content import seed_content
from app.data.redflags import RED_FLAGS
from app.engine.assess import assess, check_emergency
from app.engine.chatbot import ChatBot
from app.engine.reports import explain
from app.engine.text import PhraseMatcher, find_red_flags

CONTENT = seed_content()
BOT = ChatBot(CONTENT)
MATCH = PhraseMatcher({k: v["phrases"] for k, v in CONTENT["symptom"].items()})


def run(symptoms, **kw):
    data = {"symptoms": symptoms, "duration": "1-2", "severity": "mild", "age": 30, "history": [], "text": "", "redFlags": [], "temperatureC": None}
    return assess({**data, **kw}, CONTENT)


def ids(result, key="conditions"):
    return [c["id"] for c in result[key]]


# ---------- emergencies ----------
@pytest.mark.parametrize("text,flag", [
    ("I have chest pain", "chest_pain"), ("my chest hurts a lot", "chest_pain"), ("pain in my chest since morning", "chest_pain"),
    ("no relief from chest pain", "chest_pain"), ("chst pain", None), ("I can't breathe", "breathing"), ("I can’t breathe", "breathing"),
    ("not able to breathe properly", "breathing"), ("he had a seizure", "seizure"), ("my father is unconscious", "unconscious"),
    ("she fainted twice", "unconscious"), ("I want to die", "self_harm"), ("vomiting blood", "bleeding"),
    ("मुझे सीने में दर्द है", "chest_pain"), ("साँस नहीं ले पा रहा हूँ", "breathing"), ("सांस लेने में तकलीफ", "breathing"), ("वह बेहोश हो गया", "unconscious"),
    ("दौरा पड़ा है", "seizure"), ("छातीत दुखत आहे", "chest_pain"), ("श्वास घेण्यास त्रास होतो", "breathing"), ("तो बेशुद्ध पडला", "unconscious"), ("झटके येत आहेत", "seizure"),
    ("सीने में दर्द नहीं जा रहा", "chest_pain"), ("I do not have fever but I have chest pain", "chest_pain"), ("snake bite on leg", "poisoning"),
])
def test_red_flags_detected(text, flag):
    found = find_red_flags(text)
    if flag:
        assert flag in found
    else:
        assert found == ["chest_pain"]      # spelling mistake still caught


@pytest.mark.parametrize("text", [
    "I have no chest pain", "I don't have any chest pain", "I have food poisoning", "mild back pain and a cold", "stomach pain", "neck pain and headache",
    "सीने में दर्द नहीं है", "छातीत दुखत नाही", "मुझे बुखार है", "सीने में जलन", "I have a sore throat", "breakfast was fine", "feeling better today", "my head hurts",
    "I feel tired and have body pain", "what should I eat when I have a cold?", "how can I prevent dehydration?",
])
def test_no_false_alarm(text):
    assert find_red_flags(text) == []


def test_emergency_stops_routine_assessment():
    for flag in RED_FLAGS:
        r = run(["fever", "cough"], redFlags=[flag])
        assert r["type"] == "emergency"
        assert "conditions" not in r and "medicines" not in r and "home" not in r


def test_emergency_from_free_text_and_temperature_and_combinations():
    assert run(["fever"], text="also chest pain")["type"] == "emergency"
    assert run(["fever"], temperatureC=41.2)["type"] == "emergency"
    assert run(["weakness"], temperatureC=34.0)["type"] == "emergency"
    assert "stiff_neck" in check_emergency({"symptoms": ["fever", "neck_pain", "light_sensitivity"]})
    assert "chest_pain" in check_emergency({"symptoms": ["heartburn", "arm_pain"]})


# ---------- symptom text ----------
@pytest.mark.parametrize("text,expected", [
    ("I have fever and headache since two days", {"fever", "headache"}), ("hedache and vomitting", {"headache", "vomiting"}),
    ("no fever, just a cough", {"cough"}), ("मुझे बुखार और सिरदर्द है", {"fever", "headache"}), ("बुखार नहीं है, खांसी है", {"cough"}),
    ("मला ताप आणि खोकला आहे", {"fever", "cough"}), ("ताप नाही, पोटात दुखत आहे", {"stomach_pain"}), ("माझे तापमान सामान्य आहे", set()),
    ("bukhar aur sir dard", {"fever", "headache"}), ("burning when I pee", {"burning_urination"}),
])
def test_symptom_extraction(text, expected):
    assert set(MATCH.find(text)) == expected


# ---------- assessment ----------
def test_cold_is_self_care():
    r = run(["cold", "sneezing", "sore_throat"])
    assert ids(r)[0] == "common_cold" and r["level"] == "self"


def test_dengue_listed_same_day_and_never_with_ibuprofen():
    r = run(["fever", "headache", "joint_pain", "rash", "body_pain"])
    assert "dengue" in ids(r) and r["level"] == "today"
    assert "ibuprofen" not in ids(r, "medicines")
    assert "nsaids" in ids(r, "avoid")


def test_respiratory_fever_is_flu_not_dengue():
    r = run(["fever", "cough", "body_pain", "headache"])
    assert "flu" in ids(r) and "dengue" not in ids(r)


def test_typhoid_needs_lasting_fever():
    s = ["fever", "stomach_pain", "weakness"]
    assert "typhoid" not in ids(run(s)) and "typhoid" in ids(run(s, duration="3-5"))


def test_measured_temperature_counts_as_fever():
    r = run(["chills"], temperatureC=38.6)
    assert "malaria" in ids(r)


@pytest.mark.parametrize("kw,level", [
    ({"severity": "severe"}, "today"), ({"temperatureC": 39.6}, "today"), ({"age": 0, "temperatureC": 38.5}, "today"), ({"age": 3}, "doctor"),
    ({"age": 70}, "doctor"), ({"history": ["pregnancy"]}, "doctor"), ({"history": ["immunity"], "temperatureC": 38.2}, "today"), ({"duration": "5+"}, "doctor"),
])
def test_risk_raises_level(kw, level):
    assert run(["cold", "sore_throat"], **kw)["level"] == level


def test_unmatched_symptoms_do_not_invent_a_condition():
    r = run(["rash"])
    assert r["conditions"] == [] and r["level"] == "doctor" and r["home"] and r["symptoms"][0]["causes"]


def test_medicine_cautions_follow_history():
    r = run(["headache"], history=["kidney"])
    med = {m["id"]: m for m in r["medicines"]}
    assert med["ibuprofen"]["cautions"] == ["kidney"]


def test_no_percentages_or_doses_anywhere():
    import itertools, json, re
    for combo in itertools.combinations(CONTENT["symptom"], 2):
        blob = json.dumps(run(list(combo)), ensure_ascii=False)
        assert not re.search(r"\d\s*%|confidence|probability|\d\s*mg\b", blob)


def test_every_text_has_three_languages():
    def walk(x, path=""):
        if isinstance(x, dict):
            if "en" in x:
                assert all(x.get(k) for k in ("en", "hi", "mr")), path
            else:
                for k, v in x.items():
                    walk(v, f"{path}/{k}")
    walk(CONTENT)


# ---------- chatbot ----------
@pytest.mark.parametrize("q,topic", [
    ("Why am I experiencing a fever?", "why_fever"), ("What should I eat when I have a cold?", "eat_cold"), ("How can I prevent dehydration?", "prevent_dehydration"),
    ("When should I consult a doctor?", "when_doctor"), ("what is dengue", "dengue"), ("tell me about migraine", "migraine"), ("which medicine should I take for fever", "antibiotics"),
    ("give me 500 mg dose", "antibiotics"), ("मुझे बुखार क्यों आ रहा है", "why_fever"), ("सर्दी झाल्यावर काय खावे", "eat_cold"), ("I have ear pain", "ear_pain"), ("do I have dengue", "what_are_you"),
    ("how to prevent dengue", "prevent_dengue"), ("when should i see doctor", "when_doctor"),
])
def test_chatbot_topics(q, topic):
    assert BOT.reply(q)["topic"] == topic


def test_chatbot_emergency_and_fallback():
    assert BOT.reply("I have chest pain, what should I eat?")["type"] == "emergency"
    for q in ("who won the cricket match", "write python code", "capital of France", "asdf qwer"):
        assert BOT.reply(q)["type"] == "fallback", q


# ---------- reports ----------
def test_report_units_and_ranges():
    text = """Haemoglobin (Hb) 10.2 g/dL 13.0 - 17.0
    Total Leucocyte Count 7,200 /cumm
    Platelet Count 1.2 lakhs/cumm
    Vitamin D (25-OH) 14 ng/mL
    Vitamin B12 350 pg/mL 200 - 900
    HbA1c 6.9 %
    Potassium 6.4 mmol/L
    Creatinine 0.9 mg/dL
    TSH 2.1
    LDL Cholesterol 90 mg/dL < 100"""
    r = {x["id"]: x for x in explain(text)}
    assert (r["haemoglobin"]["value"], r["haemoglobin"]["status"], r["haemoglobin"]["rangeFrom"]) == (10.2, "low", "report")
    assert r["wbc"]["status"] == "within" and r["wbc"]["value"] == 7200
    assert r["platelets"]["status"] == "low" and r["platelets"]["low"] == 1.5
    assert r["vitamin_d"]["value"] == 14 and r["vitamin_d"]["status"] == "low"
    assert r["vitamin_b12"]["value"] == 350 and r["vitamin_b12"]["status"] == "within"
    assert r["hba1c"]["status"] == "high" and r["potassium"]["status"] == "urgent" and r["creatinine"]["status"] == "within"
    assert r["tsh"]["status"] == "unknown"      # no unit, so no guess
    assert r["ldl"]["status"] == "within"


def test_report_split_lines_and_si_units():
    r = {x["id"]: x for x in explain("Hemoglobin\n145\ng/L\nGlucose Fasting\n5.2\nmmol/L\nPlatelets\n210\nx10^9/L")}
    assert r["haemoglobin"]["status"] == "within" and r["glucose_fasting"]["status"] == "within" and r["platelets"]["status"] == "within"
    assert explain("Dear patient, thank you for visiting.") == []


@pytest.mark.parametrize("q,topic", [("why do i have fever", "why_fever"), ("i feel stressed about exams", "stress"), ("why is the sky blue", None),
                                     ("is milk good for health", None), ("my stomach hurts", "stomach_pain"), ("who are you", "what_are_you"), ("how are you", None)])
def test_chatbot_stays_on_topic(q, topic):
    assert BOT.reply(q)["topic"] == topic
