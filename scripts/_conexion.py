import os
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()


def get_db():
    uri = os.getenv("MONGODB_URI")
    if not uri:
        raise SystemExit("Falta MONGODB_URI en el archivo .env")
    client = MongoClient(uri, serverSelectionTimeoutMS=15000)
    return client, client[os.getenv("MONGODB_DB", "streammind")]
