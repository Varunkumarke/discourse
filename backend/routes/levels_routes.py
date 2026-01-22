# levels_routes.py - UPDATED FOR FRONTEND COMPATIBILITY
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
from db import collection
# Load environment variables
load_dotenv()

levels_routes = Blueprint("levels_routes", __name__)

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt', quiet=True)

# ============================================
# RELATION-FOCUSED STORY EVALUATOR
# ============================================

class RelationFocusedEvaluator:
    """
    Evaluator that focuses on finding the correct relation between sentences
    """
    
    def __init__(self):
        """Initialize the relation-focused evaluator"""
        self.vectorizer = TfidfVectorizer(
            stop_words='english',
            ngram_range=(1, 2),
            max_features=1000
        )
        
        # All possible discourse relations
        self.discourse_relations = {
            'causal': ['because', 'since', 'therefore', 'thus', 'hence', 'consequently', 'as', 'so'],
            'temporal': ['then', 'next', 'after', 'before', 'while', 'when', 'finally', 'later', 'as', 'during', 'meanwhile'],
            'contrast': ['but', 'however', 'although', 'though', 'nevertheless', 'yet', 'whereas', 'while', 'on the other hand'],
            'addition': ['and', 'also', 'furthermore', 'moreover', 'additionally', 'besides', 'in addition'],
            'exemplification': ['for example', 'for instance', 'such as', 'specifically'],
            'result': ['so', 'therefore', 'thus', 'consequently', 'as a result', 'hence'],
            'purpose': ['so that', 'in order to', 'so as to'],
            'condition': ['if', 'unless', 'provided that', 'as long as']
        }
        
        # Flatten all relations for checking
        self.all_relations = []
        for relations in self.discourse_relations.values():
            self.all_relations.extend(relations)
        
        print("✅ RelationFocusedEvaluator initialized")
    
    def preprocess_text(self, text: str) -> str:
        """Clean and preprocess text"""
        text = text.lower()
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate cosine similarity between two texts"""
        if not text1 or not text2:
            return 0.0
        
        text1_clean = self.preprocess_text(text1)
        text2_clean = self.preprocess_text(text2)
        
        try:
            tfidf_matrix = self.vectorizer.fit_transform([text1_clean, text2_clean])
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            return float(similarity)
        except Exception as e:
            print(f"Error calculating similarity: {e}")
            return 0.0
    
    def find_used_relation(self, text: str) -> Dict[str, Any]:
        """Find which discourse relation is used in the text"""
        text_lower = text.lower()
        
        used_relation = None
        relation_type = None
        
        for rel_type, relations in self.discourse_relations.items():
            for relation in relations:
                # Check if relation appears as a separate word (with word boundaries)
                pattern = r'\b' + re.escape(relation) + r'\b'
                if re.search(pattern, text_lower):
                    used_relation = relation
                    relation_type = rel_type
                    break
            if used_relation:
                break
        
        # Also check for comma usage (implicit relation)
        if ',' in text and not used_relation:
            used_relation = ','
            relation_type = 'implicit'
        
        return {
            'relation': used_relation,
            'type': relation_type,
            'text': text
        }
    
    def find_correct_combination(self, sentence_texts: List[str], reference_story: str) -> Dict[str, Any]:
        """
        Find how these sentences are actually combined in the reference story
        Returns the correct combined version and the relation used
        """
        if not sentence_texts or len(sentence_texts) < 2:
            return {
                'found': False,
                'message': 'Need at least 2 sentences to find a relation'
            }
        
        # Preprocess texts
        reference_lower = reference_story.lower()
        sentence_texts_lower = [self.preprocess_text(s) for s in sentence_texts]
        
        # Tokenize the reference story into sentences
        try:
            reference_sentences = nltk.sent_tokenize(reference_story)
        except Exception as e:
            print(f"Error tokenizing reference story: {e}")
            # Fallback to simple period splitting
            reference_sentences = [s.strip() for s in reference_story.split('.') if s.strip()]
        
        # Look through each sentence in the reference story
        for ref_sent in reference_sentences:
            ref_sent_lower = ref_sent.lower()
            
            # Check if ALL sentence texts appear in this reference sentence
            all_found = True
            for text in sentence_texts_lower:
                if text not in ref_sent_lower:
                    all_found = False
                    break
            
            if all_found:
                # We found the combined sentence!
                # Extract the exact combined part
                combined = ref_sent.strip()
                
                # Find what relation is used
                relation_info = self.find_used_relation(combined)
                
                return {
                    'found': True,
                    'correct_combination': combined,
                    'relation_info': relation_info,
                    'original_sentences': sentence_texts
                }
        
        # If not found in the same sentence, try to find them in consecutive sentences
        for i in range(len(reference_sentences) - 1):
            current_sent = reference_sentences[i].lower()
            next_sent = reference_sentences[i + 1].lower()
            
            # Check if first sentence is in current_sent and second in next_sent
            if (sentence_texts_lower[0] in current_sent and 
                len(sentence_texts_lower) > 1 and 
                sentence_texts_lower[1] in next_sent):
                
                combined = reference_sentences[i].strip() + " " + reference_sentences[i + 1].strip()
                relation_info = self.find_used_relation(combined)
                
                return {
                    'found': True,
                    'correct_combination': combined,
                    'relation_info': relation_info,
                    'original_sentences': sentence_texts
                }
        
        # If still not found, check if sentences appear individually in the story
        individual_sentences = []
        for text in sentence_texts:
            for sent in reference_sentences:
                if self.preprocess_text(text) in self.preprocess_text(sent):
                    individual_sentences.append(sent)
                    break
        
        if len(individual_sentences) >= 2:
            # Analyze what relation might be appropriate
            suggested_relation = self.suggest_relation(sentence_texts[0], sentence_texts[1])
            
            return {
                'found': False,
                'individual_sentences': individual_sentences,
                'suggested_relation': suggested_relation,
                'message': 'Sentences not found combined in reference. Suggested relation based on meaning.'
            }
        
        return {
            'found': False,
            'message': 'Could not find sentences in reference story'
        }
    
    def suggest_relation(self, sentence1: str, sentence2: str) -> Dict[str, Any]:
        """Suggest an appropriate relation between two sentences based on their content"""
        s1_lower = sentence1.lower()
        s2_lower = sentence2.lower()
        
        # Check for causal relationships based on meaning (not just keywords)
        # Example: "Rohan missed the bus" (effect) and "he woke up late" (cause)
        
        # Pattern 1: First sentence shows effect, second shows cause
        effect_keywords = ['missed', 'failed', 'could not', 'did not', 'unable to', 'forgot', 'lost']
        cause_keywords = ['because', 'since', 'due to', 'as a result of', 'woke up', 'was late', 'was sick', 'was tired']
        
        # Check if first sentence has effect and second shows cause
        has_effect = any(word in s1_lower for word in effect_keywords)
        has_cause_indicators = any(word in s2_lower for word in ['late', 'early', 'sick', 'tired', 'forgot', 'busy', 'traffic'])
        
        if has_effect and has_cause_indicators:
            return {'relation': 'because', 'type': 'causal', 'explanation': 'Shows cause and effect'}
        
        # Check for temporal relationships
        temporal_keywords = ['then', 'after', 'before', 'when', 'while', 'during', 'later', 'next']
        if any(word in s1_lower for word in temporal_keywords) or any(word in s2_lower for word in temporal_keywords):
            return {'relation': 'then', 'type': 'temporal', 'explanation': 'Shows time sequence'}
        
        # Check for contrast
        contrast_keywords = ['but', 'however', 'although', 'though', 'yet', 'whereas']
        if any(word in s1_lower for word in contrast_keywords) or any(word in s2_lower for word in contrast_keywords):
            return {'relation': 'but', 'type': 'contrast', 'explanation': 'Shows contrast'}
        
        # Check for result
        result_keywords = ['so', 'therefore', 'thus', 'consequently']
        if any(word in s1_lower for word in result_keywords) or any(word in s2_lower for word in result_keywords):
            return {'relation': 'so', 'type': 'result', 'explanation': 'Shows result'}
        
        # Default to addition
        return {'relation': 'and', 'type': 'addition', 'explanation': 'Adds information'}
    
    def evaluate_combination(self, user_combined: str, sentence_texts: List[str], reference_story: str) -> Dict[str, Any]:
        """Evaluate the user's combination against the correct one"""
        # Find correct combination
        correct_info = self.find_correct_combination(sentence_texts, reference_story)
        
        # Analyze user's combination
        user_relation_info = self.find_used_relation(user_combined)
        
        if correct_info['found']:
            # Calculate similarity with correct combination
            similarity = self.calculate_similarity(user_combined, correct_info['correct_combination'])
            
            # Check if relation is correct
            relation_correct = False
            if user_relation_info['relation'] and correct_info['relation_info']['relation']:
                user_rel = user_relation_info['relation'].lower()
                correct_rel = correct_info['relation_info']['relation'].lower()
                relation_correct = user_rel == correct_rel
            
            # Score based on similarity and relation correctness
            similarity_score = similarity * 10  # Convert to 0-10 scale
            relation_score = 10 if relation_correct else 5  # Penalty for wrong relation
            
            overall_score = (similarity_score * 0.7) + (relation_score * 0.3)
            
            return {
                'overall_score': round(float(overall_score), 2),
                'similarity_score': round(float(similarity), 3),
                'similarity_percentage': round(float(similarity) * 100, 1),
                'relation_correct': relation_correct,
                'user_relation': user_relation_info,
                'correct_combination': correct_info['correct_combination'],
                'correct_relation': correct_info['relation_info'],
                'is_correct': overall_score >= 6.0,
                'feedback': self._generate_feedback(similarity, relation_correct, correct_info, user_combined),
                'found_in_reference': True
            }
        else:
            # Couldn't find exact combination, use general evaluation
            similarity = self.calculate_similarity(user_combined, reference_story)
            similarity_score = similarity * 10
            
            return {
                'overall_score': round(float(similarity_score), 2),
                'similarity_score': round(float(similarity), 3),
                'similarity_percentage': round(float(similarity) * 100, 1),
                'relation_correct': None,
                'user_relation': user_relation_info,
                'correct_combination': None,
                'suggested_relation': correct_info.get('suggested_relation'),
                'individual_sentences': correct_info.get('individual_sentences'),
                'is_correct': similarity_score >= 6.0,
                'feedback': ["Sentences not found combined in reference. Check if you're combining the right sentences."],
                'found_in_reference': False
            }
    
    def _generate_feedback(self, similarity: float, relation_correct: bool, correct_info: Dict, user_combined: str = "") -> List[str]:
        """Generate feedback based on evaluation"""
        feedback = []
        
        if similarity >= 0.8:
            feedback.append("🎯 Excellent combination! Very close to the original.")
        elif similarity >= 0.6:
            feedback.append("👍 Good combination. Close to the reference.")
        elif similarity >= 0.4:
            feedback.append("📝 Reasonable attempt. Some differences from reference.")
        else:
            feedback.append("🔍 Needs improvement. Significant differences from reference.")
        
        if correct_info.get('found', False):
            if relation_correct:
                feedback.append("✅ Correct relation used!")
            else:
                correct_rel = correct_info.get('relation_info', {}).get('relation', '')
                user_rel_info = self.find_used_relation(user_combined)
                user_rel = user_rel_info.get('relation', '')
                
                if correct_rel:
                    if correct_rel == ',':
                        feedback.append("ℹ️ Try connecting the sentences with a comma and appropriate conjunction.")
                    else:
                        feedback.append(f"ℹ️ The correct relation should be: '{correct_rel}'")
                
                # Add more specific feedback based on relation type
                correct_type = correct_info.get('relation_info', {}).get('type', '')
                if correct_type == 'causal':
                    feedback.append("💡 This is a cause-effect relationship. The second sentence explains why the first happened.")
                elif correct_type == 'temporal':
                    feedback.append("⏰ This shows a time sequence. Use words like 'then', 'after', or 'before'.")
        
        return feedback

