from flask import Blueprint, jsonify, request

from app.services.conversation_store import ConversationStore

conversations_bp = Blueprint("conversations", __name__)


def _get_store() -> ConversationStore:
    store = getattr(conversations_bp, "store", None)
    if store is None:
        raise RuntimeError("Conversation store is not configured. Check PINECONE_API_KEY on Vercel.")
    return store


@conversations_bp.route("/conversations", methods=["GET"])
def list_conversations():
    try:
        query = request.args.get("query", "")
        conversations = _get_store().list_conversations(query=query)
        return jsonify({"conversations": conversations})
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 503
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@conversations_bp.route("/conversations/<conversation_id>", methods=["GET"])
def get_conversation(conversation_id: str):
    try:
        conversation = _get_store().get_conversation(conversation_id)
        if not conversation:
            return jsonify({"error": "Conversation not found"}), 404
        return jsonify(conversation)
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 503
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@conversations_bp.route("/conversations/<conversation_id>", methods=["DELETE"])
def delete_conversation(conversation_id: str):
    try:
        deleted = _get_store().delete_conversation(conversation_id)
        if not deleted:
            return jsonify({"error": "Conversation not found"}), 404
        return jsonify({"message": "Conversation deleted"})
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 503
    except Exception as e:
        return jsonify({"error": str(e)}), 500
