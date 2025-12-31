# levels_routes.py - MODIFIED VERSION

from flask import Blueprint, jsonify, request, current_app
from datetime import datetime
from bson import ObjectId
import os
from dotenv import load_dotenv
import nltk
import spacy
import numpy as np
from typing import Dict, List, Any, Optional

# Load environment variables
load_dotenv()

levels_routes = Blueprint("levels_routes", __name__)

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt', quiet=True)

# Initialize spaCy model (lazy loaded)
nlp_spacy = None

# ============================================
# HYBRID STORY EVALUATOR CLASS - FIXED VERSION
# ============================================

class HybridStoryEvaluator:
    """
    Hybrid, explainable, reference-free story evaluation system
    Implements the 5-step workflow from the proposed method
    """
    
    def __init__(self):
        """Initialize the hybrid evaluation components"""
        self.discourse_markers = {
            'causal': ['because', 'since', 'therefore', 'thus', 'hence', 'consequently'],
            'temporal': ['then', 'next', 'after', 'before', 'while', 'when', 'finally', 'later'],
            'contrast': ['but', 'however', 'although', 'though', 'nevertheless', 'yet', 'whereas'],
            'addition': ['and', 'also', 'furthermore', 'moreover', 'additionally', 'besides'],
            'exemplification': ['for example', 'for instance', 'such as', 'specifically'],
            'conclusion': ['in conclusion', 'finally', 'overall', 'to sum up', 'in summary']
        }
        
        self.academic_words = set([
            'analyze', 'approach', 'area', 'assess', 'assume', 'authority',
            'available', 'benefit', 'concept', 'consistent', 'constitutional',
            'context', 'contract', 'create', 'data', 'define', 'derive',
            'distribute', 'economy', 'environment', 'establish', 'estimate',
            'evident', 'export', 'factor', 'finance', 'formula', 'function',
            'identify', 'income', 'indicate', 'individual', 'interpret',
            'involve', 'issue', 'labor', 'legal', 'legislate', 'major',
            'method', 'occur', 'percent', 'period', 'policy', 'principle',
            'proceed', 'process', 'require', 'research', 'respond', 'role',
            'section', 'sector', 'significant', 'similar', 'source', 'specific',
            'structure', 'theory', 'vary', 'achieve', 'acquire', 'administer',
            'affect', 'appropriate', 'aspect', 'assist', 'category', 'chapter',
            'commission', 'community', 'complex', 'compute', 'conclude', 'conduct',
            'consequence', 'construct', 'consult', 'consume', 'credit', 'culture',
            'design', 'distinct', 'element', 'equate', 'evaluate', 'feature',
            'final', 'focus', 'impact', 'injure', 'institute', 'invest',
            'item', 'journal', 'maintain', 'normal', 'obtain', 'participate',
            'perceive', 'positive', 'potential', 'previous', 'primary', 'purchase',
            'range', 'region', 'regulate', 'relevant', 'resident', 'resource',
            'restrict', 'secure', 'seek', 'select', 'site', 'strategy',
            'survey', 'text', 'traditional', 'transfer'
        ])
        
        print("✅ HybridStoryEvaluator initialized with multi-model approach")
    
    # Helper function to convert numpy types to Python types
    def _to_python_type(self, value):
        """Convert numpy types to Python native types"""
        if hasattr(value, 'item'):  # For numpy scalars
            return value.item()
        elif isinstance(value, (np.float32, np.float64, np.float_)):
            return float(value)
        elif isinstance(value, (np.int32, np.int64, np.int_)):
            return int(value)
        elif isinstance(value, np.bool_):
            return bool(value)
        elif isinstance(value, np.ndarray):
            return value.tolist()
        else:
            return value
    
    # Step 1: Writing Quality Scoring (RaDME-inspired)
    def analyze_writing_quality(self, text: str) -> Dict[str, Any]:
        """Step 1: Analyze writing quality (Grammar, Vocabulary, Organization)"""
        sentences = nltk.sent_tokenize(text)
        if not sentences:
            return self._fallback_scores("No sentences detected")
        
        # Grammar score (simplified)
        grammar_errors = 0
        total_words = len(text.split())
        
        # Check for basic grammar issues
        for sentence in sentences:
            words = sentence.split()
            if len(words) < 2:
                grammar_errors += 1
            # Check capitalization
            if sentence and not sentence[0].isupper():
                grammar_errors += 0.5
            # Check ending punctuation
            if sentence and sentence[-1] not in '.!?':
                grammar_errors += 0.5
        
        grammar_score = max(0, 10 - (grammar_errors / max(len(sentences), 1)) * 2)
        
        # Vocabulary score
        words = [w.lower() for w in text.split() if w.isalpha()]
        unique_words = set(words)
        
        if not words:
            vocabulary_score = 0
        else:
            type_token_ratio = len(unique_words) / len(words)
            sophisticated_words = [w for w in unique_words if w in self.academic_words]
            sophistication_ratio = len(sophisticated_words) / max(len(unique_words), 1)
            
            vocabulary_score = min(10, (type_token_ratio * 5) + (sophistication_ratio * 5))
        
        # Organization score
        paragraphs = text.split('\n\n')
        org_score = min(10, len(paragraphs) * 2) if len(paragraphs) > 1 else 5
        
        rationales = {
            'grammar': f"Found {grammar_errors} potential grammar issues in {len(sentences)} sentences.",
            'vocabulary': f"Vocabulary diversity: {len(unique_words)} unique words out of {len(words)} total ({type_token_ratio:.1%} type-token ratio).",
            'organization': f"Document has {len(paragraphs)} paragraph(s). Good paragraphing improves readability."
        }
        
        overall_writing = (grammar_score + vocabulary_score + org_score) / 3
        
        # Convert to Python types
        return {
            'scores': {
                'grammar': round(float(grammar_score), 2),
                'vocabulary': round(float(vocabulary_score), 2),
                'organization': round(float(org_score), 2)
            },
            'rationales': rationales,
            'overall_writing': round(float(overall_writing), 2)
        }
    
    # Step 2: Coherence Analysis (RoBERTa-inspired)
    def analyze_coherence(self, text: str) -> Dict[str, Any]:
        """Step 2: Analyze coherence between sentences"""
        sentences = nltk.sent_tokenize(text)
        
        if len(sentences) < 2:
            return {
                'coherence_score': 5.0,
                'rationale': "Only one sentence found. Coherence analysis requires multiple sentences.",
                'sentence_count': len(sentences)
            }
        
        # Simple word overlap coherence measure
        similarities = []
        for i in range(len(sentences) - 1):
            words1 = set(sentences[i].lower().split())
            words2 = set(sentences[i+1].lower().split())
            
            if words1 and words2:
                intersection = len(words1.intersection(words2))
                union = len(words1.union(words2))
                
                if union > 0:
                    similarity = intersection / union
                    similarities.append(similarity)
        
        if similarities:
            avg_similarity = float(sum(similarities) / len(similarities))
            # Convert to 0-10 scale with reasonable baseline
            coherence_score = min(10, 5 + (avg_similarity * 5))
        else:
            coherence_score = 5.0
            avg_similarity = 0
        
        rationale = f"Average sentence similarity: {avg_similarity:.3f} ({len(sentences)} sentences analyzed)."
        
        return {
            'coherence_score': round(float(coherence_score), 2),
            'rationale': rationale,
            'sentence_count': len(sentences),
            'avg_similarity': round(float(avg_similarity), 3)
        }
    
    # Step 3: Discourse Analysis (spaCy-inspired rules)
    def analyze_discourse(self, text: str) -> Dict[str, Any]:
        """Step 3: Analyze discourse structure and logical flow"""
        text_lower = text.lower()
        
        # Count discourse markers
        marker_counts = {category: 0 for category in self.discourse_markers}
        for category, markers in self.discourse_markers.items():
            for marker in markers:
                marker_counts[category] += text_lower.count(marker)
        
        total_markers = sum(marker_counts.values())
        sentences = nltk.sent_tokenize(text)
        
        # Calculate discourse score
        if not sentences:
            discourse_score = 0
            marker_density = 0
        else:
            marker_density = total_markers / len(sentences)
            
            if marker_density < 0.3:
                discourse_score = marker_density * 20  # Scale up low densities
            elif marker_density > 1.5:
                discourse_score = 10 - (marker_density - 1.5) * 5  # Penalize overuse
            else:
                discourse_score = 8  # Good baseline
        
        # Bonus for using varied discourse markers
        marker_variety = len([c for c, count in marker_counts.items() if count > 0])
        variety_bonus = min(2, marker_variety * 0.5)
        discourse_score = min(10, discourse_score + variety_bonus)
        
        # Generate rationale
        used_categories = [cat for cat, count in marker_counts.items() if count > 0]
        if used_categories:
            rationale = f"Used {total_markers} discourse markers from {len(used_categories)} categories: {', '.join(used_categories)}."
        else:
            rationale = "No discourse markers detected. Consider adding words like 'because', 'then', 'however' to improve flow."
        
        return {
            'discourse_score': round(float(discourse_score), 2),
            'marker_counts': marker_counts,
            'rationale': rationale,
            'marker_density': round(float(marker_density), 2),
            'marker_variety': marker_variety
        }
    
    # Step 4: Lexical Analysis (TAALES-inspired)
    def analyze_lexical_syntactic(self, text: str) -> Dict[str, Any]:
        """Step 4: Analyze lexical and syntactic complexity"""
        sentences = nltk.sent_tokenize(text)
        
        if not sentences:
            return self._fallback_scores("No text to analyze")
        
        # Syntactic complexity
        sentence_lengths = [len(sent.split()) for sent in sentences]
        if sentence_lengths:
            avg_sentence_length = sum(sentence_lengths) / len(sentence_lengths)
        else:
            avg_sentence_length = 0
        
        # Count complex structures
        subordinating_conjunctions = ['because', 'although', 'since', 'while', 'if', 'when', 'unless', 'until']
        subordinate_count = sum(1 for word in text.lower().split() 
                              if word in subordinating_conjunctions)
        
        # Lexical analysis
        words = [w.lower() for w in text.split() if w.isalpha()]
        unique_words = set(words)
        
        if not words:
            return self._fallback_scores("No words to analyze")
        
        type_token_ratio = len(unique_words) / len(words)
        
        # Academic word usage
        academic_words_used = [w for w in unique_words if w in self.academic_words]
        academic_ratio = len(academic_words_used) / max(len(unique_words), 1)
        
        # Calculate scores
        syntactic_score = min(10, (avg_sentence_length / 15) * 5 + 
                             (subordinate_count / max(len(sentences), 1)) * 5)
        
        lexical_score = min(10, (type_token_ratio * 6) + (academic_ratio * 4))
        
        rationale = f"Average sentence length: {avg_sentence_length:.1f} words. " \
                   f"Vocabulary diversity: {type_token_ratio:.1%}. " \
                   f"Used {len(academic_words_used)} academic words."
        
        return {
            'syntactic_score': round(float(syntactic_score), 2),
            'lexical_score': round(float(lexical_score), 2),
            'metrics': {
                'avg_sentence_length': round(float(avg_sentence_length), 1),
                'type_token_ratio': round(float(type_token_ratio), 3),
                'academic_words': len(academic_words_used),
                'subordinate_clauses': subordinate_count
            },
            'rationale': rationale
        }
    
    # Step 5: Score Fusion
    def evaluate_story(self, text: str) -> Dict[str, Any]:
        """Step 5: Combine all scores for final evaluation"""
        if not text or len(text.strip()) < 10:
            return {
                'overall_score': 0,
                'is_correct': False,
                'error': 'Text too short for meaningful evaluation (minimum 10 characters)'
            }
        
        print(f"🔍 Hybrid evaluation started for text: {text[:50]}...")
        
        try:
            # Run all analyses
            writing = self.analyze_writing_quality(text)
            coherence = self.analyze_coherence(text)
            discourse = self.analyze_discourse(text)
            lexical = self.analyze_lexical_syntactic(text)
            
            # Calculate weighted overall score
            weights = {
                'writing': 0.25,
                'coherence': 0.30,
                'discourse': 0.20,
                'lexical': 0.15,
                'syntactic': 0.10
            }
            
            overall_score = (
                writing['overall_writing'] * weights['writing'] +
                coherence['coherence_score'] * weights['coherence'] +
                discourse['discourse_score'] * weights['discourse'] +
                lexical['lexical_score'] * weights['lexical'] +
                lexical['syntactic_score'] * weights['syntactic']
            )
            
            # Determine if it's "correct" based on score threshold
            is_correct = overall_score >= 6.5  # Adjustable threshold
            
            # Generate comprehensive feedback
            feedback = self._generate_feedback(writing, coherence, discourse, lexical)
            
            # Ensure all values are Python native types
            result = {
                'overall_score': round(float(overall_score), 2),
                'is_correct': bool(is_correct),
                'component_scores': {
                    'writing_quality': round(float(writing['overall_writing']), 2),
                    'coherence': round(float(coherence['coherence_score']), 2),
                    'discourse': round(float(discourse['discourse_score']), 2),
                    'lexical': round(float(lexical['lexical_score']), 2),
                    'syntactic': round(float(lexical['syntactic_score']), 2)
                },
                'detailed_analysis': {
                    'writing': writing,
                    'coherence': coherence,
                    'discourse': discourse,
                    'lexical': lexical
                },
                'feedback': feedback,
                'explanation': self._generate_explanation(overall_score, is_correct)
            }
            
            return result
            
        except Exception as e:
            print(f"❌ Error in hybrid evaluation: {e}")
            import traceback
            traceback.print_exc()
            return {
                'overall_score': 0,
                'is_correct': False,
                'error': f'Evaluation error: {str(e)}'
            }
    
    def _generate_feedback(self, writing, coherence, discourse, lexical):
        """Generate targeted feedback based on component scores"""
        feedback = []
        
        # Writing quality feedback
        if writing['overall_writing'] < 5:
            feedback.append("📝 Improve grammar and sentence structure.")
        elif writing['overall_writing'] > 8:
            feedback.append("📝 Excellent writing quality!")
        
        # Coherence feedback
        if coherence['coherence_score'] < 4:
            feedback.append("🔄 Connect your sentences better for smoother flow.")
        elif coherence['coherence_score'] > 8:
            feedback.append("🔄 Great logical flow between sentences!")
        
        # Discourse feedback
        if discourse['discourse_score'] < 4:
            feedback.append("🔗 Use discourse markers (e.g., 'because', 'however', 'then') to show relationships.")
        
        # Lexical feedback
        if lexical['lexical_score'] < 4:
            feedback.append("📚 Try using more varied vocabulary.")
        elif lexical['lexical_score'] > 8:
            feedback.append("📚 Impressive vocabulary range!")
        
        # Syntactic feedback
        if lexical['syntactic_score'] < 4:
            feedback.append("⚙️ Vary your sentence structures for better readability.")
        
        if not feedback:
            feedback.append("Good overall structure. Keep practicing!")
        
        return feedback
    
    def _generate_explanation(self, overall_score: float, is_correct: bool) -> str:
        """Generate an explanation of the score"""
        if overall_score >= 8:
            return "Excellent story with strong coherence, varied vocabulary, and good structure."
        elif overall_score >= 6.5:
            return "Good story with clear structure and reasonable flow."
        elif overall_score >= 5:
            return "Average story with some areas for improvement."
        elif overall_score >= 3:
            return "Needs improvement in coherence, vocabulary, or structure."
        else:
            return "Very basic story. Focus on forming complete sentences and logical flow."
    
    def _fallback_scores(self, reason: str):
        """Return fallback scores when analysis fails"""
        return {
            'scores': {'grammar': 0, 'vocabulary': 0, 'organization': 0},
            'rationales': {'error': reason},
            'overall_writing': 0
        }

