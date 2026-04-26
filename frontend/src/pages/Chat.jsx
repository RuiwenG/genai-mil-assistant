import { useState, useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { sendChat, getProfile } from "../api";
import ReactMarkdown from "react-markdown";
import { Send, User, Bot, FileText, Settings, BookOpen, Loader, LogOut } from "lucide-react";

export default function Chat() {
  const navigate = useNavigate();
  const profileId = localStorage.getItem("profileId");
  const [profile, setProfile] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [showSources, setShowSources] = useState(null);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    if (!localStorage.getItem("username")) {
      navigate("/");
      return;
    }
    if (!profileId) {
      navigate("/setup");
      return;
    }
    getProfile(profileId).then((p) => {
      if (!p) navigate("/");
      else setProfile(p);
    });
  }, [profileId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || loading) return;

    const userMsg = { role: "user", content: input.trim() };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    try {
      // Build chat history for context
      const history = messages.map((m) => ({
        role: m.role,
        content: m.content,
      }));

      const result = await sendChat(userMsg.content, profileId, history);

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: result.answer,
          sources: result.sources || [],
        },
      ]);
    } catch (e) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "Error: Failed to get a response. Please try again." },
      ]);
    }

    setLoading(false);
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  if (!profile) return null;

  return (
    <div className="chat-container">
      {/* Sidebar */}
      <aside className="chat-sidebar">
        <div className="sidebar-header">
          <h2>MilAssist</h2>
        </div>
        <div className="profile-summary">
          <div className="profile-field"><span className="label">Branch</span><span>{profile.branch}</span></div>
          <div className="profile-field"><span className="label">Rank</span><span>{profile.rank}</span></div>
          <div className="profile-field"><span className="label">Role</span><span>{profile.role}</span></div>
          {profile.installation && (
            <div className="profile-field"><span className="label">Base</span><span>{profile.installation}</span></div>
          )}
          {profile.unit && (
            <div className="profile-field"><span className="label">Unit</span><span>{profile.unit}</span></div>
          )}
        </div>
        <nav className="sidebar-nav">
          <button onClick={() => navigate("/documents")}>
            <BookOpen size={16} /> Knowledge Base
          </button>
          <button onClick={() => navigate("/setup")}>
            <Settings size={16} /> Edit Profile
          </button>
          <button onClick={() => {
            localStorage.removeItem("username");
            localStorage.removeItem("profileId");
            navigate("/");
          }}>
            <LogOut size={16} /> Log Out
          </button>
        </nav>
      </aside>

      {/* Main chat area */}
      <main className="chat-main">
        <div className="messages-area">
          {messages.length === 0 && (
            <div className="welcome-message">
              <Bot size={40} />
              <h2>Ready to assist, {profile.rank?.split(" ")[0] || "Soldier"}.</h2>
              <p>Ask me about regulations, policies, forms, or any administrative task. I have access to your uploaded documents and will cite my sources.</p>
              <div className="example-queries">
                <button onClick={() => setInput("What is the process for requesting leave beyond 30 days?")}>
                  Leave policy beyond 30 days?
                </button>
                <button onClick={() => setInput("How do I submit a DA 31 for emergency leave?")}>
                  Emergency leave DA 31?
                </button>
                <button onClick={() => setInput("What are the requirements for an enlisted promotion packet?")}>
                  Promotion packet requirements?
                </button>
              </div>
            </div>
          )}

          {messages.map((msg, i) => (
            <div key={i} className={`message ${msg.role}`}>
              <div className="message-avatar">
                {msg.role === "user" ? <User size={18} /> : <Bot size={18} />}
              </div>
              <div className="message-content">
                <ReactMarkdown>{msg.content}</ReactMarkdown>
                {msg.sources && msg.sources.length > 0 && (
                  <div className="sources-section">
                    <button
                      className="sources-toggle"
                      onClick={() => setShowSources(showSources === i ? null : i)}
                    >
                      <FileText size={14} />
                      {msg.sources.length} source{msg.sources.length > 1 ? "s" : ""} referenced
                    </button>
                    {showSources === i && (
                      <div className="sources-list">
                        {msg.sources.map((s, j) => (
                          <div key={j} className="source-item">
                            <span className="source-index">[{s.index}]</span>
                            <span className="source-file">{s.filename}</span>
                            <span className="source-type">{s.doc_type}</span>
                            <span className="source-score">{Math.round(s.relevance_score * 100)}% match</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="message assistant">
              <div className="message-avatar"><Bot size={18} /></div>
              <div className="message-content loading-dots">
                <Loader className="spin" size={18} />
                <span>Searching knowledge base...</span>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input area */}
        <div className="input-area">
          <div className="input-wrapper">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask about regulations, policies, or admin tasks..."
              rows={1}
              disabled={loading}
            />
            <button className="send-btn" onClick={handleSend} disabled={!input.trim() || loading}>
              <Send size={18} />
            </button>
          </div>
          <p className="input-hint">Responses are grounded in your uploaded documents. Always verify against official sources.</p>
        </div>
      </main>
    </div>
  );
}
