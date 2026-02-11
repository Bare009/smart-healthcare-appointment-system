"""
Gemini AI Service
Handles symptom analysis using Google Gemini API
Stores every AI response in Redis for NoSQL demonstration
"""

import google.generativeai as genai
from config import GEMINI_API_KEY, REDIS_CONFIG
import json
import re
from datetime import datetime

try:
    import redis
    redis_client = redis.Redis(**REDIS_CONFIG)
    redis_client.ping()
    REDIS_AVAILABLE = True
    print("\u2705 Redis connected for Gemini response storage")
except Exception as e:
    redis_client = None
    REDIS_AVAILABLE = False
    print(f"\u26a0\ufe0f Redis not available ({e}). Gemini responses will not be stored in Redis.")

# Initialize Gemini
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-2.5-flash')


def _store_response_in_redis(symptom_text, diagnosis, source="gemini"):
    """
    Store every Gemini AI response in Redis.
    Uses a Redis List (gemini:responses) for chronological storage
    and a Hash per response for quick lookup.
    """
    if not REDIS_AVAILABLE or not redis_client:
        return
    try:
        timestamp = datetime.now().isoformat()
        entry = {
            "timestamp": timestamp,
            "symptom_text": symptom_text[:500],
            "predicted_disease": diagnosis.get("predicted_disease", ""),
            "probability": str(diagnosis.get("probability", 0)),
            "urgency_level": str(diagnosis.get("urgency_level", 0)),
            "urgency_reason": diagnosis.get("urgency_reason", ""),
            "secondary_conditions": json.dumps(diagnosis.get("secondary_conditions", [])),
            "source": source  # 'gemini' or 'fallback'
        }
        # Push JSON to a list (newest first)
        redis_client.lpush("gemini:responses", json.dumps(entry))
        # Also store as a Hash keyed by timestamp for direct access
        redis_client.hset(f"gemini:response:{timestamp}", mapping=entry)
        # Keep list trimmed to latest 500 entries
        redis_client.ltrim("gemini:responses", 0, 499)
        print(f"\u2705 Gemini response stored in Redis (source={source})")
    except Exception as e:
        print(f"\u26a0\ufe0f Failed to store in Redis: {e}")


def get_all_gemini_responses(limit=100):
    """
    Retrieve stored Gemini responses from Redis.
    Returns list of dicts, newest first.
    """
    if not REDIS_AVAILABLE or not redis_client:
        return []
    try:
        raw = redis_client.lrange("gemini:responses", 0, limit - 1)
        return [json.loads(r) for r in raw]
    except Exception as e:
        print(f"\u26a0\ufe0f Failed to read from Redis: {e}")
        return []


def get_gemini_response_count():
    """Return total number of Gemini responses stored in Redis."""
    if not REDIS_AVAILABLE or not redis_client:
        return 0
    try:
        return redis_client.llen("gemini:responses")
    except Exception:
        return 0


def get_redis_status():
    """Return Redis connection info for display."""
    if not REDIS_AVAILABLE or not redis_client:
        return {"connected": False, "info": {}}
    try:
        info = redis_client.info(section="server")
        memory = redis_client.info(section="memory")
        return {
            "connected": True,
            "redis_version": info.get("redis_version", "N/A"),
            "uptime_seconds": info.get("uptime_in_seconds", 0),
            "used_memory_human": memory.get("used_memory_human", "N/A"),
            "total_keys": redis_client.dbsize(),
        }
    except Exception:
        return {"connected": False, "info": {}}

