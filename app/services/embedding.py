# app/services/embedding.py
from sentence_transformers import SentenceTransformer

class EmbeddingService:
    def __init__(self):
        # Local, ultra-fast model that runs on CPU natively
        self.model = SentenceTransformer('all-MiniLM-L6-v2')

    def generate_embedding(self, text: str) -> list[float]:
        """Converts text profiles into 384-dimensional floating-point arrays."""
        return self.model.encode(text).tolist()