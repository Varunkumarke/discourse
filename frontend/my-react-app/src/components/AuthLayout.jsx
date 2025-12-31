const AuthLayout = ({ children, sidePanel }) => {
  return (
    <div className="auth-page">
      <div className="container">
        <div className="form-container">{children}</div>
        {sidePanel}
      </div>
    </div>
  );
};

export default AuthLayout;
