import os, re, json
from collections import Counter

CATEGORIES = {
    "Water": ["water", "pipeline", "leak", "tap", "drainage", "sewage", "sewer"],
    "Roads": ["road", "pothole", "traffic", "street", "bridge", "footpath", "sidewalk"],
    "Safety": ["unsafe", "crime", "streetlight", "lighting", "harassment", "police", "accident"],
    "Healthcare": ["hospital", "clinic", "doctor", "ambulance", "health", "medicine"],
    "Education": ["school", "college", "classroom", "teacher", "library", "education"],
    "Sanitation": ["garbage", "waste", "toilet", "cleanliness", "dump", "trash"],
    "Public Transport": ["bus", "metro", "transport", "stop", "rickshaw", "station"],
    "Environment": ["tree", "pollution", "air", "park", "green", "flood", "climate"],
}
STOPWORDS = {"the","and","for","with","this","that","there","have","from","are","our","need","please","very","near","area","people","want","should","would","into","because","about","also"}

def infer_category(text: str, supplied: str = "Other") -> str:
    if supplied and supplied != "Other": return supplied
    low = text.lower()
    scores = {c: sum(1 for w in words if re.search(rf"\b{re.escape(w)}\b", low)) for c, words in CATEGORIES.items()}
    return max(scores, key=scores.get) if max(scores.values(), default=0) else "Other"

def extract_keywords(text: str, limit: int = 5) -> list[str]:
    words = re.findall(r"[a-zA-Z][a-zA-Z'-]{2,}", text.lower())
    counts = Counter(w for w in words if w not in STOPWORDS)
    return [w for w, _ in counts.most_common(limit)]

def local_analysis(text: str, urgency: int, impact: int) -> dict:
    category = infer_category(text)
    keywords = extract_keywords(text)
    return {"category": category, "keywords": keywords, "summary": f"Citizen request related to {category.lower()}, highlighting {', '.join(keywords[:3]) or 'a local service need'}.", "urgency": urgency, "impact": impact}

def calculate_priority(urgency: int, impact: int, frequency: int = 1) -> float:
    frequency_signal = min(frequency / 10, 1)
    return round((urgency / 5) * 40 + (impact / 5) * 40 + frequency_signal * 20, 1)

def gemini_analysis(text: str) -> dict | None:
    key = os.getenv("GEMINI_API_KEY")
    if not key: return None
    try:
        from google import genai
        client = genai.Client(api_key=key)
        prompt = f'''Analyze this civic citizen request. Return ONLY JSON with category, keywords, summary, urgency and impact. Category must be one of Water, Roads, Safety, Healthcare, Education, Sanitation, Public Transport, Environment, Other. urgency and impact are integers 1-5.\n\nRequest:\n{text}'''
        response = client.models.generate_content(model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"), contents=prompt)
        return json.loads(response.text.strip().replace("```json", "").replace("```", ""))
    except Exception:
        return None
