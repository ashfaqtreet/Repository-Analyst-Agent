"""Optional Atlas memory scoped to a random, user-held recovery token."""
import hashlib
import re


def memory(uri, token, record=None):
    from pymongo import MongoClient
    if not re.fullmatch("[0-9a-f]{64}", token):
        raise ValueError("Invalid memory token")
    identity = hashlib.sha256(token.encode()).hexdigest()
    with MongoClient(uri, timeoutMS=6000, serverSelectionTimeoutMS=4000) as client:
        table = client.repopilot.profiles
        if record is None:
            return table.find_one({"_id": identity}) or {}
        table.update_one({"_id": identity},
                         {"$set": {"style": record["style"], "recent": record["recent"][:10]}},
                         upsert=True)
