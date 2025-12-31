import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import "./userinterface.css";
import SelectRelations from "./SelectRelations";
import { logout } from "../utils/auth";


export default function UserInterface() {
  const navigate = useNavigate();
  const [levels, setLevels] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedLevel, setSelectedLevel] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [selectedTask, setSelectedTask] = useState(null);
  const [showSelectRelations, setShowSelectRelations] = useState(false);

  useEffect(() => {
    fetchLevels();
  }, []);

  /* ================= LOGOUT ================= */
  const handleLogout = () => {
    logout();                 // clears token
    navigate("/login");       // redirect
  };

  const fetchLevels = async () => {
    try {
      setLoading(true);
      const response = await fetch("http://localhost:5000/api/levels");
      if (!response.ok) throw new Error(`Failed to fetch levels`);
      const data = await response.json();
      setLevels(data);
      setError("");
    } catch (err) {
      setError(err.message);
      console.error("Error fetching levels:", err);
    } finally {
      setLoading(false);
    }
  };

  const fetchTasks = async (levelName) => {
    try {
      setLoading(true);
      const response = await fetch(`http://localhost:5000/api/levels/${levelName}`);
      if (!response.ok) throw new Error(`Failed to fetch tasks`);
      const data = await response.json();
      setTasks(data.tasks || []);
      setSelectedLevel(levelName);
      setSelectedTask(null);
      setShowSelectRelations(false);
      setError("");
    } catch (err) {
      setError(err.message);
      console.error("Error fetching tasks:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleTaskSelect = (task) => {
    setSelectedTask(task);
    setShowSelectRelations(true);
  };

  const handleBackToLevels = () => {
    setSelectedLevel(null);
    setTasks([]);
    setSelectedTask(null);
    setShowSelectRelations(false);
  };

  const handleBackToTasks = () => {
    setSelectedTask(null);
    setShowSelectRelations(false);
  };

  if (showSelectRelations && selectedTask) {
    return <SelectRelations task={selectedTask} level={selectedLevel} taskId={selectedTask.id} onBack={handleBackToTasks} />;
  }

  if (selectedLevel && tasks.length > 0) {
    return (
      <div className="user-interface-page">
        <nav className="ui-top-nav">
          <div className="ui-nav-left">
            <button className="ui-back-btn" onClick={handleBackToLevels}>
              <span className="back-arrow">←</span> Back to Levels
            </button>
          </div>
          <div className="nav-right">
            <button className="ui-logout-btn" onClick={handleLogout}>
               <span className="btn-icon">🚪</span> Logout
            </button>

          </div>
        </nav>

        <div className="ui-tasks-page">
          <div className="ui-page-header">
            <div className="ui-level-indicator">
              <div className="ui-level-icon-circle">
                {selectedLevel.charAt(0).toUpperCase()}
              </div>
              <div>
                <h1 className="ui-page-title">{selectedLevel.charAt(0).toUpperCase() + selectedLevel.slice(1)} Level</h1>
                <p className="ui-page-subtitle">Select a task to begin</p>
              </div>
            </div>
            <div className="ui-task-counter">
              <div className="ui-counter-badge">{tasks.length} Tasks</div>
            </div>
          </div>

          {error && <div style={{color: 'red', padding: '16px', background: '#ffe6e6', borderRadius: '8px', marginBottom: '24px'}}>⚠️ {error}</div>}

          <div className="ui-tasks-grid">
            {tasks.map((task, index) => (
              <div key={task.id || index} className="ui-task-card" onClick={() => handleTaskSelect(task)}>
                <div className="ui-task-card-header">
                  <div className="ui-task-number">#{task.id || index + 1}</div>
                  <div className="ui-task-status">READY</div>
                </div>
                <div className="ui-task-card-body">
                  <h3 className="ui-task-title">{task.title || `Task ${task.id || index + 1}`}</h3>
                  <p className="ui-task-description">{task.description || "Click to start this task"}</p>
                </div>
                <div className="ui-task-card-footer">
                  <button className="ui-primary-btn" onClick={(e) => { e.stopPropagation(); handleTaskSelect(task); }}>
                    Start Task →
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (selectedLevel && tasks.length === 0 && !loading) {
    return (
      <div className="user-interface-page">
        <nav className="ui-top-nav">
          <div className="ui-nav-left">
            <button className="ui-back-btn" onClick={handleBackToLevels}>
              <span className="back-arrow">←</span> Back to Levels
            </button>
          </div>
          <div className="nav-right">
            <button className="ui-logout-btn" onClick={handleLogout}>
              <span className="btn-icon">🚪</span> Logout
            </button>

          </div>
        </nav>
        <div className="ui-tasks-page">
          <div className="ui-empty-state">
            <div className="ui-empty-state-icon">📭</div>
            <h2 className="ui-empty-state-title">No Tasks Available</h2>
            <p className="ui-empty-state-description">No tasks found for this level. Please try another level.</p>
            <button className="ui-primary-btn" onClick={handleBackToLevels}>Back to Levels</button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="user-interface-page">
      <nav className="ui-top-nav">
        <div className="ui-nav-left">
          <h1 className="ui-nav-title">LearnSphere</h1>
        </div>
        <div className="nav-right">
          <button className="ui-logout-btn" onClick={handleLogout}>
             <span className="btn-icon">🚪</span> Logout
          </button>

        </div>
      </nav>

      <div className="ui-main-container">
        <section className="ui-hero-section">
          <div className="ui-hero-content">
            <h1 className="ui-hero-title">Welcome to <span style={{color: '#4da6ff'}}>LearnPlatform</span></h1>
            <p className="ui-hero-subtitle">
              Select a learning level to begin your educational journey. Each level offers carefully curated tasks to enhance your skills.
            </p>
          </div>
        </section>

        {error && <div style={{color: 'red', padding: '16px', background: '#ffe6e6', borderRadius: '8px', marginBottom: '24px', margin: '0 20px'}}>⚠️ {error}</div>}

        {loading ? (
          <div className="ui-levels-wrapper">
            <div className="ui-loading-container">
              <div className="ui-spinner"></div>
              <p className="ui-loading-text">Loading learning levels...</p>
            </div>
          </div>
        ) : Object.keys(levels).length === 0 ? (
          <div className="ui-levels-wrapper">
            <div className="ui-empty-state">
              <div className="ui-empty-state-icon">🔌</div>
              <h2 className="ui-empty-state-title">Connection Issue</h2>
              <p className="ui-empty-state-description">Unable to load levels. Please check your backend connection.</p>
              <button className="ui-primary-btn" onClick={fetchLevels}>Retry Connection</button>
            </div>
          </div>
        ) : (
          <div className="ui-levels-wrapper">
            <div className="ui-section-header">
              <h2 className="ui-section-title">Available Levels</h2>
              <p className="ui-section-subtitle">Choose a level that matches your current skill stage</p>
            </div>

            <div className="ui-levels-grid">
              {Object.entries(levels).map(([levelKey, levelData]) => (
                <div key={levelKey} className="ui-level-card" onClick={() => fetchTasks(levelKey)}>
                  <div className="ui-level-card-header">
                    <div className="ui-level-icon-wrapper">
                      <div className="ui-level-icon">{levelKey.charAt(0).toUpperCase()}</div>
                    </div>
                    <div className="ui-level-meta">
                      {/* <span className="ui-level-tag">Level</span> */}
                      <span className="ui-level-task-count">{levelData.taskCount || 0} tasks</span>
                    </div>
                  </div> 
                  <h3 className="ui-level-name">{levelData.name}</h3>
                  <p className="ui-level-description">{levelData.description}</p>
                  <div className="ui-level-card-footer">
                    <button className="ui-level-select-btn">Start Learning →</button>
                    <div className="ui-progress-indicator">
                      <div className="ui-progress-bar">
                        <div className="ui-progress-fill" style={{width: '0%'}}></div>
                      </div>
                      <span className="ui-progress-text">0% Complete</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}


