from flask import Blueprint, request, jsonify

from app.services.rag_service import retrieve_context
from app.services.llm_service import generate_answer
from app.services.conversation_store import ConversationStore

chat_bp = Blueprint("chat", __name__)


def _get_store() -> ConversationStore:
    return chat_bp.store  # type: ignore[attr-defined]


@chat_bp.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json(silent=True) or {}

        question = data.get("question")
        conversation_id = data.get("conversationId")

        if not question:
            return jsonify({"error": "Question is required"}), 400

        context_chunks = retrieve_context(question)
        if not context_chunks:
            answer = "No relevant information found in indexed documents. Upload a PDF first or ask a more specific question."
            conversation = _get_store().create_or_append_exchange(conversation_id, question, answer)
            return jsonify({
                "answer": answer,
                "conversationId": conversation["id"],
            }), 200

        context = "\n\n".join(context_chunks)

        answer = generate_answer(context, question)
        conversation = _get_store().create_or_append_exchange(conversation_id, question, answer)

        return jsonify({
            "answer": answer,
            "conversationId": conversation["id"],
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500