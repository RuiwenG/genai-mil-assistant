import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { login, signup } from "../api";
import { Shield, LogIn, UserPlus } from "lucide-react";

export default function Login() {
  const navigate = useNavigate();
  const [isSignup, setIsSignup] = useState(false);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    if (!username.trim() || !password) {
      setError("Username and password are required.");
      return;
    }

    if (isSignup && password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    if (isSignup && password.length < 4) {
      setError("Password must be at least 4 characters.");
      return;
    }

    setLoading(true);
    try {
      if (isSignup) {
        const user = await signup(username.trim(), password);
        localStorage.setItem("username", user.username);
        localStorage.removeItem("profileId");
        navigate("/setup");
      } else {
        const user = await login(username.trim(), password);
        localStorage.setItem("username", user.username);
        if (user.profile_id) {
          localStorage.setItem("profileId", user.profile_id);
          navigate("/chat");
        } else {
          localStorage.removeItem("profileId");
          navigate("/setup");
        }
      }
    } catch (err) {
      setError(err.message);
    }
    setLoading(false);
  };

  return (
    <div className="setup-container">
      <div className="setup-card">
        <div className="setup-header">
          <Shield size={32} />
          <h1>MilAssist</h1>
          <p>Your persistent, context-aware military assistant.</p>
        </div>

        <div className="auth-tabs">
          <button
            className={`auth-tab ${!isSignup ? "active" : ""}`}
            onClick={() => { setIsSignup(false); setError(""); }}
          >
            <LogIn size={16} />
            Log In
          </button>
          <button
            className={`auth-tab ${isSignup ? "active" : ""}`}
            onClick={() => { setIsSignup(true); setError(""); }}
          >
            <UserPlus size={16} />
            Sign Up
          </button>
        </div>

        <form onSubmit={handleSubmit} className="auth-form">
          <label>Username</label>
          <input
            type="text"
            placeholder="Enter your username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoFocus
          />

          <label>Password</label>
          <input
            type="password"
            placeholder="Enter your password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />

          {isSignup && (
            <>
              <label>Confirm Password</label>
              <input
                type="password"
                placeholder="Confirm your password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
              />
            </>
          )}

          {error && <div className="auth-error">{error}</div>}

          <button className="next-btn" type="submit" disabled={loading}>
            {loading ? "Please wait..." : isSignup ? "Create Account" : "Log In"}
          </button>
        </form>

        <p className="auth-switch">
          {isSignup ? "Already have an account?" : "Don't have an account?"}{" "}
          <button onClick={() => { setIsSignup(!isSignup); setError(""); }}>
            {isSignup ? "Log in" : "Sign up"}
          </button>
        </p>
      </div>
    </div>
  );
}
