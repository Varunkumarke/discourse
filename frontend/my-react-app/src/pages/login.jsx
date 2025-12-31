import { useState, useEffect } from "react";
import { Link, useNavigate, useLocation } from "react-router-dom";
import { login } from "../services/authservice";
import { isValidEmail, saveAuth, getUser } from "../utils/auth";

function Login() {
  const navigate = useNavigate();
  const location = useLocation();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

  useEffect(() => {
    if (location.state?.message) {
      setSuccessMessage(location.state.message);
      window.history.replaceState({}, document.title);
    }
  }, [location]);

  useEffect(() => {
    if (successMessage) {
      const timer = setTimeout(() => setSuccessMessage(""), 3000);
      return () => clearTimeout(timer);
    }
  }, [successMessage]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSuccessMessage("");

    if (!isValidEmail(email)) {
      setError("Please enter a valid email");
      return;
    }

    try {
      const data = await login({ email, password });
      saveAuth(data.token, data.user);

      const user = getUser();
      navigate(
        user?.role === "admin" ? "/dashboard" : "/user-dashboard",
        {
          state: { message: "Login successful! Welcome back." },
        }
      );
    } catch (err) {
      setError(err.message || "Login failed");
    }
  };

  return (
    <div className="auth-page">
      <div className="container">
        <div className="form-container">
          <div className="form-header">
            <h1>Welcome Back Learner!</h1>
            <p>Sign in to continue your learning journey with EduMaster</p>
          </div>

          {successMessage && (
            <div className="success-message">
              <i className="fas fa-check-circle"></i>
              {successMessage}
            </div>
          )}

          {error && <div className="error-message">{error}</div>}

          <form onSubmit={handleSubmit}>
            <div className="form-group input-icon">
              <label>Email Address</label>
              <i className="fas fa-envelope input-left-icon"></i>
              <input
                type="email"
                placeholder="student@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>

            <div className="form-group input-icon">
              <label>Password</label>
              <i className="fas fa-lock input-left-icon"></i>
              <input
                type={showPassword ? "text" : "password"}
                placeholder="Enter your password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
              <i
                className={`fas ${
                  showPassword ? "fa-eye-slash" : "fa-eye"
                } input-right-icon`}
                onClick={() => setShowPassword(!showPassword)}
              />
            </div>

            <div className="form-options">
              <div className="remember-me">
                <input type="checkbox" />
                <label>Remember me on this device</label>
              </div>

              <Link to="/forgot-password" className="forgot-password">
                Forgot Password?
              </Link>
            </div>

            <button className="btn" type="submit">
              Sign In to EduMaster
            </button>
          </form>

          <div className="switch-form">
            New to EduMaster?
            <Link to="/signup"> Create a student account</Link>
          </div>
        </div>

        <div className="side-panel">
          <div className="panel-content">
            <div className="brand">
              <i className="fas fa-graduation-cap"></i>
              <span>EduMaster</span>
            </div>

            <h2>Empower Your Learning</h2>
            <p>
              Join thousands of students and educators who trust EduMaster
              for academic growth and skill development
            </p>

            <div className="features">
              <div className="feature">
                <i className="fas fa-book"></i>
                <span>Structured Learning Resources</span>
              </div>
              <div className="feature">
                <i className="fas fa-video"></i>
                <span>Interactive Video Lectures</span>
              </div>
              <div className="feature">
                <i className="fas fa-chalkboard-teacher"></i>
                <span>Expert-Led Courses</span>
              </div>
              <div className="feature">
                <i className="fas fa-chart-line"></i>
                <span>Track Your Learning Progress</span>
              </div>
            </div>

            <Link to="/signup" className="btn btn-outline">
              Start Learning Free
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Login;
