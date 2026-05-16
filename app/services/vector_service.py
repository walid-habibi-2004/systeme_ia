import os

from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec

load_dotenv()

EMBEDDING_DIMENSION = 384

_pc = None
_index = None


def _get_pc() -> Pinecone:
    global _pc
    if _pc is None:
        api_key = os.getenv("PINECONE_API_KEY")
        if not api_key:
            raise RuntimeError("PINECONE_API_KEY is not set")
        _pc = Pinecone(api_key=api_key)
    return _pc


def get_pinecone_index():
    global _index
    if _index is not None:
        return _index

    index_name = os.getenv("PINECONE_INDEX_NAME")
    if not index_name:
        raise RuntimeError("PINECONE_INDEX_NAME is not set")

    pc = _get_pc()
    existing_indexes = [index["name"] for index in pc.list_indexes()]

    if index_name not in existing_indexes:
        pc.create_index(
            name=index_name,
            dimension=EMBEDDING_DIMENSION,
            metric="cosine",
            spec=ServerlessSpec(
                cloud="aws",
                region="us-east-1",
            ),
        )

    _index = pc.Index(index_name)
    return _index


def store_vectors(chunks, embeddings, source):
    vectors = []

    for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
        vectors.append(
            {
                "id": f"{source}-{i}",
                "values": embedding,
                "metadata": {
                    "text": chunk,
                    "source": source,
                },
            }
        )

    get_pinecone_index().upsert(vectors=vectors)


def search_vectors(query_embedding, top_k=5):
    response = get_pinecone_index().query(
        vector=query_embedding,
        top_k=top_k,
        include_metadata=True,
    )

    return [match["metadata"]["text"] for match in response["matches"]]
