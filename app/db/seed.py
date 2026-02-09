"""Database seeding with initial users and policies."""
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from passlib.context import CryptContext
from app.db.mongodb import get_database

logger = logging.getLogger(__name__)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def seed_database():
    """Seed users and policies if collections are empty. Idempotent."""
    db = get_database()

    # Load seed data
    seed_path = Path(__file__).parent / "seed_data.json"
    with open(seed_path) as f:
        seed_data = json.load(f)

    # Seed users if empty
    if await db.users.count_documents({}) == 0:
        users = []
        for user_data in seed_data["users"]:
            users.append({
                "username": user_data["username"],
                "password_hash": pwd_context.hash(user_data["password"]),
                "full_name": user_data["full_name"],
                "email": user_data["email"],
                "role": user_data["role"],
                "company_id": user_data["company_id"],
                "company_name": user_data["company_name"],
                "is_admin": user_data["is_admin"],
                "policy_up_to_date": False,
                "created_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc),
            })
        await db.users.insert_many(users)
        logger.info(f"Seeded {len(users)} users")
    else:
        logger.info("Users collection not empty, skipping seed")

    # Seed policies if any are provided and collection is empty
    if seed_data.get("policies") and await db.policies.count_documents({}) == 0:
        policies = []
        for policy_data in seed_data["policies"]:
            policies.append({
                "company_id": policy_data["company_id"],
                "company_name": policy_data["company_name"],
                "version": policy_data["version"],
                "rules": policy_data["rules"],
                "raw_text": "",
                "raw_text_preview": policy_data.get("raw_text_preview", ""),
                "source_filename": policy_data.get("source_filename", ""),
                "is_seed": policy_data.get("is_seed", False),
                "created_at": datetime.now(timezone.utc),
            })
        await db.policies.insert_many(policies)
        logger.info(f"Seeded {len(policies)} policies")
    else:
        logger.info("No seed policies to insert (admin will upload via UI)")
