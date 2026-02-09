"""MongoDB connection manager."""
import motor.motor_asyncio
from app.config import Config

_client: motor.motor_asyncio.AsyncIOMotorClient | None = None
_db: motor.motor_asyncio.AsyncIOMotorDatabase | None = None


async def connect_db():
    """Connect to MongoDB. Called on app startup."""
    global _client, _db
    _client = motor.motor_asyncio.AsyncIOMotorClient(Config.MONGODB_URI)
    _db = _client[Config.MONGODB_DB_NAME]
    # Create indexes
    await _db.users.create_index("username", unique=True)
    await _db.users.create_index("company_id")
    await _db.policies.create_index(
        [("company_id", 1), ("version", -1)], unique=True
    )


async def close_db():
    """Close MongoDB connection. Called on app shutdown."""
    global _client, _db
    if _client:
        _client.close()
    _client = None
    _db = None


def get_database() -> motor.motor_asyncio.AsyncIOMotorDatabase:
    """Get the database instance. Must call connect_db() first."""
    if _db is None:
        raise RuntimeError("Database not connected. Call connect_db() first.")
    return _db
