import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { uploadDocument, listDocuments, deleteDocument } from "../api";
import { Upload, FileText, Trash2, ArrowRight, ArrowLeft, Loader } from "lucide-react";

export default function Documents() {
  const navigate = useNavigate();
  const profileId = localStorage.getItem("profileId");
  const [docs, setDocs] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState(null);
  const [dragOver, setDragOver] = useState(false);

  useEffect(() => {
    if (!localStorage.getItem("username")) {
      navigate("/");
      return;
    }
    if (!profileId) {
      navigate("/setup");
      return;
    }
    loadDocs();
  }, [profileId]);

  const loadDocs = async () => {
    try {
      const result = await listDocuments(profileId);
      setDocs(Array.isArray(result) ? result : []);
    } catch (e) {
      console.error("Failed to load documents:", e);
      setDocs([]);
    }
  };

  const handleUpload = async (files) => {
    setUploading(true);
    setUploadStatus(null);

    for (const file of files) {
      try {
        const result = await uploadDocument(file, profileId, "unit");
        setUploadStatus({ type: "success", message: `${file.name}: ${result.chunks || 0} chunks indexed` });
      } catch (e) {
        setUploadStatus({ type: "error", message: `${file.name}: Upload failed` });
      }
    }

    await loadDocs();
    setUploading(false);
  };

  const handleDelete = async (docHash) => {
    if (!confirm("Remove this document from the knowledge base?")) return;
    await deleteDocument(docHash);
    await loadDocs();
  };

  const onDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    const files = Array.from(e.dataTransfer.files).filter(
      (f) => f.name.endsWith(".pdf") || f.name.endsWith(".txt") || f.name.endsWith(".md")
    );
    if (files.length) handleUpload(files);
  };

  return (
    <div className="docs-container">
      <div className="docs-card">
        <button className="back-btn" onClick={() => navigate(-1)} style={{ marginBottom: "1rem" }}>
          <ArrowLeft size={16} /> Back
        </button>
        <h1>Knowledge Base</h1>
        <p>Upload unit SOPs, regulations, or any documents the assistant should reference.</p>

        {/* Upload zone */}
        <div
          className={`drop-zone ${dragOver ? "drag-over" : ""}`}
          onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
          onDragLeave={() => setDragOver(false)}
          onDrop={onDrop}
          onClick={() => document.getElementById("file-input").click()}
        >
          {uploading ? (
            <Loader className="spin" size={32} />
          ) : (
            <Upload size={32} />
          )}
          <span>{uploading ? "Processing..." : "Drop PDF/TXT files here, or click to browse"}</span>
          <input
            id="file-input"
            type="file"
            accept=".pdf,.txt,.md"
            multiple
            hidden
            onChange={(e) => handleUpload(Array.from(e.target.files))}
          />
        </div>

        {uploadStatus && (
          <div className={`upload-status ${uploadStatus.type}`}>
            {uploadStatus.message}
          </div>
        )}

        {/* Document list */}
        <div className="doc-list">
          <h2>Indexed Documents {docs.length > 0 && <span className="doc-count">{docs.length}</span>}</h2>
          {docs.length === 0 ? (
            <p className="empty-state">No documents yet. Upload files to build your knowledge base.</p>
          ) : (
            docs.map((doc) => (
              <div key={doc.doc_hash} className="doc-item">
                <FileText size={18} />
                <div className="doc-info">
                  <span className="doc-name">{doc.filename}</span>
                  <span className="doc-type">{doc.doc_type === "regulation" ? "Official Regulation" : "Unit Document"}</span>
                </div>
                <button className="delete-btn" onClick={() => handleDelete(doc.doc_hash)}>
                  <Trash2 size={16} />
                </button>
              </div>
            ))
          )}
        </div>

        <button className="next-btn" onClick={() => navigate("/chat")}>
          <span>Start Chatting</span>
          <ArrowRight size={18} />
        </button>
      </div>
    </div>
  );
}
