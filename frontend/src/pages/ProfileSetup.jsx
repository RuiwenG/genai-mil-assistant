import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { createProfile, getProfile, updateProfile, linkProfile } from "../api";
import { Shield, ArrowLeft } from "lucide-react";

const BRANCHES = ["US Army", "US Air Force", "US Navy", "US Marine Corps", "US Space Force", "US Coast Guard"];

const ARMY_RANKS = [
  "PVT (E-1)", "PV2 (E-2)", "PFC (E-3)", "SPC (E-4)", "CPL (E-4)",
  "SGT (E-5)", "SSG (E-6)", "SFC (E-7)", "MSG (E-8)", "1SG (E-8)", "SGM (E-9)", "CSM (E-9)",
  "2LT (O-1)", "1LT (O-2)", "CPT (O-3)", "MAJ (O-4)", "LTC (O-5)", "COL (O-6)",
  "WO1 (W-1)", "CW2 (W-2)", "CW3 (W-3)", "CW4 (W-4)", "CW5 (W-5)",
];

const COMMON_ROLES = [
  "S1 Personnel NCO", "S1 Officer", "S2 Intelligence", "S3 Operations",
  "S4 Supply/Logistics", "S6 Signal/Comms", "Company Commander",
  "Platoon Leader", "Platoon Sergeant", "First Sergeant", "XO",
  "Contracting Officer", "Training NCO", "Maintenance NCO",
  "Other (type below)",
];

export default function ProfileSetup() {
  const navigate = useNavigate();
  const username = localStorage.getItem("username");
  const existingProfileId = localStorage.getItem("profileId");
  const isEditing = !!existingProfileId;

  useEffect(() => {
    if (!username) {
      navigate("/");
    }
  }, [username]);

  const [form, setForm] = useState({
    branch: "",
    rank: "",
    role: "",
    installation: "",
    unit: "",
    mos: "",
    additional_context: "",
  });
  const [customRole, setCustomRole] = useState("");
  const [loading, setLoading] = useState(false);
  const [initialLoading, setInitialLoading] = useState(isEditing);
  const [step, setStep] = useState(0);

  useEffect(() => {
    if (!existingProfileId) return;
    getProfile(existingProfileId).then((p) => {
      if (p) {
        const role = COMMON_ROLES.includes(p.role) ? p.role : "Other (type below)";
        setForm({
          branch: p.branch || "",
          rank: p.rank || "",
          role: role,
          installation: p.installation || "",
          unit: p.unit || "",
          mos: p.mos || "",
          additional_context: p.additional_context || "",
        });
        if (role === "Other (type below)") {
          setCustomRole(p.role || "");
        }
      }
      setInitialLoading(false);
    });
  }, [existingProfileId]);

  const set = (key, val) => setForm((f) => ({ ...f, [key]: val }));

  const handleSubmit = async () => {
    setLoading(true);
    const data = {
      ...form,
      role: form.role === "Other (type below)" ? customRole : form.role,
    };
    try {
      if (isEditing) {
        await updateProfile(existingProfileId, data);
        navigate("/chat");
      } else {
        const profile = await createProfile(data);
        localStorage.setItem("profileId", profile.id);
        // Link profile to user account
        if (username) {
          await linkProfile(username, profile.id);
        }
        navigate("/documents");
      }
    } catch (e) {
      alert("Failed to save profile: " + e.message);
    }
    setLoading(false);
  };

  if (initialLoading) return null;

  return (
    <div className="setup-container">
      <div className="setup-card">
        {isEditing && (
          <button className="back-btn" onClick={() => navigate(-1)} style={{ marginBottom: "1rem" }}>
            <ArrowLeft size={16} /> Back
          </button>
        )}
        <div className="setup-header">
          <Shield size={32} />
          <h1>{isEditing ? "Edit Profile" : "Unit Profile Setup"}</h1>
          <p>{isEditing ? "Update your identity and preferences." : "Configure your identity so the assistant speaks your language."}</p>
        </div>

        {step === 0 && (
          <div className="setup-step">
            <label>Branch of Service</label>
            <div className="option-grid">
              {BRANCHES.map((b) => (
                <button
                  key={b}
                  className={`option-btn ${form.branch === b ? "selected" : ""}`}
                  onClick={() => set("branch", b)}
                >
                  {b}
                </button>
              ))}
            </div>
            <button className="next-btn" disabled={!form.branch} onClick={() => setStep(1)}>
              Continue
            </button>
          </div>
        )}

        {step === 1 && (
          <div className="setup-step">
            <label>Rank</label>
            <select value={form.rank} onChange={(e) => set("rank", e.target.value)}>
              <option value="">Select rank...</option>
              {ARMY_RANKS.map((r) => (
                <option key={r} value={r}>{r}</option>
              ))}
            </select>

            <label>Duty Position / Role</label>
            <div className="option-grid small">
              {COMMON_ROLES.map((r) => (
                <button
                  key={r}
                  className={`option-btn ${form.role === r ? "selected" : ""}`}
                  onClick={() => set("role", r)}
                >
                  {r}
                </button>
              ))}
            </div>
            {form.role === "Other (type below)" && (
              <input
                type="text"
                placeholder="Enter your duty position..."
                value={customRole}
                onChange={(e) => setCustomRole(e.target.value)}
              />
            )}
            <div className="step-nav">
              <button className="back-btn" onClick={() => setStep(0)}>Back</button>
              <button className="next-btn" disabled={!form.rank || !form.role} onClick={() => setStep(2)}>
                Continue
              </button>
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="setup-step">
            <label>Installation / Base</label>
            <input
              type="text"
              placeholder="e.g., Fort Liberty, NC"
              value={form.installation}
              onChange={(e) => set("installation", e.target.value)}
            />

            <label>Unit (optional)</label>
            <input
              type="text"
              placeholder="e.g., 82nd Airborne Division, 1st BCT"
              value={form.unit}
              onChange={(e) => set("unit", e.target.value)}
            />

            <label>MOS / AFSC / Rating (optional)</label>
            <input
              type="text"
              placeholder="e.g., 42A Human Resources Specialist"
              value={form.mos}
              onChange={(e) => set("mos", e.target.value)}
            />

            <label>Additional Context (optional)</label>
            <textarea
              placeholder="Anything else the assistant should know about your role or unit..."
              value={form.additional_context}
              onChange={(e) => set("additional_context", e.target.value)}
              rows={3}
            />

            <div className="step-nav">
              <button className="back-btn" onClick={() => setStep(1)}>Back</button>
              <button className="next-btn" disabled={loading} onClick={handleSubmit}>
                {loading ? "Saving..." : isEditing ? "Save Changes" : "Create Profile & Continue"}
              </button>
            </div>
          </div>
        )}

        <div className="step-indicators">
          {[0, 1, 2].map((s) => (
            <span key={s} className={`dot ${step === s ? "active" : step > s ? "done" : ""}`} />
          ))}
        </div>
      </div>
    </div>
  );
}
