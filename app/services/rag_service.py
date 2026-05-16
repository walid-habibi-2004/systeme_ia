from app.services.embedding_service import embed_query
from app.services.vector_service import search_vectors


def retrieve_context(question):
    query_embedding = embed_query(question)
    results = search_vectors(query_embedding)
    return results