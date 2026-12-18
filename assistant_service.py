import json
import os
import re
from typing import Any, Dict, List, Optional
import httpx
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from analysis import Analysis
from chat_history import ChatHistory
from backend_app_models__dataset import Dataset
from analytics_service import analyze_dataset, verify_dataset_ownership
from assistant_nontechnical import (
    answer_general_or_conceptual_prompt,
    build_open_ended_solution_reply,
    build_plain_dataset_explanation,
)
from assistant_lang_normalizer import normalize_multilingual_query
from assistant_query_engine import compute_query_facts, load_dataset_frame
from auth_service import _load_project_env

GEMINI_MODELS = ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"]


def get_assistant_status() -> Dict[str, Any]:
    """Safely reports whether GEMINI_API_KEY is configured without exposing secrets."""
    _load_project_env()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    configured = bool(api_key) and api_key != "your_gemini_api_key_here"
    return {"gemini_configured": configured}

LANGUAGE_NAMES = {
    "en": "English",
    "hi": "Hindi (हिन्दी)",
    "kn": "Kannada (ಕನ್ನಡ)",
    "ta": "Tamil (தமிழ்)",
    "te": "Telugu (తెలుగు)",
    "mr": "Marathi (मराठी)",
}

KPI_LABELS = {
    "hi": {
        "total_revenue": "कुल राजस्व",
        "average_revenue": "औसत राजस्व",
        "total_sales": "कुल बिक्री",
        "average_sales": "औसत बिक्री",
        "total_orders": "कुल ऑर्डर",
        "average_order_value": "औसत ऑर्डर मूल्य",
        "top_category": "शीर्ष श्रेणी",
        "top_product": "शीर्ष उत्पाद",
        "top_region": "शीर्ष क्षेत्र",
    },
    "kn": {
        "total_revenue": "ಒಟ್ಟು ಆದಾಯ",
        "average_revenue": "ಸರಾಸರಿ ಆದಾಯ",
        "total_sales": "ಒಟ್ಟು ಮಾರಾಟ",
        "average_sales": "ಸರಾಸರಿ ಮಾರಾಟ",
        "total_orders": "ಒಟ್ಟು ಆರ್ಡರ್‌ಗಳು",
        "average_order_value": "ಸರಾಸರಿ ಆರ್ಡರ್ ಮೌಲ್ಯ",
        "top_category": "ಅಗ್ರ ವರ್ಗ",
        "top_product": "ಅಗ್ರ ಉತ್ಪನ್ನ",
        "top_region": "ಅಗ್ರ ಪ್ರದೇಶ",
    },
    "ta": {
        "total_revenue": "மொத்த வருவாய்",
        "average_revenue": "சராசரி வருவாய்",
        "total_sales": "மொத்த விற்பனை",
        "average_sales": "சராசரி விற்பனை",
        "total_orders": "மொத்த ஆர்டர்கள்",
        "average_order_value": "சராசரி ஆர்டர் மதிப்பு",
        "top_category": "சிறந்த வகை",
        "top_product": "சிறந்த தயாரிப்பு",
        "top_region": "சிறந்த பகுதி",
    },
    "te": {
        "total_revenue": "మొత్తం ఆదాయం",
        "average_revenue": "సగటు ఆదాయం",
        "total_sales": "మొత్తం అమ్మకాలు",
        "average_sales": "సగటు అమ్మకాలు",
        "total_orders": "మొత్తం ఆర్డర్లు",
        "average_order_value": "సగటు ఆర్డర్ విలువ",
        "top_category": "అగ్ర వర్గం",
        "top_product": "అగ్ర ఉత్పత్తి",
        "top_region": "అగ్ర ప్రాంతం",
    },
    "mr": {
        "total_revenue": "एकूण महसूल",
        "average_revenue": "सरासरी महसूल",
        "total_sales": "एकूण विक्री",
        "average_sales": "सरासरी विक्री",
        "total_orders": "एकूण ऑर्डर",
        "average_order_value": "सरासरी ऑर्डर मूल्य",
        "top_category": "सर्वोत्तम वर्ग",
        "top_product": "सर्वोत्तम उत्पादन",
        "top_region": "सर्वोत्तम प्रदेश",
    },
}


def _kpi_label(kpi: Dict[str, Any], lang: str) -> str:
    return KPI_LABELS.get(lang, {}).get(kpi.get("key", ""), kpi.get("label", ""))