# Global evaluator instance
story_evaluator = RelationFocusedEvaluator()

# --------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------

def get_db_collections():
    """Get database collections from Flask app context"""
    db = current_app.db
    sentences_collection = db["sentences"]
    paragraphs_collection = db["educational_platform_db.paragraphs"]
    return sentences_collection, paragraphs_collection
def get_mongo_task_id(level_name, task_id):
    return f"{level_name.lower()}_{task_id}"


def get_reference_story(level: str, task_id: str) -> str:
    """Get the complete reference story from MongoDB"""
    try:
        sentences_collection, paragraphs_collection = get_db_collections()

        # 🔹 First: Try paragraph collection
        paragraph_doc = paragraphs_collection.find_one({
            "task_id": task_id,
            "level": level
        })

        if paragraph_doc and "paragraph_text" in paragraph_doc:
            print("paragraph_doc", paragraph_doc)
            return paragraph_doc["paragraph_text"].strip()

        # 🔹 Fallback: reconstruct from sentences collection
        sentences_cursor = sentences_collection.find(
            {"task_id": task_id, "level": level}
        ).sort("step_number", 1)

        story_parts = [doc["text"] for doc in sentences_cursor if "text" in doc]

        return " ".join(story_parts).strip()

    except Exception as e:
        print(f"❌ Error getting reference story for task_id={task_id}, level={level}: {e}")
        return ""

