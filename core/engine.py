import re
from difflib import SequenceMatcher
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

LANGUAGES = {
    "తెలుగు (Telugu)": "te", "हिन्दी (Hindi)": "hi", "English": "en",
    "தமிழ் (Tamil)": "ta", "ಕನ್ನಡ (Kannada)": "kn", "മലയാളം (Malayalam)": "ml",
    "বাংলা (Bengali)": "bn", "मराठी (Marathi)": "mr", "ગુજરાતી (Gujarati)": "gu",
    "ਪੰਜਾਬੀ (Punjabi)": "pa", "ଓଡ଼ିଆ (Odia)": "or", "اردو (Urdu)": "ur",
    "অসমীয়া (Assamese)": "as", "कोंकणी (Konkani)": "kok", "संस्कृतम् (Sanskrit)": "sa"
}

DEPARTMENTS = {
    "Roads & Public Works": ["pothole","road","street","footpath","bridge","రోడ్డు","గుంత","சாலை","ರಸ್ತೆ"],
    "Water Supply": ["water","drinking","pipeline","leak","supply","నీరు","తాగునీరు","தண்ணீர்","ನೀರು"],
    "Drainage & Sanitation": ["drain","drainage","sewage","overflow","garbage","waste","చెత్త","మురుగు","கழிவு","ಕಸ"],
    "Electricity": ["electric","wire","transformer","power","streetlight","విద్యుత్","కరెంట్","மின்சாரம்","ವಿದ್ಯುತ್"],
    "Public Health": ["mosquito","disease","contamination","health","hospital","డెంగ్యూ","ఆరోగ్యం"],
    "Municipal Administration": ["certificate","tax","permit","administration","document","పత్రం"]
}

SUBCATEGORIES = {
    "Roads & Public Works": "Road damage / pothole",
    "Water Supply": "Water supply / leakage",
    "Drainage & Sanitation": "Drainage / waste issue",
    "Electricity": "Electrical / streetlight issue",
    "Public Health": "Public-health concern",
    "Municipal Administration": "Administrative service request",
    "General Grievance": "Unclassified civic grievance"
}

CRITICAL_TERMS = [
    "exposed wire","exposed electric wire","electric wire near school","fallen electric wire","live wire","electric shock","electrocution",
    "contaminated drinking water","poisoned water","building collapse","wall collapse",
    "fire","major accident","gas leak","ప్రమాదం","విద్యుత్ తీగ","కలుషిత నీరు",
    "உயிருக்கு ஆபத்து","ಮುರಿದ ವಿದ್ಯುತ್ ತಂತಿ"
]
HIGH_TERMS = [
    "large pothole","deep pothole","overflowing drain","sewage overflow","open manhole",
    "water logging","flooding","broken bridge","road cave-in","garbage near school",
    "డ్రైనేజీ","రోడ్డుపై నీరు","పెద్ద గుంత","மழைநீர் தேக்கம்"
]
MEDIUM_TERMS = ["streetlight not working","minor road damage","irregular water supply",
                "garbage collection","broken streetlight","చెత్త","వీధి దీపం"]

def normalize(text):
    text = (text or "").lower().strip()
    text = re.sub(r"https?://\S+|www\.\S+", " ", text)
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()

def classify_department(text):
    t = normalize(text)
    scores = {}
    for dept, terms in DEPARTMENTS.items():
        scores[dept] = sum(1 for term in terms if normalize(term) in t)
    best = max(scores, key=scores.get)
    if scores[best] == 0:
        return "General Grievance", "General Grievance", []
    hits = [term for term in DEPARTMENTS[best] if normalize(term) in t]
    return best, SUBCATEGORIES[best], hits[:5]

def risk_assessment(text):
    t = normalize(text)
    critical = [x for x in CRITICAL_TERMS if normalize(x) in t]
    high = [x for x in HIGH_TERMS if normalize(x) in t]
    medium = [x for x in MEDIUM_TERMS if normalize(x) in t]
    if critical:
        return "Critical", f"Potential immediate safety/health hazard indicated by: {', '.join(critical[:2])}."
    if high:
        return "High", f"Potential significant public-service or safety issue indicated by: {', '.join(high[:2])}."
    if medium:
        return "Medium", f"Service disruption or maintenance issue indicated by: {', '.join(medium[:2])}."
    return "Low", "No configured high-risk indicators were detected. Officer review is still required."

def risk_sla_hours(risk):
    return {"Critical": 2, "High": 12, "Medium": 48, "Low": 120}.get(risk, 120)

def duplicate_similarity(candidate):
    candidate = normalize(candidate)
    def compare(existing):
        existing = normalize(existing)
        if not candidate or not existing:
            return 0.0
        if candidate == existing:
            return 1.0
        vec = TfidfVectorizer(analyzer="char", ngram_range=(2,5), min_df=1)
        try:
            mat = vec.fit_transform([candidate, existing])
            return float(cosine_similarity(mat[0:1], mat[1:2])[0][0])
        except ValueError:
            return SequenceMatcher(None, candidate, existing).ratio()
    return compare

def analyse_complaint(text, language="English"):
    department, subcategory, hits = classify_department(text)
    risk, reason = risk_assessment(text)
    phrases = hits or [x for x in CRITICAL_TERMS + HIGH_TERMS + MEDIUM_TERMS if normalize(x) in normalize(text)][:3]
    if not phrases:
        phrases = ["No configured keyword matched"]
    explanation = (f"Assigned to {department} because the complaint contains: {', '.join(phrases)}."
                   if hits else "No strong department keyword was found; routed to General Grievance for manual review.")
    return {
        "department": department, "subcategory": subcategory, "risk": risk,
        "risk_reason": reason, "key_phrases": phrases, "explanation": explanation,
        "normalized_text": normalize(text), "duplicate_similarity": duplicate_similarity(normalize(text))
    }

def make_acknowledgement(cid, result, language, status):
    # Only verified templates are included here. Other language choices retain the original text,
    # but the starter prototype does not pretend to translate reliably without a translation model.
    if language.startswith("తెలుగు"):
        return (f"మీ ఫిర్యాదు నమోదు చేయబడింది. ట్రాకింగ్ ID: {cid}. "
                f"విభాగం: {result['department']}. స్థితి: {status}.")
    return (f"Your grievance has been registered. Tracking ID: {cid}. "
            f"Department: {result['department']}. Risk: {result['risk']}. Status: {status}.")
