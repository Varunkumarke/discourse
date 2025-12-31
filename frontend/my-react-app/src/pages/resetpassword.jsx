import AuthLayout from "../components/AuthLayout";
import SidePanel from "../components/SidePanel";

const ResetPassword = () => {
  return (
    <AuthLayout
      sidePanel={
        <SidePanel
          title="Security First"
          subtitle="Create a strong new password"
          features={[
            { icon: "fa-key", text: "Secure Reset" },
            { icon: "fa-user-shield", text: "Account Protection" },
          ]}
        />
      }
    >
      <div className="form-header">
        <h1>Set New Password</h1>
        <p>Minimum 8 characters</p>
      </div>

      <form>
        <div className="form-group">
          <label>New Password</label>
          <input type="password" />
        </div>

        <div className="form-group">
          <label>Confirm Password</label>
          <input type="password" />
        </div>

        <button className="btn">Reset Password</button>
      </form>
    </AuthLayout>
  );
};

export default ResetPassword;
