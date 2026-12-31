import numpy as np

from sentence_transformers import SentenceTransformer




class LocalEmbedder:

    name = "BAAI/bge-m3"
    revision = "5617a9f61b028005a4858fdac845db406aefb181"
    dimensions = 1024

    def __init__(self, download: bool = False):

        self.model = SentenceTransformer(
            self.name,
            revision=self.revision,
            device="cpu",
            trust_remote_code=False,
            local_files_only=not download,
        )

        self.model.max_seq_length = 512

    def embed(self, texts: list[str]) -> np.ndarray:

        vectors = self.model.encode(
            texts,
            batch_size=4,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )

        if vectors.shape != (len(texts), self.dimensions):
            raise ValueError("Unexpected embedding dimensions")

        if not np.isfinite(vectors).all():
            raise ValueError("Invalid embedding values")

        return vectors