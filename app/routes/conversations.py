from flask import Blueprint, jsonify, request

from app.services.conversation_store import ConversationStore

conversations_bp = Blueprint("conversations", __name__)


def _get_store() -> ConversationStore:
    return conversations_bp.store  # type: ignore[attr-defined]


@conversations_bp.route("/conversations", methods=["GET"])
def list_conversations():
    query = request.args.get("query", "")
    conversations = _get_store().list_conversations(query=query)
    return jsonify({"conversations": conversations})


@conversations_bp.route("/conversations/<conversation_id>", methods=["GET"])
def get_conversation(conversation_id: str):
    conversation = _get_store().get_conversation(conversation_id)
    if not conversation:
        return jsonify({"error": "Conversation not found"}), 404
    return jsonify(conversation)


@conversations_bp.route("/conversations/<conversation_id>", methods=["DELETE"])
def delete_conversation(conversation_id: str):
    deleted = _get_store().delete_conversation(conversation_id)
    if not deleted:
        return jsonify({"error": "Conversation not found"}), 404
    return jsonify({"message": "Conversation deleted"})