def get_sentence_texts(sentence_ids: List[str], sentences_collection) -> List[str]:
    """Get the actual text of sentences given their IDs"""
    if not sentence_ids:
        return []
    
    texts = []
    for sent_id in sentence_ids:
        sent_doc = sentences_collection.find_one({"sentence_id": sent_id})
        if sent_doc:
            texts.append(sent_doc["text"].strip())
    
    return texts

def extract_sentence_ids_from_selected(sentence_order: List[Any]) -> List[str]:
    """
    Extract all sentence IDs from the sentence order array
    Handles both simple IDs and combined sentence objects
    """
    sentence_ids = []
    
    for item in sentence_order:
        if isinstance(item, dict):
            if 'type' in item and item['type'] == 'combined' and 'sentences' in item:
                # Combined sentences
                sentence_ids.extend(item['sentences'])
            elif 'id' in item:
                # Single sentence with ID
                sentence_ids.append(item['id'])
        elif isinstance(item, str):
            # Simple string ID
            sentence_ids.append(item)
        elif isinstance(item, list):
            # List of sentence IDs
            sentence_ids.extend(item)
    
    return sentence_ids

def extract_sentence_texts_from_final_structure(final_structure: List[Any], sentences_collection) -> List[str]:
    """Extract sentence texts from the final structure sent by frontend"""
    sentence_texts = []
    
    for item in final_structure:
        if isinstance(item, dict):
            if item.get('type') == 'combined' and 'sentences' in item:
                # Get texts for each sentence ID in combined sentence
                for sent_id in item['sentences']:
                    sent_doc = sentences_collection.find_one({"sentence_id": sent_id})
                    if sent_doc:
                        sentence_texts.append(sent_doc["text"].strip())
            elif item.get('type') == 'sentence' and 'id' in item:
                # Get text for single sentence
                sent_doc = sentences_collection.find_one({"sentence_id": item['id']})
                if sent_doc:
                    sentence_texts.append(sent_doc["text"].strip())
    
    return sentence_texts

