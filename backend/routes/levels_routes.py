from flask import Blueprint, jsonify, request, current_app
from datetime import datetime
from bson import ObjectId
import os
from dotenv import load_dotenv
import nltk
import numpy as np
from typing import Dict, List, Any, Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import re

# Load environment variables
load_dotenv()

levels_routes = Blueprint("levels_routes", __name__)

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt', quiet=True)

# ============================================
# COSINE SIMILARITY STORY EVALUATOR
# ============================================

class CosineStoryEvaluator:
    """
    Cosine similarity based story evaluation system
    Compares user's combined text with reference story
    """
    
    def __init__(self):
        """Initialize the cosine similarity evaluator"""
        self.vectorizer = TfidfVectorizer(
            stop_words='english',
            ngram_range=(1, 2),  # Use unigrams and bigrams
            max_features=1000
        )
        
        self.discourse_markers = {
            'causal': ['because', 'since', 'therefore', 'thus', 'hence', 'consequently'],
            'temporal': ['then', 'next', 'after', 'before', 'while', 'when', 'finally', 'later'],
            'contrast': ['but', 'however', 'although', 'though', 'nevertheless', 'yet', 'whereas'],
            'addition': ['and', 'also', 'furthermore', 'moreover', 'additionally', 'besides'],
        }
        
        print("✅ CosineStoryEvaluator initialized")
    
    def preprocess_text(self, text: str) -> str:
        """Clean and preprocess text for similarity comparison"""
        # Convert to lowercase
        text = text.lower()
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove punctuation (keeping basic sentence structure)
        text = re.sub(r'[^\w\s]', ' ', text)
        return text.strip()
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate cosine similarity between two texts"""
        if not text1 or not text2:
            return 0.0
        
        # Preprocess both texts
        text1_clean = self.preprocess_text(text1)
        text2_clean = self.preprocess_text(text2)
        
        # Create TF-IDF vectors
        try:
            tfidf_matrix = self.vectorizer.fit_transform([text1_clean, text2_clean])
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            return float(similarity)
        except Exception as e:
            print(f"Error calculating similarity: {e}")
            return 0.0
    
    def analyze_structure(self, user_text: str, reference_text: str) -> Dict[str, Any]:
        """Analyze structural aspects of the text"""
        user_sentences = nltk.sent_tokenize(user_text)
        reference_sentences = nltk.sent_tokenize(reference_text)
        
        # Calculate sentence count ratio
        sentence_ratio = len(user_sentences) / max(len(reference_sentences), 1)
        
        # Calculate word count ratio
        user_words = len(user_text.split())
        reference_words = len(reference_text.split())
        word_ratio = user_words / max(reference_words, 1)
        
        # Analyze discourse markers
        discourse_score = 0
        marker_counts = {}
        for category, markers in self.discourse_markers.items():
            count = 0
            for marker in markers:
                count += user_text.lower().count(marker)
            marker_counts[category] = count
            if count > 0:
                discourse_score += min(1, count / 2)  # Cap contribution at 1 per category
        
        # Normalize discourse score (0-10 scale)
        discourse_score = min(10, discourse_score * 2.5)
        
        return {
            'sentence_count': len(user_sentences),
            'word_count': user_words,
            'sentence_ratio': round(float(sentence_ratio), 2),
            'word_ratio': round(float(word_ratio), 2),
            'discourse_score': round(float(discourse_score), 2),
            'marker_counts': marker_counts
        }
    
    def evaluate_story(self, user_text: str, reference_text: str) -> Dict[str, Any]:
        """Evaluate user's story against reference story"""
        if not user_text or len(user_text.strip()) < 10:
            return {
                'overall_score': 0,
                'is_correct': False,
                'error': 'Text too short for meaningful evaluation (minimum 10 characters)'
            }
        
        if not reference_text:
            return {
                'overall_score': 0,
                'is_correct': False,
                'error': 'No reference text provided for comparison'
            }
        
        print(f"🔍 Cosine evaluation started:")
        print(f"   User text: {user_text[:50]}...")
        print(f"   Reference text: {reference_text[:50]}...")
        
        try:
            # Calculate cosine similarity (0-1 scale)
            similarity = self.calculate_similarity(user_text, reference_text)
            
            # Analyze structure
            structure = self.analyze_structure(user_text, reference_text)
            
            # Calculate overall score (weighted combination)
            # 70% similarity + 30% structure
            similarity_component = similarity * 10  # Convert to 0-10 scale
            structure_component = structure['discourse_score']
            
            overall_score = (similarity_component * 0.7) + (structure_component * 0.3)
            
            # Determine if correct (adjustable threshold)
            is_correct = overall_score >= 6.0
            
            # Generate feedback
            feedback = self._generate_feedback(similarity, structure, overall_score)
            
            return {
                'overall_score': round(float(overall_score), 2),
                'similarity_score': round(float(similarity), 3),  # Raw similarity 0-1
                'similarity_component': round(float(similarity_component), 2),  # 0-10 scale
                'structure_component': round(float(structure_component), 2),
                'is_correct': bool(is_correct),
                'structure_analysis': structure,
                'feedback': feedback,
                'explanation': self._generate_explanation(overall_score, similarity)
            }
            
        except Exception as e:
            print(f"❌ Error in cosine evaluation: {e}")
            import traceback
            traceback.print_exc()
            return {
                'overall_score': 0,
                'is_correct': False,
                'error': f'Evaluation error: {str(e)}'
            }
    
    def _generate_feedback(self, similarity: float, structure: Dict, overall_score: float) -> List[str]:
        """Generate targeted feedback based on scores"""
        feedback = []
        
        # Similarity feedback
        if similarity >= 0.8:
            feedback.append("🎯 Excellent! Your story closely matches the reference.")
        elif similarity >= 0.6:
            feedback.append("👍 Good similarity to the reference story.")
        elif similarity >= 0.4:
            feedback.append("📝 Moderate similarity. Try to match key concepts more closely.")
        else:
            feedback.append("🔍 Low similarity. Review the original sentences and their connections.")
        
        # Structure feedback
        if structure['discourse_score'] < 3:
            feedback.append("🔗 Use more connecting words (because, then, however) to improve flow.")
        
        sentence_ratio = structure['sentence_ratio']
        if sentence_ratio < 0.5:
            feedback.append("📉 Your story is much shorter than expected. Try combining more sentences.")
        elif sentence_ratio > 2.0:
            feedback.append("📈 Your story is much longer than expected. Focus on the key elements.")
        
        # Overall score feedback
        if overall_score >= 8:
            feedback.append("🏆 Excellent overall composition!")
        elif overall_score >= 6:
            feedback.append("✅ Good attempt. Minor improvements needed.")
        
        if not feedback:
            feedback.append("Keep practicing to improve your story composition skills.")
        
        return feedback
    
    def _generate_explanation(self, overall_score: float, similarity: float) -> str:
        """Generate explanation of the score"""
        if overall_score >= 8:
            return f"Excellent story with high similarity ({similarity:.1%}) to reference."
        elif overall_score >= 6:
            return f"Good story with reasonable similarity ({similarity:.1%}) to reference."
        elif overall_score >= 4:
            return f"Fair attempt but needs improvement in matching the reference ({similarity:.1%} similarity)."
        else:
            return f"Needs significant improvement. Low similarity ({similarity:.1%}) to reference."

