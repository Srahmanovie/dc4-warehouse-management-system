from typing import Optional
from pathlib import Path
from PIL import Image
import torch
from sentence_transformers import SentenceTransformer
from app.config import settings


class EmbeddingService:
    _model: Optional[SentenceTransformer] = None

    @classmethod
    def get_model(cls) -> SentenceTransformer:
        if cls._model is None:
            cls._model = SentenceTransformer(settings.embedding_model)
        return cls._model

    @classmethod
    async def generate_embedding(cls, image_path: str | Path) -> list[float]:
        """Generate CLIP embedding for an image."""
        model = cls.get_model()

        # Load and preprocess image
        image = Image.open(image_path).convert("RGB")

        # Generate embedding
        with torch.no_grad():
            embedding = model.encode(image, convert_to_tensor=True)
            embedding = embedding.cpu().numpy().tolist()

        return embedding

    @classmethod
    async def generate_embeddings_batch(cls, image_paths: list[str | Path]) -> list[list[float]]:
        """Generate embeddings for multiple images."""
        model = cls.get_model()

        images = [Image.open(p).convert("RGB") for p in image_paths]

        with torch.no_grad():
            embeddings = model.encode(images, convert_to_tensor=True, batch_size=32)
            embeddings = embeddings.cpu().numpy().tolist()

        return embeddings