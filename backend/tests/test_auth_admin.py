from typing import Any
from datetime import datetime, timezone

from bson import ObjectId
from fastapi.testclient import TestClient

from app.core.security import create_access_token, hash_password, verify_password
from app.database.client import mongo
from app.main import app


class FakeAggregateCursor:
    def __init__(self, documents: list[dict]):
        self.documents = documents

    async def to_list(self, length: int | None = None):
        return self.documents[:length] if length else self.documents


def matches(document: dict, query: dict) -> bool:
    for key, expected in query.items():
        value = document.get(key)
        if isinstance(expected, dict):
            if "$gte" in expected and (value is None or value < expected["$gte"]):
                return False
            if "$lt" in expected and (value is None or value >= expected["$lt"]):
                return False
            if "$ne" in expected and value == expected["$ne"]:
                return False
            if "$in" in expected and value not in expected["$in"]:
                return False
        elif value != expected:
            return False
    return True


def facet(documents: list[dict], stages: list[dict]) -> list[dict]:
    rows = documents
    for stage in stages:
        if "$match" in stage:
            rows = [item for item in rows if matches(item, stage["$match"])]
        elif "$group" in stage:
            group_field = stage["$group"]["_id"].removeprefix("$")
            rows = [{"_id": value} for value in {item.get(group_field) for item in rows}]
        elif "$count" in stage:
            return [{"count": len(rows)}] if rows else []
    return rows


class FakeUsers:
    def __init__(self) -> None:
        self.documents: list[dict[str, Any]] = []

    async def find_one(self, query: dict, projection: dict | None = None):
        for document in self.documents:
            if query.get("email") == document.get("email") or query.get("_id") == document.get("_id"):
                return document
        return None

    async def insert_one(self, document: dict):
        saved = dict(document)
        saved["_id"] = ObjectId()
        self.documents.append(saved)
        return type("InsertResult", (), {"inserted_id": saved["_id"]})()

    async def update_one(self, query: dict, update: dict):
        document = await self.find_one(query)
        if document:
            document.update(update.get("$set", {}))

    async def count_documents(self, query: dict):
        if not query:
            return len(self.documents)
        date_filter = query.get("created_at", {})
        return sum(
            1 for document in self.documents
            if document.get("created_at") is not None
            and date_filter.get("$gte", document["created_at"]) <= document["created_at"] < date_filter.get("$lt", datetime.max.replace(tzinfo=timezone.utc))
        )

    def aggregate(self, pipeline: list[dict]):
        facets = pipeline[0]["$facet"]
        return FakeAggregateCursor([
            {name: facet(self.documents, stages) for name, stages in facets.items()}
        ])


class FakeLogs:
    def __init__(self) -> None:
        self.documents: list[dict[str, Any]] = []

    async def insert_one(self, document: dict):
        self.documents.append(dict(document))

    async def count_documents(self, query: dict):
        result = self.documents
        if query.get("login_status"):
            result = [item for item in result if item.get("login_status") == query["login_status"]]
        date_filter = query.get("login_at")
        if date_filter:
            result = [
                item for item in result
                if date_filter.get("$gte", item["login_at"]) <= item["login_at"] < date_filter.get("$lt", datetime.max.replace(tzinfo=timezone.utc))
            ]
        return len(result)

    async def distinct(self, field: str, query: dict):
        return list({item.get(field) for item in self.documents if item.get(field) is not None and item.get("login_status") == query.get("login_status")})

    def aggregate(self, pipeline: list[dict]):
        facets = pipeline[0]["$facet"]
        return FakeAggregateCursor([
            {name: facet(self.documents, stages) for name, stages in facets.items()}
        ])


class FakeEmergencies:
    async def count_documents(self, query: dict):
        return 0

    def aggregate(self, pipeline: list[dict]):
        facets = pipeline[0]["$facet"]
        return FakeAggregateCursor([{name: [] for name in facets}])


class FakeDatabase:
    def __init__(self) -> None:
        self.users = FakeUsers()
        self.login_logs = FakeLogs()
        self.emergency_requests = FakeEmergencies()


