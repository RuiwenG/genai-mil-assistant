"""Layer 2: Document Upload, Chunking, and Embedding.

Handles PDF/text upload, splits into chunks, embeds via OpenAI,
and stores persistently in ChromaDB so documents survive across sessions.
"""

import os
import hashlib
from pathlib import Path
import pdfplumber
from openai import OpenAI
import chromadb

CHROMA_DIR = Path(__file__).parent / "data" / "chroma_db"
CHROMA_DIR.mkdir(parents=True, exist_ok=True)

UPLOAD_DIR = Path(__file__).parent / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Chunking config
CHUNK_SIZE = 1000  # characters
CHUNK_OVERLAP = 200

client_openai = None
chroma_client = None
collection = None


def init_documents():
    """Initialize OpenAI client and ChromaDB collection."""
    global client_openai, chroma_client, collection
    client_openai = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    chroma_client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = chroma_client.get_or_create_collection(
        name="mil_documents",
        metadata={"hnsw:space": "cosine"},
    )


def get_collection():
    """Get the ChromaDB collection, initializing if needed."""
    global collection
    if collection is None:
        init_documents()
    return collection


def ingest_pdf(file_path: str, profile_id: str, doc_type: str = "unit") -> dict:
    """Ingest a PDF: extract text, chunk, embed, store in ChromaDB.

    Args:
        file_path: Path to the PDF file.
        profile_id: The user's profile ID (for scoping documents).
        doc_type: "regulation" for official regs, "unit" for user-uploaded docs.

    Returns:
        dict with document metadata and chunk count.
    """
    print(f"[INGEST] Starting PDF ingestion: {file_path}")
    col = get_collection()

    # Extract text from PDF using pdfplumber (layout-aware, handles multi-column ARs)
    pages = []
    total_page_count = 0
    with pdfplumber.open(file_path) as pdf:
        total_page_count = len(pdf.pages)
        print(f"[INGEST] PDF has {total_page_count} pages")
        for i, page in enumerate(pdf.pages):
            text = page.extract_text(layout=True) or ""
            if text.strip():
                pages.append({"page_num": i + 1, "text": text})
            if (i + 1) % 10 == 0 or i == total_page_count - 1:
                print(f"[INGEST] Extracted text from page {i + 1}/{total_page_count}")

    if not pages:
        print("[INGEST] ERROR: No text extracted from PDF")
        return {"error": "No text could be extracted. This may be a scanned PDF — text-based PDFs from armypubs.army.mil work best."}

    # Warn if extracted text is suspiciously sparse (likely scanned)
    total_chars = sum(len(p["text"]) for p in pages)
    chars_per_page = total_chars / total_page_count if total_page_count else 0
    scanned_warning = chars_per_page < 100
    print(f"[INGEST] Extracted {total_chars} chars from {len(pages)} pages ({chars_per_page:.0f} chars/page)")
    if scanned_warning:
        print("[INGEST] WARNING: Low text density — PDF may be scanned")

    full_text = "\n".join(p["text"] for p in pages)
    doc_hash = hashlib.md5(full_text.encode()).hexdigest()[:12]
    filename = Path(file_path).name

    # Check if already ingested
    existing = col.get(where={"doc_hash": doc_hash})
    if existing and existing["ids"]:
        print(f"[INGEST] Already ingested: {filename} ({len(existing['ids'])} chunks)")
        return {
            "filename": filename,
            "status": "already_ingested",
            "chunks": len(existing["ids"]),
        }

    # Chunk the text and filter out empty chunks
    chunks = [c for c in chunk_text(full_text, CHUNK_SIZE, CHUNK_OVERLAP) if c["text"].strip()]
    print(f"[INGEST] Split into {len(chunks)} chunks (empty chunks removed)")

    # Embed all chunks
    print(f"[INGEST] Embedding {len(chunks)} chunks via OpenAI...")
    embeddings = embed_texts([c["text"] for c in chunks])
    print(f"[INGEST] Embedding complete")

    # Store in ChromaDB
    print(f"[INGEST] Storing in ChromaDB...")
    ids = [f"{doc_hash}_{i}" for i in range(len(chunks))]
    metadatas = [
        {
            "filename": filename,
            "doc_hash": doc_hash,
            "doc_type": doc_type,
            "profile_id": profile_id,
            "chunk_index": c["index"],
            "page_approx": c.get("page_approx", 0),
        }
        for c in chunks
    ]

    col.add(
        ids=ids,
        embeddings=embeddings,
        documents=[c["text"] for c in chunks],
        metadatas=metadatas,
    )
    print(f"[INGEST] Done! Stored {len(chunks)} chunks for {filename} (hash: {doc_hash})")

    result = {
        "filename": filename,
        "status": "ingested",
        "chunks": len(chunks),
        "doc_hash": doc_hash,
        "doc_type": doc_type,
    }
    if scanned_warning:
        result["warning"] = "Low text density detected — this PDF may be scanned. Retrieval quality may be poor."
    return result