# Full localized templates for all 6 supported languages
LANG_TEXT = {
    "en": {
        "overview_title": "Dataset Overview",
        "overview_body": "'{filename}' contains {rows} rows and {cols} columns (categories: {cats}; numeric metrics: {nums}).",
        "period": "Date range: {min_d} to {max_d} ({days} days).",
        "kpi_title": "Key Performance Indicators (KPIs)",
        "no_kpis": "No standard revenue/sales/order KPIs were detected in this dataset.",
        "col_title": "Column Details",
        "quality_title": "Data Quality & Hygiene",
        "quality_clean": "The dataset has 0 missing cells and 0 duplicate rows — ready for reliable analysis.",
        "quality_issues": "Found {missing} missing cells ({missing_pct}%) and {dups} duplicate rows{cols_part}.",
        "insights_title": "Key Insights & Patterns",
        "charts_title": "Recommended Charts",
        "no_charts": "No chart recommendations are available for this dataset.",
        "forecast_title": "Predictive Outlook & Trend Guidance",
        "forecast_body": "Based on {rows} historical records{period_part}, performance is anchored by {anchor}. Scaling high-performing segments while lifting lagging segments offers the strongest near-term growth potential.",
        "solutions_title": "Recommended Solutions & Action Plan",
        "sol_clean_missing": "• Data Cleaning Solution: Fill or remove {missing} missing cells (highest in {cols}) so averages and totals stay accurate.",
        "sol_dedup": "• Deduplication Solution: Remove {dups} duplicate rows to avoid double-counting revenue or orders.",
        "sol_segment": "• Segment Growth Solution ('{col}'): '{top}' leads at {top_pct}% while '{low}' is at {low_pct}%. Replicate successful campaigns from '{top}' into '{low}'.",
        "sol_variance": "• Outlier & Pricing Solution ('{col}'): Values span from {min_v} to {max_v} (avg {mean_v}). Segment high-value vs low-value customers to optimize pricing.",
        "sol_kpi": "• KPI Monitoring Solution: Track {kpis} weekly across top regions and categories.",
        "sol_default": "• Optimization Solution: The dataset is clean. Compare top categories over time using the recommended charts to spot new growth opportunities.",
        "top_item": "Top {label} is '{val}' (from '{col}').",
        "top_missing": "Top {label} is not available because no matching {label} column was found.",
        "num_stat": "• Numeric '{col}': {cnt} values | min={min_v}, median={med_v}, mean={mean_v}, max={max_v}, std={std_v}.",
        "cat_stat": "• Category '{col}' ({uniq} unique): {top_str}.",
    },
    "hi": {
        "overview_title": "डेटासेट अवलोकन",
        "overview_body": "'{filename}' में {rows} पंक्तियाँ और {cols} स्तंभ हैं (श्रेणियाँ: {cats}; संख्यात्मक कॉलम: {nums})।",
        "period": "तिथि अवधि: {min_d} से {max_d} ({days} दिन)।",
        "kpi_title": "मुख्य प्रदर्शन संकेतक (KPIs)",
        "no_kpis": "इस डेटासेट में कोई मानक राजस्व/बिक्री/ऑर्डर KPI नहीं मिला।",
        "col_title": "स्तंभ विवरण",
        "quality_title": "डेटा गुणवत्ता और सफाई",
        "quality_clean": "इस डेटासेट में 0 अनुपलब्ध मान और 0 डुप्लिकेट पंक्तियाँ हैं — यह विश्लेषण के लिए पूरी तरह तैयार है।",
        "quality_issues": "{missing} अनुपलब्ध मान ({missing_pct}%) और {dups} डुप्लिकेट पंक्तियाँ मिलीं{cols_part}।",
        "insights_title": "मुख्य अंतर्दृष्टि और पैटर्न",
        "charts_title": "अनुशंसित चार्ट",
        "no_charts": "इस डेटासेट के लिए कोई चार्ट अनुशंसा उपलब्ध नहीं है।",
        "forecast_title": "पूर्वानुमान और भविष्य की दिशा",
        "forecast_body": "{rows} ऐतिहासिक रिकॉर्ड{period_part} के आधार पर प्रदर्शन {anchor} से संचालित है। शीर्ष श्रेणियों को बढ़ाना और कमजोर श्रेणियों में सुधार करना सबसे तेज़ विकास देगा।",
        "solutions_title": "अनुशंसित समाधान और कार्य योजना",
        "sol_clean_missing": "• डेटा सफाई समाधान: {missing} खाली मानों (मुख्यतः {cols}) को भरें या हटाएं ताकि औसत और कुल योग सही रहें।",
        "sol_dedup": "• डुप्लिकेट हटाने का समाधान: दोहरी गिनती रोकने के लिए {dups} डुप्लिकेट पंक्तियाँ हटाएं।",
        "sol_segment": "• श्रेणी सुधार समाधान ('{col}'): '{top}' ({top_pct}%) सबसे आगे है और '{low}' ({low_pct}%) पीछे है। '{top}' की रणनीति को '{low}' में लागू करें।",
        "sol_variance": "• मूल्य और विचलन समाधान ('{col}'): मान {min_v} से {max_v} (औसत {mean_v}) तक हैं। उच्च और निम्न मूल्य के ग्राहकों को अलग करके रणनीति बनाएं।",
        "sol_kpi": "• KPI निगरानी समाधान: {kpis} को साप्ताहिक आधार पर ट्रैक करें।",
        "sol_default": "• सुधार समाधान: आपका डेटा साफ़ है। विकास के अवसर खोजने के लिए अनुशंसित चार्ट के माध्यम से श्रेणियों की तुलना करें।",
        "top_item": "शीर्ष {label} '{val}' है ('{col}' से)।",
        "top_missing": "शीर्ष {label} उपलब्ध नहीं है क्योंकि संबंधित स्तंभ नहीं मिला।",
        "num_stat": "• संख्यात्मक '{col}': {cnt} मान | न्यूनतम={min_v}, माध्यिका={med_v}, औसत={mean_v}, अधिकतम={max_v}।",
        "cat_stat": "• श्रेणी '{col}' ({uniq} अद्वितीय): {top_str}।",
    },
    "kn": {
        "overview_title": "ಡೇಟಾಸೆಟ್ ಅವಲೋಕನ",
        "overview_body": "'{filename}' ನಲ್ಲಿ {rows} ಸಾಲುಗಳು ಮತ್ತು {cols} ಕಾಲಂಗಳು ಇವೆ (ವರ್ಗಗಳು: {cats}; ಸಂಖ್ಯಾತ್ಮಕ ಕಾಲಂಗಳು: {nums}).",
        "period": "ದಿನಾಂಕ ಅವಧಿ: {min_d} ರಿಂದ {max_d} ({days} ದಿನಗಳು).",
        "kpi_title": "ಪ್ರಮುಖ ಕಾರ್ಯಕ್ಷಮತೆ ಸೂಚಕಗಳು (KPIs)",
        "no_kpis": "ಈ ಡೇಟಾಸೆಟ್‌ನಲ್ಲಿ ಆದಾಯ/ಮಾರಾಟ KPIಗಳು ಕಂಡುಬಂದಿಲ್ಲ.",
        "col_title": "ಕಾಲಂ ವಿವರಗಳು",
        "quality_title": "ಡೇಟಾ ಗುಣಮಟ್ಟ ಮತ್ತು ಶುದ್ಧತೆ",
        "quality_clean": "ಡೇಟಾಸೆಟ್‌ನಲ್ಲಿ 0 ಖಾಲಿ ಮೌಲ್ಯಗಳು ಮತ್ತು 0 ನಕಲಿ ಸಾಲುಗಳಿವೆ — ವಿಶ್ಲೇಷಣೆಗೆ ಸಿದ್ಧವಾಗಿದೆ.",
        "quality_issues": "{missing} ಖಾಲಿ ಮೌಲ್ಯಗಳು ({missing_pct}%) ಮತ್ತು {dups} ನಕಲಿ ಸಾಲುಗಳು ಕಂಡುಬಂದಿವೆ{cols_part}.",
        "insights_title": "ಪ್ರಮುಖ ಒಳನೋಟಗಳು",
        "charts_title": "ಶಿಫಾರಸು ಮಾಡಿದ ಚಾರ್ಟ್‌ಗಳು",
        "no_charts": "ಈ ಡೇಟಾಸೆಟ್‌ಗೆ ಚಾರ್ಟ್ ಶಿಫಾರಸುಗಳು ಲಭ್ಯವಿಲ್ಲ.",
        "forecast_title": "ಭವಿಷ್ಯದ ಮುನ್ಸೂಚನೆ ಮತ್ತು ಪ್ರವೃತ್ತಿ",
        "forecast_body": "{rows} ದಾಖಲೆಗಳ ಆಧಾರದ ಮೇಲೆ{period_part} ಕಾರ್ಯಕ್ಷಮತೆಯು {anchor} ಮೇಲೆ ಅವಲಂಬಿತವಾಗಿದೆ. ಮುಂಚೂಣಿ ವಿಭಾಗಗಳನ್ನು ವಿಸ್ತರಿಸುವುದು ಉತ್ತಮ ಬೆಳವಣಿಗೆ ನೀಡುತ್ತದೆ.",
        "solutions_title": "ಪರಿಹಾರಗಳು ಮತ್ತು ಕಾರ್ಯ ಯೋಜನೆ",
        "sol_clean_missing": "• ಡೇಟಾ ಶುದ್ಧೀಕರಣ ಪರಿಹಾರ: ನಿಖರ ಲೆಕ್ಕಾಚಾರಕ್ಕಾಗಿ {missing} ಖಾಲಿ ಮೌಲ್ಯಗಳನ್ನು ({cols}) ಸರಿಪಡಿಸಿ.",
        "sol_dedup": "• ನಕಲಿ ತೆಗೆದುಹಾಕುವ ಪರಿಹಾರ: {dups} ನಕಲಿ ಸಾಲುಗಳನ್ನು ತೆಗೆದುಹಾಕಿ.",
        "sol_segment": "• ವಿಭಾಗ ಅಭಿವೃದ್ಧಿ ಪರಿಹಾರ ('{col}'): '{top}' ({top_pct}%) ಮುಂದಿದೆ ಮತ್ತು '{low}' ({low_pct}%) ಹಿಂದಿದೆ. '{top}' ತಂತ್ರಗಳನ್ನು '{low}' ನಲ್ಲಿ ಬಳಸಿ.",
        "sol_variance": "• ಮೌಲ್ಯ ವ್ಯತ್ಯಾಸ ಪರಿಹಾರ ('{col}'): ಮೌಲ್ಯಗಳು {min_v} ರಿಂದ {max_v} (ಸರಾಸರಿ {mean_v}) ವರೆಗೆ ಇವೆ. ಗ್ರಾಹಕರನ್ನು ವಿಭಾಗಿಸಿ ಯೋಜನೆ ರೂಪಿಸಿ.",
        "sol_kpi": "• KPI ಮೇಲ್ವಿಚಾರಣೆ ಪರಿಹಾರ: {kpis} ಅನ್ನು ನಿಯಮಿತವಾಗಿ ಗಮನಿಸಿ.",
        "sol_default": "• ಸುಧಾರಣಾ ಪರಿಹಾರ: ಡೇಟಾ ಶುದ್ಧವಾಗಿದೆ. ಬೆಳವಣಿಗೆಯ ಅವಕಾಶಗಳನ್ನು ಕಂಡುಹಿಡಿಯಲು ಶಿಫಾರಸು ಮಾಡಿದ ಚಾರ್ಟ್‌ಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
        "top_item": "ಅಗ್ರ {label} '{val}' ಆಗಿದೆ ('{col}' ನಿಂದ).",
        "top_missing": "ಸಂಬಂಧಿತ ಕಾಲಂ ಇಲ್ಲದ ಕಾರಣ ಅಗ್ರ {label} ಲಭ್ಯವಿಲ್ಲ.",
        "num_stat": "• ಸಂಖ್ಯಾತ್ಮಕ '{col}': {cnt} ಮೌಲ್ಯಗಳು | ಕನಿಷ್ಠ={min_v}, ಮಧ್ಯಮ={med_v}, ಸರಾಸರಿ={mean_v}, ಗರಿಷ್ಠ={max_v}.",
        "cat_stat": "• ವರ್ಗ '{col}' ({uniq} ವಿಭಿನ್ನ): {top_str}.",
    },
    "ta": {
        "overview_title": "தரவுத்தொகுப்பு கண்ணோட்டம்",
        "overview_body": "'{filename}' இல் {rows} வரிசைகள் மற்றும் {cols} நெடுவரிசைகள் உள்ளன (வகைகள்: {cats}; எண் நெடுவரிசைகள்: {nums}).",
        "period": "தேதி வரம்பு: {min_d} முதல் {max_d} வரை ({days} நாட்கள்).",
        "kpi_title": "முக்கிய செயல்திறன் குறிகாட்டிகள் (KPIs)",
        "no_kpis": "நிலையான வருவாய்/விற்பனை KPIகள் கண்டறியப்படவில்லை.",
        "col_title": "நெடுவரிசை விவரங்கள்",
        "quality_title": "தரவு தரம்",
        "quality_clean": "தரவுத்தொகுப்பில் 0 விடுபட்ட மதிப்புகள் மற்றும் 0 நகல் வரிசைகள் உள்ளன — பகுப்பாய்விற்கு தயாராக உள்ளது.",
        "quality_issues": "{missing} விடுபட்ட மதிப்புகள் ({missing_pct}%) மற்றும் {dups} நகல் வரிசைகள் உள்ளன{cols_part}.",
        "insights_title": "முக்கிய நுண்ணறிவுகள்",
        "charts_title": "பரிந்துரைக்கப்பட்ட விளக்கப்படங்கள்",
        "no_charts": "விளக்கப்பட பரிந்துரைகள் எதுவும் இல்லை.",
        "forecast_title": "முன்னறிவிப்பு மற்றும் போக்கு வழிகாட்டுதல்",
        "forecast_body": "{rows} பதிவுகளின் அடிப்படையில்{period_part} செயல்திறன் {anchor} மூலம் வழிநடத்தப்படுகிறது. முன்னணி பிரிவுகளை விரிவாக்குவது வளர்ச்சியை அதிகரிக்கும்.",
        "solutions_title": "பரிந்துரைக்கப்பட்ட தீர்வுகள் & செயல் திட்டம்",
        "sol_clean_missing": "• தரவு சுத்திகரிப்பு தீர்வு: துல்லியமான முடிவுகளுக்கு {missing} விடுபட்ட மதிப்புகளை ({cols}) சரிசெய்யவும்.",
        "sol_dedup": "• நகல் நீக்க தீர்வு: இரட்டிப்பு எண்ணிக்கையைத் தவிர்க்க {dups} நகல் வரிசைகளை நீக்கவும்.",
        "sol_segment": "• பிரிவு மேம்பாட்டு தீர்வு ('{col}'): '{top}' ({top_pct}%) முன்னணியில் உள்ளது, '{low}' ({low_pct}%) பின்தங்கியுள்ளது. '{top}' உத்திகளை '{low}' இல் செயல்படுத்தவும்.",
        "sol_variance": "• மதிப்பு பரவல் தீர்வு ('{col}'): மதிப்புகள் {min_v} முதல் {max_v} வரை (சராசரி {mean_v}). வாடிக்கையாளர்களைப் பிரித்து விலை நிர்ணயம் செய்யுங்கள்.",
        "sol_kpi": "• KPI கண்காணிப்பு தீர்வு: {kpis} ஆகியவற்றை வாரந்தோறும் கண்காணிக்கவும்.",
        "sol_default": "• மேம்பாட்டு தீர்வு: தரவு சுத்தமாக உள்ளது. புதிய வாய்ப்புகளைக் கண்டறிய பரிந்துரைக்கப்பட்ட விளக்கப்படங்களைப் பார்க்கவும்.",
        "top_item": "சிறந்த {label} '{val}' ('{col}' இலிருந்து).",
        "top_missing": "தொடர்புடைய நெடுவரிசை இல்லாததால் சிறந்த {label} கிடைக்கவில்லை.",
        "num_stat": "• எண் '{col}': {cnt} மதிப்புகள் | குறைந்தபட்சம்={min_v}, இடைநிலை={med_v}, சராசரி={mean_v}, அதிகபட்சம்={max_v}.",
        "cat_stat": "• வகை '{col}' ({uniq} தனித்துவம்): {top_str}.",
    },
    "te": {
        "overview_title": "డేటాసెట్ అవలోకనం",
        "overview_body": "'{filename}' లో {rows} వరుసలు మరియు {cols} నిలువు వరుసలు ఉన్నాయి (వర్గాలు: {cats}; సంఖ్యలు: {nums}).",
        "period": "తేదీ వ్యవధి: {min_d} నుండి {max_d} వరకు ({days} రోజులు).",
        "kpi_title": "కీలక పనితీరు సూచికలు (KPIs)",
        "no_kpis": "ప్రామాణిక ఆదాయ/అమ్మకాల KPIలు కనుగొనబడలేదు.",
        "col_title": "నిలువు వరుసల వివరాలు",
        "quality_title": "డేటా నాణ్యత",
        "quality_clean": "డేటాసెట్‌లో 0 ఖాళీ విలువలు మరియు 0 నకిలీ వరుసలు ఉన్నాయి — విశ్లేషణకు సిద్ధంగా ఉంది.",
        "quality_issues": "{missing} ఖాళీ విలువలు ({missing_pct}%) మరియు {dups} నకిలీ వరుసలు ఉన్నాయి{cols_part}.",
        "insights_title": "ముఖ్య అంతర్దృష్టులు",
        "charts_title": "సిఫార్సు చేసిన చార్ట్‌లు",
        "no_charts": "చార్ట్ సిఫార్సులు అందుబాటులో లేవు.",
        "forecast_title": "భవిష్యత్ అంచనా & ట్రెండ్",
        "forecast_body": "{rows} రికార్డుల ఆధారంగా{period_part} పనితీరు {anchor} పై ఆధారపడి ఉంది. బలమైన విభాగాలను విస్తరించడం మెరుగైన వృద్ధిని ఇస్తుంది.",
        "solutions_title": "సూచించిన పరిష్కారాలు & కార్యాచరణ ప్రణాళిక",
        "sol_clean_missing": "• డేటా శుభ్రపరిచే పరిష్కారం: ఖచ్చితమైన గణనల కోసం {missing} ఖాళీ విలువలను ({cols}) సరిచేయండి.",
        "sol_dedup": "• నకిలీ తొలగింపు పరిష్కారం: {dups} నకిలీ వరుసలను తొలగించండి.",
        "sol_segment": "• విభాగ అభివృద్ధి పరిష్కారం ('{col}'): '{top}' ({top_pct}%) ముందంజలో ఉంది, '{low}' ({low_pct}%) వెనుకబడి ఉంది. '{top}' వ్యూహాలను '{low}' లో అమలు చేయండి.",
        "sol_variance": "• విలువ వ్యత్యాస పరిష్కారం ('{col}'): విలువలు {min_v} నుండి {max_v} (సగటు {mean_v}) వరకు ఉన్నాయి. అధిక మరియు తక్కువ విలువ ఆర్డర్లను వేరు చేసి విశ్లేషించండి.",
        "sol_kpi": "• KPI పర్యవేక్షణ పరిష్కారం: {kpis} ను క్రమం తప్పకుండా ట్రాక్ చేయండి.",
        "sol_default": "• మెరుగుదల పరిష్కారం: డేటా శుభ్రంగా ఉంది. వృద్ధి అవకాశాల కోసం సిఫార్సు చేసిన చార్ట్‌లను పరిశీలించండి.",
        "top_item": "అగ్ర {label} '{val}' ('{col}' నుండి).",
        "top_missing": "సంబంధిత నిలువు వరుస లేనందున అగ్ర {label} అందుబాటులో లేదు.",
        "num_stat": "• సంఖ్యా '{col}': {cnt} విలువలు | కనిష్టం={min_v}, మధ్యస్థం={med_v}, సగటు={mean_v}, గరిష్టం={max_v}.",
        "cat_stat": "• వర్గం '{col}' ({uniq} ప్రత్యేక): {top_str}.",
    },
    "mr": {
        "overview_title": "डेटासेट आढावा",
        "overview_body": "'{filename}' मध्ये {rows} ओळी आणि {cols} स्तंभ आहेत (वर्ग: {cats}; संख्यात्मक स्तंभ: {nums}).",
        "period": "तारीख कालावधी: {min_d} ते {max_d} ({days} दिवस).",
        "kpi_title": "मुख्य कार्यप्रदर्शन निर्देशक (KPIs)",
        "no_kpis": "या डेटासेटमध्ये मानक महसूल/विक्री KPI आढळले नाहीत.",
        "col_title": "स्तंभ तपशील",
        "quality_title": "डेटा गुणवत्ता",
        "quality_clean": "डेटासेटमध्ये 0 गहाळ मूल्ये आणि 0 डुप्लिकेट ओळी आहेत — विश्लेषणासाठी तयार आहे.",
        "quality_issues": "{missing} गहाळ मूल्ये ({missing_pct}%) आणि {dups} डुप्लिकेट ओळी आढळल्या{cols_part}.",
        "insights_title": "मुख्य अंतर्दृष्टी",
        "charts_title": "शिफारस केलेले चार्ट",
        "no_charts": "या डेटासेटसाठी चार्ट शिफारसी उपलब्ध नाहीत.",
        "forecast_title": "भविष्यकालीन अंदाज आणि दिशा",
        "forecast_body": "{rows} नोंदींच्या आधारे{period_part} कामगिरी {anchor} वर आधारित आहे. आघाडीच्या विभागांचा विस्तार केल्यास जलद वाढ होईल.",
        "solutions_title": "शिफारस केलेले उपाय आणि कृती आराखडा",
        "sol_clean_missing": "• डेटा स्वच्छता उपाय: अचूक बेरीज आणि सरासरीसाठी {missing} गहाळ मूल्ये ({cols}) दुरुस्त करा.",
        "sol_dedup": "• डुप्लिकेट काढण्याचा उपाय: दुहेरी मोजणी टाळण्यासाठी {dups} डुप्लिकेट ओळी काढा.",
        "sol_segment": "• विभाग वाढ उपाय ('{col}'): '{top}' ({top_pct}%) आघाडीवर आहे तर '{low}' ({low_pct}%) मागे आहे. '{top}' ची रणनीती '{low}' मध्ये वापरा.",
        "sol_variance": "• मूल्य तफावत उपाय ('{col}'): मूल्ये {min_v} ते {max_v} (सरासरी {mean_v}) आहेत. उच्च आणि कमी मूल्याच्या ग्राहकांचे विभाजन करा.",
        "sol_kpi": "• KPI निरीक्षण उपाय: {kpis} वर नियमित लक्ष ठेवा.",
        "sol_default": "• सुधारणा उपाय: डेटा स्वच्छ आहे. नवीन संधी शोधण्यासाठी शिफारस केलेले चार्ट पहा.",
        "top_item": "सर्वोत्तम {label} '{val}' आहे ('{col}' मधून).",
        "top_missing": "संबंधित स्तंभ नसल्यामुळे सर्वोत्तम {label} उपलब्ध नाही.",
        "num_stat": "• संख्यात्मक '{col}': {cnt} मूल्ये | किमान={min_v}, मध्य={med_v}, सरासरी={mean_v}, कमाल={max_v}.",
        "cat_stat": "• वर्ग '{col}' ({uniq} अद्वितीय): {top_str}.",
    },
}


