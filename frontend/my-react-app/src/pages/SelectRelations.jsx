import React, { useEffect, useState, useMemo, useRef } from "react";
import PropTypes from "prop-types";
import "./SelectRelations.css";

const RELATIONS = [
  "although",
  "if then",
  "then",
  "if",
  "otherwise",
  "or",
  "after",
  "before",
  "thus",
  "that's why",
  "as a result",
  "because",
  "because of",
  "due to",
  "and",
  "as well as",
  "besides",
  "in addition",
  "along with",
  "not only..but also",
  "but",
  "even though",
  "despite",
  "however",
  "in other words",
  "for example",
];

// API Base URL
const API_BASE_URL = "http://localhost:5000";

export default function SelectRelations({
  task = null,
  level = "easy",
  taskId = 1,
  onBack = null,
}) {
  const [instructions, setInstructions] = useState([]);
  const [selectedIndices, setSelectedIndices] = useState([]);
  const [selectedSentences, setSelectedSentences] = useState([]); // New state
  const [relation, setRelation] = useState("and");
  const [combinedSentences, setCombinedSentences] = useState([]);
  const [combinedResult, setCombinedResult] = useState("—");
  const [finalSteps, setFinalSteps] = useState([]);
  const [finalStructure, setFinalStructure] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [generatedText, setGeneratedText] = useState("");
  const [generating, setGenerating] = useState(false);
  const [userOrders, setUserOrders] = useState({});
  
  // Store relation information for each combined sentence
  const [combinedRelations, setCombinedRelations] = useState({});
  
  // Evaluation states
  const [evaluating, setEvaluating] = useState(false);
  const [evaluationResult, setEvaluationResult] = useState(null);
  const [showEvaluation, setShowEvaluation] = useState(false);
  
  // New state for temporary messages
  const [message, setMessage] = useState({ text: "", type: "", visible: false });
  const messageIdRef = useRef(0);
  
  // Ref to track if we're already showing evaluation
  const evaluationDisplayedRef = useRef(false);
  
  // Ref for auto-scrolling to final section
  const finalSectionRef = useRef(null);

  // New refs for sentence navigation
  const sentenceRefs = useRef([]);

  const normalizeSentence = (s) => {
    if (!s) return "";
    let out = s.trim();
    if (out.endsWith(".")) out = out.slice(0, -1);
    return out;
  };

  const lowerFirst = (s) => {
    if (!s) return "";
    return s.charAt(0).toLowerCase() + s.slice(1);
  };

  const upperFirst = (s) => {
    if (!s) return "";
    return s.charAt(0).toUpperCase() + s.slice(1);
  };

  // Function to show temporary message
  const showMessage = (text, type = "info") => {
    const messageId = ++messageIdRef.current;
    
    setMessage({ text: "", type: "", visible: false });
    
    setTimeout(() => {
      setMessage({ text, type, visible: true });
      
      setTimeout(() => {
        setMessage(prev => {
          if (messageId === messageIdRef.current) {
            return { ...prev, visible: false };
          }
          return prev;
        });
      }, 3000);
    }, 50);
  };

  // Fetch sentences from MongoDB
  useEffect(() => {
    const loadInstructions = async () => {
      try {
        setLoading(true);
        setError("");
        
        const mongoTaskId = `${level}_${taskId}`;
        const response = await fetch(
          `${API_BASE_URL}/api/select-relations/${level}/${taskId}`
        );

        if (response.ok) {
          const data = await response.json();
          
          if (data.sentences && Array.isArray(data.sentences)) {
            const sentencesList = data.sentences.map((item, index) => ({
              text: item.text,
              sentence_id: item.sentence_id || `sent_${index + 1}`,
              step_number: item.step_number || index + 1,
              letter: item.letter || "",
              level: item.level || level,
              task_id: item.task_id || mongoTaskId
            }));
            
            setInstructions(sentencesList);
            showMessage(`Loaded ${sentencesList.length} sentences`, "success");
          } else {
            throw new Error("Invalid response format");
          }
        } else {
          throw new Error(`Server error: ${response.status}`);
        }
      } catch (err) {
        console.error("❌ Error loading from MongoDB:", err);
        
        // Fallback to mock data
        const mockInstructions = [
          { text: "The student studied hard for the exam.", sentence_id: "sent_1" },
          { text: "She completed all her assignments on time.", sentence_id: "sent_2" },
          { text: "He understood the complex concepts.", sentence_id: "sent_3" },
          { text: "They passed with flying colors.", sentence_id: "sent_4" },
          { text: "The teacher was very proud.", sentence_id: "sent_5" },
        ];
        
        setInstructions(mockInstructions);
        showMessage("Using mock data (backend unavailable)", "warning");
      } finally {
        setLoading(false);
      }
    };

    loadInstructions();
  }, [level, taskId]);

  const allSteps = useMemo(() => {
    const original = instructions.map((inst) => ({
      text: inst.text,
      sentence_id: inst.sentence_id,
      isCombined: false,
      letter: inst.letter,
      step_number: inst.step_number
    }));

    const combined = combinedSentences.map((c) => ({
      text: c.text,
      sentence_ids: c.sentence_ids,
      isCombined: true,
      relation: c.relation
    }));

    return [...original, ...combined];
  }, [instructions, combinedSentences]);

  // Update selected sentences when indices change
  useEffect(() => {
    const selected = selectedIndices.map(index => allSteps[index]);
    setSelectedSentences(selected);
  }, [selectedIndices, allSteps]);

  const toggleSelect = (index) => {
    setSelectedIndices((prev) => {
      if (prev.includes(index)) {
        return prev.filter((i) => i !== index);
      }
      if (prev.length >= 2) {
        showMessage("You can only select two sentences.", "warning");
        return prev;
      }
      return [...prev, index];
    });
  };

  // Remove selected sentence from selection box
  const removeSelected = (indexToRemove) => {
    setSelectedIndices(prev => prev.filter((_, idx) => idx !== indexToRemove));
  };

  // Jump to sentence in list
  const jumpToSentence = (index) => {
    if (sentenceRefs.current[index]) {
      sentenceRefs.current[index].scrollIntoView({ 
        behavior: 'smooth', 
        block: 'center' 
      });
      
      // Add highlight effect
      const element = sentenceRefs.current[index];
      element.classList.add('highlight-pulse');
      setTimeout(() => {
        element.classList.remove('highlight-pulse');
      }, 1500);
    }
  };

  const buildCombinedSentence = (s1Raw, s2Raw, relation) => {
    let s1 = normalizeSentence(s1Raw);
    let s2 = normalizeSentence(s2Raw);

    if (!s1 || !s2) return "";

    switch (relation) {
      case "then":
        return upperFirst(`${s1} then ${lowerFirst(s2)}.`);
      case "and":
        return upperFirst(`${s1} and ${lowerFirst(s2)}.`);
      case "or":
        return upperFirst(`${s1} or ${lowerFirst(s2)}.`);
      case "but":
        return upperFirst(`${s1} but ${lowerFirst(s2)}.`);
      case "as well as":
        return upperFirst(`${s1} as well as ${lowerFirst(s2)}.`);
      case "besides":
        return upperFirst(`${s1} besides ${lowerFirst(s2)}.`);
      case "in addition":
        return upperFirst(`${s1} in addition ${lowerFirst(s2)}.`);
      case "along with":
        return upperFirst(`${s1} along with ${lowerFirst(s2)}.`);
      case "if then":
      case "if":
        return upperFirst(`If ${lowerFirst(s1)}, then ${lowerFirst(s2)}.`);
      case "otherwise":
        return upperFirst(`${s1}. Otherwise, ${lowerFirst(s2)}.`);
      case "after":
        return upperFirst(`After ${lowerFirst(s1)}, ${lowerFirst(s2)}.`);
      case "before":
        return upperFirst(`Before ${lowerFirst(s1)}, ${lowerFirst(s2)}.`);
      case "because":
        return upperFirst(`Because ${lowerFirst(s1)}, ${lowerFirst(s2)}.`);
      case "because of":
        return upperFirst(`Because of ${lowerFirst(s1)}, ${lowerFirst(s2)}.`);
      case "due to":
        return upperFirst(`Due to ${lowerFirst(s1)}, ${lowerFirst(s2)}.`);
      case "thus":
        return upperFirst(`${s1}. Thus, ${lowerFirst(s2)}.`);
      case "that's why":
        return upperFirst(`${s1}. That's why ${lowerFirst(s2)}.`);
      case "as a result":
        return upperFirst(`${s1}. As a result, ${lowerFirst(s2)}.`);
      case "although":
        return upperFirst(`Although ${lowerFirst(s1)}, ${lowerFirst(s2)}.`);
      case "even though":
        return upperFirst(`Even though ${lowerFirst(s1)}, ${lowerFirst(s2)}.`);
      case "despite":
        return upperFirst(`Despite ${lowerFirst(s1)}, ${lowerFirst(s2)}.`);
      case "not only..but also":
        return upperFirst(`Not only ${lowerFirst(s1)}, but also ${lowerFirst(s2)}.`);
      case "however":
        return upperFirst(`${s1}. However, ${lowerFirst(s2)}.`);
      case "in other words":
        return upperFirst(`${s1}. In other words, ${lowerFirst(s2)}.`);
      case "for example":
        return upperFirst(`${s1}. For example, ${lowerFirst(s2)}.`);
      default:
        return upperFirst(`${s1} ${relation} ${lowerFirst(s2)}.`);
    }
  };

  const handleCombine = async () => {
    if (selectedIndices.length !== 2) {
      showMessage("Select exactly two sentences.", "warning");
      return;
    }

    const step1 = allSteps[selectedIndices[0]];
    const step2 = allSteps[selectedIndices[1]];

    const ids1 = step1.isCombined ? step1.sentence_ids : [step1.sentence_id];
    const ids2 = step2.isCombined ? step2.sentence_ids : [step2.sentence_id];

    const isSameGroup = combinedSentences.some(
      (c) =>
        ids1.every((id) => c.sentence_ids.includes(id)) &&
        ids2.every((id) => c.sentence_ids.includes(id))
    );

    if (isSameGroup) {
      showMessage("These sentences are already combined together.", "warning");
      return;
    }

    const result = buildCombinedSentence(step1.text, step2.text, relation);
    if (!result) {
      showMessage("Could not combine sentences.", "error");
      return;
    }

    const newCombined = {
      text: result,
      sentence_ids: [...ids1, ...ids2],
      isCombined: true,
      relation: relation,
      original_sentences: [step1.text, step2.text]
    };

    try {
      const response = await fetch(`${API_BASE_URL}/api/add-discourse`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          sentence1_id: ids1[0],
          sentence2_id: ids2[0],
          relation: relation,
        }),
      });

      if (response.ok) {
        console.log("✅ Discourse added");
      }
    } catch (err) {
      console.error("❌ Error sending discourse:", err);
    }

    setCombinedResult(result);
    setCombinedSentences((prev) => [...prev, newCombined]);
    setSelectedIndices([]); // Clear selections after combining
    
    setCombinedRelations(prev => ({
      ...prev,
      [newCombined.sentence_ids.join(",")]: relation
    }));
    
    showMessage("✅ Sentences combined successfully!", "success");
  };

  const handleAddToFinal = (step) => {
    if (step.isCombined) {
      const alreadyExists = finalStructure.some(
        (item) =>
          item.type === "combined" &&
          JSON.stringify(item.sentences.sort()) === JSON.stringify(step.sentence_ids.sort())
      );

      if (alreadyExists) {
        showMessage("This combined step is already in the final list.", "warning");
        return;
      }

      const newItem = {
        type: "combined",
        sentences: step.sentence_ids,
        relation: step.relation,
        text: step.text
      };
      
      setFinalSteps((prev) => [...prev, step.text]);
      setFinalStructure((prev) => [...prev, newItem]);
      showMessage("✅ Combined step added to final list", "success");
    } else {
      const alreadyExists = finalStructure.some(
        (item) => item.type === "sentence" && item.id === step.sentence_id
      );

      if (alreadyExists) {
        showMessage("This step is already in the final list.", "warning");
        return;
      }

      const newItem = {
        type: "sentence",
        id: step.sentence_id,
        text: step.text
      };
      
      setFinalSteps((prev) => [...prev, step.text]);
      setFinalStructure((prev) => [...prev, newItem]);
      showMessage("✅ Step added to final list", "success");
    }

    setTimeout(() => {
      if (finalSectionRef.current) {
        finalSectionRef.current.scrollIntoView({ 
          behavior: 'smooth', 
          block: 'nearest'
        });
      }
    }, 100);
  };

  const handleRemoveCombined = (idx) => {
    const removed = combinedSentences[idx];

    setCombinedSentences((prev) => prev.filter((_, i) => i !== idx));
    
    const removedFromFinal = finalStructure.filter(item => 
      item.type === "combined" && 
      JSON.stringify(item.sentences.sort()) === JSON.stringify(removed.sentence_ids.sort())
    ).length > 0;
    
    if (removedFromFinal) {
      setFinalSteps((prev) => prev.filter((step) => step !== removed.text));
      setFinalStructure((prev) =>
        prev.filter((item) => {
          if (item.type === "combined") {
            return JSON.stringify(item.sentences.sort()) !== JSON.stringify(removed.sentence_ids.sort());
          }
          return true;
        })
      );
    }

    setSelectedIndices([]);
    showMessage("✅ Combined sentence removed", "info");
  };

  const handleSaveAll = async () => {
    if (combinedSentences.length === 0) {
      showMessage("No combined sentences to save.", "warning");
      return;
    }
    
    try {
      const response = await fetch(`${API_BASE_URL}/api/submit-relations`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          task_id: `${level}_${taskId}`,
          level: level,
          task_number: taskId,
          combined_sentences: combinedSentences,
          final_structure: finalStructure,
        }),
      });

      const data = await response.json();
      console.log("✅ Saved to backend:", data);
      showMessage("✅ Combined sentences saved successfully!", "success");
    } catch (err) {
      console.error("❌ Error saving:", err);
      showMessage("Saved locally (backend unavailable)", "warning");
    }
  };

  const handleGenerateRunningText = async () => {
    if (finalStructure.length === 0) {
      showMessage("Please add at least one step to the final list first.", "warning");
      return;
    }

    try {
      setGenerating(true);
      setGeneratedText("");
      
      setEvaluationResult(null);
      setShowEvaluation(false);
      evaluationDisplayedRef.current = false;

      const recipe_id = `${level}_${taskId}`;
      
      const sentenceOrder = finalStructure.map(item => {
        if (item.type === "combined") {
          return item.sentences;
        } else {
          return item.id;
        }
      });
      
      const payload = {
        recipe_id: recipe_id,
        sentence_order: sentenceOrder,
        ui_language: "english",
        evaluate: false,
      };

      console.log("Sending payload to generate-running-text:", payload);

      const response = await fetch(`${API_BASE_URL}/api/generate-running-text`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        throw new Error(`Server error: ${response.status}`);
      }

      const data = await response.json();

      if (data.status === "success") {
        const resultText = data.generated_text || finalSteps.join(" ");
        setGeneratedText(resultText);
        showMessage("✅ Running text generated successfully!", "success");
      } else {
        throw new Error(data.message || "Generation failed");
      }
    } catch (err) {
      console.error("❌ Generation failed:", err);
      const fallbackText = finalSteps.join(" ");
      setGeneratedText(fallbackText);
      showMessage("Using combined text (error occurred)", "warning");
    } finally {
      setGenerating(false);
    }
  };

  const handleSubmitFinalEvaluation = async () => {
    if (!generatedText.trim()) {
      showMessage("Please generate running text first.", "warning");
      return;
    }

    try {
      setEvaluating(true);
      setEvaluationResult(null);
      setShowEvaluation(false);
      evaluationDisplayedRef.current = false;
      
      const task_id = `${level}_${taskId}`;
      
      const response = await fetch(`${API_BASE_URL}/api/evaluate-combination`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          task_id: task_id,
          level: level,
          combined_text: generatedText,
          selected_sentences: finalStructure.flat()
        })
      });

      if (!response.ok) {
        throw new Error(`Evaluation failed: ${response.status}`);
      }

      const data = await response.json();
      
      if (data.status === "success") {
        setEvaluationResult(data);
        
        setTimeout(() => {
          setShowEvaluation(true);
          evaluationDisplayedRef.current = true;
          
          showMessage(
            `Evaluation complete! Score: ${data.similarity_score}% - ${data.is_correct ? 'Perfect match!' : 'Needs improvement'}`,
            data.is_correct ? "success" : "warning"
          );
        }, 100);
      } else {
        throw new Error(data.message || "Evaluation failed");
      }
    } catch (err) {
      console.error("❌ Final evaluation error:", err);
      showMessage(`Could not evaluate: ${err.message}`, "error");
    } finally {
      setEvaluating(false);
    }
  };

  const handleCloseEvaluation = () => {
    setShowEvaluation(false);
    evaluationDisplayedRef.current = false;
  };

  const handleRemoveFromFinal = (index) => {
    setFinalSteps((prev) => prev.filter((_, i) => i !== index));
    setFinalStructure((prev) => prev.filter((_, i) => i !== index));

    const newOrders = { ...userOrders };
    delete newOrders[index];

    const updatedOrders = {};
    Object.keys(newOrders).forEach((key) => {
      const keyNum = parseInt(key);
      if (keyNum > index) {
        updatedOrders[keyNum - 1] = newOrders[key];
      } else {
        updatedOrders[key] = newOrders[key];
      }
    });

    setUserOrders(updatedOrders);
    showMessage("✅ Step removed from final list", "info");
  };

  const moveFinalStep = (index, direction) => {
    const newIndex = index + direction;
    if (newIndex < 0 || newIndex >= finalSteps.length) return;

    setFinalSteps((prev) => {
      const copy = [...prev];
      [copy[index], copy[newIndex]] = [copy[newIndex], copy[index]];
      return copy;
    });

    setFinalStructure((prev) => {
      const copy = [...prev];
      [copy[index], copy[newIndex]] = [copy[newIndex], copy[index]];
      return copy;
    });

    showMessage(`✅ Step moved ${direction === -1 ? 'up' : 'down'}`, "success");
  };

  const handleUserOrderChange = (index, value) => {
    setUserOrders((prev) => ({
      ...prev,
      [index]: value,
    }));
  };

  const handleKeepInOrder = () => {
    const entries = Object.entries(userOrders);

    if (entries.length !== finalSteps.length) {
      showMessage("Please enter order numbers for all steps before applying the order.", "warning");
      return;
    }

    const itemsWithOrder = finalSteps.map((text, index) => ({
      originalIndex: index,
      order: parseInt(userOrders[index]) || 999,
      text: text,
      structure: finalStructure[index],
    }));

    const orderNumbers = itemsWithOrder.map((item) => item.order).filter((o) => o !== 999);
    const uniqueOrders = new Set(orderNumbers);

    if (orderNumbers.length !== uniqueOrders.size) {
      showMessage("Duplicate order numbers found! Please use unique numbers for each step.", "error");
      return;
    }

    const hasInvalidNumbers = orderNumbers.some((o) => o < 1 || o > finalSteps.length);
    if (hasInvalidNumbers) {
      showMessage(`Please use numbers between 1 and ${finalSteps.length}.`, "error");
      return;
    }

    itemsWithOrder.sort((a, b) => a.order - b.order);

    setFinalSteps(itemsWithOrder.map((item) => item.text));
    setFinalStructure(itemsWithOrder.map((item) => item.structure));

    setUserOrders({});

    showMessage("✅ Steps reordered successfully!", "success");
  };

  const finalText = finalSteps.join(" ");

  const handleCopyFinal = async () => {
    const textToCopy = generatedText || finalText;

    if (!textToCopy.trim()) {
      showMessage("No final text to copy.", "warning");
      return;
    }

    try {
      await navigator.clipboard.writeText(textToCopy);
      showMessage("✅ Final text copied to clipboard!", "success");
    } catch {
      showMessage("Could not copy text. Please copy manually.", "error");
    }
  };

  if (loading) {
    return (
      <div className="select-relations-container">
        <div className="loading-state">
          <div className="loading-spinner"></div>
          <p>Loading sentences from database...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="select-relations-container">
      {/* Temporary Message Display */}
      {message.visible && (
        <div className={`message-banner ${message.type}`}>
          <span>{message.text}</span>
          <button 
            className="message-close" 
            onClick={() => {
              setMessage({ text: "", type: "", visible: false });
            }}
          >
            ✕
          </button>
        </div>
      )}

      {/* Evaluation Overlay */}
      {showEvaluation && evaluationResult && (
        <div className="evaluation-overlay">
          <div className="evaluation-card">
            <div className="evaluation-header">
              <h3>📊 Detailed Evaluation Results</h3>
              <button 
                className="close-btn" 
                onClick={handleCloseEvaluation}
              >
                ✕
              </button>
            </div>
            
            <div className="evaluation-body">
              <div className={`score-card ${evaluationResult.is_correct ? 'correct' : 'incorrect'}`}>
                <div className="score-value">
                  {evaluationResult.is_correct ? '✅ Perfect Match!' : '📝 Needs Improvement'}
                </div>
                <div className="score-label">
                  Similarity Score: <strong>{evaluationResult.similarity_score}%</strong>
                </div>
              </div>
              
              <div className="comparison-section">
                <div className="comparison-item">
                  <h4>Your Generated Text:</h4>
                  <p className="user-text">{generatedText}</p>
                </div>
                <div className="comparison-item">
                  <h4>Expected Correct Text:</h4>
                  <p className="correct-text">{evaluationResult.correct_paragraph}</p>
                </div>
              </div>
              
              {!evaluationResult.is_correct && evaluationResult.feedback && evaluationResult.feedback.suggestions && evaluationResult.feedback.suggestions.length > 0 && (
                <div className="suggestions-section">
                  <h4>💡 Suggestions for Improvement:</h4>
                  <ul className="suggestions-list">
                    {evaluationResult.feedback.suggestions.map((suggestion, idx) => (
                      <li key={idx}>{suggestion}</li>
                    ))}
                  </ul>
                </div>
              )}
              
              {evaluationResult.is_correct && (
                <div className="success-message">
                  <div className="success-icon">🎉</div>
                  <p>Excellent! Your generated text matches the expected output perfectly!</p>
                </div>
              )}
            </div>
            
            <div className="evaluation-footer">
              <button 
                className="action-btn primary"
                onClick={handleCloseEvaluation}
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
      
      {/* Main Header */}
      <header className="relations-header">
        <div className="header-top">
          <button
            className="navigation-btn"
            onClick={onBack || (() => window.history.back())}
          >
            <span className="btn-icon">⬅</span> Back to Dashboard
          </button>
          
          <div className="task-info-header">
            <span className="task-badge level">{level.toUpperCase()}</span>
            <span className="task-badge task">Task {taskId}</span>
            <span className="task-badge count">{instructions.length} Sentences</span>
          </div>
        </div>
        
        <div className="header-main">
          <div className="header-title-section">
            <h1 className="main-title">
              <span className="title-icon">🔗</span>
              Sentence Relations Builder
            </h1>
            <p className="subtitle">
              Select any two sentences and combine them using logical relations
            </p>
          </div>
          
          <div className="selection-summary">
            <div className={`summary-card ${selectedIndices.length === 0 ? 'empty' : selectedIndices.length === 1 ? 'partial' : 'ready'}`}>
              <div className="summary-icon">
                {selectedIndices.length === 0 ? '👉' : selectedIndices.length === 1 ? '✅' : '🎯'}
              </div>
              <div className="summary-content">
                <div className="summary-title">
                  {selectedIndices.length === 0 && 'Select Sentences'}
                  {selectedIndices.length === 1 && 'Select One More'}
                  {selectedIndices.length === 2 && 'Ready to Combine!'}
                </div>
                <div className="summary-details">
                  {selectedIndices.length === 0 && 'Click on any two sentences below'}
                  {selectedIndices.length === 1 && `Selected 1 sentence`}
                  {selectedIndices.length === 2 && `2 sentences selected`}
                </div>
                {selectedIndices.length > 0 && (
                  <button 
                    className="clear-selections-btn"
                    onClick={() => setSelectedIndices([])}
                  >
                    Clear Selections
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content - Scrollable Sentences */}
      <div className="relations-content">
        {/* Left Panel - Available Steps */}
        <div className="content-panel left-panel">
          <div className="panel-header">
            <div className="panel-title-section">
              <h2 className="panel-title">
                <span className="panel-icon">📝</span>
                Available Sentences ({allSteps.length})
              </h2>
              <div className="selection-guide">
                <span className="guide-icon">💡</span>
                Click to select (max 2)
              </div>
            </div>
            <div className="panel-badge">
              <span className="badge-count">{instructions.length}</span> original
              {combinedSentences.length > 0 && (
                <>
                  <span className="badge-divider">•</span>
                  <span className="badge-count amber">{combinedSentences.length}</span> combined
                </>
              )}
            </div>
          </div>

          {/* Scrollable Sentences List */}
          <div className="sentences-list-container">
            <div className="sentences-list-header">
              <div className="selection-counter">
                <span className="counter-label">Selected:</span>
                <span className={`counter-value ${selectedIndices.length === 2 ? 'ready' : ''}`}>
                  {selectedIndices.length}/2
                </span>
              </div>
            </div>
            
            <div className="sentences-list">
              {allSteps.length === 0 ? (
                <div className="empty-steps">
                  <div className="empty-icon">📝</div>
                  <p>No sentences found</p>
                </div>
              ) : (
                allSteps.map((s, i) => {
                  const isSelected = selectedIndices.includes(i);
                  const isOriginal = !s.isCombined;

                  return (
                    <div
                      key={`step-${i}-${s.sentence_id || s.sentence_ids?.join("-")}`}
                      ref={el => sentenceRefs.current[i] = el}
                      className={`sentence-item ${isOriginal ? 'original' : 'combined'} ${isSelected ? 'selected' : ''}`}
                      onClick={() => toggleSelect(i)}
                    >
                      {/* Item Header */}
                      <div className="item-header">
                        <div className="item-meta">
                          <div className="item-number">#{i + 1}</div>
                          <div className={`item-type ${isOriginal ? 'type-original' : 'type-combined'}`}>
                            {isOriginal ? (
                              <>
                                <span className="type-icon original">○</span>
                                <span>Original</span>
                              </>
                            ) : (
                              <>
                                <span className="type-icon combined">🔄</span>
                                <span>Combined</span>
                              </>
                            )}
                          </div>
                        </div>
                        <div className="item-actions">
                          <button
                            type="button"
                            className="add-final-btn"
                            onClick={(e) => {
                              e.stopPropagation();
                              handleAddToFinal(s);
                            }}
                            title="Add to final list"
                          >
                            <span className="btn-icon">+</span> Add to Final
                          </button>
                        </div>
                      </div>
                      
                      {/* Sentence Text */}
                      <div className="item-text">
                        <p>{s.text}</p>
                      </div>
                      
                      {/* Item Footer */}
                      <div className="item-footer">
                        <div className="item-id">
                          <span className="id-icon">🆔</span>
                          {s.sentence_id || s.sentence_ids?.slice(0, 2).join(", ")}
                        </div>
                        
                        {/* Selection Status */}
                        {isSelected && (
                          <div className="selection-status">
                            <span className="status-icon">✓</span>
                            <span className="status-text">Selected</span>
                          </div>
                        )}
                        
                        {/* Jump Button */}
                        {/* <button
                          type="button"
                          className="jump-to-sentence-btn"
                          onClick={(e) => {
                            e.stopPropagation();
                            jumpToSentence(i);
                          }}
                          title="Jump to this sentence"
                        >
                          🔍
                        </button> */}
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>

        {/* Right Panel - Combination Tools & Results */}
        <div className="content-panel right-panel">
          <div className="panel-header">
            <div className="panel-title-section">
              <h2 className="panel-title">
                <span className="panel-icon">🛠️</span>
                Combine Sentences
              </h2>
              <div className="combination-status">
                {selectedIndices.length === 2 ? 'Ready to combine!' : 'Select 2 sentences'}
              </div>
            </div>
            <div className="panel-badge">
              <span className="badge-count amber">{combinedSentences.length}</span> combined
            </div>
          </div>

          {/* Selected Sentences Preview Box */}
          <div className="selected-sentences-box">
            <div className="selected-box-header">
              <h3>Selected for Combining</h3>
              <span className="selected-count">
                {selectedIndices.length}/2
              </span>
            </div>
            
            {selectedIndices.length === 0 ? (
              <div className="empty-selected">
                <div className="empty-selected-icon">👆</div>
                <p>No sentences selected</p>
                <small>Click on sentences from the left panel</small>
              </div>
            ) : (
              <div className="selected-items-list">
                {selectedSentences.map((sentence, idx) => (
                  <div key={`selected-${selectedIndices[idx]}`} className="selected-item-card">
                    <div className="selected-item-header">
                      <div className="selected-item-order">
                        <span className="selected-order-badge">{idx + 1}</span>
                        <span className="selected-item-index">#{selectedIndices[idx] + 1}</span>
                      </div>
                      <button
                        className="remove-selected-btn"
                        onClick={() => removeSelected(idx)}
                        title="Remove from selection"
                      >
                        ✕
                      </button>
                    </div>
                    <div className="selected-item-text">
                      {sentence.text.length > 100 
                        ? `${sentence.text.substring(0, 100)}...` 
                        : sentence.text}
                    </div>
                    <div className="selected-item-footer">
                      <button
                        className="jump-to-selected-btn"
                        onClick={() => jumpToSentence(selectedIndices[idx])}
                        title="Jump to this sentence in list"
                      >
                        Jump to Sentence →
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Combination Controls */}
          <div className="combination-controls">
            <div className="controls-header">
              <h3>Combine Selected Sentences</h3>
              {selectedIndices.length === 2 && (
                <div className="selected-indicator">
                  <span className="indicator-text">
                    Sentences #{selectedIndices.map(i => i + 1).join(' and #')} selected
                  </span>
                </div>
              )}
            </div>
            
            <div className="controls-body">
              <div className="relation-selector-section">
                <label className="selector-label">
                  <span className="label-icon">🔗</span>
                  Choose a relation:
                </label>
                <div className="selector-wrapper">
                  <select
                    value={relation}
                    onChange={(e) => setRelation(e.target.value)}
                    className="relation-selector-dropdown"
                  >
                    {RELATIONS.map((r) => (
                      <option key={r} value={r}>
                        {r}
                      </option>
                    ))}
                  </select>
                  <div className="selector-arrow">▼</div>
                </div>
              </div>
              
              <div className="combine-action-section">
                <button
                  type="button"
                  onClick={handleCombine}
                  className="combine-action-btn"
                  disabled={selectedIndices.length !== 2}
                >
                  <span className="action-icon">🔗</span>
                  <span className="action-text">
                    {selectedIndices.length === 2 ? 'Combine Sentences' : 'Select 2 Sentences First'}
                  </span>
                </button>
                {selectedIndices.length === 2 && (
                  <div className="combine-help">
                    <span className="help-icon">💡</span>
                    Creates a new combined sentence using the selected relation
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Combined Sentences List */}
          <div className="combined-sentences-list">
            <div className="list-header">
              <h3>Combined Sentences ({combinedSentences.length})</h3>
              {combinedSentences.length > 0 && (
                <button
                  type="button"
                  className="save-all-btn"
                  onClick={handleSaveAll}
                >
                  💾 Save All
                </button>
              )}
            </div>

            {combinedSentences.length === 0 ? (
              <div className="empty-combined">
                <div className="empty-illustration">
                  <div className="illustration-icon">🔗</div>
                  <div className="illustration-text">No combined sentences yet</div>
                </div>
                <p className="empty-guide">
                  Select two sentences from the left panel and click "Combine" above
                </p>
              </div>
            ) : (
              <div className="combined-items-scroll">
                {combinedSentences.map((s, i) => (
                  <div key={`combined-${i}`} className="combined-sentence-item">
                    <div className="combined-item-header">
                      <div className="item-number">#{i + 1}</div>
                      <div className="item-relation">
                        <span className="relation-icon-small">🔗</span>
                        {s.relation}
                      </div>
                      {i === combinedSentences.length - 1 && (
                        <span className="new-badge">New</span>
                      )}
                    </div>
                    <div className="combined-item-text">
                      {s.text}
                    </div>
                    <div className="combined-item-footer">
                      <div className="item-source">
                        <span className="source-icon">📌</span>
                        Created from {s.sentence_ids.length} sentences
                      </div>
                      <div className="item-actions">
                        <button
                          type="button"
                          className="remove-combined-btn"
                          onClick={() => handleRemoveCombined(i)}
                          title="Remove this combined sentence"
                        >
                          <span className="remove-icon">🗑️</span>
                          Remove
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Final Section */}
      <section className="final-section" ref={finalSectionRef}>
        <div className="section-header">
          <div>
            <h2 className="section-title">Final Recipe Text</h2>
            <p className="section-subtitle">
              Add steps from the left, arrange them, and generate a smooth running text.
            </p>
          </div>
          <div className="section-actions">
            <button
              className="generate-btn"
              onClick={handleGenerateRunningText}
              disabled={finalStructure.length === 0 || generating}
            >
              {generating ? (
                <>
                  <span className="spinner-small"></span>
                  Generating...
                </>
              ) : (
                <>
                  🧠 Generate Running Text
                </>
              )}
            </button>
            <button
              className="evaluate-btn"
              onClick={handleSubmitFinalEvaluation}
              disabled={!generatedText.trim() || evaluating}
            >
              {evaluating ? (
                <>
                  <span className="spinner-small"></span>
                  Evaluating...
                </>
              ) : (
                <>
                  📊 Evaluate Final Text
                </>
              )}
            </button>
            <button type="button" className="secondary-btn" onClick={handleCopyFinal}>
              📋 Copy Final Text
            </button>
            <button type="button" className="secondary-btn" onClick={handleSaveAll}>
              💾 Save Combined
            </button>
          </div>
        </div>

        <div className="final-content">
          {/* FINAL STEPS LIST */}
          <div className="final-steps-panel">
            <div className="list-header" style={{ padding: '20px 20px 0 20px' }}>
              <h3>Included Steps</h3>
              <button
                type="button"
                className="secondary-btn"
                onClick={handleKeepInOrder}
                disabled={finalSteps.length === 0}
                style={{
                  backgroundColor: "#10b981",
                  color: "white",
                  border: "none",
                  fontWeight: "600",
                }}
              >
                📋 Keep in Order
              </button>
            </div>
            
            <div className="steps-list-final">
              {finalSteps.length === 0 ? (
                <div className="empty-state">
                  <div className="empty-icon">📥</div>
                  <p>No steps added yet. Use "➕ Add to Final" on any step.</p>
                </div>
              ) : (
                finalSteps.map((step, index) => {
                  const structureItem = finalStructure[index];
                  return (
                    <div key={`final-${index}`} className="final-step-item">
                      <div className="step-content">
                        <div className="step-order">
                          <input
                            type="number"
                            className="order-input"
                            value={userOrders[index] || ""}
                            placeholder="#"
                            min="1"
                            max={finalSteps.length}
                            onChange={(e) => handleUserOrderChange(index, e.target.value)}
                            onClick={(e) => {
                              e.stopPropagation();
                              e.target.select();
                            }}
                            title="Enter order number (1, 2, 3...)"
                            style={{
                              width: "40px",
                              padding: "4px",
                              textAlign: "center",
                              border: "1px solid #d1d5db",
                              borderRadius: "4px",
                              fontSize: "12px",
                              marginRight: "8px"
                            }}
                          />
                          <div className="order-number">{index + 1}</div>
                        </div>
                        <div className="step-text-final">
                          <p>{step}</p>
                          {structureItem.type === "combined" && structureItem.relation && (
                            <div className="step-relation-tag">
                              <small>Relation: <strong>{structureItem.relation}</strong></small>
                            </div>
                          )}
                        </div>
                      </div>
                      <div className="step-actions">
                        <button
                          type="button"
                          className="action-btn"
                          onClick={() => moveFinalStep(index, -1)}
                          disabled={index === 0}
                          title="Move up"
                          style={{
                            padding: "6px 10px",
                            background: "#e5e7eb",
                            color: "#4b5563",
                            border: "none",
                            borderRadius: "4px",
                            cursor: "pointer",
                            fontSize: "12px"
                          }}
                        >
                          ⬆
                        </button>
                        <button
                          type="button"
                          className="action-btn"
                          onClick={() => moveFinalStep(index, 1)}
                          disabled={index === finalSteps.length - 1}
                          title="Move down"
                          style={{
                            padding: "6px 10px",
                            background: "#e5e7eb",
                            color: "#4b5563",
                            border: "none",
                            borderRadius: "4px",
                            cursor: "pointer",
                            fontSize: "12px"
                          }}
                        >
                          ⬇
                        </button>
                        <button
                          type="button"
                          className="action-btn delete"
                          onClick={() => handleRemoveFromFinal(index)}
                          title="Delete"
                          style={{
                            padding: "6px 10px",
                            background: "#fee2e2",
                            color: "#dc2626",
                            border: "1px solid #fecaca",
                            borderRadius: "4px",
                            cursor: "pointer",
                            fontSize: "12px"
                          }}
                        >
                          🗑
                        </button>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>

          {/* PREVIEW PANEL */}
          <div className="preview-panel">
            <div className="preview-content">
              <div className="text-header">
                <h3 style={{ marginBottom: '8px' }}>Running Text Preview</h3>
                <div className="text-header-badges">
                  <span className={`text-badge ${generatedText ? 'success' : 'info'}`}>
                    {generatedText ? 'Generated Text' : 'Ready for Generation'}
                  </span>
                  {evaluationResult && (
                    <span className={`score-badge ${evaluationResult.is_correct ? 'correct' : 'incorrect'}`}>
                      {evaluationResult.similarity_score}% match
                    </span>
                  )}
                </div>
              </div>

              {generating ? (
                <div className="generating-state">
                  <div className="loading-spinner" style={{ width: '32px', height: '32px' }}></div>
                  <p>Generating running text...</p>
                </div>
              ) : generatedText ? (
                <div className="generated-text">
                  <div className="text-content">
                    {generatedText}
                  </div>
                  {evaluationResult ? (
                    <div className={`correction-hint ${evaluationResult.is_correct ? 'success' : 'warning'}`}>
                      {evaluationResult.is_correct ? (
                        <small>✅ Perfect match! Click "Evaluate Final Text" to see detailed results.</small>
                      ) : (
                        <small>📝 Evaluation complete. Click "Evaluate Final Text" to see suggestions.</small>
                      )}
                    </div>
                  ) : (
                    <div className="correction-hint">
                      <small>📊 Click "Evaluate Final Text" to check against correct answer</small>
                    </div>
                  )}
                </div>
              ) : (
                <div className="empty-preview">
                  <div className="empty-icon">📄</div>
                  <p>Click "Generate Running Text" to create your final recipe text.</p>
                  <p className="hint-text">
                    <small>Steps added: {finalSteps.length}. Ready to generate.</small>
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}

SelectRelations.propTypes = {
  task: PropTypes.object,
  level: PropTypes.string,
  taskId: PropTypes.oneOfType([PropTypes.string, PropTypes.number]),
  onBack: PropTypes.func,
};