# Global evaluator instance
story_evaluator = HybridStoryEvaluator()

# --------------------------------------------
# HELPER FUNCTIONS (KEEPING EXISTING ONES)
# --------------------------------------------

def get_db_collections():
    """Get database collections from Flask app context"""
    db = current_app.db
    sentences_collection = db["educational_platform_db.sentences"]
    paragraphs_collection = db["educational_platform_db.paragraphs"]
    return sentences_collection, paragraphs_collection

def get_mongo_task_id(level_name, task_id):
    """Convert level and task_id to MongoDB task_id format"""
    return f"{level_name.lower()}_{task_id}"

# REMOVED: calculate_similarity function (replaced by hybrid evaluation)

# ========== CHANGE 1: Update this function ==========
def generate_feedback(evaluation_result: Dict, correct_paragraph: Optional[str] = None) -> Dict:
    """Generate feedback using hybrid evaluation results"""
    if 'error' in evaluation_result:
        return {
            "message": f"Evaluation error: {evaluation_result['error']}",
            "suggestions": ["Please check your input and try again."],
            "score": 0
        }
    
    overall_score = evaluation_result['overall_score']
    
    # Convert 0-10 score to 0-100 for frontend (similarity score)
    similarity_score = overall_score * 10  # This is what frontend expects
    
    if overall_score >= 7.5:
        message = "Excellent! Your story is well-written and coherent."
    elif overall_score >= 6.5:
        message = "Good job! Your story has a clear structure."
    elif overall_score >= 5:
        message = "Fair attempt. Your story can be improved."
    else:
        message = "Needs improvement. Focus on the suggestions below."
    
    # Convert component feedback to suggestions
    suggestions = evaluation_result.get('feedback', [])
    
    # Add additional suggestions if we have a correct paragraph to compare with
    if correct_paragraph:
        suggestions.append(f"Reference length: {len(correct_paragraph.split())} words")
        suggestions.append(f"Your length: {len(evaluation_result.get('user_text', '').split())} words")
    
    return {
        "message": message,
        "suggestions": suggestions,
        "score": round(similarity_score, 1),  # This is what frontend shows as "Similarity Score"
        "is_correct": evaluation_result['is_correct'],
        "detailed_scores": evaluation_result['component_scores']
    }