STAT_LABELS = {
    "en": {"total": "total", "avg": "avg", "average": "average", "median": "median", "min": "min", "max": "max", "std": "std", "records": "records", "count": "count", "features": "fields"},
    "hi": {"total": "कुल", "avg": "औसत", "average": "औसत", "median": "माध्यिका", "min": "न्यूनतम", "max": "अधिकतम", "std": "मानक विचलन", "records": "रिकॉर्ड", "count": "गिनती", "features": "कॉलम"},
    "kn": {"total": "ಒಟ್ಟು", "avg": "ಸರಾಸರಿ", "average": "ಸರಾಸರಿ", "median": "ಮಧ್ಯಮ", "min": "ಕನಿಷ್ಠ", "max": "ಗರಿಷ್ಠ", "std": "ವ್ಯತ್ಯಾಸ", "records": "ದಾಖಲೆಗಳು", "count": "ಎಣಿಕೆ", "features": "ಕಾಲಂಗಳು"},
    "ta": {"total": "மொத்தம்", "avg": "சராசரி", "average": "சராசரி", "median": "இடைநிலை", "min": "குறைந்தபட்சம்", "max": "அதிகபட்சம்", "std": "விலகல்", "records": "பதிவுகள்", "count": "எண்ணிக்கை", "features": "நெடுவரிசைகள்"},
    "te": {"total": "మొత్తం", "avg": "సగటు", "average": "సగటు", "median": "మధ్యస్థం", "min": "కనిష్టం", "max": "గరిష్టం", "std": "విచలనం", "records": "రికార్డులు", "count": "లెక్క", "features": "నిలువు వరుసలు"},
    "mr": {"total": "एकूण", "avg": "सरासरी", "average": "सरासरी", "median": "मध्य", "min": "किमान", "max": "कमाल", "std": "विचलन", "records": "नोंदी", "count": "संख्या", "features": "स्तंभ"},
}

STRENGTH_LABELS = {
    "en": {"strong": "strong", "moderate": "moderate", "weak": "weak"},
    "hi": {"strong": "मज़बूत", "moderate": "मध्यम", "weak": "कमज़ोर"},
    "kn": {"strong": "ಬಲವಾದ", "moderate": "ಮಧ್ಯಮ", "weak": "ದುರ್ಬಲ"},
    "ta": {"strong": "வலுவான", "moderate": "மிதமான", "weak": "பலவீனமான"},
    "te": {"strong": "బలమైన", "moderate": "మధ్యస్థ", "weak": "బలహీనమైన"},
    "mr": {"strong": "मजबूत", "moderate": "मध्यम", "weak": "कमकुवत"},
}


USD_TO_INR_RATE = 84

_MONETARY_KEYWORDS = [
    "revenue",
    "sales",
    "amount",
    "price",
    "order_value",
    "profit",
    "cost",
    "income",
    "budget",
    "spend",
]


def _normalize_currency(currency: str = "USD") -> str:
    return "INR" if str(currency or "USD").strip().upper() == "INR" else "USD"


def _is_monetary_name(name: str = "") -> bool:
    s = str(name or "").lower()
    if not s:
        return False
    if any(skip in s for skip in ["%", "pct", "percentage", "margin", "order_id", "total_orders"]):
        return False
    return any(kw in s for kw in _MONETARY_KEYWORDS)


def _fmt(val: Any) -> str:
    if isinstance(val, float):
        return f"{val:,.2f}"
    if isinstance(val, int):
        return f"{val:,}"
    return str(val)


def _fmt_metric_value(val: Any, name: str = "", currency: str = "USD") -> str:
    if isinstance(val, (int, float)) and not isinstance(val, bool) and _is_monetary_name(name):
        curr = _normalize_currency(currency)
        converted = float(val) * USD_TO_INR_RATE if curr == "INR" else float(val)
        symbol = "₹" if curr == "INR" else "$"
        return f"{symbol}{converted:,.2f}"
    return _fmt(val)


def _fmt_kpi_value(kpi: Dict[str, Any], currency: str = "USD") -> str:
    val = kpi.get("value")
    if kpi.get("kpi_type", "numeric") != "numeric" or not isinstance(val, (int, float)):
        return _fmt(val)
    col_hint = f"{kpi.get('key', '')} {kpi.get('label', '')} {kpi.get('source_column', '')}"
    return _fmt_metric_value(val, col_hint, currency)


