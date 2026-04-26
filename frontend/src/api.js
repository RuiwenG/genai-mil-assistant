const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

export async function signup(username, password) {
  const res = await fetch(`${API_BASE}/auth/signup`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || "Signup failed");
  }
  return res.json();
}

export async function login(username, password) {
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || "Login failed");
  }
  return res.json();
}

export async function linkProfile(username, profileId) {
  const res = await fetch(`${API_BASE}/auth/link-profile`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, profile_id: profileId }),
  });
  return res.json();
}

export async function createProfile(data) {
  const res = await fetch(`${API_BASE}/profile`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  return res.json();
}

export async function getProfile(profileId) {
  const res = await fetch(`${API_BASE}/profile/${profileId}`);
  if (!res.ok) return null;
  return res.json();
}

export async function updateProfile(profileId, data) {
  const res = await fetch(`${API_BASE}/profile/${profileId}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  return res.json();
}

export async function uploadDocument(file, profileId, docType = "unit") {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("profile_id", profileId);
  formData.append("doc_type", docType);
  const res = await fetch(`${API_BASE}/documents/upload`, {
    method: "POST",
    body: formData,
  });
  return res.json();
}

export async function listDocuments(profileId) {
  const res = await fetch(`${API_BASE}/documents/${profileId}`);
  return res.json();
}

export async function deleteDocument(docHash) {
  const res = await fetch(`${API_BASE}/documents/${docHash}`, { method: "DELETE" });
  return res.json();
}

export async function sendChat(query, profileId, chatHistory = []) {
  const res = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, profile_id: profileId, chat_history: chatHistory }),
  });
  return res.json();
}
