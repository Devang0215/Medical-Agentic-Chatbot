from functools import lru_cache

from pinecone import Pinecone, ServerlessSpec
from sentence_transformers import SentenceTransformer

from app.config import settings

# Local Embedding Model


@lru_cache
def get_embedding_model():
    return SentenceTransformer("all-MiniLM-L6-v2")


@lru_cache
def get_pinecone():
    if not settings.PINECONE_API_KEY:
        raise ValueError("Pinecone API key is not set in the environment variables.")
    return Pinecone(api_key=settings.PINECONE_API_KEY)


def ensure_index():
    pc = get_pinecone()
    if not pc.has_index(settings.PINECONE_INDEX):
        pc.create_index(
            settings.PINECONE_INDEX,
            dimension=384,
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1"),
        )
    return pc.Index(settings.PINECONE_INDEX)


def embed(texts):
    model = get_embedding_model()
    return model.encode(
        texts, convert_to_numpy=True, normalize_embeddings=True
    ).tolist()


def search_kb(query, top_k=5):
    index = ensure_index()
    vector = embed([query])[0]
    result = index.query(vector=vector, top_k=top_k, include_metadata=True)
    return [
        {
            "page": m.metadata.get("page"),
            "text": m.metadata.get("text", ""),
            "score": round(m.score, 4),
            "source": "Gale Encyclopedia (2002)",
        }
        for m in result.matches
        if m.score >= 0.30
    ]
