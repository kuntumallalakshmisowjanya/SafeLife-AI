from app.core.config import get_settings
from pymongo import ASCENDING, DESCENDING

INDEXES = {
    "users": [
        ([("email", ASCENDING)], {"unique": True, "name": "email_1"}),
        ([("created_at", DESCENDING)], {"name": "users_created_at"}),
        ([("last_login_at", DESCENDING)], {"name": "users_last_login"}),
    ],
    "login_logs": [
        ([("user_id", ASCENDING), ("login_at", DESCENDING)], {"name": "login_user_time"}),
        ([("login_status", ASCENDING), ("login_at", DESCENDING)], {"name": "login_status_time"}),
        (
            [("login_at", ASCENDING)],
            {"expireAfterSeconds": 15552000, "name": "login_logs_retention_ttl"},
        ),
    ],
    "emergency_contacts": [
        (
            [("user_id", ASCENDING), ("created_at", DESCENDING)],
            {"name": "contacts_by_user_created"},
        ),
    ],
    "emergency_requests": [
        ([("request_id", ASCENDING)], {"unique": True, "name": "request_id_unique"}),
        (
            [("user_id", ASCENDING), ("created_at", DESCENDING)],
            {"name": "user_id_1_created_at_-1"},
        ),
        (
            [("emergency_type", ASCENDING), ("created_at", DESCENDING)],
            {"name": "requests_by_type_created"},
        ),
        (
            [("status", ASCENDING), ("created_at", DESCENDING)],
            {"name": "requests_by_status_created"},
        ),
    ],
    "emergency_history": [
        (
            [("emergency_request_id", ASCENDING)],
            {
                "unique": True,
                "partialFilterExpression": {"emergency_request_id": {"$type": "string"}},
                "name": "history_request_unique",
            },
        ),
        (
            [("user_id", ASCENDING), ("created_at", DESCENDING)],
            {"name": "history_by_user_created"},
        ),
    ],
    "notifications": [
        (
            [("request_id", ASCENDING), ("created_at", DESCENDING)],
            {"name": "request_id_1_created_at_-1"},
        ),
    ],
    "agent_logs": [
        (
            [("emergency_request_id", ASCENDING), ("created_at", DESCENDING)],
            {"name": "agent_logs_by_request_created"},
        ),
    ],
    "admin_audit_logs": [
        (
            [("admin_user_id", ASCENDING), ("created_at", DESCENDING)],
            {"name": "audit_by_admin_created"},
        ),
        (
            [("created_at", ASCENDING)],
            {"expireAfterSeconds": 31536000, "name": "admin_audit_365d_ttl"},
        ),
    ],
}


async def create_indexes(database) -> None:
    settings = get_settings()
    for collection_name, index_definitions in INDEXES.items():
        collection = database[collection_name]
        for keys, options in index_definitions:
            index_options = dict(options)
            if collection_name == "login_logs" and index_options.get("expireAfterSeconds") is not None:
                index_options["expireAfterSeconds"] = settings.login_log_retention_days * 86400
            if collection_name == "admin_audit_logs" and index_options.get("expireAfterSeconds") is not None:
                index_options["expireAfterSeconds"] = settings.admin_audit_retention_days * 86400
            await collection.create_index(keys, **index_options)
