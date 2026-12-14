from datetime import datetime, timedelta, timezone

from bson.codec_options import CodecOptions
from pymongo import MongoClient


def connect(uri, name):
    client = MongoClient(uri, serverSelectionTimeoutMS=4000)
    return client.get_database(name, codec_options=CodecOptions(tz_aware=True))


def ensure_indexes(db):
    db.users.create_index("email", unique=True)
    db.assessments.create_index([("userId", 1), ("createdAt", -1)])
    db.reminders.create_index("userId")
    # MongoDB removes these by itself once they expire.
    db.revoked.create_index("expiresAt", expireAfterSeconds=0)
    db.attempts.create_index("expiresAt", expireAfterSeconds=0)
    db.events.create_index("at", expireAfterSeconds=30 * 86400)


def now():
    return datetime.now(timezone.utc)


def too_many(db, key, limit, minutes):
    """Counts a try against `key`; True once the limit is passed inside the window."""
    doc = db.attempts.find_one({"_id": key})
    if doc and doc["expiresAt"] > now():
        db.attempts.update_one({"_id": key}, {"$inc": {"count": 1}})
        return doc["count"] + 1 > limit
    db.attempts.replace_one({"_id": key}, {"_id": key, "count": 1, "expiresAt": now() + timedelta(minutes=minutes)}, upsert=True)
    return False


def count_metric(db, name):
    """Anonymous daily totals for the admin panel. Holds no user or health details."""
    db.metrics.update_one({"_id": now().strftime("%Y-%m-%d")}, {"$inc": {name: 1}}, upsert=True)
