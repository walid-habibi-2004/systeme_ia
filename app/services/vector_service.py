import os

from pinecone import Pinecone, ServerlessSpec
from dotenv import load_dotenv

load_dotenv()

EMBEDDING_DIMENSION = 384

pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))

index_name = os.getenv("PINECONE_INDEX_NAME")

_index = None


def get_pinecone_index():
    global _index
    if _index is not None:
        return _index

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


# Backward-compatible module-level index reference
index = get_pinecone_index()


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
