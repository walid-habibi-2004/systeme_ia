import json
import os
from datetime import datetime, timezone
from threading import Lock
from typing import Any
from uuid import uuid4

from app.services.embedding_service import embed_documents, embed_query
from app.services.vector_service import EMBEDDING_DIMENSION, get_pinecone_index

CONVERSATIONS_NAMESPACE = os.getenv("PINECONE_CONVERSATIONS_NAMESPACE", "conversations")
METADATA_CONTENT_MAX = 12000


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _zero_vector() -> list[float]:
    return [0.0] * EMBEDDING_DIMENSION


def _truncate(text: str, max_len: int = METADATA_CONTENT_MAX) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


def _header_id(conversation_id: str) -> str:
    return f"conv::{conversation_id}"


def _message_id(conversation_id: str, message_id: str) -> str:
    return f"conv::{conversation_id}::msg::{message_id}"


def _message_to_api(message: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": message["id"],
        "role": message["role"],
        "content": message["content"],
        "createdAt": message.get("created_at") or message.get("createdAt"),
    }


class ConversationStore:
    """Persists chat history in Pinecone (separate namespace from PDF chunks)."""

    def __init__(self) -> None:
        self._index = get_pinecone_index()
        self._namespace = CONVERSATIONS_NAMESPACE
        self._lock = Lock()

    def _build_title(self, question: str) -> str:
        normalized = " ".join(question.strip().split())
        if not normalized:
            return "Untitled conversation"
        return normalized[:68] + "..." if len(normalized) > 68 else normalized

    def _embed_passage(self, text: str) -> list[float]:
        vectors = embed_documents([text or " "])
        return vectors[0] if vectors else _zero_vector()

    def _embed_search_query(self, text: str) -> list[float]:
        try:
            return embed_query(text)
        except Exception:
            return _zero_vector()

    def _fetch_header(self, conversation_id: str) -> dict[str, Any] | None:
        response = self._index.fetch(ids=[_header_id(conversation_id)], namespace=self._namespace)
        vectors = response.get("vectors") or {}
        record = vectors.get(_header_id(conversation_id))
        if not record:
            return None
        return record.get("metadata") or {}

    def create_or_append_exchange(
        self, conversation_id: str | None, question: str, answer: str
    ) -> dict[str, Any]:
        with self._lock:
            conv_id = conversation_id or str(uuid4())
            header_meta = self._fetch_header(conv_id)
            now = _utc_now_iso()

            if not header_meta:
                title = self._build_title(question)
                header_meta = {
                    "type": "conversation",
                    "conversation_id": conv_id,
                    "title": title,
                    "created_at": now,
                    "updated_at": now,
                    "message_count": 0,
                    "last_message_preview": "",
                }
            else:
                title = header_meta.get("title", "Untitled conversation")

            user_message = {
                "id": str(uuid4()),
                "role": "user",
                "content": question,
                "created_at": now,
            }
            assistant_message = {
                "id": str(uuid4()),
                "role": "assistant",
                "content": answer,
                "created_at": _utc_now_iso(),
            }

            message_vectors = []
            for message in (user_message, assistant_message):
                content = _truncate(message["content"])
                message_vectors.append(
                    {
                        "id": _message_id(conv_id, message["id"]),
                        "values": self._embed_passage(content),
                        "metadata": {
                            "type": "message",
                            "conversation_id": conv_id,
                            "message_id": message["id"],
                            "role": message["role"],
                            "content": content,
                            "created_at": message["created_at"],
                        },
                    }
                )

            message_count = int(header_meta.get("message_count", 0)) + 2
            last_preview = _truncate(assistant_message["content"], 120)

            header_meta.update(
                {
                    "type": "conversation",
                    "conversation_id": conv_id,
                    "title": title,
                    "updated_at": assistant_message["created_at"],
                    "message_count": message_count,
                    "last_message_preview": last_preview,
                }
            )

            header_vector = {
                "id": _header_id(conv_id),
                "values": self._embed_passage(f"{title}\n{last_preview}"),
                "metadata": header_meta,
            }

            self._index.upsert(
                vectors=[header_vector, *message_vectors],
                namespace=self._namespace,
            )

            return {
                "id": conv_id,
                "title": title,
                "created_at": header_meta.get("created_at", now),
                "updated_at": header_meta["updated_at"],
                "messages": [user_message, assistant_message],
            }

    def list_conversations(self, query: str | None = None) -> list[dict[str, Any]]:
        q = (query or "").strip()
        if q:
            vector = self._embed_search_query(q)
            top_k = 100
        else:
            vector = _zero_vector()
            top_k = 200

        response = self._index.query(
            vector=vector,
            top_k=top_k,
            namespace=self._namespace,
            include_metadata=True,
            filter={"type": {"$eq": "conversation"}},
        )

        result: list[dict[str, Any]] = []
        for match in response.get("matches", []):
            meta = match.get("metadata") or {}
            if meta.get("type") != "conversation":
                continue
            result.append(
                {
                    "id": meta.get("conversation_id") or match.get("id", "").replace("conv::", ""),
                    "title": meta.get("title", "Untitled conversation"),
                    "createdAt": meta.get("created_at"),
                    "updatedAt": meta.get("updated_at"),
                    "messageCount": int(meta.get("message_count", 0)),
                    "lastMessagePreview": meta.get("last_message_preview", ""),
                }
            )

        if q:
            q_lower = q.lower()
            result = [
                item
                for item in result
                if q_lower in item["title"].lower() or q_lower in item["lastMessagePreview"].lower()
            ]

        result.sort(key=lambda item: item.get("updatedAt") or "", reverse=True)
        return result

    def get_conversation(self, conversation_id: str) -> dict[str, Any] | None:
        header_meta = self._fetch_header(conversation_id)
        if not header_meta:
            return None

        response = self._index.query(
            vector=_zero_vector(),
            top_k=500,
            namespace=self._namespace,
            include_metadata=True,
            filter={
                "$and": [
                    {"type": {"$eq": "message"}},
                    {"conversation_id": {"$eq": conversation_id}},
                ]
            },
        )

        messages: list[dict[str, Any]] = []
        for match in response.get("matches", []):
            meta = match.get("metadata") or {}
            if meta.get("type") != "message":
                continue
            messages.append(
                {
                    "id": meta.get("message_id", ""),
                    "role": meta.get("role", "user"),
                    "content": meta.get("content", ""),
                    "created_at": meta.get("created_at"),
                }
            )

        messages.sort(key=lambda item: item.get("created_at") or "")

        return {
            "id": conversation_id,
            "title": header_meta.get("title", "Untitled conversation"),
            "createdAt": header_meta.get("created_at"),
            "updatedAt": header_meta.get("updated_at"),
            "messages": [_message_to_api(message) for message in messages],
        }

    def delete_conversation(self, conversation_id: str) -> bool:
        with self._lock:
            if not self._fetch_header(conversation_id):
                return False

            self._index.delete(
                filter={"conversation_id": {"$eq": conversation_id}},
                namespace=self._namespace,
            )
            return True

    def migrate_from_json(self, json_path: str) -> int:
        """One-time import from legacy conversations.json into Pinecone."""
        if not os.path.exists(json_path):
            return 0

        with open(json_path, "r", encoding="utf-8") as fh:
            payload = json.load(fh)

        migrated = 0
        for conversation in payload.get("conversations", []):
            conv_id = conversation.get("id") or str(uuid4())
            messages = conversation.get("messages", [])
            if not messages:
                continue

            for index in range(0, len(messages) - 1, 2):
                user_msg = messages[index]
                assistant_msg = messages[index + 1] if index + 1 < len(messages) else None
                if user_msg.get("role") != "user":
                    continue
                question = user_msg.get("content", "")
                answer = assistant_msg.get("content", "") if assistant_msg else ""
                self.create_or_append_exchange(conv_id, question, answer)

            migrated += 1

        return migrated