def ingest_text(text: str, filename: str, profile_id: str, doc_type: str = "unit") -> dict:
    """Ingest raw text content (for .txt, .md files)."""
    col = get_collection()
    doc_hash = hashlib.md5(text.encode()).hexdigest()[:12]

    existing = col.get(where={"doc_hash": doc_hash})
    if existing and existing["ids"]:
        return {"filename": filename, "status": "already_ingested", "chunks": len(existing["ids"])}

    chunks = [c for c in chunk_text(text, CHUNK_SIZE, CHUNK_OVERLAP) if c["text"].strip()]
    embeddings = embed_texts([c["text"] for c in chunks])

    ids = [f"{doc_hash}_{i}" for i in range(len(chunks))]
    metadatas = [
        {
            "filename": filename,
            "doc_hash": doc_hash,
            "doc_type": doc_type,
            "profile_id": profile_id,
            "chunk_index": c["index"],
        }
        for c in chunks
    ]

    col.add(ids=ids, embeddings=embeddings, documents=[c["text"] for c in chunks], metadatas=metadatas)

    return {"filename": filename, "status": "ingested", "chunks": len(chunks), "doc_hash": doc_hash}


def query_documents(query: str, profile_id: str, n_results: int = 5) -> list[dict]:
    """Query ChromaDB for relevant document chunks.

    Returns chunks from both official regulations and user-uploaded docs,
    scoped to the user's profile.
    """
    col = get_collection()

    if col.count() == 0:
        return []

    query_embedding = embed_texts([query])[0]

    # Query: get chunks relevant to this profile OR shared regulations
    results = col.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        where={"$or": [
            {"profile_id": profile_id},
            {"doc_type": "regulation"},
        ]},
    )

    chunks = []
    if results and results["documents"]:
        for i, doc in enumerate(results["documents"][0]):
            chunks.append({
                "text": doc,
                "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                "distance": results["distances"][0][i] if results["distances"] else 0,
            })

    return chunks


def list_documents(profile_id: str) -> list[dict]:
    """List all documents ingested for a profile."""
    col = get_collection()
    if col.count() == 0:
        return []

    seen = {}

    # Query user's own documents
    try:
        user_results = col.get(where={"profile_id": profile_id})
        if user_results and user_results.get("metadatas"):
            for meta in user_results["metadatas"]:
                dh = meta["doc_hash"]
                if dh not in seen:
                    seen[dh] = {
                        "filename": meta["filename"],
                        "doc_hash": dh,
                        "doc_type": meta["doc_type"],
                        "profile_id": meta["profile_id"],
                    }
    except Exception as e:
        print(f"[LIST] Error querying user docs: {e}")

    # Query shared regulation documents
    try:
        reg_results = col.get(where={"doc_type": "regulation"})
        if reg_results and reg_results.get("metadatas"):
            for meta in reg_results["metadatas"]:
                dh = meta["doc_hash"]
                if dh not in seen:
                    seen[dh] = {
                        "filename": meta["filename"],
                        "doc_hash": dh,
                        "doc_type": meta["doc_type"],
                        "profile_id": meta["profile_id"],
                    }
    except Exception as e:
        print(f"[LIST] Error querying regulation docs: {e}")

    return list(seen.values())


def delete_document(doc_hash: str) -> bool:
    """Delete all chunks for a document by its hash."""
    col = get_collection()
    results = col.get(where={"doc_hash": doc_hash})
    if results and results["ids"]:
        col.delete(ids=results["ids"])
        return True
    return False


# --- Utilities ---

def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[dict]:
    """Split text into overlapping chunks."""
    chunks = []
    start = 0
    index = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]

        # Try to break at a sentence boundary
        if end < len(text):
            last_period = chunk.rfind(". ")
            last_newline = chunk.rfind("\n")
            break_point = max(last_period, last_newline)
            if break_point > chunk_size * 0.5:
                end = start + break_point + 1
                chunk = text[start:end]

        chunks.append({"text": chunk.strip(), "index": index})
        index += 1
        start = end - overlap

    return chunks


def embed_texts(texts: list[str], batch_size: int = 100) -> list[list[float]]:
    """Embed a list of texts using OpenAI embedding API, in batches."""
    global client_openai
    if client_openai is None:
        init_documents()

    all_embeddings = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        print(f"[INGEST] Embedding batch {i // batch_size + 1}/{(len(texts) - 1) // batch_size + 1} ({len(batch)} chunks)")
        response = client_openai.embeddings.create(
            model="text-embedding-3-small",
            input=batch,
        )
        all_embeddings.extend([item.embedding for item in response.data])

    return all_embeddings
