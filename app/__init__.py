import os

from flask import Flask, jsonify
from flask_cors import CORS

from app.config import Config
from app.routes.upload import upload_bp
from app.routes.chat import chat_bp
from app.routes.conversations import conversations_bp


def create_app():
    app = Flask(__name__)
    CORS(app)

    @app.get("/")
    def root():
        return jsonify(
            {
                "name": "BTP Assistant API",
                "status": "ok",
                "endpoints": {
                    "health": "GET /health",
                    "chat": "POST /chat",
                    "upload": "POST /upload",
                    "conversations": "GET /conversations",
                },
            }
        )

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/favicon.ico")
    @app.get("/favicon.png")
    def favicon():
        return "", 204

    app.register_blueprint(upload_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(conversations_bp)

    # Lazy init: /health works even if Pinecone env vars are missing on Vercel.
    try:
        from app.services.conversation_store import ConversationStore

        store = ConversationStore()
        chat_bp.store = store  # type: ignore[attr-defined]
        conversations_bp.store = store  # type: ignore[attr-defined]

        if os.getenv("MIGRATE_CONVERSATIONS_TO_PINECONE", "").lower() in ("1", "true", "yes"):
            migrated = store.migrate_from_json(Config.LEGACY_CONVERSATIONS_JSON)
            if migrated:
                print(f"[BTP] Migrated {migrated} conversation(s) to Pinecone.")
    except Exception as exc:
        print(f"[BTP] Warning: conversation store unavailable: {exc}")

    return app
