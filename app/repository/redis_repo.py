# app/repository/redis_repo.py

class RedisRepository:
    def __init__(self):
        pass

    def acquire_lock(self, lock_key: str, owner_id: str, ttl: int = 900) -> bool:
        return True

    def release_lock(self, lock_key: str, owner_id: str) -> None:
        return