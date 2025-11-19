import datetime
from pymongo import ReturnDocument


def generate_project_id(db):
    """
    Generates BW-<year>-<serial 4-digit> using a counters collection in mongodb.
    """
    year = datetime.datetime.utcnow().year
    key = f"projects_{year}"
    counter = db.counters.find_one_and_update(
        {"_id": key},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER
    )
    seq = counter["seq"]
    return f"BW-{year}-{seq:04d}"