# --------------------------------------------
# LEVELS DATA (KEEPING EXISTING)
# --------------------------------------------

LEVELS = {
    "easy": {
        "name": "Easy",
        "description": "Start with basic concepts",
        "color": "#4CAF50",
        "tasks": [
            {"id": 1, "title": "Introduction to Variables", "description": "Learn about variable declaration"},
            {"id": 2, "title": "Basic Data Types", "description": "Understand int, string, boolean types"},
            {"id": 3, "title": "Simple Arithmetic", "description": "Practice basic math operations"},
            {"id": 4, "title": "String Concatenation", "description": "Learn to combine strings"},
            {"id": 5, "title": "Conditional Basics", "description": "Introduction to if statements"},
            {"id": 6, "title": "Simple Loops", "description": "Learn for and while loops"},
            {"id": 7, "title": "Function Basics", "description": "Create your first function"},
            {"id": 8, "title": "Arrays and Lists", "description": "Work with collections of data"},
            {"id": 9, "title": "Input and Output", "description": "Read user input and display results"},
            {"id": 10, "title": "Basic Debugging", "description": "Learn to find and fix errors"},
        ],
    },
    "medium": {
        "name": "Medium",
        "description": "Intermediate level challenges",
        "color": "#FFC107",
        "tasks": [
            {"id": 1, "title": "Object-Oriented Programming", "description": "Learn classes and objects"},
            {"id": 2, "title": "Error Handling", "description": "Try-catch and exception handling"},
            {"id": 3, "title": "File Operations", "description": "Read and write files"},
            {"id": 4, "title": "Working with APIs", "description": "Make HTTP requests and handle responses"},
            {"id": 5, "title": "Data Structures", "description": "Dictionaries, sets, and tuples"},
            {"id": 6, "title": "List Comprehension", "description": "Advanced list operations"},
            {"id": 7, "title": "Recursion", "description": "Functions that call themselves"},
            {"id": 8, "title": "Regular Expressions", "description": "Pattern matching and text processing"},
            {"id": 9, "title": "Database Basics", "description": "SQL and database connections"},
            {"id": 10, "title": "JSON Handling", "description": "Parse and generate JSON data"},
        ],
    },
    "hard": {
        "name": "Hard",
        "description": "Advanced programming concepts",
        "color": "#FF5722",
        "tasks": [
            {"id": 1, "title": "Design Patterns", "description": "Singleton, Factory, Observer patterns"},
            {"id": 2, "title": "Multithreading", "description": "Concurrent programming and threading"},
            {"id": 3, "title": "Memory Management", "description": "Garbage collection and optimization"},
            {"id": 4, "title": "Algorithms", "description": "Sorting, searching, and optimization"},
            {"id": 5, "title": "Data Structure Implementation", "description": "Create your own data structures"},
            {"id": 6, "title": "Testing and TDD", "description": "Unit testing and test-driven development"},
            {"id": 7, "title": "Performance Optimization", "description": "Code optimization and profiling"},
            {"id": 8, "title": "Security Best Practices", "description": "Secure coding principles"},
            {"id": 9, "title": "Asynchronous Programming", "description": "Async/await and promises"},
            {"id": 10, "title": "System Design", "description": "Scalable architecture design"},
        ],
    },
    "pro": {
        "name": "Pro",
        "description": "Expert level mastery",
        "color": "#9C27B0",
        "tasks": [
            {"id": 1, "title": "Microservices Architecture", "description": "Build distributed systems"},
            {"id": 2, "title": "Cloud Deployment", "description": "AWS, Azure, or GCP deployment"},
            {"id": 3, "title": "Machine Learning Integration", "description": "ML models in production"},
            {"id": 4, "title": "Advanced Database Design", "description": "Optimization and sharding"},
            {"id": 5, "title": "Blockchain Development", "description": "Smart contracts and Web3"},
            {"id": 6, "title": "Advanced Cryptography", "description": "Encryption and security protocols"},
            {"id": 7, "title": "Performance Engineering", "description": "High-performance systems"},
            {"id": 8, "title": "DevOps and CI/CD", "description": "Continuous integration and deployment"},
            {"id": 9, "title": "Open Source Contribution", "description": "Contribute to major projects"},
            {"id": 10, "title": "Technical Leadership", "description": "Mentor and lead engineering teams"},
        ],
    },
}

