import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    HUGGINGFACE_API_KEY = os.getenv("HUGGINGFACE_API_KEY")
    PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
    PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME")
    PINECONE_CONVERSATIONS_NAMESPACE = os.getenv("PINECONE_CONVERSATIONS_NAMESPACE", "conversations")
    LEGACY_CONVERSATIONS_JSON = os.getenv(
        "LEGACY_CONVERSATIONS_JSON",
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "conversations.json")),
    )