FOCUSED_TEXT = {
    "en": {
        "row_count": "Your file '{filename}' contains {rows} records.",
        "col_list": "Your file '{filename}' tracks {cols} details per record: {col_details}.",
        "filter_header": "In {filters} ({rows} entries, {share}% of your data):",
        "filter_empty": "There are no entries matching {filters} in '{filename}'.",
        "rank_header": "{dir_label} {group} by {metric}:",
        "dir_highest": "Top performing",
        "dir_lowest": "Lowest performing",
        "trend_header": "How {metric} changed over {periods} periods ({first_p} to {last_p}):",
        "trend_change": "• Overall shift from {first_p} ({first_v}) to {last_p} ({last_v}): {pct}%.",
        "trend_peak_low": "• Best period: {peak_p} ({peak_v}) | Slowest period: {low_p} ({low_v}).",
        "corr_line": "• '{a}' and '{b}' have a {strength} relationship (r = {r}), showing how closely they move together.",
        "outlier_line": "In '{col}', most entries fall naturally between {low} and {high}, while {cnt} of {total} entries stand out as unusual extremes.",
        "outlier_range": "Those unusual values fall between {min_v} and {max_v} — worth checking if they are bulk orders or entry mistakes.",
        "missing_clean": "Good news: '{filename}' has 0 missing values, so all numbers are complete.",
        "missing_found": "Found {missing} missing entries ({pct}% of data) in {cols}. Filling or reviewing these will keep totals accurate.",
        "dup_clean": "Good news: '{filename}' has 0 duplicate rows.",
        "dup_found": "Found {dups} duplicate rows in '{filename}'. Removing duplicates will prevent double-counting.",
        "unmatched": "Could not find '{filename}' values matching that exact phrase. Available columns: {cols}.",
        "profit_line": "Estimated Profit ({rev_col} - {cost_col}): {total_profit} total (avg {avg_profit} per entry, {margin}% margin).",
        "orders_line": "Total Orders / Transactions in '{filename}': {count} (from '{source}').",
        "orders_unique": "Unique Order IDs: {uniq}.",
    },
    "hi": {
        "row_count": "'{filename}' में {rows} पंक्तियाँ हैं।",
        "col_list": "'{filename}' में {cols} स्तंभ हैं: {col_details}।",
        "filter_header": "{filters} के लिए परिणाम ({rows} पंक्तियाँ, डेटासेट का {share}%):",
        "filter_empty": "'{filename}' में {filters} के लिए कोई पंक्ति नहीं मिली।",
        "rank_header": "{metric} के अनुसार {dir_label} {group}:",
        "dir_highest": "शीर्ष / अधिकतम",
        "dir_lowest": "न्यूनतम",
        "trend_header": "{metric} का समय रुझान ({periods} अवधि, {first_p} से {last_p}):",
        "trend_change": "• {first_p} ({first_v}) से {last_p} ({last_v}) तक बदलाव: {pct}%।",
        "trend_peak_low": "• उच्चतम: {peak_p} ({peak_v}) | न्यूनतम: {low_p} ({low_v})।",
        "corr_line": "• '{a}' और '{b}' के बीच सहसंबंध: r = {r} ({strength})।",
        "outlier_line": "'{col}' में आउटलायर जांच: {total} में से {cnt} मान सामान्य सीमा ({low} से {high}) से बाहर हैं।",
        "outlier_range": "आउटलायर मान {min_v} से {max_v} तक हैं।",
        "missing_clean": "'{filename}' में कोई खाली (missing) मान नहीं है।",
        "missing_found": "{missing} खाली मान ({pct}%) मिले: {cols}।",
        "dup_clean": "'{filename}' में 0 डुप्लिकेट पंक्तियाँ हैं।",
        "dup_found": "'{filename}' में {dups} डुप्लिकेट पंक्तियाँ मिलीं।",
        "unmatched": "'{filename}' में इस प्रश्न से मेल खाने वाला मान या कॉलम नहीं मिला। उपलब्ध कॉलम: {cols}।",
        "profit_line": "अनुमानित लाभ ({rev_col} - {cost_col}): कुल {total_profit} (औसत {avg_profit}, लाभ मार्जिन {margin}%)।",
        "orders_line": "'{filename}' में कुल ऑर्डर / लेनदेन: {count} ('{source}' से)।",
        "orders_unique": "अद्वितीय ऑर्डर आईडी: {uniq}।",
    },
    "kn": {
        "row_count": "'{filename}' ನಲ್ಲಿ {rows} ಸಾಲುಗಳು ಇವೆ.",
        "col_list": "'{filename}' ನಲ್ಲಿ {cols} ಕಾಲಂಗಳು ಇವೆ: {col_details}.",
        "filter_header": "{filters} ಫಲಿತಾಂಶ ({rows} ಸಾಲುಗಳು, ಡೇಟಾಸೆಟ್‌ನ {share}%):",
        "filter_empty": "'{filename}' ನಲ್ಲಿ {filters} ಗೆ ಯಾವುದೇ ಸಾಲುಗಳು ಕಂಡುಬಂದಿಲ್ಲ.",
        "rank_header": "{metric} ಪ್ರಕಾರ {dir_label} {group}:",
        "dir_highest": "ಗರಿಷ್ಠ",
        "dir_lowest": "ಕನಿಷ್ಠ",
        "trend_header": "{metric} ಸಮಯದ ಪ್ರವೃತ್ತಿ ({periods} ಅವಧಿಗಳು, {first_p} ರಿಂದ {last_p}):",
        "trend_change": "• {first_p} ({first_v}) ರಿಂದ {last_p} ({last_v}) ಗೆ ಬದಲಾವಣೆ: {pct}%.",
        "trend_peak_low": "• ಗರಿಷ್ಠ: {peak_p} ({peak_v}) | ಕನಿಷ್ಠ: {low_p} ({low_v}).",
        "corr_line": "• '{a}' ಮತ್ತು '{b}' ನಡುವಿನ ಸಂಬಂಧ: r = {r} ({strength}).",
        "outlier_line": "'{col}' ನಲ್ಲಿ ಔಟ್‌ಲೈಯರ್ ಪರಿಶೀಲನೆ: {total} ರಲ್ಲಿ {cnt} ಮೌಲ್ಯಗಳು ಸಾಮಾನ್ಯ ವ್ಯಾಪ್ತಿಯ ({low} ರಿಂದ {high}) ಹೊರಗಿವೆ.",
        "outlier_range": "ಔಟ್‌ಲೈಯರ್ ಮೌಲ್ಯಗಳು {min_v} ರಿಂದ {max_v} ವರೆಗೆ ಇವೆ.",
        "missing_clean": "'{filename}' ನಲ್ಲಿ ಯಾವುದೇ ಖಾಲಿ ಮೌಲ್ಯಗಳಿಲ್ಲ.",
        "missing_found": "{missing} ಖಾಲಿ ಮೌಲ್ಯಗಳು ({pct}%) ಕಂಡುಬಂದಿವೆ: {cols}.",
        "dup_clean": "'{filename}' ನಲ್ಲಿ 0 ನಕಲಿ ಸಾಲುಗಳು ಇವೆ.",
        "dup_found": "'{filename}' ನಲ್ಲಿ {dups} ನಕಲಿ ಸಾಲುಗಳು ಕಂಡುಬಂದಿವೆ.",
        "unmatched": "'{filename}' ನಲ್ಲಿ ಈ ಪ್ರಶ್ನೆಗೆ ಹೊಂದುವ ಮೌಲ್ಯ ಕಂಡುಬಂದಿಲ್ಲ. ಲಭ್ಯವಿರುವ ಕಾಲಂಗಳು: {cols}.",
        "profit_line": "ಅಂದಾಜು ಲಾಭ ({rev_col} - {cost_col}): ಒಟ್ಟು {total_profit} (ಸರಾಸರಿ {avg_profit}, ಲಾಭದ ಅಂಚು {margin}%).",
        "orders_line": "'{filename}' ನಲ್ಲಿ ಒಟ್ಟು ಆರ್ಡರ್‌ಗಳು: {count} ('{source}' ನಿಂದ).",
        "orders_unique": "ವಿಭಿನ್ನ ಆರ್ಡರ್ ಐಡಿಗಳು: {uniq}.",
    },
    "ta": {
        "row_count": "'{filename}' இல் {rows} வரிசைகள் உள்ளன.",
        "col_list": "'{filename}' இல் {cols} நெடுவரிசைகள் உள்ளன: {col_details}.",
        "filter_header": "{filters} முடிவு ({rows} வரிசைகள், தரவின் {share}%):",
        "filter_empty": "'{filename}' இல் {filters} க்கான வரிசைகள் எதுவும் இல்லை.",
        "rank_header": "{metric} அடிப்படையில் {dir_label} {group}:",
        "dir_highest": "அதிகபட்ச",
        "dir_lowest": "குறைந்தபட்ச",
        "trend_header": "{metric} காலப் போக்கு ({periods} காலகட்டங்கள், {first_p} முதல் {last_p}):",
        "trend_change": "• {first_p} ({first_v}) இலிருந்து {last_p} ({last_v}) மாற்றம்: {pct}%.",
        "trend_peak_low": "• உச்சம்: {peak_p} ({peak_v}) | குறைந்தபட்சம்: {low_p} ({low_v}).",
        "corr_line": "• '{a}' மற்றும் '{b}' தொடர்பு: r = {r} ({strength}).",
        "outlier_line": "'{col}' அவுட்லையர் சோதனை: {total} இல் {cnt} மதிப்புகள் சாதாரண வரம்பிற்கு ({low} முதல் {high}) வெளியே உள்ளன.",
        "outlier_range": "அவுட்லையர் மதிப்புகள் {min_v} முதல் {max_v} வரை உள்ளன.",
        "missing_clean": "'{filename}' இல் விடுபட்ட மதிப்புகள் இல்லை (0).",
        "missing_found": "{missing} விடுபட்ட மதிப்புகள் ({pct}%) கண்டறியப்பட்டன: {cols}.",
        "dup_clean": "'{filename}' இல் 0 நகல் வரிசைகள் உள்ளன.",
        "dup_found": "'{filename}' இல் {dups} நகல் வரிசைகள் உள்ளன.",
        "unmatched": "'{filename}' இல் இந்தக் கேள்விக்கு பொருந்தும் மதிப்பு கிடைக்கவில்லை. உள்ள நெடுவரிசைகள்: {cols}.",
        "profit_line": "மதிப்பிடப்பட்ட லாபம் ({rev_col} - {cost_col}): மொத்தம் {total_profit} (சராசரி {avg_profit}, லாப வரம்பு {margin}%).",
        "orders_line": "'{filename}' இல் மொத்த ஆர்டர்கள்: {count} ('{source}' இலிருந்து).",
        "orders_unique": "தனித்துவமான ஆர்டர் ஐடிகள்: {uniq}.",
    },
    "te": {
        "row_count": "'{filename}' లో {rows} వరుసలు ఉన్నాయి.",
        "col_list": "'{filename}' లో {cols} నిలువు వరుసలు ఉన్నాయి: {col_details}.",
        "filter_header": "{filters} ఫలితం ({rows} వరుసలు, డేటాసెట్‌లో {share}%):",
        "filter_empty": "'{filename}' లో {filters} కోసం వరుసలు లేవు.",
        "rank_header": "{metric} ఆధారంగా {dir_label} {group}:",
        "dir_highest": "అత్యధిక",
        "dir_lowest": "అత్యల్ప",
        "trend_header": "{metric} కాల ధోరణి ({periods} కాలాలు, {first_p} నుండి {last_p}):",
        "trend_change": "• {first_p} ({first_v}) నుండి {last_p} ({last_v}) మార్పు: {pct}%.",
        "trend_peak_low": "• గరిష్టం: {peak_p} ({peak_v}) | కనిష్టం: {low_p} ({low_v}).",
        "corr_line": "• '{a}' మరియు '{b}' సహసంబంధం: r = {r} ({strength}).",
        "outlier_line": "'{col}' అవుట్‌లయర్ తనిఖీ: {total} లో {cnt} విలువలు సాధారణ పరిధి ({low} నుండి {high}) వెలుపల ఉన్నాయి.",
        "outlier_range": "అవుట్‌లయర్ విలువలు {min_v} నుండి {max_v} వరకు ఉన్నాయి.",
        "missing_clean": "'{filename}' లో ఖాళీ విలువలు లేవు (0).",
        "missing_found": "{missing} ఖాళీ విలువలు ({pct}%) కనుగొనబడ్డాయి: {cols}.",
        "dup_clean": "'{filename}' లో 0 నకిలీ వరుసలు ఉన్నాయి.",
        "dup_found": "'{filename}' లో {dups} నకిలీ వరుసలు ఉన్నాయి.",
        "unmatched": "'{filename}' లో ఈ ప్రశ్నకు సరిపోయే విలువ కనుగొనబడలేదు. ఉన్న నిలువు వరుసలు: {cols}.",
        "profit_line": "అంచనా లాభం ({rev_col} - {cost_col}): మొత్తం {total_profit} (సగటు {avg_profit}, లాభ మార్జిన్ {margin}%).",
        "orders_line": "'{filename}' లో మొత్తం ఆర్డర్లు: {count} ('{source}' నుండి).",
        "orders_unique": "ప్రత్యేక ఆర్డర్ ఐడీలు: {uniq}.",
    },
    "mr": {
        "row_count": "'{filename}' मध्ये {rows} ओळी आहेत.",
        "col_list": "'{filename}' मध्ये {cols} स्तंभ आहेत: {col_details}.",
        "filter_header": "{filters} साठी निकाल ({rows} ओळी, डेटासेटच्या {share}%):",
        "filter_empty": "'{filename}' मध्ये {filters} साठी ओळी आढळल्या नाहीत.",
        "rank_header": "{metric} नुसार {dir_label} {group}:",
        "dir_highest": "सर्वाधिक",
        "dir_lowest": "किमान",
        "trend_header": "{metric} वेळेचा कल ({periods} कालावधी, {first_p} ते {last_p}):",
        "trend_change": "• {first_p} ({first_v}) ते {last_p} ({last_v}) बदल: {pct}%.",
        "trend_peak_low": "• उच्चांक: {peak_p} ({peak_v}) | किमान: {low_p} ({low_v}).",
        "corr_line": "• '{a}' आणि '{b}' मधील सहसंबंध: r = {r} ({strength}).",
        "outlier_line": "'{col}' आउटलायर तपासणी: {total} पैकी {cnt} मूल्ये सामान्य मर्यादेबाहेर ({low} ते {high}) आहेत.",
        "outlier_range": "आउटलायर मूल्ये {min_v} ते {max_v} दरम्यान आहेत.",
        "missing_clean": "'{filename}' मध्ये गहाळ मूल्ये नाहीत (0).",
        "missing_found": "{missing} गहाळ मूल्ये ({pct}%) आढळली: {cols}.",
        "dup_clean": "'{filename}' मध्ये 0 डुप्लिकेट ओळी आहेत.",
        "dup_found": "'{filename}' मध्ये {dups} डुप्लिकेट ओळी आढळल्या.",
        "unmatched": "'{filename}' मध्ये या प्रश्नाशी जुळणारे मूल्य सापडले नाही. उपलब्ध स्तंभ: {cols}.",
        "profit_line": "अंदाजित नफा ({rev_col} - {cost_col}): एकूण {total_profit} (सरासरी {avg_profit}, नफा मार्जिन {margin}%).",
        "orders_line": "'{filename}' मधील एकूण ऑर्डर्स: {count} ('{source}' मधून).",
        "orders_unique": "स्वतंत्र ऑर्डर आयडी: {uniq}.",
    },
}