# ============================================
# ROUTES - ALL ROUTINGS KEPT AS IS
# ============================================

@levels_routes.route("/api/levels", methods=["GET"])
def get_levels():
    """Get all levels with summary information"""
    try:
        levels_summary = {}
        for level_key, level_data in LEVELS.items():
            levels_summary[level_key] = {
                "name": level_data["name"],
                "description": level_data["description"],
                "color": level_data["color"],
                "taskCount": len(level_data["tasks"]),
            }
        return jsonify(levels_summary), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@levels_routes.route("/api/levels/<level_name>", methods=["GET"])
def get_level_tasks(level_name):
    """Get all tasks for a specific level"""
    try:
        level_name_lower = level_name.lower()

        if level_name_lower not in LEVELS:
            return jsonify({"error": "Level not found"}), 404

        level_data = LEVELS[level_name_lower]
        return jsonify(
            {
                "level": level_name_lower,
                "name": level_data["name"],
                "description": level_data["description"],
                "color": level_data["color"],
                "tasks": level_data["tasks"],
            }
        ), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@levels_routes.route("/api/levels/<level_name>/tasks/<int:task_id>", methods=["GET"])
def get_task(level_name, task_id):
    """Get a specific task from a level"""
    try:
        level_name_lower = level_name.lower()

        if level_name_lower not in LEVELS:
            return jsonify({"error": "Level not found"}), 404

        tasks = LEVELS[level_name_lower]["tasks"]
        task = next((t for t in tasks if t["id"] == task_id), None)

        if not task:
            return jsonify({"error": "Task not found"}), 404

        return jsonify({"level": level_name_lower, "task": task}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@levels_routes.route("/api/select-relations/<level_name>/<int:task_id>", methods=["GET"])
def get_task_relations(level_name, task_id):
    """Get the select relations data for a specific task FROM MONGODB"""
    try:
        level_name_lower = level_name.lower()

        if level_name_lower not in LEVELS:
            return jsonify({"error": "Level not found"}), 404

        tasks = LEVELS[level_name_lower]["tasks"]
        task = next((t for t in tasks if t["id"] == task_id), None)

        if not task:
            return jsonify({"error": "Task not found"}), 404

        # Get MongoDB collections
        sentences_collection, _ = get_db_collections()
        
        # Get MongoDB task_id (e.g., "easy_1")
        mongo_task_id = get_mongo_task_id(level_name_lower, task_id)
        
        # Fetch sentences from MongoDB
        sentences_cursor = sentences_collection.find(
            {"task_id": mongo_task_id}
        ).sort("step_number", 1)
        
        sentences = []
        for doc in sentences_cursor:
            sentences.append({
                "text": doc["text"],
                "sentence_id": doc["sentence_id"],
                "letter": doc.get("letter", ""),
                "step_number": doc.get("step_number", 0),
                "level": doc.get("level", ""),
                "task_id": doc.get("task_id", "")
            })
        
        if not sentences:
            # Fallback to sample sentences if no data in MongoDB
            sample_sentences = [
                "The student studied hard for the exam.",
                "She completed all her assignments on time.",
                "He understood the complex concepts.",
                "They passed with flying colors.",
            ]
            sentences = [{"text": s, "sentence_id": f"sample_{i+1}"} for i, s in enumerate(sample_sentences)]

        return jsonify(
            {
                "level": level_name_lower,
                "taskId": task_id,
                "mongoTaskId": mongo_task_id,
                "taskTitle": task["title"],
                "sentences": sentences,
                "instructions": "Select and combine the sentences using appropriate relations.",
            }
        ), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ============================================
# UPDATED EVALUATION ENDPOINT WITH HYBRID MODEL
# ============================================

@levels_routes.route("/api/evaluate-combination", methods=["POST", "OPTIONS"])
def evaluate_combination():
    """Evaluate the combined sentence using HYBRID MODEL"""
    if request.method == "OPTIONS":
        return "", 200
    
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"status": "error", "message": "No data provided"}), 400
        
        task_id = data.get("task_id")
        level = data.get("level")
        combined_text = data.get("combined_text", "").strip()
        selected_sentences = data.get("selected_sentences", [])
        
        print(f"📥 Received evaluation request:")
        print(f"   Task ID: {task_id}")
        print(f"   Level: {level}")
        print(f"   Text: '{combined_text[:50]}...'" if len(combined_text) > 50 else f"   Text: '{combined_text}'")
        
        if not all([task_id, level, combined_text]):
            return jsonify({
                "status": "error",
                "message": "Missing required fields: task_id, level, combined_text"
            }), 400
        
        # PERFORM HYBRID EVALUATION
        print(f"   Starting hybrid evaluation...")
        evaluation_result = story_evaluator.evaluate_story(combined_text)
        print(f"   Evaluation complete. Score: {evaluation_result.get('overall_score', 'N/A')}")
        
        # Check for evaluation error
        if 'error' in evaluation_result:
            return jsonify({
                "status": "error",
                "message": f"Evaluation failed: {evaluation_result['error']}"
            }), 500
        
        # Add metadata to evaluation result
        evaluation_result['user_text'] = combined_text
        evaluation_result['task_id'] = task_id
        evaluation_result['level'] = level
        
        # Get correct paragraph from MongoDB for reference (optional)
        correct_paragraph = None
        try:
            _, paragraphs_collection = get_db_collections()
            paragraph_doc = paragraphs_collection.find_one({
                "task_id": task_id,
                "level": level
            })
            
            if paragraph_doc:
                correct_paragraph = paragraph_doc["paragraph_text"].strip()
                print(f"   Found reference paragraph: {len(correct_paragraph)} chars")
        except Exception as db_error:
            print(f"   Database warning: {db_error}")
        
        # Generate feedback using hybrid evaluation
        feedback = generate_feedback(evaluation_result, correct_paragraph)
        
        # ========== CHANGE 2: Update this response block ==========
        # Convert 0-10 score to 0-100 for frontend compatibility
        overall_score = evaluation_result['overall_score']
        similarity_score = overall_score * 10  # Convert to 0-100 scale
        
        response = {
            "status": "success",
            "is_correct": evaluation_result['is_correct'],
            "overall_score": overall_score,
            "similarity_score": round(similarity_score, 1),  # ADD THIS for frontend
            "component_scores": evaluation_result.get('component_scores', {}),
            "user_combined_text": combined_text,
            "feedback": feedback,
            "detailed_analysis": evaluation_result.get('detailed_analysis', {}),
            "explanation": evaluation_result.get('explanation', '')
        }
        
        # Add correct paragraph if available
        if correct_paragraph:
            response["correct_paragraph"] = correct_paragraph
            response["has_reference"] = True
        else:
            response["has_reference"] = False
        
        print(f"   ✅ Sending response with score: {response['overall_score']}")
        return jsonify(response), 200
        
    except Exception as e:
        print(f"❌ CRITICAL ERROR in evaluate-combination:")
        print(f"   Error: {str(e)}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")
        return jsonify({
            "status": "error", 
            "message": f"Internal server error: {str(e)}"
        }), 500

