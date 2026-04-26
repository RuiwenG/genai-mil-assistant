"""FastAPI application for GenAI.mil Assistant.

Endpoints:
- POST /profile          Create a user profile
- GET  /profile/{id}     Get a profile
- PUT  /profile/{id}     Update a profile
- GET  /profiles         List all profiles

- POST /documents/upload Upload and ingest a document
- GET  /documents/{pid}  List documents for a profile
- DELETE /documents/{hash} Delete a document

- POST /chat             RAG-powered chat
"""

import os
import shutil
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

import profile as profile_mod
import documents as doc_mod
import rag as rag_mod
import auth as auth_mod

app = FastAPI(title="GenAI.mil Assistant", version="0.1.0")

# CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path(__file__).parent / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# --- Auth Endpoints ---

class AuthRequest(BaseModel):
    username: str
    password: str


@app.post("/auth/signup")
def signup(data: AuthRequest):
    try:
        user = auth_mod.signup(data.username, data.password)
        return user
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/auth/login")
def login(data: AuthRequest):
    try:
        user = auth_mod.login(data.username, data.password)
        return user
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))


class LinkProfileRequest(BaseModel):
    username: str
    profile_id: str


@app.post("/auth/link-profile")
def link_profile(data: LinkProfileRequest):
    """Link a profile to a user account after profile creation."""
    try:
        return auth_mod.link_profile(data.username, data.profile_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# --- Profile Endpoints ---

class ProfileCreate(BaseModel):
    branch: str = ""
    rank: str = ""
    role: str = ""
    installation: str = ""
    unit: str = ""
    mos: str = ""
    additional_context: str = ""


class ProfileUpdate(BaseModel):
    branch: str | None = None
    rank: str | None = None
    role: str | None = None
    installation: str | None = None
    unit: str | None = None
    mos: str | None = None
    additional_context: str | None = None


@app.post("/profile")
def create_profile(data: ProfileCreate):
    return profile_mod.create_profile(data.model_dump())


@app.get("/profile/{profile_id}")
def get_profile(profile_id: str):
    p = profile_mod.get_profile(profile_id)
    if not p:
        raise HTTPException(status_code=404, detail="Profile not found")
    return p


@app.put("/profile/{profile_id}")
def update_profile(profile_id: str, data: ProfileUpdate):
    updates = {k: v for k, v in data.model_dump().items() if v is not None}
    p = profile_mod.update_profile(profile_id, updates)
    if not p:
        raise HTTPException(status_code=404, detail="Profile not found")
    return p


@app.get("/profiles")
def list_profiles():
    return profile_mod.list_profiles()


@app.delete("/profile/{profile_id}")
def delete_profile(profile_id: str):
    if profile_mod.delete_profile(profile_id):
        return {"status": "deleted"}
    raise HTTPException(status_code=404, detail="Profile not found")


# --- Document Endpoints ---

@app.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    profile_id: str = Form(...),
    doc_type: str = Form("unit"),
):
    """Upload a PDF or text file and ingest it into the vector store."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename")

    suffix = Path(file.filename).suffix.lower()
    if suffix not in [".pdf", ".txt", ".md"]:
        raise HTTPException(status_code=400, detail="Only .pdf, .txt, and .md files are supported")

    # Save uploaded file
    save_path = UPLOAD_DIR / f"{profile_id}_{file.filename}"
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Ingest
    try:
        if suffix == ".pdf":
            result = doc_mod.ingest_pdf(str(save_path), profile_id, doc_type)
        else:
            text = save_path.read_text(encoding="utf-8", errors="ignore")
            result = doc_mod.ingest_text(text, file.filename, profile_id, doc_type)
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")

    return result


@app.get("/documents/{profile_id}")
def list_documents(profile_id: str):
    return doc_mod.list_documents(profile_id)


@app.delete("/documents/{doc_hash}")
def delete_document(doc_hash: str):
    if doc_mod.delete_document(doc_hash):
        return {"status": "deleted"}
    raise HTTPException(status_code=404, detail="Document not found")


# --- Chat Endpoint ---

class ChatRequest(BaseModel):
    query: str
    profile_id: str
    chat_history: list[dict] = []


@app.post("/chat")
def chat(req: ChatRequest):
    """Main RAG chat endpoint."""
    # Load profile
    prof = profile_mod.get_profile(req.profile_id)
    if not prof:
        raise HTTPException(status_code=404, detail="Profile not found. Create a profile first.")

    # Run RAG pipeline
    try:
        result = rag_mod.run_query(
            query=req.query,
            profile=prof,
            profile_id=req.profile_id,
            chat_history=req.chat_history if req.chat_history else None,
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Chat failed: {str(e)}")

    return result


# --- Health ---

@app.get("/health")
def health():
    return {
        "status": "ok",
        "openai_key_set": bool(os.getenv("OPENAI_API_KEY")),
    }