def _ask_gemini(
    question: str,
    analytics: Dict[str, Any],
    query_facts: Dict[str, Any],
    recent_history: Optional[List[ChatHistory]] = None,
    language: str = "en",
    currency: str = "USD",
) -> Optional[str]:
    """
    Calls Google Gemini API using the backend-only GEMINI_API_KEY environment variable,
    grounding the prompt in computed dataset analytics and direct query calculations.
    """
    _load_project_env()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key_here":
        return None

    curr = _normalize_currency(currency)
    context_payload = {
        "filename": analytics.get("filename"),
        "display_currency": curr,
        "usd_to_inr_rate": USD_TO_INR_RATE,
        "row_count": analytics.get("row_count"),
        "column_count": analytics.get("column_count"),
        "duplicate_rows": analytics.get("duplicate_rows"),
        "missing_values": analytics.get("missing_values"),
        "numeric_columns": analytics.get("numeric_columns", []),
        "categorical_columns": analytics.get("categorical_columns", []),
        "date_columns": analytics.get("date_columns", []),
        "date_summary": analytics.get("date_summary", []),
        "kpis": analytics.get("kpis", []),
        "numeric_statistics": analytics.get("numeric_statistics", []),
        "categorical_information": analytics.get("categorical_information", []),
        "direct_query_calculations": query_facts,
    }

    history_block = ""
    if recent_history:
        turns = "\n".join(
            f"User: {h.question}\nAssistant: {h.answer}"
            for h in reversed(recent_history)
        )
        history_block = f"\n\nRecent Conversation:\n{turns}"

    target_lang = LANGUAGE_NAMES.get((language or "en").lower(), "English")
    currency_rule = (
        f"Format ALL monetary amounts in INR (₹) by multiplying dataset USD amounts by {USD_TO_INR_RATE}. Do NOT multiply counts, orders, quantities, or percentages."
        if curr == "INR"
        else "Format ALL monetary amounts in USD ($). Do NOT add currency symbols to counts, orders, quantities, or percentages."
    )

    system_prompt = (
        "You are GenBI, a helpful, friendly Business Intelligence AI Assistant built for non-technical users. "
        f"IMPORTANT: Respond naturally and completely in {target_lang}. "
        f"CURRENCY RULE: {currency_rule} "
        "RESPONSE STYLE RULES:\n"
        "1. Write in clear, simple, everyday language that any non-technical user or business beginner can understand immediately. Avoid technical/statistical jargon unless asked.\n"
        "2. Answer whatever prompt the user asks accurately — whether it is about the uploaded dataset, a business strategy or decision, a presentation/report summary, or a general conceptual question.\n"
        "3. When explaining a finding or giving a solution, briefly explain WHY it matters and give clear, practical action steps.\n"
        "4. Stay focused on what the user asked — do NOT dump unrelated column lists or boilerplate menus.\n"
        "5. Whenever referring to numbers from the uploaded dataset, use ONLY the exact values from Dataset Context and 'direct_query_calculations'. Never invent dataset numbers.\n\n"
        f"Uploaded Dataset Context:\n{json.dumps(context_payload, default=str)}"
        f"{history_block}"
    )

    body = {
        "contents": [
            {
                "role": "user",
                "parts": [{"text": f"{system_prompt}\n\nUser Prompt: {question}"}],
            }
        ],
        "generationConfig": {
            "temperature": 0.3,
            "maxOutputTokens": 900,
        },
    }

    try:
        with httpx.Client(timeout=25.0) as client:
            for model in GEMINI_MODELS:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
                resp = client.post(
                    url,
                    headers={
                        "Content-Type": "application/json",
                        "x-goog-api-key": api_key,
                    },
                    json=body,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates") or []
                    if not candidates:
                        continue
                    parts = candidates[0].get("content", {}).get("parts") or []
                    text = "".join(p.get("text", "") for p in parts).strip()
                    if text:
                        return text
                elif resp.status_code not in (404, 429, 500, 503):
                    return None
        return None
    except Exception:
        return None


def _build_solutions_lines(
    analytics: Dict[str, Any],
    L: Dict[str, str],
    lang: str = "en",
    currency: str = "USD",
) -> List[str]:
    missing = analytics.get("missing_values", {})
    total_missing = missing.get("total_missing_cells", 0)
    by_col = missing.get("by_column", {})
    duplicate_rows = analytics.get("duplicate_rows", 0)
    cat_info: List[Dict[str, Any]] = analytics.get("categorical_information", [])
    numeric_stats: List[Dict[str, Any]] = analytics.get("numeric_statistics", [])
    kpis: List[Dict[str, Any]] = analytics.get("kpis", [])

    solutions: List[str] = []

    if total_missing > 0:
        worst_cols = ", ".join(
            [
                f"'{c}' ({cnt})"
                for c, cnt in sorted(by_col.items(), key=lambda x: x[1], reverse=True)
                if cnt > 0
            ][:3]
        )
        solutions.append(L["sol_clean_missing"].format(missing=f"{total_missing:,}", cols=worst_cols or "affected columns"))

    if duplicate_rows > 0:
        solutions.append(L["sol_dedup"].format(dups=f"{duplicate_rows:,}"))

    for cat in cat_info[:2]:
        vals = cat.get("top_values", [])
        if len(vals) >= 2 and vals[0]["percentage"] > vals[-1]["percentage"]:
            top = vals[0]
            low = vals[-1]
            solutions.append(
                L["sol_segment"].format(
                    col=cat["column"],
                    top=top["value"],
                    top_pct=top["percentage"],
                    low=low["value"],
                    low_pct=low["percentage"],
                )
            )

    high_var = next(
        (s for s in numeric_stats if s.get("mean") and s.get("std") and s["mean"] > 0 and s["std"] > s["mean"] * 0.75),
        None,
    )
    if high_var:
        hcol = high_var["column"]
        solutions.append(
            L["sol_variance"].format(
                col=hcol,
                min_v=_fmt_metric_value(high_var["min"], hcol, currency),
                max_v=_fmt_metric_value(high_var["max"], hcol, currency),
                mean_v=_fmt_metric_value(high_var["mean"], hcol, currency),
            )
        )

    if kpis:
        kpi_txt = ", ".join(f"{_kpi_label(k, lang)}={_fmt_kpi_value(k, currency)}" for k in kpis[:3])
        solutions.append(L["sol_kpi"].format(kpis=kpi_txt))

    if not solutions:
        solutions.append(L["sol_default"])

    return solutions


def _build_focused_solutions(
    q: str,
    analytics: Dict[str, Any],
    query_facts: Dict[str, Any],
    L: Dict[str, str],
    lang: str,
    currency: str = "USD",
) -> List[str]:
    """Builds solutions focused strictly on the problem, column, or segment asked about."""
    missing = analytics.get("missing_values", {})
    total_missing = missing.get("total_missing_cells", 0)
    by_col = missing.get("by_column", {})
    duplicate_rows = analytics.get("duplicate_rows", 0)
    cat_info: List[Dict[str, Any]] = analytics.get("categorical_information", [])

    solutions: List[str] = []

    if any(w in q for w in ["missing", "null", "empty", "nan", "clean"]):
        if total_missing > 0:
            worst_cols = ", ".join(
                [
                    f"'{c}' ({cnt})"
                    for c, cnt in sorted(by_col.items(), key=lambda x: x[1], reverse=True)
                    if cnt > 0
                ][:3]
            )
            solutions.append(L["sol_clean_missing"].format(missing=f"{total_missing:,}", cols=worst_cols or "affected columns"))
        else:
            solutions.append(FOCUSED_TEXT[lang]["missing_clean"].format(filename=analytics.get("filename", "this dataset")))

    if "duplicate" in q:
        if duplicate_rows > 0:
            solutions.append(L["sol_dedup"].format(dups=f"{duplicate_rows:,}"))
        else:
            solutions.append(FOCUSED_TEXT[lang]["dup_clean"].format(filename=analytics.get("filename", "this dataset")))

    if solutions:
        return solutions

    # Filtered entity solution when a specific segment value (e.g., 'West' or 'Electronics') was named
    filtered = query_facts.get("filtered")
    if filtered and filtered.get("filters"):
        flt = filtered["filters"][0]
        col_name = flt["column"]
        seg_val = flt["value"]
        cat_match = next((c for c in cat_info if c.get("column") == col_name), None)
        top_vals = cat_match.get("top_values", []) if cat_match else []
        if top_vals:
            leader = top_vals[0]
            if str(leader["value"]).lower() != seg_val.lower():
                solutions.append(
                    L["sol_segment"].format(
                        col=col_name,
                        top=leader["value"],
                        top_pct=leader["percentage"],
                        low=seg_val,
                        low_pct=filtered["share_pct"],
                    )
                )
                return solutions

    # Segment / group-specific solution when a categorical dimension or comparison was queried
    groupby = query_facts.get("groupby")
    if groupby and len(groupby.get("items", [])) >= 2:
        items = groupby["items"]
        first_item = items[0]
        last_item = items[-1]
        if groupby.get("direction") == "lowest":
            low_item, top_item = first_item, last_item
        else:
            top_item, low_item = first_item, last_item
        solutions.append(
            L["sol_segment"].format(
                col=groupby["group_column"],
                top=top_item["name"],
                top_pct=top_item["share_pct"],
                low=low_item["name"],
                low_pct=low_item["share_pct"],
            )
        )
        return solutions

    # Fallback: concise general solution list (no dataset dump!)
    return _build_solutions_lines(analytics, L, lang, currency=currency)


def _match_asked_kpis(q: str, kpis: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    matched: List[Dict[str, Any]] = []
    for k in kpis:
        key_words = k.get("key", "").replace("_", " ").lower()
        label = k.get("label", "").lower()
        src = (k.get("source_column") or "").replace("_", " ").lower()
        key_tokens = [tok for tok in key_words.split() if tok]
        if label in q or key_words in q or (len(key_tokens) >= 2 and all(re.search(rf"\b{re.escape(tok)}\b", q) for tok in key_tokens)):
            matched.append(k)
        elif src and re.search(rf"\b{re.escape(src)}\b", q):
            if ("total" in q or "sum" in q) and k.get("key", "").startswith("total_"):
                matched.append(k)
            elif any(w in q for w in ["average", "avg", "mean"]) and k.get("key", "").startswith("average_"):
                matched.append(k)
            elif any(w in q for w in ["top", "best", "highest"]) and k.get("key", "").startswith("top_"):
                matched.append(k)
    return matched


def _is_whole_dataset_overview_request(q: str) -> bool:
    """Returns True when the user asks to explain/summarize the uploaded dataset simply."""
    dataset_nouns = ["dataset", "data set", "file", "csv", "excel", "table", "uploaded data", "this data", "everything", "uploaded"]
    overview_verbs = ["explain", "describe", "overview", "summarize", "summary", "about", "nontechnical", "non-technical", "non technical", "simple", "easy", "understand", "layman", "meaning", "what is", "beginner"]
    has_dataset_noun = any(n in q for n in dataset_nouns)
    has_overview_verb = any(v in q for v in overview_verbs)
    return (has_dataset_noun and has_overview_verb) or any(
        p in q for p in ["dataset overview", "dataset summary", "explain this dataset", "explain dataset", "explain uploaded dataset", "non-technical", "nontechnical", "non technical", "simple words", "easy language", "easy way"]
    )


def _format_metric_stats(
    stat: Dict[str, Any],
    q: str,
    L: Dict[str, str],
    lang: str = "en",
    col_total: Optional[float] = None,
    currency: str = "USD",
) -> str:
    col = stat["column"]
    S = STAT_LABELS.get(lang, STAT_LABELS["en"])
    parts: List[str] = []
    if any(w in q for w in ["total", "sum"]):
        total_val = col_total if col_total is not None else round(float(stat["mean"]) * float(stat["count"]), 2)
        parts.append(f"{S['total']}={_fmt_metric_value(total_val, col, currency)}")
    if any(w in q for w in ["average", "avg", "mean"]):
        parts.append(f"{S['average']}={_fmt_metric_value(stat['mean'], col, currency)}")
    if "median" in q:
        parts.append(f"{S['median']}={_fmt_metric_value(stat['median'], col, currency)}")
    if any(w in q for w in ["min", "minimum", "lowest", "smallest"]):
        parts.append(f"{S['min']}={_fmt_metric_value(stat['min'], col, currency)}")
    if any(w in q for w in ["max", "maximum", "highest", "largest"]):
        parts.append(f"{S['max']}={_fmt_metric_value(stat['max'], col, currency)}")
    if any(w in q for w in ["std", "deviation", "spread", "variance"]):
        parts.append(f"{S['std']}={_fmt_metric_value(stat['std'], col, currency)}")
    if parts:
        return f"'{col}': " + ", ".join(parts) + "."
    return L["num_stat"].format(
        col=col,
        cnt=f"{stat['count']:,}",
        min_v=_fmt_metric_value(stat["min"], col, currency),
        med_v=_fmt_metric_value(stat["median"], col, currency),
        mean_v=_fmt_metric_value(stat["mean"], col, currency),
        max_v=_fmt_metric_value(stat["max"], col, currency),
        std_v=_fmt_metric_value(stat["std"], col, currency),
    )


def _generate_rule_based_answer(
    question: str,
    analytics: Dict[str, Any],
    query_facts: Optional[Dict[str, Any]] = None,
    recent_history: Optional[List[ChatHistory]] = None,
    language: str = "en",
    currency: str = "USD",
) -> str:
    """
    Focused, data-backed multilingual QA engine:
    Answers ONLY the exact question or problem asked using real DataFrame query calculations
    and computed analytics—localized cleanly across all 6 supported languages and USD/INR.
    """
    lang = (language or "en").lower()
    if lang not in LANG_TEXT:
        lang = "en"
    curr = _normalize_currency(currency)
    L = LANG_TEXT[lang]
    F = FOCUSED_TEXT[lang]
    S = STAT_LABELS.get(lang, STAT_LABELS["en"])
    ST = STRENGTH_LABELS.get(lang, STRENGTH_LABELS["en"])
    facts = query_facts or {}

    q = normalize_multilingual_query(question)
    filename = analytics.get("filename", "this dataset")
    row_count = analytics.get("row_count", 0)
    column_count = analytics.get("column_count", 0)
    missing = analytics.get("missing_values", {})
    total_missing = missing.get("total_missing_cells", 0)
    missing_pct = missing.get("overall_missing_percentage", 0.0)
    duplicate_rows = analytics.get("duplicate_rows", 0)
    numeric_cols: List[str] = analytics.get("numeric_columns", [])
    categorical_cols: List[str] = analytics.get("categorical_columns", [])
    date_cols: List[str] = analytics.get("date_columns", [])
    date_summary: List[Dict[str, Any]] = analytics.get("date_summary", [])
    kpis: List[Dict[str, Any]] = analytics.get("kpis", [])
    numeric_stats: List[Dict[str, Any]] = analytics.get("numeric_statistics", [])
    cat_info: List[Dict[str, Any]] = analytics.get("categorical_information", [])
    charts: List[Dict[str, Any]] = analytics.get("chart_recommendations", [])

    matched_num_cols: List[str] = facts.get("matched_numeric_cols", [])
    matched_cat_cols: List[str] = facts.get("matched_categorical_cols", [])

    # Specific focused intents (using normalized multilingual tokens)
    wants_overview = _is_whole_dataset_overview_request(q)
    wants_rows = (
        "row_count" in q
        or any(p in q for p in ["how many row", "total row", "number of row", "how many record", "total record", "how many total row"])
    )
    wants_cols = (
        "col_list" in q
        or any(p in q for p in ["column name", "what are the column", "list column", "all column", "how many column", "schema", "features"])
    )
    wants_kpi_list = any(w in q for w in ["kpi", "all metric", "key metric", "performance indicator"])
    wants_missing = any(w in q for w in ["missing", "null", "empty", "nan"])
    wants_dups = "duplicate" in q
    wants_quality_check = "quality" in q and not wants_missing and not wants_dups
    wants_charts = any(w in q for w in ["chart", "graph", "plot", "visual"])
    wants_forecast = any(w in q for w in ["predict", "forecast", "future", "outlook", "projection"])
    wants_solutions = any(w in q for w in ["solution", "recommend", "suggest", "improve", "fix", "action", "solve", "how to", "what should", "strategy", "increase", "grow", "reduce", "optimize"])
    wants_followup_more = any(p in q for p in ["more info", "more information", "more infromation", "more detail", "tell me more", "anything else", "what else"])

    # Check general, conceptual, presentation, or greeting prompts ONLY when no concrete dataset filter/ranking/column stat is requested
    has_concrete_data_query = bool(
        facts.get("filtered")
        or facts.get("groupby")
        or facts.get("date_trend")
        or facts.get("derived_profit")
        or facts.get("order_count")
        or matched_num_cols
        or matched_cat_cols
        or wants_rows
        or wants_cols
        or wants_charts
        or wants_missing
        or wants_dups
        or wants_quality_check
    )
    if not wants_overview and not has_concrete_data_query:
        early_general = answer_general_or_conceptual_prompt(
            question=question,
            analytics=analytics,
            kpi_label_fn=_kpi_label,
            fmt_fn=_fmt_metric_value,
            solutions_fn=_build_solutions_lines,
            L=L,
            lang=lang,
            currency=curr,
        )
        if early_general:
            return early_general

    sections: List[str] = []

    # 0. Plain-language dataset explanation first when user explicitly asks to explain the dataset
    if wants_overview and not facts.get("filtered") and not facts.get("groupby"):
        sections.append(
            build_plain_dataset_explanation(
                analytics=analytics,
                kpi_label_fn=_kpi_label,
                fmt_fn=_fmt_metric_value,
                solutions_fn=_build_solutions_lines,
                L=L,
                lang=lang,
                currency=curr,
            )
        )

    # 1. Filtered segment / entity lookup (e.g., "total revenue in South")
    filtered = facts.get("filtered")
    if filtered is not None:
        filter_desc = ", ".join(f"{fl['column']} = {fl['value']}" for fl in filtered["filters"])
        if filtered["row_count"] == 0:
            sections.append(F["filter_empty"].format(filters=filter_desc, filename=filename))
        else:
            lines = [F["filter_header"].format(filters=filter_desc, rows=f"{filtered['row_count']:,}", share=filtered["share_pct"])]
            for m in filtered.get("metrics", []):
                mcol = m["column"]
                stat_parts: List[str] = []
                if any(w in q for w in ["total", "sum"]):
                    stat_parts.append(f"{S['total']}={_fmt_metric_value(m['sum'], mcol, curr)}")
                if any(w in q for w in ["average", "avg", "mean"]):
                    stat_parts.append(f"{S['avg']}={_fmt_metric_value(m['mean'], mcol, curr)}")
                if "median" in q:
                    stat_parts.append(f"{S['median']}={_fmt_metric_value(m['median'], mcol, curr)}")
                if any(w in q for w in ["min", "minimum", "lowest"]):
                    stat_parts.append(f"{S['min']}={_fmt_metric_value(m['min'], mcol, curr)}")
                if any(w in q for w in ["max", "maximum", "highest"]):
                    stat_parts.append(f"{S['max']}={_fmt_metric_value(m['max'], mcol, curr)}")
                if not stat_parts:
                    stat_parts = [
                        f"{S['total']}={_fmt_metric_value(m['sum'], mcol, curr)}",
                        f"{S['avg']}={_fmt_metric_value(m['mean'], mcol, curr)}",
                    ]
                lines.append(f"• {mcol}: " + ", ".join(stat_parts))
            sections.append("\n".join(lines))

    # 2. Group-by ranking / top / bottom / comparison
    groupby = facts.get("groupby")
    if groupby and groupby.get("items") and not filtered:
        dir_label = F["dir_lowest"] if groupby["direction"] == "lowest" else F["dir_highest"]
        g_metric_col = groupby.get("metric_column")
        metric_label = g_metric_col or S["count"]
        if groupby.get("sort_by") == "mean":
            metric_label = f"{S['average']} {metric_label}"
        header = F["rank_header"].format(dir_label=dir_label, group=groupby["group_column"], metric=metric_label)
        lines = [header]
        for idx, item in enumerate(groupby["items"], start=1):
            if g_metric_col is None:
                lines.append(f"{idx}. {item['name']}: {item['count']:,} {S['records']} ({item['share_pct']}%)")
            elif groupby.get("sort_by") == "mean":
                lines.append(
                    f"{idx}. {item['name']}: {S['avg']} = {_fmt_metric_value(item['mean'], g_metric_col, curr)} "
                    f"({S['total']} = {_fmt_metric_value(item['sum'], g_metric_col, curr)}, {item['count']:,} {S['records']})"
                )
            else:
                lines.append(
                    f"{idx}. {item['name']}: {_fmt_metric_value(item['sum'], g_metric_col, curr)} "
                    f"({item['share_pct']}%, {S['avg']} = {_fmt_metric_value(item['mean'], g_metric_col, curr)})"
                )
        sections.append("\n".join(lines))

    # 3. Correlation / Outliers
    correlation = facts.get("correlation")
    if correlation and correlation.get("pairs"):
        corr_lines = []
        for p in correlation["pairs"]:
            r_abs = abs(p["r"])
            strength_key = "strong" if r_abs >= 0.7 else "moderate" if r_abs >= 0.4 else "weak"
            corr_lines.append(F["corr_line"].format(a=p["col_a"], b=p["col_b"], r=p["r"], strength=ST[strength_key]))
        sections.append("\n".join(corr_lines))

    outliers = facts.get("outliers")
    if outliers:
        ocol = outliers["column"]
        out_lines = [
            F["outlier_line"].format(
                col=ocol,
                cnt=f"{outliers['outlier_count']:,}",
                total=f"{outliers['total_count']:,}",
                low=_fmt_metric_value(outliers["lower_bound"], ocol, curr),
                high=_fmt_metric_value(outliers["upper_bound"], ocol, curr),
            )
        ]
        if outliers["outlier_count"] > 0 and outliers.get("min_outlier") is not None:
            out_lines.append(
                F["outlier_range"].format(
                    min_v=_fmt_metric_value(outliers["min_outlier"], ocol, curr),
                    max_v=_fmt_metric_value(outliers["max_outlier"], ocol, curr),
                )
            )
        sections.append("\n".join(out_lines))

    # 4. Date trend & Forecast
    date_trend = facts.get("date_trend")
    if date_trend:
        tcol = date_trend.get("metric_column") or ""
        metric_name = tcol or S["records"]
        trend_lines = [
            F["trend_header"].format(
                metric=metric_name,
                periods=date_trend["periods_count"],
                first_p=date_trend["first_period"],
                last_p=date_trend["last_period"],
            )
        ]
        if date_trend.get("pct_change") is not None:
            trend_lines.append(
                F["trend_change"].format(
                    first_p=date_trend["first_period"],
                    first_v=_fmt_metric_value(date_trend["first_value"], tcol, curr),
                    last_p=date_trend["last_period"],
                    last_v=_fmt_metric_value(date_trend["last_value"], tcol, curr),
                    pct=date_trend["pct_change"],
                )
            )
        trend_lines.append(
            F["trend_peak_low"].format(
                peak_p=date_trend["peak_period"],
                peak_v=_fmt_metric_value(date_trend["peak_value"], tcol, curr),
                low_p=date_trend["lowest_period"],
                low_v=_fmt_metric_value(date_trend["lowest_value"], tcol, curr),
            )
        )
        sections.append("\n".join(trend_lines))
    elif wants_forecast:
        period_part = f" ({date_summary[0]['min_date']} – {date_summary[0]['max_date']})" if date_summary else ""
        anchor = ", ".join(f"{_kpi_label(k, lang)}={_fmt_kpi_value(k, curr)}" for k in kpis[:2]) if kpis else f"{column_count} {S['features']}"
        sections.append(L["forecast_body"].format(rows=f"{row_count:,}", period_part=period_part, anchor=anchor))

    # 5. Derived Profit / Margin or Order Count when queried dynamically
    derived_profit = facts.get("derived_profit")
    if derived_profit and not filtered:
        sections.append(
            F["profit_line"].format(
                rev_col=derived_profit["revenue_column"],
                cost_col=derived_profit["cost_column"],
                total_profit=_fmt_metric_value(derived_profit["total_profit"], "profit", curr),
                avg_profit=_fmt_metric_value(derived_profit["avg_profit"], "profit", curr),
                margin=derived_profit["profit_margin_pct"],
            )
        )

    order_count = facts.get("order_count")
    if order_count and not filtered and not groupby:
        line = F["orders_line"].format(
            filename=filename,
            count=f"{order_count['count']:,}",
            source=order_count["source"],
        )
        if order_count.get("unique_orders") is not None:
            line += " " + F["orders_unique"].format(uniq=f"{order_count['unique_orders']:,}")
        sections.append(line)

    # 6. Specific KPI or numeric column stat (only when NOT already answered by filter/groupby/derived profit)
    if not filtered and not groupby and not date_trend and not outliers and not correlation and not derived_profit:
        asked_kpis = _match_asked_kpis(q, kpis)
        if wants_kpi_list:
            if kpis:
                sections.append("\n".join(f"• {_kpi_label(k, lang)}: {_fmt_kpi_value(k, curr)}" for k in kpis))
            else:
                sections.append(L["no_kpis"])
        elif not wants_overview and asked_kpis:
            sections.append("\n".join(f"• {_kpi_label(k, lang)}: {_fmt_kpi_value(k, curr)}" for k in asked_kpis))
        elif not wants_overview and matched_num_cols:
            num_lines = []
            col_totals = facts.get("column_totals", {})
            for col_name in matched_num_cols[:3]:
                stat = next((s for s in numeric_stats if s.get("column") == col_name), None)
                if stat:
                    num_lines.append(
                        _format_metric_stats(
                            stat,
                            q,
                            L,
                            lang=lang,
                            col_total=col_totals.get(col_name),
                            currency=curr,
                        )
                    )
            if num_lines:
                sections.append("\n".join(num_lines))
        elif not wants_overview and matched_cat_cols:
            cat_lines = []
            for col_name in matched_cat_cols[:3]:
                c_stat = next((c for c in cat_info if c.get("column") == col_name), None)
                if c_stat:
                    top_str = ", ".join(f"{v['value']} ({v['count']} / {v['percentage']}%)" for v in c_stat.get("top_values", [])[:5])
                    cat_lines.append(L["cat_stat"].format(col=c_stat["column"], uniq=c_stat["unique_count"], top_str=top_str))
            if cat_lines:
                sections.append("\n".join(cat_lines))

    # 6. Focused Data Quality
    if (wants_missing or wants_quality_check) and not wants_solutions:
        if total_missing == 0:
            sections.append(F["missing_clean"].format(filename=filename))
        else:
            by_col = missing.get("by_column", {})
            cols_with_missing = [f"{col} ({cnt})" for col, cnt in sorted(by_col.items(), key=lambda x: x[1], reverse=True) if cnt > 0]
            sections.append(F["missing_found"].format(missing=f"{total_missing:,}", pct=missing_pct, cols=", ".join(cols_with_missing[:6])))

    if (wants_dups or wants_quality_check) and not wants_solutions:
        if duplicate_rows == 0:
            sections.append(F["dup_clean"].format(filename=filename))
        else:
            sections.append(F["dup_found"].format(dups=f"{duplicate_rows:,}", filename=filename))

    # 7. Focused Schema (rows / columns)
    if wants_rows and not filtered:
        sections.append(F["row_count"].format(filename=filename, rows=f"{row_count:,}"))
    if wants_cols:
        col_details = ", ".join(f"{c.get('name')} ({c.get('data_type')})" for c in analytics.get("columns", []))
        sections.append(F["col_list"].format(filename=filename, cols=column_count, col_details=col_details))

    # 8. Focused Charts
    if wants_charts:
        if charts:
            sections.append("\n".join(
                f"• {c['title']} ({c['chart_type'].title()}: {c['x_column']}"
                + (f" vs {c['y_column']}" if c.get("y_column") else "")
                + ")"
                for c in charts
            ))
        else:
            sections.append(L["no_charts"])

    # 9. Focused Solutions / Recommendations
    if wants_solutions and (not wants_overview or wants_kpi_list or len(q) > 0):
        sol_lines = _build_focused_solutions(q, analytics, facts, L, lang, currency=curr)
        sections.append("\n".join(sol_lines))

    # 10. Complementary follow-up when user explicitly asks "more information" / "tell me more"
    previous_answers = {h.answer for h in (recent_history or [])}
    if not sections and wants_followup_more:
        candidates: List[str] = []
        if kpis:
            candidates.append("\n".join(f"• {_kpi_label(k, lang)}: {_fmt_kpi_value(k, curr)}" for k in kpis[:5]))
        if cat_info:
            candidates.append("\n".join(
                L["cat_stat"].format(
                    col=c["column"],
                    uniq=c["unique_count"],
                    top_str=", ".join(f"{v['value']} ({v['percentage']}%)" for v in c.get("top_values", [])[:3]),
                )
                for c in cat_info[:3]
            ))
        if numeric_stats:
            candidates.append("\n".join(
                L["num_stat"].format(
                    col=s["column"],
                    cnt=f"{s['count']:,}",
                    min_v=_fmt_metric_value(s["min"], s["column"], curr),
                    med_v=_fmt_metric_value(s["median"], s["column"], curr),
                    mean_v=_fmt_metric_value(s["mean"], s["column"], curr),
                    max_v=_fmt_metric_value(s["max"], s["column"], curr),
                    std_v=_fmt_metric_value(s["std"], s["column"], curr),
                )
                for s in numeric_stats[:3]
            ))
        candidates.append("\n".join(_build_solutions_lines(analytics, L, lang, currency=curr)))
        for cand in candidates:
            if cand and cand not in previous_answers:
                return cand

    if sections:
        final_text = "\n\n".join(sections)
        if final_text in previous_answers and cat_info and not groupby:
            extra = "\n".join(
                L["cat_stat"].format(
                    col=c["column"], uniq=c["unique_count"],
                    top_str=", ".join(f"{v['value']} ({v['percentage']}%)" for v in c.get("top_values", [])[:3]),
                )
                for c in cat_info[:2]
            )
            if extra not in previous_answers:
                return extra
        return final_text

    # 13. Constructive, non-technical solution fallback for open-ended prompts
    return build_open_ended_solution_reply(
        analytics=analytics,
        kpi_label_fn=_kpi_label,
        fmt_fn=_fmt_metric_value,
        solutions_fn=_build_solutions_lines,
        L=L,
        lang=lang,
        currency=curr,
    )


def ask_dataset_question(
    db: Session,
    dataset_id: int,
    user_id: int,
    question: str,
    language: str = "en",
    currency: str = "USD",
) -> Dict[str, Any]:
    """
    Answers a natural-language question about an uploaded dataset:
    - Verifies dataset existence (404) and ownership (403)
    - Loads dataset analytics & real DataFrame query facts
    - Uses Google Gemini when GEMINI_API_KEY is configured, with focused Pandas fallback
    - Converts monetary metrics between USD and INR cleanly
    - Saves conversation turns in ChatHistory
    """
    cleaned_question = question.strip()
    if not cleaned_question:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question cannot be empty.",
        )

    dataset = verify_dataset_ownership(db=db, dataset_id=dataset_id, user_id=user_id)

    analytics = None
    cached = db.query(Analysis).filter(
        Analysis.dataset_id == dataset_id,
        Analysis.analysis_type == "analytics_summary",
    ).first()
    if cached and cached.result:
        try:
            analytics = json.loads(cached.result)
        except Exception:
            analytics = None

    if analytics is None:
        analytics = analyze_dataset(db=db, dataset_id=dataset_id, user_id=user_id)

    df = load_dataset_frame(dataset)
    query_facts = compute_query_facts(cleaned_question, df, analytics)

    recent_history = (
        db.query(ChatHistory)
        .filter(
            ChatHistory.dataset_id == dataset_id,
            ChatHistory.user_id == user_id,
            ~ChatHistory.answer.startswith("[Dataset Search]"),
        )
        .order_by(ChatHistory.id.desc())
        .limit(5)
        .all()
    )

    curr = _normalize_currency(currency)
    gemini_answer = _ask_gemini(
        cleaned_question,
        analytics,
        query_facts,
        recent_history,
        language=language,
        currency=curr,
    )
    if gemini_answer:
        provider = "gemini"
        final_answer = gemini_answer
    else:
        provider = "rule_based"
        final_answer = _generate_rule_based_answer(
            cleaned_question,
            analytics,
            query_facts=query_facts,
            recent_history=recent_history,
            language=language,
            currency=curr,
        )

    history_id = None
    try:
        record = ChatHistory(
            user_id=user_id,
            dataset_id=dataset_id,
            question=cleaned_question,
            answer=final_answer,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        history_id = record.id
    except Exception:
        db.rollback()

    return {
        "dataset_id": dataset_id,
        "question": cleaned_question,
        "answer": final_answer,
        "provider": provider,
        "history_id": history_id,
    }


def _serialize_history_row(row: ChatHistory, dataset_name: str) -> Dict[str, Any]:
    ans = row.answer or ""
    entry_type = "dataset_search" if ans.startswith("[Dataset Search]") else "assistant"
    return {
        "id": row.id,
        "dataset_id": row.dataset_id,
        "dataset_name": dataset_name,
        "question": row.question,
        "answer": ans,
        "entry_type": entry_type,
        "created_at": row.created_at,
    }


def get_user_assistant_history(
    db: Session,
    user_id: int,
    dataset_id: Optional[int] = None,
    search: str = "",
    limit: int = 100,
) -> List[Dict[str, Any]]:
    """Lists saved AI questions and dataset searches for the authenticated user, newest first."""
    if dataset_id is not None:
        verify_dataset_ownership(db=db, dataset_id=dataset_id, user_id=user_id)

    query = (
        db.query(ChatHistory, Dataset.original_filename, Dataset.filename)
        .join(Dataset, ChatHistory.dataset_id == Dataset.id)
        .filter(ChatHistory.user_id == user_id)
    )
    if dataset_id is not None:
        query = query.filter(ChatHistory.dataset_id == dataset_id)

    cleaned_search = (search or "").strip().lower()
    rows = query.order_by(ChatHistory.id.desc()).limit(max(limit, 1) * 3 if cleaned_search else limit).all()

    items: List[Dict[str, Any]] = []
    for row, orig_name, fname in rows:
        ds_name = orig_name or fname or f"Dataset #{row.dataset_id}"
        if cleaned_search:
            haystack = f"{row.question} {row.answer} {ds_name}".lower()
            if cleaned_search not in haystack:
                continue
        items.append(_serialize_history_row(row, ds_name))
        if len(items) >= limit:
            break

    return items


def save_dataset_search_history(
    db: Session,
    user_id: int,
    dataset_id: int,
    query_text: str,
    matched_rows: int = 0,
) -> Dict[str, Any]:
    """Saves a dataset row search query so users can reopen it later from History."""
    cleaned = query_text.strip()
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Search query cannot be empty.",
        )

    dataset = verify_dataset_ownership(db=db, dataset_id=dataset_id, user_id=user_id)
    ds_name = dataset.original_filename or dataset.filename
    summary = f"[Dataset Search] Searched '{cleaned}' in '{ds_name}' — found {matched_rows:,} matching rows."

    record = ChatHistory(
        user_id=user_id,
        dataset_id=dataset_id,
        question=cleaned,
        answer=summary,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _serialize_history_row(record, ds_name)


def delete_assistant_history_item(
    db: Session,
    user_id: int,
    history_id: int,
) -> Dict[str, Any]:
    """Deletes a single history record owned by the authenticated user."""
    record = db.query(ChatHistory).filter(ChatHistory.id == history_id).first()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="History item not found.",
        )
    if record.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this history item.",
        )
    db.delete(record)
    db.commit()
    return {"message": "History item deleted.", "id": history_id}


