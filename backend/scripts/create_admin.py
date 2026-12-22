import asyncio
from datetime import datetime, timezone

from pydantic import EmailStr, TypeAdapter, ValidationError

from app.core.config import get_settings
from app.core.security import hash_password
from app.database.client import mongo


async def main() -> None:
    settings = get_settings()
    if not settings.bootstrap_admin_email or not settings.bootstrap_admin_name:
        raise SystemExit("Set BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_NAME in backend/.env.")
    if len(settings.bootstrap_admin_password) < 12:
        raise SystemExit("Set BOOTSTRAP_ADMIN_PASSWORD to a unique password of at least 12 characters.")
    try:
        email = str(TypeAdapter(EmailStr).validate_python(settings.bootstrap_admin_email)).lower()
    except ValidationError as exc:
        raise SystemExit("BOOTSTRAP_ADMIN_EMAIL is invalid.") from exc

    await mongo.connect()
    if mongo.database is None:
        raise SystemExit("MongoDB did not connect; check MONGODB_URI.")
    now = datetime.now(timezone.utc)
    existing = await mongo.database.users.find_one({"email": email})
    if existing:
        await mongo.database.users.update_one(
            {"_id": existing["_id"]},
            {"$set": {"role": "admin", "account_status": "active", "updated_at": now}},
        )
        print(f"Existing account {email} was granted admin role.")
    else:
        await mongo.database.users.insert_one({
            "name": settings.bootstrap_admin_name.strip(),
            "email": email,
            "phone": None,
            "password_hash": hash_password(settings.bootstrap_admin_password),
            "role": "admin",
            "account_status": "active",
            "created_at": now,
            "updated_at": now,
            "last_login_at": None,
        })
        print(f"Admin account {email} was created.")
    await mongo.close()


if __name__ == "__main__":
    asyncio.run(main())
