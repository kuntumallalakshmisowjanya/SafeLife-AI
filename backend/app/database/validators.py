from pymongo.errors import CollectionInvalid

COLLECTION_VALIDATORS = {
    "users": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["name", "email", "password_hash", "role", "account_status", "created_at", "updated_at"],
            "properties": {
                "name": {"bsonType": "string", "minLength": 2, "maxLength": 100},
                "email": {"bsonType": "string"},
                "phone": {"bsonType": ["string", "null"]},
                "password_hash": {"bsonType": "string"},
                "role": {"enum": ["user", "admin"]},
                "account_status": {"enum": ["active", "deactivated"]},
                "created_at": {"bsonType": "date"},
                "updated_at": {"bsonType": "date"},
                "last_login_at": {"bsonType": ["date", "null"]},
            },
        }
    },
    "login_logs": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["login_at", "login_status", "session_id", "authentication_method"],
            "properties": {
                "user_id": {"bsonType": ["objectId", "string", "null"]},
                "login_at": {"bsonType": "date"},
                "login_status": {"enum": ["success", "failed"]},
                "session_id": {"bsonType": "string"},
                "authentication_method": {"bsonType": "string"},
            },
        }
    },
    "emergency_requests": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["emergency_type", "description", "location_consent", "status", "created_at", "updated_at"],
            "properties": {
                "user_id": {"bsonType": ["objectId", "string", "null"]},
                "emergency_type": {"enum": ["medical", "road_accident", "women_safety", "elderly", "other"]},
                "description": {"bsonType": "string", "maxLength": 3000},
                "location_consent": {"bsonType": "bool"},
                "status": {"bsonType": "string"},
                "created_at": {"bsonType": "date"},
                "updated_at": {"bsonType": "date"},
            },
        }
    },
    "emergency_contacts": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["user_id", "contact_name", "phone_number", "relationship", "created_at"],
            "properties": {
                "contact_name": {"bsonType": "string", "minLength": 2, "maxLength": 100},
                "phone_number": {"bsonType": "string", "minLength": 7, "maxLength": 30},
                "relationship": {"bsonType": "string", "maxLength": 50},
                "created_at": {"bsonType": "date"},
            },
        }
    },
    "emergency_history": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["user_id", "emergency_request_id", "emergency_type", "status", "created_at"],
            "properties": {
                "emergency_type": {"bsonType": "string"},
                "status": {"bsonType": "string"},
                "created_at": {"bsonType": "date"},
            },
        }
    },
    "notifications": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["notification_type", "approval_status", "delivery_status", "created_at"],
            "properties": {
                "notification_type": {"bsonType": "string"},
                "approval_status": {"enum": ["pending", "approved", "rejected"]},
                "delivery_status": {"bsonType": "string"},
                "created_at": {"bsonType": "date"},
            },
        }
    },
    "agent_logs": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["emergency_request_id", "agent_name", "execution_status", "execution_time", "created_at"],
            "properties": {
                "agent_name": {"bsonType": "string"},
                "execution_status": {"bsonType": "string"},
                "execution_time": {"bsonType": ["double", "int", "long"]},
                "created_at": {"bsonType": "date"},
            },
        }
    },
    "admin_audit_logs": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["admin_user_id", "action", "target_type", "target_id", "created_at"],
            "properties": {
                "admin_user_id": {"bsonType": "string"},
                "action": {"bsonType": "string"},
                "target_type": {"bsonType": "string"},
                "target_id": {"bsonType": "string"},
                "created_at": {"bsonType": "date"},
            },
        }
    },
}


async def apply_validators(database) -> None:
    existing = set(await database.list_collection_names())
    for name, validator in COLLECTION_VALIDATORS.items():
        if name in existing:
            await database.command(
                "collMod",
                name,
                validator=validator,
                validationLevel="moderate",
                validationAction="error",
            )
        else:
            try:
                await database.create_collection(
                    name,
                    validator=validator,
                    validationLevel="strict",
                    validationAction="error",
                )
            except CollectionInvalid:
                # Another application process may have created the collection concurrently.
                await database.command(
                    "collMod",
                    name,
                    validator=validator,
                    validationLevel="moderate",
                    validationAction="error",
                )
