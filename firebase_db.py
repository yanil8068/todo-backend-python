import json
import os
from pathlib import Path
import firebase_admin
from firebase_admin import credentials, firestore

KEY_PATH = Path(__file__).resolve().parent / "serviceAccountKey.json"


def _load_credentials() -> credentials.Certificate:
    raw_json = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON")
    if raw_json:
        service_account_info = json.loads(raw_json)
        if isinstance(service_account_info.get("private_key"), str):
            service_account_info["private_key"] = service_account_info[
                "private_key"
            ].replace("\\n", "\n")
        return credentials.Certificate(service_account_info)

    if KEY_PATH.exists():
        return credentials.Certificate(str(KEY_PATH))

    raise RuntimeError(
        "Firebase credentials not found. Set FIREBASE_SERVICE_ACCOUNT_JSON or provide serviceAccountKey.json."
    )


if not firebase_admin._apps:
    cred = _load_credentials()
    firebase_admin.initialize_app(cred)

db = firestore.client()
todos_collection = db.collection("todos")
