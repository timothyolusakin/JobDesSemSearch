from __future__ import annotations
from sentence_transformers import SentenceTransformer, util


class SBERTSemanticMatcher:
    """Infrastructure service wrapping SentenceTransformer embeddings."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        self.model = SentenceTransformer(model_name)

    def compute_similarity(self, text_a: str, text_b: str) -> float:
        emb_a = self.model.encode(text_a, convert_to_tensor=True)
        emb_b = self.model.encode(text_b, convert_to_tensor=True)
        return float(util.cos_sim(emb_a, emb_b).item())

    def encode_chunks(self, chunks: list[str]):
        """Encode a list of text chunks into tensor embeddings."""
        if not chunks:
            return None
        return self.model.encode(chunks, convert_to_tensor=True)

    def compute_chunk_matrix(self, cv_chunks: list[str], jd_chunks: list[str]) -> list[list[float]]:
        """Compute cosine similarity matrix between CV chunks and JD chunks.
        
        Returns 2D list matrix of shape (len(cv_chunks), len(jd_chunks)).
        """
        if not cv_chunks or not jd_chunks:
            return []

        emb_cv = self.encode_chunks(cv_chunks)
        emb_jd = self.encode_chunks(jd_chunks)

        sim_matrix_tensor = util.cos_sim(emb_cv, emb_jd)  # shape: (len(cv_chunks), len(jd_chunks))

        # Convert tensor to nested Python float list
        matrix: list[list[float]] = []
        for i in range(len(cv_chunks)):
            row: list[float] = [float(sim_matrix_tensor[i][j].item()) for j in range(len(jd_chunks))]
            matrix.append(row)

        return matrix