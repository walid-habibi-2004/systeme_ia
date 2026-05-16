# Postman Testing Guide

## 1) Start backend

```bash
python3 run.py
```

Base URL:

```text
http://127.0.0.1:5000
```

## 2) Test upload endpoint

Endpoint:

```text
POST /upload
```

Postman setup:
- Method: `POST`
- URL: `http://127.0.0.1:5000/upload`
- Body -> `form-data`
- Add key:
  - Key: `file`
  - Type: `File`
  - Value: select a `.pdf` file

Expected success response:

```json
{
  "message": "File uploaded successfully",
  "chunks": 12
}
```

Common errors:
- `{"error":"No file uploaded"}` -> key must be exactly `file`
- `{"error":"Empty PDF"}` -> PDF has no extractable text

## 3) Test chat endpoint

Endpoint:

```text
POST /chat
```

Postman setup:
- Method: `POST`
- URL: `http://127.0.0.1:5000/chat`
- Headers:
  - `Content-Type: application/json`
- Body -> `raw` -> `JSON`:

```json
{
  "question": "What does this document talk about?"
}
```

Expected success response:

```json
{
  "answer": "..."
}
```

Common errors:
- `{"error":"Question is required"}` -> missing `question` field

## 4) Quick test order (important)
1. First call `POST /upload` with a PDF.
2. Then call `POST /chat` with your question.

If you call `/chat` before uploading documents, the answer quality will be poor or empty.