# Global evaluator instance
story_evaluator = CosineStoryEvaluator()

# --------------------------------------------
# HELPER FUNCTIONS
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

def get_reference_story(level: str, task_id: str) -> str:
    """Get the complete reference story from MongoDB sentences"""
    try:
        sentences_collection, _ = get_db_collections()
        
        # Find all sentences for this task, ordered by step_number
        sentences_cursor = sentences_collection.find(
            {"task_id": task_id, "level": level}
        ).sort("step_number", 1)
        
        # Build the complete story by concatenating sentences
        story_parts = []
        for doc in sentences_cursor:
            story_parts.append(doc["text"])
        
        # Join with spaces to form complete story
        complete_story = " ".join(story_parts)
        
        # Clean up any double spaces
        complete_story = " ".join(complete_story.split())
        
        return complete_story
        
    except Exception as e:
        print(f"Error getting reference story: {e}")
        return ""

def generate_feedback(evaluation_result: Dict, reference_story: Optional[str] = None) -> Dict:
    """Generate feedback using cosine evaluation results"""
    if 'error' in evaluation_result:
        return {
            "message": f"Evaluation error: {evaluation_result['error']}",
            "suggestions": ["Please check your input and try again."],
            "score": 0
        }
    
    overall_score = evaluation_result['overall_score']
    
    # Convert 0-10 score to 0-100 for frontend (similarity score)
    similarity_score = overall_score * 10  # This is what frontend expects
    
    # Generate message based on score
    if overall_score >= 8:
        message = "Excellent! Your story closely matches the reference."
    elif overall_score >= 6:
        message = "Good job! Your story has good similarity to the reference."
    elif overall_score >= 4:
        message = "Fair attempt. Your story needs better alignment with the reference."
    else:
        message = "Needs improvement. Focus on matching the reference story more closely."
    
    # Get suggestions from evaluation
    suggestions = evaluation_result.get('feedback', [])
    
    # Add structural information
    structure = evaluation_result.get('structure_analysis', {})
    suggestions.append(f"Your story has {structure.get('sentence_count', 0)} sentences.")
    suggestions.append(f"Similarity score: {evaluation_result.get('similarity_score', 0):.1%}")
    
    if reference_story:
        ref_sentences = len(nltk.sent_tokenize(reference_story))
        suggestions.append(f"Reference story has {ref_sentences} sentences.")
    
    return {
        "message": message,
        "suggestions": suggestions,
        "score": round(similarity_score, 1),  # This is what frontend shows as "Similarity Score"
        "is_correct": evaluation_result['is_correct'],
        "detailed_scores": {
            "overall_score": overall_score,
            "similarity": evaluation_result.get('similarity_score', 0),
            "structure": evaluation_result.get('structure_component', 0)
        }
    }

