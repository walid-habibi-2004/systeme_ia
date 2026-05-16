from flask import Blueprint, request, jsonify

from app.services.pdf_service import extract_text
from app.utils.chunker import split_text
from app.utils.text_cleaner import clean_text
from app.services.embedding_service import embed_documents
from app.services.vector_service import store_vectors

upload_bp = Blueprint("upload", __name__)

@upload_bp.route("/upload", methods=["POST"])
def upload_file():
    try:
        if "file" not in request.files:
            return jsonify({"error": "No file uploaded"}), 400

        file = request.files["file"]

        text = extract_text(file)

        if not text:
            return jsonify({"error": "Empty PDF"}), 400

        cleaned_text = clean_text(text)
        chunks = split_text(cleaned_text)
        chunks = [chunk for chunk in chunks if len(chunk.strip()) > 40]
        if not chunks:
            return jsonify({"error": "No usable chunks after cleaning"}), 400

        embeddings = embed_documents(chunks)

        store_vectors(chunks, embeddings, file.filename)

        return jsonify({
            "message": "File uploaded successfully",
            "chunks": len(chunks)
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500