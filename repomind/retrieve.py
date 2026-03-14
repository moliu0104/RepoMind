from sentence_transformers import SentenceTransformer


def retrieve(query, collection, k=6):
    model = SentenceTransformer("all-MiniLM-L6-v2")
    embedding = model.encode(query).tolist()
    results = collection.query(query_embeddings=[embedding], n_results=k)
    return [
        {"path": meta["path"], "chunk": doc}
        for meta, doc in zip(results["metadatas"][0], results["documents"][0])
    ]
