import hashlib

class DeduplicationService:
    @staticmethod
    def compute_sha256(file_bytes: bytes) -> str:
        """Generates a cryptographic fingerprint of a binary file payload."""
        hasher = hashlib.sha256()
        hasher.update(file_bytes)
        return hasher.hexdigest()