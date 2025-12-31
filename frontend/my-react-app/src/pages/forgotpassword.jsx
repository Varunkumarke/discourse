import AuthLayout from "../components/AuthLayout";
import SidePanel from "../components/SidePanel";

const ForgotPassword = () => {
  return (
    <AuthLayout
      sidePanel={
        <SidePanel
          title="Secure Recovery"
          subtitle="Your account is protected"
          features={[
            { icon: "fa-shield-alt", text: "Secure Reset" },
            { icon: "fa-clock", text: "Link expires in 1 hour" },
          ]}
          actionText="Create New Account"
          actionLink="/signup"
        />
      }
    >
      <div className="form-header">
        <h1>Reset Password</h1>
        <p>Enter your registered email</p>
      </div>

      <form>
        <div className="form-group">
          <label>Email</label>
          <input type="email" />
        </div>

        <button className="btn">Send Reset Link</button>

        <div className="switch-form">
          <a href="/login">Back to Login</a>
        </div>
      </form>
    </AuthLayout>
  );
};

export default ForgotPassword;