# ============================================
# OTHER ROUTES (KEEPING EXISTING LOGIC)
# ============================================

@levels_routes.route("/api/get-sentences-with-id/<recipe_id>", methods=["GET"])
def get_sentences_with_id(recipe_id):
    """Get sentences/instructions for a specific recipe FROM MONGODB"""
    try:
        # Get MongoDB collections
        sentences_collection, _ = get_db_collections()
        
        # Fetch sentences from MongoDB using recipe_id as task_id
        sentences_cursor = sentences_collection.find(
            {"task_id": recipe_id}
        ).sort("step_number", 1)
        
        sentences = []
        for doc in sentences_cursor:
            sentences.append({
                "text": doc["text"],
                "sentence_id": doc["sentence_id"],
                "letter": doc.get("letter", ""),
                "step_number": doc.get("step_number", 0),
                "level": doc.get("level", ""),
                "task_id": doc.get("task_id", "")
            })
        
        if not sentences:
            return jsonify({
                "status": "error",
                "message": f"No sentences found for recipe_id: {recipe_id}"
            }), 404
        
        return jsonify({
            "status": "success",
            "recipe_id": recipe_id,
            "sentences": sentences,
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@levels_routes.route("/api/add-discourse", methods=["POST", "OPTIONS"])
def add_discourse():
    """Add a discourse relation between two sentences"""
    if request.method == "OPTIONS":
        return "", 200

    try:
        data = request.get_json()

        if not data:
            return jsonify({"status": "error", "message": "No data provided"}), 400

        sentence1_id = data.get("sentence1_id")
        sentence2_id = data.get("sentence2_id")
        relation = data.get("relation")

        if not all([sentence1_id, sentence2_id, relation]):
            return jsonify(
                {
                    "status": "error",
                    "message": "Missing required fields: sentence1_id, sentence2_id, relation",
                }
            ), 400

        # Using global discourse_relations from original code
        discourse_entry = {
            "id": len(discourse_relations) + 1,
            "sentence1_id": sentence1_id,
            "sentence2_id": sentence2_id,
            "relation": relation,
            "timestamp": datetime.now().isoformat(),
        }

        discourse_relations.append(discourse_entry)

        return jsonify(
            {
                "status": "success",
                "message": "Discourse relation added successfully",
                "data": discourse_entry,
            }
        ), 200

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@levels_routes.route("/api/remove-discourse", methods=["POST", "OPTIONS"])
def remove_discourse():
    """Remove discourse relations for given sentence IDs"""
    if request.method == "OPTIONS":
        return "", 200

    try:
        data = request.get_json()

        if not data:
            return jsonify({"status": "error", "message": "No data provided"}), 400

        sentence_ids = data.get("sentence_ids", [])

        if not sentence_ids:
            return jsonify({"status": "error", "message": "No sentence_ids provided"}), 400

        global discourse_relations
        original_count = len(discourse_relations)

        discourse_relations = [
            rel
            for rel in discourse_relations
            if rel["sentence1_id"] not in sentence_ids
            and rel["sentence2_id"] not in sentence_ids
        ]

        removed_count = original_count - len(discourse_relations)

        return jsonify(
            {
                "status": "success",
                "message": f"Removed {removed_count} discourse relation(s)",
                "removed_count": removed_count,
            }
        ), 200

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@levels_routes.route("/api/get-discourse/<recipe_id>", methods=["GET"])
def get_discourse(recipe_id):
    """Get all discourse relations for a recipe"""
    try:
        return jsonify(
            {
                "status": "success",
                "recipe_id": recipe_id,
                "relations": discourse_relations,
            }
        ), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# ============================================
# UPDATED GENERATE RUNNING TEXT WITH HYBRID EVALUATION
# ============================================

@levels_routes.route("/api/generate-running-text", methods=["POST", "OPTIONS"])
def generate_running_text():
    """Generate running text from ordered sentences WITH HYBRID EVALUATION"""
    if request.method == "OPTIONS":
        return "", 200

    try:
        data = request.get_json()

        if not data:
            return jsonify({"status": "error", "message": "No data provided"}), 400

        recipe_id = data.get("recipe_id")
        sentence_order = data.get("sentence_order", [])
        ui_language = data.get("ui_language", "english")
        evaluate = data.get("evaluate", False)  # New parameter for evaluation

        if not recipe_id or not sentence_order:
            return jsonify(
                {
                    "status": "error",
                    "message": "Missing required fields: recipe_id, sentence_order",
                }
            ), 400

        # Get MongoDB collections
        sentences_collection, paragraphs_collection = get_db_collections()

        # Fetch sentences from MongoDB
        sentences_cursor = sentences_collection.find(
            {"task_id": recipe_id}
        ).sort("step_number", 1)
        
        sentence_map = {}
        for doc in sentences_cursor:
            sentence_map[doc["sentence_id"]] = doc["text"]

        # If no sentences found in MongoDB, return error
        if not sentence_map:
            return jsonify({
                "status": "error",
                "message": f"No sentences found for recipe_id: {recipe_id}"
            }), 404

        # Generate combined text
        generated_sentences = []

        for item in sentence_order:
            if isinstance(item, list):
                combined_text = " ".join(
                    [sentence_map.get(sid, "") for sid in item if sid in sentence_map]
                )
                if combined_text:
                    generated_sentences.append(combined_text)
            else:
                text = sentence_map.get(item, "")
                if text:
                    generated_sentences.append(text)

        running_text = " ".join(generated_sentences)
        paragraph_wrapped = f"<p>{running_text}</p>"

        response = {
            "status": "success",
            "generated_text": running_text,
            "generator_response": {
                "paragraph": running_text,
                "paragraph_wrapped": paragraph_wrapped,
            },
            "sentence_count": len(generated_sentences),
        }

        # If evaluation is requested, use HYBRID evaluation
        if evaluate and running_text:
            try:
                # Perform hybrid evaluation
                evaluation_result = story_evaluator.evaluate_story(running_text)
                evaluation_result['user_text'] = running_text
                
                # Get correct paragraph for reference if available
                correct_paragraph = None
                level = recipe_id.split("_")[0] if "_" in recipe_id else ""
                
                if paragraphs_collection:
                    paragraph_doc = paragraphs_collection.find_one({
                        "task_id": recipe_id,
                        "level": level
                    })
                    
                    if paragraph_doc:
                        correct_paragraph = paragraph_doc["paragraph_text"].strip()
                
                # Generate feedback using hybrid evaluation
                feedback = generate_feedback(evaluation_result, correct_paragraph)
                
                response["evaluation"] = {
                    "is_correct": evaluation_result['is_correct'],
                    "overall_score": evaluation_result['overall_score'],
                    "component_scores": evaluation_result['component_scores'],
                    "feedback": feedback
                }
                
                if correct_paragraph:
                    response["evaluation"]["correct_paragraph"] = correct_paragraph
                    
            except Exception as eval_error:
                print(f"⚠️ Hybrid evaluation error: {eval_error}")
                # Don't fail if evaluation fails

        return jsonify(response), 200

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# ============================================
# OTHER EXISTING ROUTES (MINIMAL CHANGES)
# ============================================

@levels_routes.route("/api/submit-relations", methods=["POST", "OPTIONS"])
def submit_relations():
    """Submit selected relations for evaluation"""
    if request.method == "OPTIONS":
        return "", 200

    try:
        data = request.get_json()

        if not data:
            return jsonify({"status": "error", "message": "No data provided"}), 400

        response = {
            "status": "success",
            "message": "Relations submitted successfully",
            "timestamp": datetime.now().isoformat(),
            "data": data,
        }

        return jsonify(response), 200

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@levels_routes.route("/api/get-paragraph/<task_id>/<level>", methods=["GET"])
def get_paragraph(task_id, level):
    """Get the correct paragraph for debugging purposes"""
    try:
        _, paragraphs_collection = get_db_collections()
        
        paragraph_doc = paragraphs_collection.find_one({
            "task_id": task_id,
            "level": level
        })
        
        if not paragraph_doc:
            return jsonify({
                "status": "error",
                "message": f"No paragraph found for task_id: {task_id}, level: {level}"
            }), 404
        
        return jsonify({
            "status": "success",
            "task_id": task_id,
            "level": level,
            "paragraph_text": paragraph_doc["paragraph_text"],
            "sentence_ids": paragraph_doc.get("sentence_ids", []),
            "paragraph_id": paragraph_doc.get("paragraph_id", "")
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# ============================================
# NEW ROUTES FOR HYBRID MODEL INFORMATION
# ============================================

@levels_routes.route("/api/hybrid-evaluation-info", methods=["GET"])
def hybrid_evaluation_info():
    """Get information about the hybrid evaluation model"""
    return jsonify({
        "status": "success",
        "model": "Hybrid Story Evaluator",
        "version": "1.0",
        "components": [
            {
                "name": "Writing Quality",
                "description": "Grammar, vocabulary, organization analysis",
                "weight": "25%"
            },
            {
                "name": "Coherence Analysis", 
                "description": "Sentence-to-sentence flow and logical connections",
                "weight": "30%"
            },
            {
                "name": "Discourse Analysis",
                "description": "Discourse markers and logical connectors",
                "weight": "20%"
            },
            {
                "name": "Lexical Analysis",
                "description": "Vocabulary richness and sophistication",
                "weight": "15%"
            },
            {
                "name": "Syntactic Analysis",
                "description": "Sentence structure complexity",
                "weight": "10%"
            }
        ],
        "scoring": {
            "scale": "0-10",
            "threshold": "6.5+ for 'correct'",
            "interpretation": {
                "9-10": "Excellent",
                "7-8.9": "Good", 
                "6-6.9": "Fair",
                "5-5.9": "Needs improvement",
                "0-4.9": "Poor"
            }
        }
    }), 200

@levels_routes.route("/api/test-hybrid-evaluator", methods=["POST", "OPTIONS"])
def test_hybrid_evaluator():
    """Test the hybrid evaluator with custom text"""
    if request.method == "OPTIONS":
        return "", 200
    
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"status": "error", "message": "No data provided"}), 400
        
        test_text = data.get("text", "").strip()
        
        if not test_text:
            return jsonify({"status": "error", "message": "Test text required"}), 400
        
        # Perform hybrid evaluation
        evaluation_result = story_evaluator.evaluate_story(test_text)
        
        return jsonify({
            "status": "success",
            "test_text_preview": test_text[:100] + ("..." if len(test_text) > 100 else ""),
            "evaluation": evaluation_result,
            "timestamp": datetime.now().isoformat()
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# Initialize discourse relations (keeping from original)
discourse_relations = []