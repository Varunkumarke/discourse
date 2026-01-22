const SidePanel = ({ title, subtitle, features, actionText, actionLink }) => {
  return (
    <div className="side-panel">
      <div className="panel-content">
        <div className="brand">
          <i className="fas fa-user-graduate"></i>
          <span>LearnSphere</span>
        </div>

        <h2>{title}</h2>
        <p>{subtitle}</p>

        <div className="features">
          {features.map((item, index) => (
            <div className="feature" key={index}>
              <i className={`fas ${item.icon}`}></i>
              <span>{item.text}</span>
            </div>
          ))}
        </div>

        {actionText && (
          <a href={actionLink} className="btn btn-outline">
            {actionText}
          </a>
        )}
      </div>
    </div>
  );
};

export default SidePanel;
