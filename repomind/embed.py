import os, chromadb
from sentence_transformers import SentenceTransformer


def embed_and_store(chunks, owner, repo):
    model = SentenceTransformer("all-MiniLM-L6-v2")
    db_path = os.path.expanduser(f"~/.repomind/{owner}-{repo}")
    os.makedirs(db_path, exist_ok=True)
    client = chromadb.PersistentClient(path=db_path)
    collection = client.get_or_create_collection(f"{owner}-{repo}")

    texts = [c["chunk"] for c in chunks]
    embeddings = model.encode(texts, show_progress_bar=True).tolist()

    collection.upsert(
        ids=[c["chunk_id"] for c in chunks],
        embeddings=embeddings,
        documents=texts,
        metadatas=[{"path": c["path"], "chunk_id": c["chunk_id"]} for c in chunks],
    )
    return collection
