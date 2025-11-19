import os
from functools import lru_cache
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

@lru_cache(maxsize=1)
def _client():
    uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    return AsyncIOMotorClient(uri)


def get_db():
    db_name = os.getenv("MONGODB_DB", "billinsights")
    return _client()[db_name]