def analyze_symptoms(symptom_text):
    """
    Analyze patient symptoms using Gemini AI
    
    Args:
        symptom_text (str): Detailed symptom description
    
    Returns:
        dict: {
            'predicted_disease': str,
            'probability': float (0-100),
            'urgency_level': int (1-10),
            'urgency_reason': str,
            'secondary_conditions': list
        }
        None if API fails
    """
    
    prompt = f"""
You are a medical AI assistant analyzing patient symptoms for triage purposes.

PATIENT SYMPTOMS:
{symptom_text}

Analyze these symptoms and provide a structured medical assessment.

RESPOND ONLY IN VALID JSON FORMAT (no markdown, no code blocks):
{{
  "predicted_disease": "most likely medical condition",
  "probability": 75,
  "urgency_level": 7,
  "urgency_reason": "brief medical explanation for this urgency score",
  "secondary_conditions": [
    {{"disease": "alternative diagnosis 1", "probability": 15}},
    {{"disease": "alternative diagnosis 2", "probability": 10}}
  ]
}}

URGENCY SCALE GUIDELINES:
1-2: Minor issues (common cold, mild allergies, routine check-up needed)
3-4: Non-urgent but requires attention (chronic pain, skin rash, minor infections)
5-6: Moderate priority (persistent fever, severe headache, respiratory infection)
7-8: High priority - needs same-day attention (chest discomfort, severe pain, difficulty breathing)
9-10: CRITICAL EMERGENCY (heart attack symptoms, stroke signs, severe trauma, uncontrolled bleeding)

Consider severity, duration, and potential complications when assigning urgency.
"""
    
    try:
        print("🤖 Calling Gemini API for diagnosis...")
        response = model.generate_content(prompt)
        result_text = response.text.strip()
        
        # Clean the response (remove markdown code blocks if present)
        if "```json" in result_text:
            result_text = result_text.split("```json").split("```").strip()[1]
        elif "```" in result_text:
            result_text = result_text.split("```")[1].split("```")[0].strip()
        
        # Remove any leading/trailing whitespace or newlines
        result_text = result_text.strip()
        
        # Parse JSON
        diagnosis = json.loads(result_text)
        
        # Validate required fields
        required_fields = ['predicted_disease', 'probability', 'urgency_level']
        for field in required_fields:
            if field not in diagnosis:
                raise ValueError(f"Missing required field: {field}")
        
        # Validate ranges
        diagnosis['probability'] = max(0, min(100, float(diagnosis['probability'])))
        diagnosis['urgency_level'] = max(1, min(10, int(diagnosis['urgency_level'])))
        
        # Ensure urgency_reason exists
        if 'urgency_reason' not in diagnosis or not diagnosis['urgency_reason']:
            diagnosis['urgency_reason'] = f"Urgency level {diagnosis['urgency_level']} based on symptom analysis"
        
        # Ensure secondary_conditions is a list
        if 'secondary_conditions' not in diagnosis:
            diagnosis['secondary_conditions'] = []
        
        print(f"✅ AI Analysis Complete: {diagnosis['predicted_disease']} (Urgency: {diagnosis['urgency_level']}/10)")
        _store_response_in_redis(symptom_text, diagnosis, source="gemini")
        return diagnosis
        
    except json.JSONDecodeError as e:
        print(f"❌ JSON parsing error: {e}")
        print(f"Raw response: {result_text[:200]}...")
        return create_fallback_response(symptom_text)
        
    except Exception as e:
        print(f"❌ Gemini API error: {e}")
        return create_fallback_response(symptom_text)

def create_fallback_response(symptom_text):
    """
    Create fallback response when AI fails
    Uses simple keyword matching for basic triage
    
    Args:
        symptom_text (str): Symptom description
    
    Returns:
        dict: Basic diagnosis structure
    """
    symptom_lower = symptom_text.lower()
    
    # Critical keywords
    critical_keywords = ['chest pain', 'heart attack', 'stroke', 'bleeding', 
                         'unconscious', 'seizure', 'severe trauma']
    high_keywords = ['severe pain', 'high fever', 'difficulty breathing', 
                     'vomiting blood', 'cannot walk']
    moderate_keywords = ['fever', 'pain', 'cough', 'headache', 'diarrhea']
    
    # Determine urgency based on keywords
    if any(keyword in symptom_lower for keyword in critical_keywords):
        urgency = 9
        disease = "Emergency Medical Condition"
        reason = "Critical symptoms detected - immediate medical attention required"
    elif any(keyword in symptom_lower for keyword in high_keywords):
        urgency = 7
        disease = "Acute Medical Condition"
        reason = "Severe symptoms - same-day medical consultation recommended"
    elif any(keyword in symptom_lower for keyword in moderate_keywords):
        urgency = 5
        disease = "Medical Condition Requiring Evaluation"
        reason = "Moderate symptoms - consultation within 24-48 hours recommended"
    else:
        urgency = 3
        disease = "General Medical Consultation"
        reason = "Symptoms require professional evaluation"
    
    fallback = {
        'predicted_disease': disease,
        'probability': 50,
        'urgency_level': urgency,
        'urgency_reason': reason + " (AI analysis unavailable - manual review required)",
        'secondary_conditions': []
    }
    _store_response_in_redis(symptom_text, fallback, source="fallback")
    return fallback

def get_urgency_label(urgency_level):
    """
    Convert urgency number to label
    
    Args:
        urgency_level (int): 1-10
    
    Returns:
        str: HIGH/MEDIUM/LOW
    """
    if urgency_level >= 8:
        return "HIGH"
    elif urgency_level >= 4:
        return "MEDIUM"
    else:
        return "LOW"

def get_urgency_color(urgency_level):
    """
    Get color code for urgency level (for UI)
    
    Args:
        urgency_level (int): 1-10
    
    Returns:
        str: Color name or hex code
    """
    if urgency_level >= 8:
        return "🔴"  # Red
    elif urgency_level >= 4:
        return "🟡"  # Orange/Yellow
    else:
        return "🟢"  # Green
