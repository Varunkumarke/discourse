import { useState } from "react";
import { useNavigate } from "react-router-dom";
import AuthLayout from "../components/AuthLayout";
import SidePanel from "../components/SidePanel";
import { register } from "../services/authservice";
import { isValidEmail } from "../utils/auth";
import {
  getPasswordStrength,
  getStrengthLabel,
} from "../utils/passwordStrength";

const Signup = () => {
  const navigate = useNavigate();

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [error, setError] = useState("");

  // role state (⚠ values MUST remain user/admin)
  const [role, setRole] = useState("user");

  const strength = getPasswordStrength(password);
  const { text, color } = getStrengthLabel(strength);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    if (!name.trim()) {
      setError("Name is required");
      return;
    }

    if (!isValidEmail(email)) {
      setError("Invalid email address");
      return;
    }

    if (password.length < 8) {
      setError("Password must be at least 8 characters");
      return;
    }

    if (password !== confirmPassword) {
      setError("Passwords do not match");
      return;
    }

    try {
      await register({ name, email, password, role });

      navigate("/login", {
        state: {
          message: "Signup successful! Please login to continue.",
        },
      });
    } catch (err) {
      setError(err.message || "Signup failed");
    }
  };

  return (
    <AuthLayout
      sidePanel={
        <SidePanel
          title="Your Learning Journey Begins"
          subtitle="Join students and educators worldwide"
          features={[
            { icon: "fa-user-graduate", text: "Personal Learning Profile" },
            { icon: "fa-book-open", text: "Course Planning & Tracking" },
            { icon: "fa-chalkboard-teacher", text: "Expert-Led Learning" },
            { icon: "fa-certificate", text: "Earn Certificates & Badges" },
          ]}
          actionText="Sign In"
          actionLink="/login"
        />
      }
    >
      <div className="form-header">
        <h1>Become an LearnSphere</h1>
        <p>Create your student account</p>
      </div>

      {error && (
        <div className="error-message" style={{ display: "flex" }}>
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit}>
        {/* Name */}
        <div className="form-group">
          <label>Student Name</label>
          <div className="input-with-icon">
            <i className="fas fa-user-graduate input-icon"></i>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Enter your name"
            />
          </div>
        </div>

        {/* Email */}
        <div className="form-group">
          <label>Email</label>
          <div className="input-with-icon">
            <i className="fas fa-envelope input-icon"></i>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Enter your email"
            />
          </div>
        </div>

        {/* Password */}
        <div className="form-group">
          <label>Password</label>
          <div className="input-with-icon input-with-action">
            <i className="fas fa-lock input-icon"></i>
            <input
              type={showPassword ? "text" : "password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Create a password"
            />
            <button
              type="button"
              className="password-toggle"
              onClick={() => setShowPassword(!showPassword)}
            >
              <i
                className={`fas ${
                  showPassword ? "fa-eye-slash" : "fa-eye"
                }`}
              />
            </button>
          </div>

          <div className="password-strength">
            <div style={{ display: "flex", justifyContent: "space-between" }}>
              <span>Password strength:</span>
              <span style={{ color }}>{text}</span>
            </div>
            <div style={{ height: "4px", background: "#E6EEFF" }}>
              <div
                style={{
                  width: `${strength}%`,
                  background: color,
                  height: "100%",
                }}
              />
            </div>
          </div>
        </div>

        {/* Confirm Password */}
        <div className="form-group">
          <label>Confirm Password</label>
          <div className="input-with-icon input-with-action">
            <i className="fas fa-lock input-icon"></i>
            <input
              type={showConfirmPassword ? "text" : "password"}
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="Confirm your password"
            />
            <button
              type="button"
              className="password-toggle"
              onClick={() =>
                setShowConfirmPassword(!showConfirmPassword)
              }
            >
              <i
                className={`fas ${
                  showConfirmPassword ? "fa-eye-slash" : "fa-eye"
                }`}
              />
            </button>
          </div>
        </div>

        {/* Role */}
        <div className="form-group">
          <label>Account Type</label>
          <div className="input-with-icon">
            <i className="fas fa-user-shield input-icon"></i>
            <select
              value={role}
              onChange={(e) => setRole(e.target.value)}
              style={{
                width: "100%",
                padding: "12px",
                borderRadius: "10px",
                border: "2px solid #E6EEFF",
                background: "#F8FAFF",
                fontSize: "1rem",
              }}
            >
              {/* ⚠ values unchanged */}
              <option value="user">Student</option>
              <option value="admin">Admin</option>
            </select>
          </div>
        </div>

        <button className="btn" type="submit">
          Create Student Account
        </button>
      </form>
    </AuthLayout>
  );
};

export default Signup;