# --------------------------------------------
# LEVELS DATA (SAME AS BEFORE)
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
# ROUTES (MINIMAL CHANGES TO EXISTING ROUTES)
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

        # Get the complete reference story
        reference_story = get_reference_story(level_name_lower, mongo_task_id)
        
        return jsonify(
            {
                "level": level_name_lower,
                "taskId": task_id,
                "mongoTaskId": mongo_task_id,
                "taskTitle": task["title"],
                "sentences": sentences,
                "reference_story_preview": reference_story[:100] + "..." if len(reference_story) > 100 else reference_story,
                "instructions": "Select and combine the sentences using appropriate relations.",
            }
        ), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ============================================
# UPDATED EVALUATION ENDPOINT WITH COSINE SIMILARITY
# ============================================

@levels_routes.route("/api/evaluate-combination", methods=["POST", "OPTIONS"])
def evaluate_combination():
    """Evaluate the combined sentence using COSINE SIMILARITY"""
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
        
        # Get the reference story from MongoDB
        reference_story = get_reference_story(level, task_id)
        
        if not reference_story:
            return jsonify({
                "status": "error",
                "message": f"No reference story found for task_id: {task_id}, level: {level}"
            }), 404
        
        print(f"   Reference story: {reference_story[:50]}...")
        
        # PERFORM COSINE SIMILARITY EVALUATION
        print(f"   Starting cosine similarity evaluation...")
        evaluation_result = story_evaluator.evaluate_story(combined_text, reference_story)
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
        evaluation_result['reference_story'] = reference_story
        
        # Generate feedback using cosine evaluation
        feedback = generate_feedback(evaluation_result, reference_story)
        
        # Convert 0-10 score to 0-100 for frontend compatibility
        overall_score = evaluation_result['overall_score']
        similarity_score = overall_score * 10  # Convert to 0-100 scale
        
        response = {
            "status": "success",
            "is_correct": evaluation_result['is_correct'],
            "overall_score": overall_score,
            "similarity_score": round(similarity_score, 1),  # ADD THIS for frontend
            "raw_similarity": round(evaluation_result.get('similarity_score', 0), 3),
            "component_scores": evaluation_result.get('detailed_scores', {}),
            "user_combined_text": combined_text,
            "reference_story": reference_story,
            "feedback": feedback,
            "structure_analysis": evaluation_result.get('structure_analysis', {}),
            "explanation": evaluation_result.get('explanation', '')
        }
        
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

# Initialize discourse relations (keeping from original)
discourse_relations = []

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
# GENERATE RUNNING TEXT ENDPOINT WITH COSINE EVALUATION
# ============================================

