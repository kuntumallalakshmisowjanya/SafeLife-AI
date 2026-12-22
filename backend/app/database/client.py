from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import get_settings
from app.database.indexes import create_indexes
from app.database.validators import apply_validators


class MongoDatabase:
    client: AsyncIOMotorClient | None = None
    database: AsyncIOMotorDatabase | None = None

    async def connect(self) -> None:
        settings = get_settings()
        if not settings.mongodb_uri:
            self.client = None
            self.database = None
            return
        client = AsyncIOMotorClient(settings.mongodb_uri)
        database = client[settings.mongodb_database]
        try:
            await database.command("ping")
            await apply_validators(database)
            await create_indexes(database)
        except Exception:
            client.close()
            self.client = None
            self.database = None
            raise
        self.client = client
        self.database = database

    async def close(self) -> None:
        if self.client:
            self.client.close()

mongo = MongoDatabase()
