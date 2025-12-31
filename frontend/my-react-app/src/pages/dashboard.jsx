import { useEffect, useRef, useState } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import "../styles/dashboard.css";

const Dashboard = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const fileInputRef = useRef(null);
  const previewRef = useRef(null);

  const [userInitial, setUserInitial] = useState("C");
  const [selectedFile, setSelectedFile] = useState(null);
  const [pastedText, setPastedText] = useState("");
  const [showPreview, setShowPreview] = useState(false);
  const [successMessage, setSuccessMessage] = useState("");
  const [isDragging, setIsDragging] = useState(false);
  const [activeNav, setActiveNav] = useState("upload");
  const [particles, setParticles] = useState([]);
  const [showTextModal, setShowTextModal] = useState(false);
  const [history, setHistory] = useState([]);
  const [historyPage, setHistoryPage] = useState(1);
  const itemsPerPage = 5;

  const [showClearConfirm, setShowClearConfirm] = useState(false);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [itemToDelete, setItemToDelete] = useState(null);
  const [showViewModal, setShowViewModal] = useState(false);
  const [selectedHistoryItem, setSelectedHistoryItem] = useState(null);

  useEffect(() => {
    const user = localStorage.getItem("user");
    if (!user) {
      navigate("/login");
      return;
    }
    const userData = JSON.parse(user);
    setUserInitial(userData.name?.charAt(0) || "C");

    const savedHistory = localStorage.getItem("recipeHistory");
    if (savedHistory) {
      setHistory(JSON.parse(savedHistory));
    }

    if (location.state?.message) {
      setSuccessMessage(location.state.message);
      showParticles();
      window.history.replaceState({}, document.title);
      const timer = setTimeout(() => {
        setSuccessMessage("");
      }, 4000);
      return () => clearTimeout(timer);
    }
  }, [navigate, location]);

  useEffect(() => {
    if (showPreview && previewRef.current) {
      setTimeout(() => {
        previewRef.current.scrollIntoView({ 
          behavior: 'smooth', 
          block: 'center' 
        });
      }, 300);
    }
  }, [showPreview]);

  const showParticles = () => {
    const newParticles = Array.from({ length: 20 }, (_, i) => ({
      id: i,
      x: Math.random() * window.innerWidth,
      y: Math.random() * window.innerHeight,
      vx: (Math.random() - 0.5) * 4,
      vy: (Math.random() - 0.5) * 4,
      life: 1,
    }));
    setParticles(newParticles);
    setTimeout(() => setParticles([]), 2000);
  };

  const saveToHistory = (item) => {
    const newItem = {
      id: Date.now(),
      ...item,
      timestamp: new Date().toISOString(),
    };
    
    const updatedHistory = [newItem, ...history];
    setHistory(updatedHistory);
    localStorage.setItem("recipeHistory", JSON.stringify(updatedHistory));
    
    return newItem;
  };

  const handleFileSelect = (file) => {
    if (file) {
      setSelectedFile(file);
      setPastedText("");
      setShowPreview(true);
      setShowTextModal(false);
    }
  };

  const pasteText = () => {
    setShowTextModal(true);
    setShowPreview(false);
  };

  const handleTextSubmit = () => {
    if (pastedText.trim()) {
      setShowPreview(true);
      setShowTextModal(false);
      setSelectedFile(null);
    } else {
      alert("Please enter some text first");
    }
  };

  const removeFile = () => {
    setSelectedFile(null);
    setPastedText("");
    setShowPreview(false);
    setIsDragging(false);
    setShowTextModal(false);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const uploadFile = () => {
    if (selectedFile) {
      const historyItem = saveToHistory({
        type: 'file',
        name: selectedFile.name,
        size: selectedFile.size,
        content: null,
        preview: null,
        fullContent: null,
        status: 'processed'
      });
      
      alert(`Uploading ${selectedFile.name}`);
      showParticles();
      setSuccessMessage(`Successfully uploaded "${selectedFile.name}"`);
      
      setTimeout(() => {
        setSelectedFile(null);
        setShowPreview(false);
        if (fileInputRef.current) fileInputRef.current.value = "";
      }, 1500);
      
    } else if (pastedText.trim()) {
      const historyItem = saveToHistory({
        type: 'text',
        name: `Text Recipe - ${new Date().toLocaleDateString()}`,
        size: pastedText.length,
        content: pastedText.substring(0, 200) + (pastedText.length > 200 ? '...' : ''),
        preview: pastedText.substring(0, 200) + (pastedText.length > 200 ? '...' : ''),
        fullContent: pastedText,
        status: 'processed'
      });
      
      alert("Uploading pasted recipe text");
      showParticles();
      setSuccessMessage("Successfully uploaded text recipe!");
      
      setTimeout(() => {
        setPastedText("");
        setShowPreview(false);
      }, 1500);
      
    } else {
      alert("Please select a file or enter text first");
    }
  };

  const logout = () => {
    localStorage.removeItem("authToken");
    localStorage.removeItem("user");
    navigate("/login");
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files.length) {
      handleFileSelect(e.dataTransfer.files[0]);
    }
  };

  const viewItem = (item) => {
    setSelectedHistoryItem(item);
    setShowViewModal(true);
  };

  const confirmDeleteItem = (item) => {
    setItemToDelete(item);
    setShowDeleteConfirm(true);
  };

  const deleteFromHistory = (id) => {
    const updatedHistory = history.filter(item => item.id !== id);
    setHistory(updatedHistory);
    localStorage.setItem("recipeHistory", JSON.stringify(updatedHistory));
    setSuccessMessage("Item removed from history");
    setShowDeleteConfirm(false);
    setItemToDelete(null);
  };

  const confirmClearHistory = () => {
    setShowClearConfirm(true);
  };

  const clearHistory = () => {
    setHistory([]);
    localStorage.removeItem("recipeHistory");
    setSuccessMessage("History cleared successfully");
    setShowClearConfirm(false);
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMins < 1) return "Just now";
    if (diffMins < 60) return `${diffMins} min ago`;
    if (diffHours < 24) return `${diffHours} hours ago`;
    if (diffDays < 7) return `${diffDays} days ago`;
    return date.toLocaleDateString();
  };

  const formatFileSize = (bytes) => {
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
  };

  const renderUploadView = () => (
    <>
      <div className="content-header">
        <div>
          <h1 className="page-title">
            <span className="title-gradient">Upload Recipe</span>
          </h1>
          <p className="page-subtitle">Upload files or paste text to extract recipes with AI</p>
        </div>
        <div className="quick-actions">
          <button 
            className="quick-action-btn" 
            onClick={() => fileInputRef.current.click()}
          >
            <i className="fas fa-plus"></i>
            Quick Upload
          </button>
        </div>
      </div>

      <div className="upload-container">
        <div className={`upload-card ${isDragging ? "dragging" : ""}`}>
          <div className="card-header">
            <h3>Choose Upload Method</h3>
            <div className="file-type-badge">
              <i className="fas fa-info-circle"></i>
            </div>
          </div>

          <div className="upload-zone">
            <div 
              className={`drop-zone ${isDragging ? "active" : ""}`}
              onClick={() => fileInputRef.current.click()}
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onDrop={handleDrop}
            >
              <div className="upload-visual">
                <div className="visual-icon">
                  <i className="fas fa-cloud-upload-alt"></i>
                </div>
                <div className="visual-wave"></div>
                <div className="visual-wave wave-delay"></div>
              </div>
              <h3>Drag & Drop Here</h3>
              <p>or click to browse files from your device</p>
              <div className="upload-hint">
                <i className="fas fa-arrow-up"></i>
                Drop files anywhere to upload
              </div>
              <input
                type="file"
                ref={fileInputRef}
                hidden
                onChange={(e) => handleFileSelect(e.target.files[0])}
                accept=".pdf,.txt,.doc,.docx"
              />
            </div>
          </div>

          <div className="upload-methods">
            <div className="method-card" onClick={() => fileInputRef.current.click()}>
              <div className="method-icon pdf">
                <i className="fas fa-file-pdf"></i>
              </div>
              <h4>PDF File</h4>
              <p>Upload and scan PDF recipes</p>
            </div>

            <div className="method-card" onClick={() => fileInputRef.current.click()}>
              <div className="method-icon text">
                <i className="fas fa-file-alt"></i>
              </div>
              <h4>Text File</h4>
              <p>Upload .txt, .doc, .docx files</p>
            </div>

            <div className="method-card" onClick={pasteText}>
              <div className="method-icon paste">
                <i className="fas fa-paste"></i>
              </div>
              <h4>Paste Text</h4>
              <p>Copy & paste recipe directly</p>
            </div>
          </div>
        </div>

        {showPreview && (
          <div className="preview-panel" ref={previewRef}>
            <div className="panel-header">
              <h3>File Preview</h3>
              <button className="close-preview" onClick={removeFile}>
                <i className="fas fa-times"></i>
              </button>
            </div>

            <div className="file-card">
              <div className="file-header">
                <div className="file-icon-large">
                  <i className={`fas ${selectedFile ? "fa-file-pdf" : "fa-file-alt"}`}></i>
                </div>
                <div className="file-info">
                  <h4>{selectedFile ? selectedFile.name : "Pasted Text Recipe"}</h4>
                  {selectedFile && (
                    <div className="file-meta">
                      <span className="meta-item">
                        <i className="fas fa-weight"></i>
                        {formatFileSize(selectedFile.size)}
                      </span>
                      <span className="meta-item">
                        <i className="fas fa-clock"></i>
                        Just now
                      </span>
                    </div>
                  )}
                  {!selectedFile && pastedText && (
                    <div className="file-meta">
                      <span className="meta-item">
                        <i className="fas fa-text-height"></i>
                        {pastedText.length} characters
                      </span>
                      <span className="meta-item">
                        <i className="fas fa-clock"></i>
                        Just now
                      </span>
                    </div>
                  )}
                </div>
                <button className="remove-btn" onClick={removeFile}>
                  <i className="fas fa-trash"></i>
                </button>
              </div>

              {!selectedFile && pastedText && (
                <div className="text-preview">
                  <div className="preview-header">
                    <h5>Recipe Content Preview</h5>
                    <span className="char-count">
                      {pastedText.length} characters
                    </span>
                  </div>
                  <div className="text-preview-content">
                    {pastedText.length > 300 
                      ? `${pastedText.substring(0, 300)}...` 
                      : pastedText}
                    {pastedText.length > 300 && (
                      <div className="preview-note">
                        (showing first 300 characters)
                      </div>
                    )}
                  </div>
                </div>
              )}

              <div className="upload-actions">
                <button className="cancel-btn" onClick={removeFile}>
                  Cancel
                </button>
                <button className="upload-action-btn" onClick={uploadFile}>
                  <i className="fas fa-upload"></i>
                  Process Recipe
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </>
  );

  const renderHistoryView = () => {
    const totalPages = Math.ceil(history.length / itemsPerPage);
    const startIndex = (historyPage - 1) * itemsPerPage;
    const paginatedHistory = history.slice(startIndex, startIndex + itemsPerPage);

    return (
      <>
        <div className="content-header">
          <div>
            <h1 className="page-title">
              <span className="title-gradient">History</span>
            </h1>
            <p className="page-subtitle">Your previously uploaded recipes and files</p>
          </div>
          <div className="quick-actions">
            {history.length > 0 && (
              <button 
                className="clear-history-btn" 
                onClick={confirmClearHistory}
              >
                <i className="fas fa-trash-alt"></i>
                Clear All
              </button>
            )}
          </div>
        </div>

        <div className="history-container">
          {history.length === 0 ? (
            <div className="empty-history">
              <div className="empty-icon">
                <i className="fas fa-history"></i>
              </div>
              <h3>No History Yet</h3>
              <p>Your uploaded files and recipes will appear here</p>
              <button 
                className="browse-files-btn"
                onClick={() => setActiveNav("upload")}
              >
                <i className="fas fa-upload"></i>
                Upload Files
              </button>
            </div>
          ) : (
            <>
              <div className="history-stats">
                <div className="stat-card">
                  <div className="stat-icon total">
                    <i className="fas fa-layer-group"></i>
                  </div>
                  <div className="stat-info">
                    <h4>{history.length}</h4>
                    <p>Total Items</p>
                  </div>
                </div>
                <div className="stat-card">
                  <div className="stat-icon files">
                    <i className="fas fa-file"></i>
                  </div>
                  <div className="stat-info">
                    <h4>{history.filter(item => item.type === 'file').length}</h4>
                    <p>Files</p>
                  </div>
                </div>
                <div className="stat-card">
                  <div className="stat-icon texts">
                    <i className="fas fa-font"></i>
                  </div>
                  <div className="stat-info">
                    <h4>{history.filter(item => item.type === 'text').length}</h4>
                    <p>Text Recipes</p>
                  </div>
                </div>
              </div>

              <div className="history-list">
                {paginatedHistory.map((item) => (
                  <div key={item.id} className="history-item">
                    <div className="history-item-icon">
                      <div className={`item-icon ${item.type}`}>
                        <i className={`fas ${item.type === 'file' ? 'fa-file-pdf' : 'fa-file-alt'}`}></i>
                      </div>
                      <div className={`status-dot ${item.status}`}></div>
                    </div>
                    
                    <div className="history-item-content">
                      <div className="item-header">
                        <h4>{item.name}</h4>
                        <div className="item-meta">
                          <span className="meta-item">
                            <i className="fas fa-calendar"></i>
                            {formatDate(item.timestamp)}
                          </span>
                          <span className="meta-item">
                            <i className="fas fa-weight"></i>
                            {item.type === 'file' 
                              ? formatFileSize(item.size) 
                              : `${item.size} chars`
                            }
                          </span>
                          <span className={`status-badge ${item.status}`}>
                            {item.status}
                          </span>
                        </div>
                      </div>
                      
                      {item.preview && (
                        <div className="item-preview">
                          <p>{item.preview}</p>
                        </div>
                      )}
                      
                      <div className="item-actions">
                        <button 
                          className="view-btn"
                          onClick={() => viewItem(item)}
                        >
                          <i className="fas fa-eye"></i>
                          View
                        </button>
                        <button 
                          className="download-btn"
                          onClick={() => alert(`Downloading ${item.name}`)}
                        >
                          <i className="fas fa-download"></i>
                          Download
                        </button>
                        <button 
                          className="delete-btn"
                          onClick={() => confirmDeleteItem(item)}
                        >
                          <i className="fas fa-trash"></i>
                          Delete
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>

              {/* Pagination */}
              {totalPages > 1 && (
                <div className="pagination">
                  <button 
                    className="page-btn"
                    onClick={() => setHistoryPage(prev => Math.max(1, prev - 1))}
                    disabled={historyPage === 1}
                  >
                    <i className="fas fa-chevron-left"></i>
                    Previous
                  </button>
                  
                  <div className="page-numbers">
                    {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
                      let pageNum;
                      if (totalPages <= 5) {
                        pageNum = i + 1;
                      } else if (historyPage <= 3) {
                        pageNum = i + 1;
                      } else if (historyPage >= totalPages - 2) {
                        pageNum = totalPages - 4 + i;
                      } else {
                        pageNum = historyPage - 2 + i;
                      }
                      
                      return (
                        <button
                          key={pageNum}
                          className={`page-number ${historyPage === pageNum ? 'active' : ''}`}
                          onClick={() => setHistoryPage(pageNum)}
                        >
                          {pageNum}
                        </button>
                      );
                    })}
                  </div>
                  
                  <button 
                    className="page-btn"
                    onClick={() => setHistoryPage(prev => Math.min(totalPages, prev + 1))}
                    disabled={historyPage === totalPages}
                  >
                    Next
                    <i className="fas fa-chevron-right"></i>
                  </button>
                </div>
              )}
            </>
          )}
        </div>
      </>
    );
  };

  return (
    <div className="dashboard-page">
      {/* Particles */}
      {particles.map((particle) => (
        <div
          key={particle.id}
          className="particle"
          style={{
            left: particle.x,
            top: particle.y,
            transform: `translate(${particle.vx * 100}px, ${particle.vy * 100}px)`,
            opacity: particle.life,
            background: `hsl(${Math.random() * 60 + 190}, 70%, 60%)`,
          }}
        />
      ))}

      {/* Success Message */}
      {successMessage && (
        <div className="global-success-message">
          <div className="success-content-wrapper">
            <div className="success-icon">
              <i className="fas fa-check-circle"></i>
            </div>
            <div className="success-text">
              <h4>Success!</h4>
              <p>{successMessage}</p>
            </div>
            <button className="close-success" onClick={() => setSuccessMessage("")}>
              <i className="fas fa-times"></i>
            </button>
          </div>
        </div>
      )}

      {/* Background */}
      <div className="bg-blob blob-1"></div>
      <div className="bg-blob blob-2"></div>

      {/* Header */}
      <header className="dashboard-header">
        <div className="logo-container">
          <div className="logo-icon">
            <i className="fas fa-mortar-pestle"></i>
          </div>
          <div className="logo-text">
            <h1 className="title-gradient">EduMaster</h1>
            <p className="logo-subtitle">AI Recipe Processor</p>
          </div>
        </div>

        <div className="user-menu">
          <div className="user-avatar-container">
            <div className="user-avatar-ring">
              <div className="user-avatar">{userInitial}</div>
            </div>
            <div className="user-status"></div>
          </div>
          <button className="logout-btn" onClick={logout}>
            <i className="fas fa-sign-out-alt"></i>
            <span>Logout</span>
          </button>
        </div>
      </header>

      {/* Text Input Modal */}
      {showTextModal && (
        <div className="text-input-modal-overlay">
          <div className="text-input-modal">
            <div className="modal-header">
              <h3>Paste Recipe Text</h3>
              <button className="close-modal" onClick={() => setShowTextModal(false)}>
                <i className="fas fa-times"></i>
              </button>
            </div>
            <div className="modal-body">
              <textarea
                className="recipe-textarea-modal"
                placeholder="Paste your recipe here... (Ingredients, instructions, cooking time, etc.)"
                value={pastedText}
                onChange={(e) => setPastedText(e.target.value)}
                rows={8}
                autoFocus
              />
              <div className="modal-footer">
                <button 
                  className="cancel-btn" 
                  onClick={() => {
                    setPastedText("");
                    setShowTextModal(false);
                  }}
                >
                  Cancel
                </button>
                <button 
                  className="submit-text-btn" 
                  onClick={handleTextSubmit}
                  disabled={!pastedText.trim()}
                >
                  <i className="fas fa-check"></i>
                  Submit Text
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Clear All Confirmation Modal */}
      {showClearConfirm && (
        <div className="confirmation-modal-overlay">
          <div className="confirmation-modal">
            <div className="confirmation-header warning">
              <i className="fas fa-exclamation-triangle"></i>
              <h3>Clear All History</h3>
            </div>
            <div className="confirmation-body">
              <p>Are you sure you want to clear all history? This action cannot be undone.</p>
              <div className="confirmation-stats">
                <div className="stat-warning">
                  <i className="fas fa-layer-group"></i>
                  <span>{history.length} items will be removed</span>
                </div>
              </div>
            </div>
            <div className="confirmation-footer">
              <button 
                className="cancel-confirm-btn"
                onClick={() => setShowClearConfirm(false)}
              >
                Cancel
              </button>
              <button 
                className="confirm-delete-all-btn"
                onClick={clearHistory}
              >
                <i className="fas fa-trash-alt"></i>
                Clear All History
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Delete Item Confirmation Modal */}
      {showDeleteConfirm && itemToDelete && (
        <div className="confirmation-modal-overlay">
          <div className="confirmation-modal">
            <div className="confirmation-header warning">
              <i className="fas fa-exclamation-triangle"></i>
              <h3>Delete Item</h3>
            </div>
            <div className="confirmation-body">
              <p>Are you sure you want to delete this item?</p>
              <div className="item-to-delete">
                <div className="item-icon-small">
                  <i className={`fas ${itemToDelete.type === 'file' ? 'fa-file-pdf' : 'fa-file-alt'}`}></i>
                </div>
                <div className="item-details">
                  <h4>{itemToDelete.name}</h4>
                  <div className="item-meta-small">
                    <span>
                      <i className="fas fa-calendar"></i>
                      {formatDate(itemToDelete.timestamp)}
                    </span>
                    <span>
                      <i className="fas fa-weight"></i>
                      {itemToDelete.type === 'file' 
                        ? formatFileSize(itemToDelete.size) 
                        : `${itemToDelete.size} chars`
                      }
                    </span>
                  </div>
                </div>
              </div>
            </div>
            <div className="confirmation-footer">
              <button 
                className="cancel-confirm-btn"
                onClick={() => {
                  setShowDeleteConfirm(false);
                  setItemToDelete(null);
                }}
              >
                Cancel
              </button>
              <button 
                className="confirm-delete-btn"
                onClick={() => deleteFromHistory(itemToDelete.id)}
              >
                <i className="fas fa-trash"></i>
                Delete Item
              </button>
            </div>
          </div>
        </div>
      )}

      {/* View Item Modal */}
      {showViewModal && selectedHistoryItem && (
        <div className="view-modal-overlay">
          <div className="view-modal">
            <div className="view-modal-header">
              <div className="view-header-left">
                <div className={`view-item-icon ${selectedHistoryItem.type}`}>
                  <i className={`fas ${selectedHistoryItem.type === 'file' ? 'fa-file-pdf' : 'fa-file-alt'}`}></i>
                </div>
                <div>
                  <h3>{selectedHistoryItem.name}</h3>
                  <div className="view-item-meta">
                    <span>
                      <i className="fas fa-calendar"></i>
                      {formatDate(selectedHistoryItem.timestamp)}
                    </span>
                    <span>
                      <i className="fas fa-weight"></i>
                      {selectedHistoryItem.type === 'file' 
                        ? formatFileSize(selectedHistoryItem.size) 
                        : `${selectedHistoryItem.size} characters`
                      }
                    </span>
                    <span className={`view-status-badge ${selectedHistoryItem.status}`}>
                      {selectedHistoryItem.status}
                    </span>
                  </div>
                </div>
              </div>
              <button 
                className="close-view-modal"
                onClick={() => setShowViewModal(false)}
              >
                <i className="fas fa-times"></i>
              </button>
            </div>
            
            <div className="view-modal-content">
              {selectedHistoryItem.type === 'text' && selectedHistoryItem.fullContent ? (
                <div className="text-content-view">
                  <div className="content-header-view">
                    <h4>Recipe Content</h4>
                    <span className="char-count-view">
                      {selectedHistoryItem.fullContent.length} characters
                    </span>
                  </div>
                  <div className="text-content-display">
                    {selectedHistoryItem.fullContent}
                  </div>
                </div>
              ) : selectedHistoryItem.type === 'file' ? (
                <div className="file-content-view">
                  <div className="file-preview-placeholder">
                    <i className="fas fa-file-pdf fa-4x"></i>
                    <p>File: {selectedHistoryItem.name}</p>
                    <p className="file-info">This is a file upload. Original file content cannot be displayed here.</p>
                    <button 
                      className="download-full-btn"
                      onClick={() => alert(`Downloading ${selectedHistoryItem.name}`)}
                    >
                      <i className="fas fa-download"></i>
                      Download Original File
                    </button>
                  </div>
                </div>
              ) : (
                <div className="no-content-view">
                  <i className="fas fa-info-circle"></i>
                  <p>No content available for this item.</p>
                </div>
              )}
            </div>
            
            <div className="view-modal-footer">
              <button 
                className="close-view-btn"
                onClick={() => setShowViewModal(false)}
              >
                Close
              </button>
              <button 
                className="download-view-btn"
                onClick={() => alert(`Downloading ${selectedHistoryItem.name}`)}
              >
                <i className="fas fa-download"></i>
                Download
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Main Layout */}
      <div className="dashboard-layout">
        <aside className="sidebar">
          <div className="sidebar-header">
            <h3>Navigation</h3>
          </div>
          <div className="sidebar-nav">
            <div 
              className={`nav-item ${activeNav === "upload" ? "active" : ""}`}
              onClick={() => setActiveNav("upload")}
            >
              <div className="nav-icon">
                <i className="fas fa-upload"></i>
              </div>
              <span>Upload</span>
              {activeNav === "upload" && <div className="nav-indicator"></div>}
            </div>
            
            <div 
              className={`nav-item ${activeNav === "history" ? "active" : ""}`}
              onClick={() => setActiveNav("history")}
            >
              <div className="nav-icon">
                <i className="fas fa-history"></i>
              </div>
              <span>History</span>
              {activeNav === "history" && <div className="nav-indicator"></div>}
            </div>
            
            <div 
              className={`nav-item ${activeNav === "recipes" ? "active" : ""}`}
              onClick={() => setActiveNav("recipes")}
            >
              <div className="nav-icon">
                <i className="fas fa-book"></i>
              </div>
              <span>My Recipes</span>
              {activeNav === "recipes" && <div className="nav-indicator"></div>}
            </div>
            
            <div 
              className={`nav-item ${activeNav === "settings" ? "active" : ""}`}
              onClick={() => setActiveNav("settings")}
            >
              <div className="nav-icon">
                <i className="fas fa-cog"></i>
              </div>
              <span>Settings</span>
              {activeNav === "settings" && <div className="nav-indicator"></div>}
            </div>
          </div>
        </aside>

        <main className="main-content-scroll">
          {activeNav === "upload" && renderUploadView()}
          {activeNav === "history" && renderHistoryView()}
        </main>
      </div>
    </div>
  );
};

export default Dashboard;