def test_registration_forces_user_and_successful_login_logs_once(monkeypatch) -> None:
    database = FakeDatabase()
    monkeypatch.setattr(mongo, "database", database)
    client = TestClient(app)

    registration = client.post(
        "/api/auth/register",
        json={
            "name": "Sample User",
            "email": "sample@example.com",
            "password": "SecurePassword!2026",
            "role": "admin",
        },
    )
    assert registration.status_code == 201
    assert database.users.documents[0]["role"] == "user"

    login = client.post(
        "/api/auth/login",
        json={"email": "sample@example.com", "password": "SecurePassword!2026"},
    )
    assert login.status_code == 200
    assert len([item for item in database.login_logs.documents if item["login_status"] == "success"]) == 1
    assert database.users.documents[0]["last_login_at"] is not None
    assert "password" not in database.login_logs.documents[0]
    assert "access_token" not in database.login_logs.documents[0]


def test_failed_login_is_logged_without_password(monkeypatch) -> None:
    database = FakeDatabase()
    monkeypatch.setattr(mongo, "database", database)
    database.users.documents.append({
        "_id": ObjectId(),
        "email": "person@example.com",
        "password_hash": hash_password("CorrectPassword!2026"),
        "role": "user",
        "account_status": "active",
    })
    client = TestClient(app)

    response = client.post(
        "/api/auth/login",
        json={"email": "person@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert database.login_logs.documents[0]["login_status"] == "failed"
    assert "password" not in database.login_logs.documents[0]


def test_authenticated_user_can_change_password(monkeypatch) -> None:
    database = FakeDatabase()
    user_id = ObjectId()
    database.users.documents.append({
        "_id": user_id,
        "email": "person@example.com",
        "password_hash": hash_password("TemporaryPassword!2026"),
        "role": "user",
        "account_status": "active",
    })
    monkeypatch.setattr(mongo, "database", database)
    client = TestClient(app)
    token = create_access_token(str(user_id))

    response = client.post(
        "/api/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "current_password": "TemporaryPassword!2026",
            "new_password": "NewSecurePassword!2026",
        },
    )

    assert response.status_code == 200
    assert verify_password("NewSecurePassword!2026", database.users.documents[0]["password_hash"])
    assert not verify_password("TemporaryPassword!2026", database.users.documents[0]["password_hash"])

    old_password_login = client.post(
        "/api/auth/login",
        json={"email": "person@example.com", "password": "TemporaryPassword!2026"},
    )
    new_password_login = client.post(
        "/api/auth/login",
        json={"email": "person@example.com", "password": "NewSecurePassword!2026"},
    )
    assert old_password_login.status_code == 401
    assert new_password_login.status_code == 200


def test_non_admin_cannot_access_admin_api(monkeypatch) -> None:
    database = FakeDatabase()
    user_id = ObjectId()
    database.users.documents.append({
        "_id": user_id,
        "email": "user@example.com",
        "role": "user",
        "account_status": "active",
    })
    monkeypatch.setattr(mongo, "database", database)
    token = create_access_token(str(user_id))

    response = TestClient(app).get(
        "/api/admin/dashboard/stats",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_admin_stats_separate_login_events_from_unique_users(monkeypatch) -> None:
    database = FakeDatabase()
    admin_id = ObjectId()
    user_id = ObjectId()
    now = datetime.now(timezone.utc)
    database.users.documents.extend([
        {"_id": admin_id, "email": "admin@example.com", "role": "admin", "account_status": "active", "created_at": now},
        {"_id": user_id, "email": "user@example.com", "role": "user", "account_status": "active", "created_at": now},
    ])
    database.login_logs.documents.extend([
        {"_id": ObjectId(), "user_id": user_id, "login_at": now, "login_status": "success", "authentication_method": "password"},
        {"_id": ObjectId(), "user_id": user_id, "login_at": now, "login_status": "success", "authentication_method": "password"},
        {"_id": ObjectId(), "user_id": admin_id, "login_at": now, "login_status": "success", "authentication_method": "password"},
        {"_id": ObjectId(), "user_id": user_id, "login_at": now, "login_status": "failed", "authentication_method": "password"},
    ])
    monkeypatch.setattr(mongo, "database", database)
    token = create_access_token(str(admin_id))

    response = TestClient(app).get(
        "/api/admin/dashboard/stats",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    stats = response.json()
    assert stats["total_registered_users"] == 2
    assert stats["total_successful_login_events"] == 3
    assert stats["total_unique_logged_in_users"] == 2
