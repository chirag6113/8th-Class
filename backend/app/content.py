"""Editable health content: seeded from app/data, stored in MongoDB, edited by admins.

Matching rules and emergency signs are code and cannot be edited here.
"""
import copy
import re
import time
from datetime import datetime, timezone

from .data.conditions import CONDITIONS
from .data.faqs import FAQS
from .data.guidance import GUIDANCE
from .data.medicines import MEDICINES
from .data.symptoms import SYMPTOMS
from .data.tips import TIPS

# type -> text fields an admin may change (each in en/hi/mr)
EDITABLE = {
    "symptom": ["label", "causes"],
    "condition": ["name", "summary"],
    "guidance": ["text"],
    "medicine": ["name", "use", "precautions", "contraindications", "side_effects"],
    "faq": ["answer"],
    "tip": ["title", "body"],
}
CAN_CREATE = ("faq", "tip")
LANGS = ("en", "hi", "mr")
CACHE_SECONDS = 20

DOSE = re.compile(r"\d\s*(?:mg|mcg|iu|ml|मि\.?\s?ग्रा|मिग्रा|मिलीग्राम|मिली)(?![a-z])|(?:\d|one|two|three|half|एक|दो|दोन|आधी|अर्धी)\s+(?:tablets?|pills?|capsules?|गोली|गोलियाँ|गोळी|गोळ्या)", re.I)


def contains_dose(text):
    return bool(DOSE.search(text))


def seed_content():
    pick = lambda src, fields: {k: {f: v[f] for f in fields} for k, v in src.items()}
    content = {
        "symptom": pick(SYMPTOMS, ["label", "causes", "group", "phrases"]),
        "condition": pick(CONDITIONS, ["name", "summary", "source"]),
        "guidance": {k: {"text": v} for k, v in GUIDANCE.items()},
        "medicine": pick(MEDICINES, ["name", "use", "precautions", "contraindications", "side_effects"]),
        "faq": pick(FAQS, ["questions", "answer", "source", "show"]),
        "tip": {k: {"category": v["category"], "title": v["title"], "body": v["body"], "for": v["for"], "only": v.get("only", False)} for k, v in TIPS.items()},
    }
    for k, v in SYMPTOMS.items():
        content["symptom"][k]["common"] = v.get("common", False)
    return copy.deepcopy(content)


def seed_database(db):
    """Adds any missing items. Never overwrites an admin's edits."""
    existing = set(db.content.distinct("_id"))
    removed = {d["_id"] for d in db.removed_content.find({}, {"_id": 1})}
    docs = [{"_id": f"{t}:{k}", "type": t, "key": k, "data": data, "reviewedBy": None, "updatedAt": datetime.now(timezone.utc), "order": n}
            for t, items in seed_content().items() for n, (k, data) in enumerate(items.items())
            if f"{t}:{k}" not in existing and f"{t}:{k}" not in removed]
    if docs:
        db.content.insert_many(docs)
    return len(docs)


class ContentStore:
    def __init__(self, db):
        self.db, self._content, self._bot, self._at = db, None, None, 0

    def get(self):
        if self._content is None or time.monotonic() - self._at > CACHE_SECONDS:
            content = {t: {} for t in EDITABLE}
            for d in self.db.content.find().sort("order", 1):
                if d["type"] in content:
                    content[d["type"]][d["key"]] = {**d["data"], "reviewedBy": d.get("reviewedBy")}
            if content != self._content:
                self._content, self._bot = content, None
            self._at = time.monotonic()
        return self._content

    def bot(self):
        content = self.get()
        if self._bot is None:
            from .engine.chatbot import ChatBot
            self._bot = ChatBot(content)
        return self._bot

    def refresh(self):
        self._content = None
