# app/repository/redis_repo.py

class RedisRepository:
    def __init__(self):
        # Blank to prevent trying to connect to a non-existent machine server
        pass

    def acquire_lock(self, lock_key: str, owner_id: str, ttl: int = 900) -> bool:
        # Always return True to pretend the concurrency lock was successful
        return True

    def release_lock(self, lock_key: str, owner_id: str) -> None:
        # Do nothing when releasing the fake lock
        return