def clear_user_assistant_history(
    db: Session,
    user_id: int,
    dataset_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Clears all saved history items for the authenticated user (optionally for one dataset)."""
    if dataset_id is not None:
        verify_dataset_ownership(db=db, dataset_id=dataset_id, user_id=user_id)

    query = db.query(ChatHistory).filter(ChatHistory.user_id == user_id)
    if dataset_id is not None:
        query = query.filter(ChatHistory.dataset_id == dataset_id)
    deleted_count = query.delete(synchronize_session=False)
    db.commit()
    return {"message": "History cleared.", "deleted_count": int(deleted_count)}


def _split_tts_chunks(text: str, max_len: int = 160) -> List[str]:
    """Splits text into clean sentence/clause chunks <= max_len characters for TTS."""
    import re
    clean = re.sub(r"[📌📊📈✨🛡️📉🔮💡•*_`#]+", " ", text)
    clean = re.sub(r"\s+", " ", clean).strip()
    if not clean:
        return []

    parts = re.split(r"(?<=[.!?।\n])\s+|(?<=[:,;])\s+", clean)
    chunks: List[str] = []
    current = ""

    for part in parts:
        part = part.strip()
        if not part:
            continue
        if len(part) > max_len:
            words = part.split(" ")
            for w in words:
                if not current:
                    current = w
                elif len(current) + 1 + len(w) <= max_len:
                    current += " " + w
                else:
                    chunks.append(current)
                    current = w
            if current:
                chunks.append(current)
                current = ""
        elif not current:
            current = part
        elif len(current) + 1 + len(part) <= max_len:
            current += " " + part
        else:
            chunks.append(current)
            current = part

    if current:
        chunks.append(current)
    return chunks


def synthesize_speech_audio(text: str, language: str = "en") -> bytes:
    """
    Synthesizes MP3 speech audio across all 6 supported languages (en, hi, kn, ta, te, mr)
    by chunking text cleanly so long multi-task chat responses read in full.
    """
    lang = (language or "en").lower()
    if lang not in LANGUAGE_NAMES:
        lang = "en"

    chunks = _split_tts_chunks(text, max_len=160)
    if not chunks:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No speakable text provided.",
        )

    audio_segments: List[bytes] = []
    try:
        with httpx.Client(timeout=15.0, follow_redirects=True) as client:
            for chunk in chunks:
                resp = client.get(
                    "https://translate.google.com/translate_tts",
                    params={"ie": "UTF-8", "client": "tw-ob", "tl": lang, "q": chunk},
                    headers={"User-Agent": "Mozilla/5.0"},
                )
                if resp.status_code == 200 and resp.content:
                    audio_segments.append(resp.content)
        if not audio_segments:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Audio synthesis service is currently unavailable.",
            )
        return b"".join(audio_segments)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to synthesize speech audio right now.",
        )
