import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import "./userinterface.css";
import SelectRelations from "./SelectRelations";
import UserManual from "./UserManual";
import { logout } from "../utils/auth";

const API_BASE_URL = "http://10.4.16.167:3003";

// Define your categories
const CATEGORIES = [
  {
    id: "vocabulary",
    name: "Vocabulary",
    icon: "📚",
    description: "Learn new words and their meanings",
  },
  { id: "Conversation", name: "Conversation", icon: "🧠", description: "__" },
  {
    id: "Sentence Composition",
    name: "Sentence Composition",
    icon: "📝",
    description: "__",
  },
  {
    id: "Text Composition",
    name: "Text Composition",
    icon: "💬",
    description: "__",
  },
];

export default function UserInterface() {
  const navigate = useNavigate();
  const [levels, setLevels] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [infoMessage, setInfoMessage] = useState(""); // For "Coming Soon" messages
  const [selectedCategory, setSelectedCategory] = useState(null);
  const [selectedLevel, setSelectedLevel] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [selectedTask, setSelectedTask] = useState(null);
  const [showSelectRelations, setShowSelectRelations] = useState(false);
  const [showUserManual, setShowUserManual] = useState(false);
  const [hasData, setHasData] = useState(true); // Track if category has data

  useEffect(() => {
    fetchLevels();
  }, []);

  useEffect(() => {
    if (selectedCategory && !selectedLevel) {
      // Fetch levels when entering level selection page
      fetchLevels();
    }
  }, [selectedCategory, selectedLevel]);

  /* ================= LOGOUT ================= */
  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  /* ================= MANUAL ================= */
  const handleShowManual = () => {
    setShowUserManual(true);
  };

  const handleCloseManual = () => {
    setShowUserManual(false);
  };

  const fetchLevels = async () => {
    try {
      setLoading(true);

      const response = await fetch(`${API_BASE_URL}/api/levels`);
      if (!response.ok) {
        throw new Error(`Failed to fetch levels: ${response.status}`);
      }

      const data = await response.json();
      console.log("Fetched levels from API:", data);

      const levelDescriptions = {
        easy: "Perfect for beginners. Start with fundamental concepts.",
        medium: "Intermediate level. Build on your existing knowledge.",
        hard: "Advanced challenges. Master complex concepts.",
      };

      const enrichedLevels = {};

      // ✅ FORCE all three keys to exist
      ["easy", "medium", "hard"].forEach((key) => {
        enrichedLevels[key] = {
          name: key.charAt(0).toUpperCase() + key.slice(1),
          description: levelDescriptions[key],
          taskCount: 0,
        };
      });

      // Merge backend data safely
      if (Array.isArray(data)) {
        data.forEach((item) => {
          const key = item._id?.toLowerCase();
          if (key && enrichedLevels[key]) {
            enrichedLevels[key] = {
              ...enrichedLevels[key],
              ...item,
              description: item.description || enrichedLevels[key].description,
            };
          }
        });
      } else {
        Object.keys(data).forEach((key) => {
          const lowerKey = key.toLowerCase();
          if (enrichedLevels[lowerKey]) {
            enrichedLevels[lowerKey] = {
              ...enrichedLevels[lowerKey],
              ...data[key],
              description:
                data[key].description || enrichedLevels[lowerKey].description,
            };
          }
        });
      }

      console.log("Final normalized levels:", enrichedLevels);
      setLevels(enrichedLevels);
      setError("");
    } catch (err) {
      console.error("Error fetching levels:", err);
      setError(
        "Could not load levels. Ensure backend is running on port 3003.",
      );
    } finally {
      setLoading(false);
    }
  };

  const fetchTasks = async (category, levelName) => {
  try {
    setLoading(true);
    setError("");
    setInfoMessage(""); // Clear previous messages

    console.log(`📡 Fetching tasks for category: "${category}", level: "${levelName}"`);

    const response = await fetch(
      `${API_BASE_URL}/api/tasks/${category}/${levelName}`,
    );

    console.log(`📊 Response status: ${response.status} ${response.statusText}`);

    if (!response.ok) {
      throw new Error(`Failed to fetch tasks: ${response.status} ${response.statusText}`);
    }

    const data = await response.json();
    
    console.log("📦 Fetched tasks data:", data);
    console.log("🔍 Checking data properties:");
    console.log("  - category:", data.category);
    console.log("  - coming_soon:", data.coming_soon);
    console.log("  - has_data:", data.has_data);
    console.log("  - message:", data.message);
    console.log("  - tasks array:", data.tasks);
    console.log("  - tasks length:", data.tasks ? data.tasks.length : 0);
    
    // 🔥 TEMPORARY FIX: Check category name directly since backend might not have new fields
    const isTextComposition = category === "Text Composition";
    
    // If NOT Text Composition, show coming soon
    if (!isTextComposition) {
      console.log(`⚠️ Category "${category}" is not Text Composition - showing coming soon`);
      setTasks([]);
      setSelectedLevel(levelName);
      setSelectedTask(null);
      setShowSelectRelations(false);
      setHasData(false);
      setInfoMessage(`Content for ${category} is coming soon!`);
      return;
    }
    
    // If Text Composition but no tasks, show empty state
    if (!data.tasks || data.tasks.length === 0) {
      console.log(`⚠️ Text Composition has no tasks`);
      setTasks([]);
      setSelectedLevel(levelName);
      setSelectedTask(null);
      setShowSelectRelations(false);
      setHasData(false);
      setInfoMessage("No tasks available for this level.");
      return;
    }
    
    console.log(`✅ Processing data for "${category}"`);
    
    // Process data for Text Composition
    const normalizedTasks = (data.tasks || [])
      .map((task) => {
        const taskNumber = task.id?.split("_")[1] || "";

        const hasInvalidTitle =
          !task.title ||
          (typeof task.title === "string" &&
            task.title.includes("task.title"));

        return {
          ...task,
          title: hasInvalidTitle
            ? `Story ${taskNumber}` // ✅ FIXED
            : task.title,
          description: task.description || "Click to start this task",
        };
      })
      .sort((a, b) => {
        const numA = parseInt(a.id.split("_")[1], 10) || 0;
        const numB = parseInt(b.id.split("_")[1], 10) || 0;
        return numA - numB;
      });

    console.log(`📝 Normalized ${normalizedTasks.length} tasks`);
    
    setTasks(normalizedTasks);
    setSelectedLevel(levelName);
    setSelectedTask(null);
    setShowSelectRelations(false);
    setHasData(true);
    setInfoMessage(""); // Clear any info messages
    setError(""); // Clear any previous errors
  } catch (err) {
    console.error("❌ Error fetching tasks:", err);
    setError("Failed to load tasks.");
    setHasData(false);
  } finally {
    setLoading(false);
  }
};

  const handleTaskSelect = (task) => {
    setSelectedTask(task);
    setShowSelectRelations(true);
  };

  const handleBackToCategories = () => {
    setSelectedCategory(null);
    setSelectedLevel(null);
    setTasks([]);
    setSelectedTask(null);
    setShowSelectRelations(false);
    setError("");
    setInfoMessage("");
    setHasData(true);
  };

  const handleBackToLevels = () => {
    setSelectedLevel(null);
    setTasks([]);
    setSelectedTask(null);
    setShowSelectRelations(false);
    setError("");
    setInfoMessage("");
    setHasData(true);
  };

  const handleBackToTasks = () => {
    setSelectedTask(null);
    setShowSelectRelations(false);
  };

  if (showUserManual) {
    return <UserManual onClose={handleCloseManual} />;
  }

  if (showSelectRelations && selectedTask) {
    return (
      <SelectRelations
        task={selectedTask}
        level={selectedLevel}
        category={selectedCategory}
        taskId={selectedTask.id}
        onBack={handleBackToTasks}
      />
    );
  }

  if (selectedCategory && selectedLevel && tasks.length > 0 && hasData) {
    const categoryInfo = CATEGORIES.find((cat) => cat.id === selectedCategory);

    return (
      <div className="user-interface-page">
        <nav className="ui-top-nav">
          <div className="ui-nav-left">
            <button className="ui-back-btn" onClick={handleBackToLevels}>
              <span className="back-arrow">←</span> Back to Levels
            </button>
          </div>
          <div className="nav-right">
            <button className="ui-help-btn" onClick={handleShowManual}>
              <span className="btn-icon">❓</span> Help
            </button>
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
                <h1 className="ui-page-title">
                  {categoryInfo?.name} -{" "}
                  {selectedLevel.charAt(0).toUpperCase() +
                    selectedLevel.slice(1)}{" "}
                  Level
                </h1>
                <p className="ui-page-subtitle">Select a task to begin</p>
              </div>
            </div>
            <div className="ui-task-counter">
              <div className="ui-counter-badge">{tasks.length} Tasks</div>
            </div>
          </div>

          {error && <div className="ui-error-message">⚠️ {error}</div>}

          <div className="ui-tasks-grid">
            {tasks.map((task, index) => (
              <div
                key={task.id || index}
                className={`ui-task-card ${task.status === "completed" ? "task-completed-border" : ""}`}
                onClick={() => handleTaskSelect(task)}
              >
                <div className="ui-task-card-header">
                  <div className="ui-task-number">#{task.id.split("_")[1]}</div>
                  <div
                    className={`ui-task-status ${task.status === "completed" ? "status-green" : "status-ready"}`}
                  >
                    {task.status === "completed" ? "COMPLETED" : "READY"}
                  </div>
                </div>
                <div className="ui-task-card-body">
                  <h3 className="ui-task-title">
                    {task.title || `Story ${task.id.split("_")[1]}`}
                  </h3>
                  <p className="ui-task-description">
                    {task.description || "Click to start this task"}
                  </p>
                </div>
                <div className="ui-task-card-footer">
                  <button
                    className="ui-primary-btn"
                    onClick={(e) => {
                      e.stopPropagation();
                      handleTaskSelect(task);
                    }}
                  >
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

  // Show "Coming Soon" or "No Data" page for non-text-composition categories
  if (selectedCategory && selectedLevel && (!hasData || tasks.length === 0) && !loading) {
    const categoryInfo = CATEGORIES.find((cat) => cat.id === selectedCategory);
    const isTextComposition = selectedCategory === "Text Composition";
    
    return (
      <div className="user-interface-page">
        <nav className="ui-top-nav">
          <div className="ui-nav-left">
            <button className="ui-back-btn" onClick={handleBackToLevels}>
              <span className="back-arrow">←</span> Back to Levels
            </button>
          </div>
          <div className="nav-right">
            <button className="ui-help-btn" onClick={handleShowManual}>
              <span className="btn-icon">❓</span> Help
            </button>
            <button className="ui-logout-btn" onClick={handleLogout}>
              <span className="btn-icon">🚪</span> Logout
            </button>
          </div>
        </nav>
        <div className="ui-tasks-page">
          <div className="ui-empty-state">
            <div className="ui-empty-state-icon">
              {isTextComposition ? "📭" : "🚧"}
            </div>
            <h2 className="ui-empty-state-title">
              {isTextComposition ? "No Tasks Available" : "Coming Soon!"}
            </h2>
            <p className="ui-empty-state-description">
              {isTextComposition 
                ? `No tasks found for ${categoryInfo?.name} - ${selectedLevel}. Please try another level.`
                : infoMessage || `The ${categoryInfo?.name} category is under development and will be available soon!`
              }
            </p>
            <button className="ui-primary-btn" onClick={handleBackToLevels}>
              Back to Levels
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (selectedCategory && !selectedLevel) {
    const categoryInfo = CATEGORIES.find((cat) => cat.id === selectedCategory);

    return (
      <div className="user-interface-page">
        <nav className="ui-top-nav">
          <div className="ui-nav-left">
            <button className="ui-back-btn" onClick={handleBackToCategories}>
              <span className="back-arrow">←</span> Back to Categories
            </button>
            <h1 className="ui-nav-title">{categoryInfo?.name}</h1>
          </div>
          <div className="nav-right">
            <button className="ui-help-btn" onClick={handleShowManual}>
              <span className="btn-icon">❓</span> Help
            </button>
            <button className="ui-logout-btn" onClick={handleLogout}>
              <span className="btn-icon">🚪</span> Logout
            </button>
          </div>
        </nav>

        <div className="ui-main-container">
          <section className="ui-hero-section-small">
            <div className="ui-hero-content">
              <h1 className="ui-hero-title">Choose Your Level</h1>
              <p className="ui-hero-subtitle">
                Select a difficulty level for {categoryInfo?.name.toLowerCase()}{" "}
                exercises
              </p>
            </div>
          </section>

          {error && <div className="ui-error-message">⚠️ {error}</div>}

          <div className="ui-levels-wrapper">
            <div className="ui-levels-grid-specific">
              {Object.keys(levels).length === 0 ? (
                <div
                  style={{
                    gridColumn: "1 / -1",
                    textAlign: "center",
                    padding: "2rem",
                  }}
                >
                  <p>Loading levels...</p>
                </div>
              ) : (
                ["easy", "medium", "hard"].map((levelKey) => {
                  const levelData = levels[levelKey];
                  if (!levelData) {
                    console.warn(`Level data not found for: ${levelKey}`);
                    return null; // Skip if level doesn't exist in backend
                  }

                  return (
                    <div
                      key={levelKey}
                      className="ui-level-card-specific"
                      onClick={() => fetchTasks(selectedCategory, levelKey)}
                    >
                      <div className="ui-level-card-header-specific">
                        <div className="ui-level-icon-wrapper-specific">
                          <div className="ui-level-icon-specific">
                            {levelKey.charAt(0).toUpperCase()}
                          </div>
                        </div>
                        <div className="ui-level-meta-specific">
                          <span className="ui-level-task-count-specific">
                            {levelData.taskCount || 0} tasks
                          </span>
                        </div>
                      </div>
                      <h3 className="ui-level-name-specific">
                        {levelData.name}
                      </h3>
                      <p className="ui-level-description-specific">
                        {levelData.description}
                      </p>
                      <div className="ui-level-card-footer-specific">
                        <button className="ui-level-select-btn-specific">
                          Select Level →
                        </button>
                        <div className="ui-progress-indicator-specific">
                          <div className="ui-progress-bar-specific">
                            <div
                              className="ui-progress-fill-specific"
                              style={{ width: "0%" }}
                            ></div>
                          </div>
                          <span className="ui-progress-text-specific">
                            0% Complete
                          </span>
                        </div>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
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
          <button className="ui-help-btn" onClick={handleShowManual}>
            <span className="btn-icon">❓</span> Help
          </button>
          <button className="ui-logout-btn" onClick={handleLogout}>
            <span className="btn-icon">🚪</span> Logout
          </button>
        </div>
      </nav>

      <div className="ui-main-container">
        <section className="ui-hero-section-small">
          <div className="ui-hero-content">
            <h1 className="ui-hero-title">
              Welcome to <span className="highlight-blue">Learnsphere</span>
            </h1>
            <p className="ui-hero-subtitle">
              Select a learning category to begin your educational journey.
            </p>
          </div>
        </section>

        {error && <div className="ui-error-message">⚠️ {error}</div>}

        {loading ? (
          <div className="ui-levels-wrapper">
            <div className="ui-loading-container">
              <div className="ui-spinner"></div>
              <p className="ui-loading-text">Loading learning categories...</p>
            </div>
          </div>
        ) : Object.keys(levels).length === 0 ? (
          <div className="ui-levels-wrapper">
            <div className="ui-empty-state">
              <div className="ui-empty-state-icon">🔌</div>
              <h2 className="ui-empty-state-title">Connection Issue</h2>
              <p className="ui-empty-state-description">
                Unable to load levels. Please check your backend connection.
              </p>
              <button className="ui-primary-btn" onClick={fetchLevels}>
                Retry Connection
              </button>
            </div>
          </div>
        ) : (
          <div className="ui-levels-wrapper">
            <div className="ui-categories-grid-specific">
              {CATEGORIES.map((category) => (
                <div
                  key={category.id}
                  className="ui-level-card-category"
                  onClick={() => setSelectedCategory(category.id)}
                >
                  <div className="ui-level-card-header-category">
                    <div className="ui-level-icon-wrapper-category">
                      <div className="ui-level-icon-category">
                        {category.icon}
                      </div>
                    </div>
                    <div className="ui-level-meta-category">
                      <span className="ui-level-tag-category">Category</span>
                    </div>
                  </div>
                  <h3 className="ui-level-name-category">{category.name}</h3>
                  <p className="ui-level-description-category">
                    {category.description}
                  </p>
                  <div className="ui-level-card-footer-category">
                    <button className="ui-level-select-btn-category">
                      Explore →
                    </button>
                    {/* Add a small indicator for non-text-composition categories */}
                    {category.id !== "Text Composition" && (
                      <div className="ui-coming-soon-badge">
                        {/* Coming Soon */}
                      </div>
                    )}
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