@levels_routes.route("/api/generate-running-text", methods=["POST", "OPTIONS"])
def generate_running_text():
    """Generate running text from ordered sentences WITH COSINE EVALUATION"""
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
        sentences_collection, _ = get_db_collections()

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
            if isinstance(item, dict):
                # Handle the case where item is an object (from old frontend format)
                # Extract sentence IDs from the object structure
                if 'type' in item and item['type'] == 'combined' and 'sentences' in item:
                    # Combined sentence
                    combined_sentence_ids = item['sentences']
                    combined_text = " ".join(
                        [sentence_map.get(sid, "") for sid in combined_sentence_ids if sid in sentence_map]
                    )
                    if combined_text:
                        generated_sentences.append(combined_text)
                elif 'id' in item:
                    # Single sentence with id field
                    text = sentence_map.get(item['id'], "")
                    if text:
                        generated_sentences.append(text)
            elif isinstance(item, list):
                # Combined sentence as list of IDs
                combined_text = " ".join(
                    [sentence_map.get(sid, "") for sid in item if sid in sentence_map]
                )
                if combined_text:
                    generated_sentences.append(combined_text)
            elif isinstance(item, str):
                # Single sentence ID as string
                text = sentence_map.get(item, "")
                if text:
                    generated_sentences.append(text)
            else:
                # Handle other unexpected formats
                print(f"⚠️ Unexpected item type in sentence_order: {type(item)} - {item}")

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

        # If evaluation is requested, use COSINE evaluation
        if evaluate and running_text:
            try:
                # Get the reference story
                reference_story = get_reference_story(recipe_id.split("_")[0] if "_" in recipe_id else "", recipe_id)
                
                if reference_story:
                    # Perform cosine evaluation
                    evaluation_result = story_evaluator.evaluate_story(running_text, reference_story)
                    evaluation_result['user_text'] = running_text
                    
                    # Generate feedback using cosine evaluation
                    feedback = generate_feedback(evaluation_result, reference_story)
                    
                    response["evaluation"] = {
                        "is_correct": evaluation_result['is_correct'],
                        "overall_score": evaluation_result['overall_score'],
                        "similarity_score": evaluation_result.get('similarity_score', 0),
                        "component_scores": evaluation_result.get('detailed_scores', {}),
                        "feedback": feedback
                    }
                    
                    response["evaluation"]["reference_story"] = reference_story
                    
            except Exception as eval_error:
                print(f"⚠️ Cosine evaluation error: {eval_error}")
                # Don't fail if evaluation fails

        return jsonify(response), 200

    except Exception as e:
        print(f"❌ ERROR in generate-running-text: {str(e)}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        return jsonify({"status": "error", "message": str(e)}), 500

# ============================================
# OTHER EXISTING ROUTES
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
        # Get reference story from sentences
        reference_story = get_reference_story(level, task_id)
        
        if not reference_story:
            return jsonify({
                "status": "error",
                "message": f"No paragraph found for task_id: {task_id}, level: {level}"
            }), 404
        
        return jsonify({
            "status": "success",
            "task_id": task_id,
            "level": level,
            "paragraph_text": reference_story,
            "sentence_ids": [],  # You can modify this to include sentence IDs if needed
            "paragraph_id": f"{level}_{task_id}"
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# ============================================
# NEW ROUTES FOR COSINE SIMILARITY INFORMATION
# ============================================

@levels_routes.route("/api/cosine-evaluation-info", methods=["GET"])
def cosine_evaluation_info():
    """Get information about the cosine similarity evaluation model"""
    return jsonify({
        "status": "success",
        "model": "Cosine Similarity Story Evaluator",
        "version": "1.0",
        "components": [
            {
                "name": "Cosine Similarity",
                "description": "TF-IDF based semantic similarity between user text and reference",
                "weight": "70%"
            },
            {
                "name": "Structural Analysis", 
                "description": "Sentence structure, discourse markers, and flow",
                "weight": "30%"
            }
        ],
        "scoring": {
            "scale": "0-10",
            "threshold": "6.0+ for 'correct'",
            "interpretation": {
                "9-10": "Excellent match",
                "7-8.9": "Good match", 
                "6-6.9": "Fair match",
                "5-5.9": "Partial match",
                "0-4.9": "Poor match"
            }
        }
    }), 200

@levels_routes.route("/api/test-cosine-evaluator", methods=["POST", "OPTIONS"])
def test_cosine_evaluator():
    """Test the cosine evaluator with custom text"""
    if request.method == "OPTIONS":
        return "", 200
    
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"status": "error", "message": "No data provided"}), 400
        
        test_text = data.get("text", "").strip()
        reference_text = data.get("reference_text", "").strip()
        
        if not test_text or not reference_text:
            return jsonify({
                "status": "error", 
                "message": "Both test text and reference text required"
            }), 400
        
        # Perform cosine evaluation
        evaluation_result = story_evaluator.evaluate_story(test_text, reference_text)
        
        return jsonify({
            "status": "success",
            "test_text_preview": test_text[:100] + ("..." if len(test_text) > 100 else ""),
            "reference_text_preview": reference_text[:100] + ("..." if len(reference_text) > 100 else ""),
            "evaluation": evaluation_result,
            "timestamp": datetime.now().isoformat()
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@levels_routes.route("/api/get-reference-story/<level>/<task_id>", methods=["GET"])
def get_reference_story_endpoint(level, task_id):
    """Get the complete reference story for a task"""
    try:
        reference_story = get_reference_story(level, task_id)
        
        if not reference_story:
            return jsonify({
                "status": "error",
                "message": f"No reference story found for level: {level}, task_id: {task_id}"
            }), 404
        
        return jsonify({
            "status": "success",
            "level": level,
            "task_id": task_id,
            "reference_story": reference_story,
            "word_count": len(reference_story.split()),
            "sentence_count": len(nltk.sent_tokenize(reference_story))
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500