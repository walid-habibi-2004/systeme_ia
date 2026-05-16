#!/usr/bin/env python3
"""Import legacy data/conversations.json into Pinecone (run once)."""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.config import Config
from app.services.conversation_store import ConversationStore


def main() -> None:
    store = ConversationStore()
    path = Config.LEGACY_CONVERSATIONS_JSON
    count = store.migrate_from_json(path)
    print(f"Migrated {count} conversation(s) from {path}")


if __name__ == "__main__":
    main()
