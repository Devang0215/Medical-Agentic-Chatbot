from functools import lru_cache
from pinecone import Pinecone,ServerlessSpec
from opensai import OpenAI
from app.config import settings

@lru_cache()
def clients():
    if not settings.OPENAI_API_KEY or not settings.PINECONE_API_KEY:
        raise ValueError("OPENAI and Pinecone API keys are not set in the environment variables.")
    return OpenAI(api_key=settings.OPENAI_API_KEY), Pinecone(api_key=settings.PINECONE_API_KEY)

def ensure_index():
    _,pc = clients()
    if not pc.has_index(settings.PINECONE_INDEX):
        pc.create_index(settings.PINECONE_INDEX, dimension=1536, metric="cosine", spec=ServerlessSpec(cloud="aws", region="us-east-1"))
    return pc.Index(settings.PINECONE_INDEX)


def embed(texts):
    openai,_ = clients()
    return [x.embedding for x in openai.embeddings.create(model=settings.OPENAI_EMBED_MODEL, input=texts).data]


def search_kb(query,top_k = 5):
    index = ensure_index()
    vector = embed([query])[0]
    result = index.query(vector=vector, top_k=top_k, include_metadata=True)
    return [{'page':m.metadata.get('page'), 'text':m.metadata.get('text',''), 'score':round(m.score, 4), 'source':'Gale Encyclopedia (2002)'} for m in result.matches if m.score >= 0.30]