# ============================================
# ROUTES - UPDATED FOR FRONTEND COMPATIBILITY
# ============================================

@levels_routes.route("/api/levels", methods=["GET"])
def get_levels():
    """Get all levels summary from MongoDB"""
    try:
        pipeline = [
            {
                "$group": {
                    "_id": "$level",
                    "taskCount": {"$addToSet": "$task_id"},
                    "storyTitles": {"$addToSet": "$story_title"}
                }
            }
        ]

        result = collection.aggregate(pipeline)


        levels_summary = {}

        for doc in result:
            level = doc["_id"]
            levels_summary[level] = {
                "name": level.capitalize(),
                "taskCount": len(doc["taskCount"]),
                "stories": doc["storyTitles"]
            }

        return jsonify(levels_summary), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@levels_routes.route("/api/tasks/<category>/<level_name>", methods=["GET"])
def get_tasks_by_category(category, level_name):
    try:
        level_name_lower = level_name.lower()
        # Convert category to match database format
        if category == "Text Composition":
            category_db = "text_composition"
        elif category == "Sentence Composition":
            category_db = "sentence_composition"
        elif category == "Conversation":
            category_db = "conversation"
        elif category == "Vocabulary":
            category_db = "vocabulary"
        else:
            category_db = category.lower().replace(" ", "_")

        print(f"🔍 [BACKEND] Fetching tasks for category: '{category}' (db: '{category_db}'), level: '{level_name_lower}'")

        # Check if category is text_composition (the only one with actual data)
        if category_db != "text_composition":
            # Return empty tasks with coming_soon flag for other categories
            print(f"⚠️ [BACKEND] Category '{category_db}' has no data - returning coming soon")
            return jsonify({
                "category": category,
                "level": level_name_lower,
                "tasks": [],  # Empty array
                "coming_soon": True,  # Flag to indicate no data
                "has_data": False,
                "message": f"Content for {category} is coming soon!"
            }), 200

        # 🔥 Only fetch data for text_composition
        # Fetch tasks for this level AND category from MongoDB
        pipeline = [
            {
                "$match": {
                    "level": level_name_lower,
                    "category": category_db  # ADDED: Filter by category
                }
            },
            {"$sort": {"step_number": 1}},
            {
                "$group": {
                    "_id": "$task_id",
                    "story_title": {"$first": "$story_title"},
                    "sentences": {
                        "$push": {
                            "sentence_id": "$sentence_id",
                            "text": "$text",
                            "letter": "$letter",
                            "step_number": "$step_number"
                        }
                    }
                }
            }
        ]

        print(f"📊 [BACKEND] MongoDB pipeline: {pipeline}")
        result = list(collection.aggregate(pipeline))
        print(f"✅ [BACKEND] Found {len(result)} tasks for category '{category_db}', level '{level_name_lower}'")

        if not result:
            print(f"⚠️ [BACKEND] No tasks found even for text_composition")
            # Even for text_composition, if no data found
            return jsonify({
                "category": category,
                "level": level_name_lower,
                "tasks": [],
                "coming_soon": False,
                "has_data": False,
                "message": "No tasks available for this level yet"
            }), 200

        tasks = []
        for task in result:
            tasks.append({
                "id": task["_id"],
                "title": task["story_title"],
                "sentenceCount": len(task["sentences"]),
                "sentences": task["sentences"]
            })

        print(f"📤 [BACKEND] Returning {len(tasks)} tasks for {category}")
        
        return jsonify({
            "category": category,
            "level": level_name_lower,
            "tasks": tasks,
            "coming_soon": False,
            "has_data": True,
            "message": f"Found {len(tasks)} tasks"
        }), 200

    except Exception as e:
        print(f"❌ [BACKEND] Error in get_tasks_by_category: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@levels_routes.route("/api/levels/<level_name>", methods=["GET"])
def get_level_tasks(level_name):
    """Get all tasks for a specific level from MongoDB"""
    try:
        level_name_lower = level_name.lower()

        pipeline = [
            {"$match": {"level": level_name_lower}},
            {"$sort": {"step_number": 1}},
            {
                "$group": {
                    "_id": "$task_id",
                    "story_title": {"$first": "$story_title"},
                    "sentences": {
                        "$push": {
                            "sentence_id": "$sentence_id",
                            "text": "$text",
                            "letter": "$letter",
                            "step_number": "$step_number"
                        }
                    }
                }
            }
        ]

        result = list(collection.aggregate(pipeline))

        if not result:
            return jsonify({"error": "Level not found or no tasks available"}), 404

        tasks = []
        for task in result:
            tasks.append({
                "id": task["_id"],
                "title": task["story_title"],
                "sentenceCount": len(task["sentences"]),
                "sentences": task["sentences"]
            })

        return jsonify({
            "level": level_name_lower,
            "name": level_name_lower.capitalize(),
            "description": f"{level_name_lower.capitalize()} level tasks",
            "tasks": tasks
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@levels_routes.route("/api/levels/<level_name>/tasks/<task_id>", methods=["GET"])
def get_task(level_name, task_id):
    """Get a specific task from MongoDB by level and task_id"""
    try:
        level_name_lower = level_name.lower()

        sentences_collection, _ = get_db_collections()

        # Fetch all sentences for this task
        sentences_cursor = sentences_collection.find(
            {
                "level": level_name_lower,
                "task_id": task_id
            }
        ).sort("step_number", 1)

        sentences = []
        category = "text_composition"  # Default
        for doc in sentences_cursor:
            sentences.append({
                "sentence_id": doc["sentence_id"],
                "text": doc["text"],
                "letter": doc.get("letter", ""),
                "step_number": doc.get("step_number", 0)
            })
            # Get category from first document
            if "category" in doc:
                category = doc["category"]

        if not sentences:
            return jsonify({"error": "Task not found"}), 404

        # Get task title
        story_doc = sentences_collection.find_one(
            {"level": level_name_lower, "task_id": task_id},
            {"story_title": 1, "category": 1, "_id": 0}
        )

        task = {
            "id": task_id,
            "title": story_doc.get("story_title", f"Task {task_id}") if story_doc else f"Task {task_id}",
            "category": story_doc.get("category", "text_composition") if story_doc else "text_composition",
            "sentenceCount": len(sentences),
            "sentences": sentences
        }

        return jsonify({
            "level": level_name_lower,
            "task": task,
            "has_data": True
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@levels_routes.route("/api/select-relations/<level_name>/<task_id>", methods=["GET"])
def get_task_relations(level_name, task_id):
    """Get select relations data for a specific task FROM MONGODB"""
    try:
        level_name_lower = level_name.lower()

        sentences_collection, _ = get_db_collections()

        # Fetch sentences for this level and task
        sentences_cursor = sentences_collection.find(
            {
                "level": level_name_lower,
                "task_id": task_id
            }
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
            return jsonify({"error": "No sentences found for this task"}), 404

        # Get story title
        story_doc = sentences_collection.find_one(
            {"level": level_name_lower, "task_id": task_id},
            {"story_title": 1, "_id": 0}
        )

        task_title = story_doc.get("story_title", f"Task {task_id}") if story_doc else f"Task {task_id}"

        return jsonify(
            {
                "level": level_name_lower,
                "taskId": task_id,
                "taskTitle": task_title,
                "sentences": sentences,
                "instructions": "Select and combine sentences using appropriate relations (because, and, then, however, etc.)"
            }
        ), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ============================================
# UPDATED EVALUATION ENDPOINT
# ============================================

@levels_routes.route("/api/evaluate-combination", methods=["POST", "OPTIONS"])
def evaluate_combination():
    """Evaluate the combined sentence with focus on CORRECT RELATIONS"""
    if request.method == "OPTIONS":
        return "", 200
    
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"status": "error", "message": "No data provided"}), 400
        
        task_id = data.get("task_id")
        level = data.get("level")
        combined_text = data.get("combined_text", "").strip()
        selected_sentences_data = data.get("selected_sentences", [])
        
        print(f"📥 Received evaluation request:")
        print(f"   Task ID: {task_id}")
        print(f"   Level: {level}")
        print(f"   Selected sentences data: {selected_sentences_data}")
        print(f"   Combined text: '{combined_text}'")
        
        if not all([task_id, level, combined_text]):
            return jsonify({
                "status": "error",
                "message": "Missing required fields: task_id, level, combined_text"
            }), 400
        
        # Get MongoDB collections
        sentences_collection, paragraphs_collection = get_db_collections()
        
        # Get the reference story
        reference_story = get_reference_story(level, task_id)
        
        print("📚 Reference story returned:", repr(reference_story))

        
        if not reference_story:
            return jsonify({
                "status": "error",
                "message": f"No reference story found for task_id: {task_id}, level: {level}"
            }), 404
        
        # Extract sentence IDs
        selected_sentence_ids = []
        if isinstance(selected_sentences_data, list):
            selected_sentence_ids = extract_sentence_ids_from_selected(selected_sentences_data)
        elif isinstance(selected_sentences_data, str):
            selected_sentence_ids = [selected_sentences_data]
        
        # Get sentence texts
        sentence_texts = []
        if selected_sentence_ids:
            sentence_texts = get_sentence_texts(selected_sentence_ids, sentences_collection)
        else:
            sentence_texts = extract_sentence_texts_from_final_structure(selected_sentences_data, sentences_collection)
        
        if not sentence_texts:
            return jsonify({
                "status": "error",
                "message": "Could not extract sentence texts from selected_sentences"
            }), 400
        
        if len(sentence_texts) < 2:
            return jsonify({
                "status": "error",
                "message": "Please select at least 2 sentences to combine"
            }), 400
        
        # PERFORM RELATION-FOCUSED EVALUATION
        evaluation_result = story_evaluator.evaluate_combination(combined_text, sentence_texts, reference_story)
        
        # Prepare response
        similarity_percentage = evaluation_result.get('similarity_percentage', 0)
        overall_score = evaluation_result['overall_score']
        
        # Determine message based on score
        if similarity_percentage >= 80:
            message = "🎯 Excellent! Your combination is very close to the reference."
        elif similarity_percentage >= 60:
            message = "👍 Good job! Your combination is mostly correct."
        elif similarity_percentage >= 40:
            message = "📝 Getting there. Check the relation you used."
        else:
            message = "🔍 Review how these sentences should be connected."
        
        response = {
            "status": "success",
            "is_correct": evaluation_result['is_correct'],
            "overall_score": overall_score,
            "similarity_score": round(overall_score * 10, 1),
            "similarity_percentage": similarity_percentage,
            "message": message,
            "user_combined_text": combined_text,
            "selected_sentences": sentence_texts,
            "selected_sentence_ids": selected_sentence_ids,
            "user_relation": evaluation_result.get('user_relation', {}),
            "feedback": evaluation_result.get('feedback', []),
            "found_in_reference": evaluation_result.get('found_in_reference', False),
            "reference_story": reference_story
        }
        
        # Add correct combination if found
        if evaluation_result.get('correct_combination'):
            response["expected_correct_text"] = evaluation_result['correct_combination']
            response["correct_relation"] = evaluation_result.get('correct_relation', {})
            response["relation_correct"] = evaluation_result.get('relation_correct', False)
        
        # Add suggestions if not found
        elif evaluation_result.get('suggested_relation'):
            response["suggested_relation"] = evaluation_result['suggested_relation']
            response["individual_sentences"] = evaluation_result.get('individual_sentences', [])
        
        return jsonify(response), 200
        
    except Exception as e:
        print(f"❌ CRITICAL ERROR in evaluate-combination: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "status": "error", 
            "message": f"Internal server error: {str(e)}"
        }), 500

# ============================================
# OTHER ROUTES
# ============================================

@levels_routes.route("/api/get-sentences-with-id/<recipe_id>", methods=["GET"])
def get_sentences_with_id(recipe_id):
    """Get sentences/instructions for a specific recipe FROM MONGODB"""
    try:
        sentences_collection, _ = get_db_collections()
        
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

# Initialize discourse relations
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

@levels_routes.route("/api/generate-running-text", methods=["POST", "OPTIONS"])
def generate_running_text():
    """Generate running text from ordered sentences"""
    if request.method == "OPTIONS":
        return "", 200

    try:
        data = request.get_json()

        if not data:
            return jsonify({"status": "error", "message": "No data provided"}), 400

        recipe_id = data.get("recipe_id")
        sentence_order = data.get("sentence_order", [])
        ui_language = data.get("ui_language", "english")
        evaluate = data.get("evaluate", False)

        if not recipe_id or not sentence_order:
            return jsonify(
                {
                    "status": "error",
                    "message": "Missing required fields: recipe_id, sentence_order",
                }
            ), 400

        sentences_collection, _ = get_db_collections()

        sentences_cursor = sentences_collection.find(
            {"task_id": recipe_id}
        ).sort("step_number", 1)
        
        sentence_map = {}
        for doc in sentences_cursor:
            sentence_map[doc["sentence_id"]] = doc["text"]

        if not sentence_map:
            return jsonify({
                "status": "error",
                "message": f"No sentences found for recipe_id: {recipe_id}"
            }), 404

        generated_sentences = []
        sentence_ids_for_eval = []

        for item in sentence_order:
            if isinstance(item, dict):
                if 'type' in item and item['type'] == 'combined':
                    if 'text' in item and item['text']:
                        combined_text = item['text']
                        generated_sentences.append(combined_text)
                        if 'sentences' in item:
                            sentence_ids_for_eval.extend(item['sentences'])
                    elif 'sentences' in item:
                        combined_parts = []
                        for sid in item['sentences']:
                            text = sentence_map.get(sid, "")
                            if text:
                                combined_parts.append(text)
                        if combined_parts:
                            combined_text = " ".join(combined_parts)
                            generated_sentences.append(combined_text)
                            sentence_ids_for_eval.extend(item['sentences'])
                elif 'id' in item:
                    text = sentence_map.get(item['id'], "")
                    if text:
                        generated_sentences.append(text)
                        sentence_ids_for_eval.append(item['id'])
            elif isinstance(item, list):
                combined_parts = []
                for sid in item:
                    text = sentence_map.get(sid, "")
                    if text:
                        combined_parts.append(text)
                if combined_parts:
                    combined_text = " ".join(combined_parts)
                    generated_sentences.append(combined_text)
                    sentence_ids_for_eval.extend(item)
            elif isinstance(item, str):
                text = sentence_map.get(item, "")
                if text:
                    generated_sentences.append(text)
                    sentence_ids_for_eval.append(item)

        # Join with period and space
        running_text = ". ".join(generated_sentences)
        if running_text and not running_text.endswith('.'):
            running_text += '.'
        running_text = running_text.replace('..', '.')
        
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

        if evaluate and running_text:
            try:
                level = recipe_id.split("_")[0] if "_" in recipe_id else ""
                reference_story = get_reference_story(level, recipe_id)
                
                if reference_story:
                    eval_sentence_texts = get_sentence_texts(sentence_ids_for_eval, sentences_collection)
                    evaluation_result = story_evaluator.evaluate_combination(running_text, eval_sentence_texts, reference_story)
                    
                    response["evaluation"] = {
                        "is_correct": evaluation_result['is_correct'],
                        "overall_score": evaluation_result['overall_score'],
                        "similarity_percentage": evaluation_result.get('similarity_percentage', 0),
                        "feedback": evaluation_result.get('feedback', [])
                    }
                    
            except Exception as eval_error:
                print(f"⚠️ Evaluation error: {eval_error}")

        return jsonify(response), 200

    except Exception as e:
        print(f"❌ ERROR in generate-running-text: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

# ============================================
# OTHER ROUTES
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
    """Get the correct paragraph for debugging"""
    try:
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
            "paragraph_id": f"{level}_{task_id}"
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@levels_routes.route("/api/test-relation-evaluator", methods=["POST", "OPTIONS"])
def test_relation_evaluator():
    """Test the relation evaluator with custom text"""
    if request.method == "OPTIONS":
        return "", 200
    
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"status": "error", "message": "No data provided"}), 400
        
        test_text = data.get("text", "").strip()
        sentence1 = data.get("sentence1", "").strip()
        sentence2 = data.get("sentence2", "").strip()
        reference_text = data.get("reference_text", "").strip()
        
        if not all([test_text, sentence1, sentence2, reference_text]):
            return jsonify({
                "status": "error", 
                "message": "All fields required: text, sentence1, sentence2, reference_text"
            }), 400
        
        evaluation_result = story_evaluator.evaluate_combination(
            test_text, 
            [sentence1, sentence2], 
            reference_text
        )
        
        return jsonify({
            "status": "success",
            "test_text": test_text,
            "evaluation": evaluation_result,
            "timestamp": datetime.now().isoformat()
        }), 200
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@levels_routes.route("/api/relation-evaluation-info", methods=["GET"])
def relation_evaluation_info():
    """Get information about the relation-focused evaluation model"""
    return jsonify({
        "status": "success",
        "model": "Relation-Focused Story Evaluator",
        "version": "1.0",
        "supported_relations": {
            "causal": ["because", "since", "therefore", "thus", "hence", "consequently"],
            "temporal": ["then", "next", "after", "before", "while", "when", "finally"],
            "contrast": ["but", "however", "although", "though", "nevertheless", "yet"],
            "addition": ["and", "also", "furthermore", "moreover", "additionally"]
        },
        "scoring": {
            "scale": "0-10",
            "threshold": "6.0+ for 'correct'",
            "weights": {
                "similarity": "70%",
                "relation_correctness": "30%" 
            }
        }
    }), 200