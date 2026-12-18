import re
from typing import Any, Callable, Dict, List, Optional

from assistant_lang_normalizer import normalize_multilingual_query


PLAIN_OVERVIEW_TEXT = {
    "en": {
        "intro": "In simple terms, '{filename}' is a business dataset with {rows} entries and {cols} pieces of information per entry.",
        "tracks": "It groups records by {cats} and tracks numbers such as {nums}.",
        "period": "The records cover {min_d} to {max_d} ({days} days).",
        "headline": "Key takeaway: {kpis}.",
        "health_clean": "Data health: Your file is clean with no blank values or duplicate rows.",
        "health_issues": "Data health: There are {missing} blank entries and {dups} duplicate rows to review.",
        "next_step": "Recommended next step: {sol}",
    },
    "hi": {
        "intro": "सरल शब्दों में, '{filename}' एक व्यावसायिक डेटा फ़ाइल है जिसमें {rows} रिकॉर्ड और प्रत्येक रिकॉर्ड में {cols} विवरण हैं।",
        "tracks": "यह डेटा {cats} के आधार पर जानकारी रखता है और {nums} जैसे नंबर ट्रैक करता है।",
        "period": "इसमें {min_d} से {max_d} तक ({days} दिन) का डेटा शामिल है।",
        "headline": "मुख्य निष्कर्ष: {kpis}।",
        "health_clean": "डेटा स्थिति: आपकी फ़ाइल साफ़ है — कोई खाली मान या डुप्लिकेट पंक्ति नहीं है।",
        "health_issues": "डेटा स्थिति: {missing} खाली मान और {dups} डुप्लिकेट पंक्तियाँ मिली हैं जिन्हें ठीक किया जा सकता है।",
        "next_step": "सुझाया गया अगला कदम: {sol}",
    },
    "kn": {
        "intro": "ಸರಳವಾಗಿ ಹೇಳುವುದಾದರೆ, '{filename}' ಒಂದು ವ್ಯಾಪಾರ ಡೇಟಾ ಫೈಲ್ ಆಗಿದ್ದು {rows} ದಾಖಲೆಗಳು ಮತ್ತು ಪ್ರತಿ ದಾಖಲೆಯಲ್ಲಿ {cols} ವಿವರಗಳನ್ನು ಹೊಂದಿದೆ.",
        "tracks": "ಇದು {cats} ಆಧಾರದಲ್ಲಿ ಮಾಹಿತಿಯನ್ನು ವಿಂಗಡಿಸಿ {nums} ನಂತಹ ಅಂಕಿಅಂಶಗಳನ್ನು ಟ್ರ್ಯಾಕ್ ಮಾಡುತ್ತದೆ.",
        "period": "ದಾಖಲೆಗಳು {min_d} ರಿಂದ {max_d} ({days} ದಿನಗಳು) ಅವಧಿಯನ್ನು ಒಳಗೊಂಡಿವೆ.",
        "headline": "ಮುಖ್ಯ ಸಾರಾಂಶ: {kpis}.",
        "health_clean": "ಡೇಟಾ ಸ್ಥಿತಿ: ಫೈಲ್ ಶುದ್ಧವಾಗಿದೆ — ಯಾವುದೇ ಖಾಲಿ ಮೌಲ್ಯಗಳು ಅಥವಾ ನಕಲಿ ಸಾಲುಗಳಿಲ್ಲ.",
        "health_issues": "ಡೇಟಾ ಸ್ಥಿತಿ: {missing} ಖಾಲಿ ಮೌಲ್ಯಗಳು ಮತ್ತು {dups} ನಕಲಿ ಸಾಲುಗಳನ್ನು ಪರಿಶೀಲಿಸಬೇಕಾಗಿದೆ.",
        "next_step": "ಮುಂದಿನ ಸಲಹೆ: {sol}",
    },
    "ta": {
        "intro": "எளிமையாகச் சொன்னால், '{filename}' என்பது {rows} பதிவுகளையும் ஒவ்வொரு பதிவிலும் {cols} விவரங்களையும் கொண்ட வணிகத் தரவுக் கோப்பாகும்.",
        "tracks": "இது {cats} அடிப்படையில் பதிவுகளைப் பிரித்து {nums} போன்ற எண்களைக் கண்காணிக்கிறது.",
        "period": "இந்தத் தரவு {min_d} முதல் {max_d} வரை ({days} நாட்கள்) உள்ளது.",
        "headline": "முக்கிய சுருக்கம்: {kpis}.",
        "health_clean": "தரவு நிலை: கோப்பு சுத்தமாக உள்ளது — வெற்று மதிப்புகள் அல்லது நகல் வரிசைகள் இல்லை.",
        "health_issues": "தரவு நிலை: {missing} வெற்று மதிப்புகள் மற்றும் {dups} நகல் வரிசைகள் சரிபார்க்கப்பட வேண்டும்.",
        "next_step": "பரிந்துரைக்கப்பட்ட அடுத்த படி: {sol}",
    },
    "te": {
        "intro": "సరళంగా చెప్పాలంటే, '{filename}' అనేది {rows} ఎంట్రీలు మరియు ప్రతి ఎంట్రీలో {cols} వివరాలతో ఉన్న వ్యాపార డేటా ఫైల్.",
        "tracks": "ఇది {cats} ప్రకారం రికార్డులను వర్గీకరించి {nums} వంటి సంఖ్యలను ట్రాక్ చేస్తుంది.",
        "period": "ఈ డేటా {min_d} నుండి {max_d} వరకు ({days} రోజులు) ఉంది.",
        "headline": "ముఖ్య సారాంశం: {kpis}.",
        "health_clean": "డేటా స్థితి: ఫైల్ శుభ్రంగా ఉంది — ఖాళీ విలువలు లేదా నకిలీ వరుసలు లేవు.",
        "health_issues": "డేటా స్థితి: {missing} ఖాళీ విలువలు మరియు {dups} నకిలీ వరుసలు సరిచేయాలి.",
        "next_step": "తదుపరి సూచన: {sol}",
    },
    "mr": {
        "intro": "सोप्या भाषेत सांगायचे तर, '{filename}' ही एक व्यावसायिक डेटा फाईल आहे ज्यामध्ये {rows} नोंदी आणि प्रत्येक नोंदीत {cols} तपशील आहेत.",
        "tracks": "हा डेटा {cats} नुसार माहिती ठेवतो आणि {nums} सारखे आकडे मोजतो.",
        "period": "नोंदी {min_d} ते {max_d} ({days} दिवस) या कालावधीतील आहेत.",
        "headline": "मुख्य निष्कर्ष: {kpis}.",
        "health_clean": "डेटा स्थिती: तुमची फाईल स्वच्छ आहे — कोणतेही रिकामे किंवा डुप्लिकेट रेकॉर्ड नाहीत.",
        "health_issues": "डेटा स्थिती: {missing} रिकामी मूल्ये आणि {dups} डुप्लिकेट ओळी तपासाव्या लागतील.",
        "next_step": "पुढील योग्य पाऊल: {sol}",
    },
}


GENERAL_PROMPTS_TEXT = {
    "en": {
        "greeting": "Hello! I am your GenBI AI Assistant. Ask me anything in simple words about '{filename}', business KPIs, charts, action plans, or general questions.",
        "quick_highlight": "Quick snapshot of your file: {rows} records | {headline}.",
        "manager_title": "Simple 3-Point Summary for Your Presentation / Manager ('{filename}'):",
        "manager_p1": "1. Overall Scale & Results: Analyzed {rows} business entries{period}. {headline}.",
        "manager_p2": "2. What Is Working Best: {leader}.",
        "manager_p3": "3. Recommended Action Plan: {action}",
        "concept_example": "In your dataset ('{filename}'): {example}",
        "open_help": "Here is how I can help directly with '{filename}' right now:\n• Highlight: {headline}\n• Practical action: {action}\nIf you want live Google Gemini answers for unrelated general-world prompts as well, make sure GEMINI_API_KEY is uncommented in the project .env file.",
    },
    "hi": {
        "greeting": "नमस्ते! मैं आपका GenBI AI सहायक हूँ। आप मुझसे '{filename}', व्यावसायिक समाधान, चार्ट, या कोई भी सामान्य प्रश्न सरल भाषा में पूछ सकते हैं।",
        "quick_highlight": "आपकी फ़ाइल की मुख्य झलक: {rows} रिकॉर्ड | {headline}।",
        "manager_title": "आपके मैनेजर / प्रेजेंटेशन के लिए सरल 3-बिंदु सारांश ('{filename}'):",
        "manager_p1": "1. मुख्य परिणाम: {rows} व्यावसायिक रिकॉर्ड का विश्लेषण{period}। {headline}।",
        "manager_p2": "2. सबसे अच्छा प्रदर्शन: {leader}।",
        "manager_p3": "3. सुझाया गया समाधान: {action}",
        "concept_example": "आपके डेटासेट ('{filename}') में उदाहरण: {example}",
        "open_help": "'{filename}' के लिए मुख्य जानकारी और समाधान:\n• मुख्य परिणाम: {headline}\n• कार्य योजना: {action}\nकिसी भी बाहरी/सामान्य विषय पर लाइव Google Gemini उत्तर पाने के लिए .env फ़ाइल में GEMINI_API_KEY सक्रिय करें।",
    },
    "kn": {
        "greeting": "ನಮಸ್ಕಾರ! ನಾನು ನಿಮ್ಮ GenBI AI ಸಹಾಯಕ. '{filename}', ವ್ಯಾಪಾರ ಪರಿಹಾರಗಳು, ಚಾರ್ಟ್‌ಗಳು ಅಥವಾ ಸಾಮಾನ್ಯ ಪ್ರಶ್ನೆಗಳನ್ನು ಸರಳ ಭಾಷೆಯಲ್ಲಿ ಕೇಳಬಹುದು.",
        "quick_highlight": "ನಿಮ್ಮ ಫೈಲ್ ಸಾರಾಂಶ: {rows} ದಾಖಲೆಗಳು | {headline}.",
        "manager_title": "ನಿಮ್ಮ ಮ್ಯಾನೇಜರ್ / ಪ್ರೆಸೆಂಟೇಶನ್‌ಗಾಗಿ 3-ಅಂಶಗಳ ಸರಳ ಸಾರಾಂಶ ('{filename}'):",
        "manager_p1": "1. ಒಟ್ಟು ಫಲಿತಾಂಶ: {rows} ದಾಖಲೆಗಳ ವಿಶ್ಲೇಷಣೆ{period}. {headline}.",
        "manager_p2": "2. ಉತ್ತಮ ಪ್ರದರ್ಶನ: {leader}.",
        "manager_p3": "3. ಮುಂದಿನ ಪರಿಹಾರ: {action}",
        "concept_example": "ನಿಮ್ಮ ಡೇಟಾಸೆಟ್ ('{filename}') ನಲ್ಲಿ ಉದಾಹರಣೆ: {example}",
        "open_help": "'{filename}' ಗಾಗಿ ಪ್ರಮುಖ ಸಾರಾಂಶ ಮತ್ತು ಪರಿಹಾರ:\n• ಮುಖ್ಯಾಂಶ: {headline}\n• ಸಲಹೆ: {action}\nಯಾವುದೇ ಸಾಮಾನ್ಯ ವಿಷಯದ ಮೇಲೆ ನೇರ Google Gemini ಉತ್ತರಗಳಿಗೆ .env ಫೈಲ್‌ನಲ್ಲಿ GEMINI_API_KEY ಸೇರಿಸಿ.",
    },
    "ta": {
        "greeting": "வணக்கம்! நான் உங்கள் GenBI AI உதவியாளர். '{filename}', வணிகத் தீர்வுகள், விளக்கப்படங்கள் அல்லது பொதுவான கேள்விகளை எளிய தமிழில் கேட்கலாம்.",
        "quick_highlight": "உங்கள் கோப்பின் சுருக்கம்: {rows} பதிவுகள் | {headline}.",
        "manager_title": "உங்கள் மேலாளர் / விளக்கக்காட்சிக்கான எளிய 3-அம்ச சுருக்கம் ('{filename}'):",
        "manager_p1": "1. மொத்த முடிவுகள்: {rows} பதிவுகள் பகுப்பாய்வு{period}. {headline}.",
        "manager_p2": "2. சிறந்த செயல்திறன்: {leader}.",
        "manager_p3": "3. பரிந்துரைக்கப்பட்ட தீர்வு: {action}",
        "concept_example": "உங்கள் தரவுத்தொகுப்பில் ('{filename}') உதாரணம்: {example}",
        "open_help": "'{filename}' க்கான நேரடி சுருக்கம் & தீர்வு:\n• முக்கிய தகவல்: {headline}\n• செயல் திட்டம்: {action}\nபொதுவான கேள்விகளுக்கும் நேரடி Google Gemini பதில்களைப் பெற .env கோப்பில் GEMINI_API_KEY ஐச் சேர்க்கவும்.",
    },
    "te": {
        "greeting": "నమస్కారం! నేను మీ GenBI AI అసిస్టెంట్‌ని. '{filename}', వ్యాపార పరిష్కారాలు, చార్ట్‌లు లేదా సాధారణ ప్రశ్నలను సులభమైన భాషలో అడగవచ్చు.",
        "quick_highlight": "మీ ఫైల్ ముఖ్యాంశాలు: {rows} రికార్డులు | {headline}.",
        "manager_title": "మీ మేనేజర్ / ప్రజెంటేషన్ కోసం సులభమైన 3-పాయింట్ల సారాంశం ('{filename}'):",
        "manager_p1": "1. ప్రధాన ఫలితాలు: {rows} రికార్డుల విశ్లేషణ{period}. {headline}.",
        "manager_p2": "2. ఉత్తమ పనితీరు: {leader}.",
        "manager_p3": "3. సూచించిన పరిష్కారం: {action}",
        "concept_example": "మీ డేటాసెట్ ('{filename}') లో ఉదాహరణ: {example}",
        "open_help": "'{filename}' కోసం ముఖ్య సారాంశం & పరిష్కారం:\n• ముఖ్యాంశం: {headline}\n• పరిష్కారం: {action}\nఏదైనా సాధారణ ప్రశ్నకు లైవ్ Google Gemini సమాధానాల కోసం .env ఫైల్‌లో GEMINI_API_KEY ఉంచండి.",
    },
    "mr": {
        "greeting": "नमस्कार! मी तुमचा GenBI AI सहाय्यक आहे. तुम्ही मला '{filename}', व्यवसाय उपाय, चार्ट किंवा कोणतेही सामान्य प्रश्न सोप्या भाषेत विचारू शकता.",
        "quick_highlight": "तुमच्या फाईलचा सारांश: {rows} नोंदी | {headline}.",
        "manager_title": "तुमच्या मॅनेजर / प्रेझेंटेशनसाठी सोपा 3-मुद्द्यांचा सारांश ('{filename}'):",
        "manager_p1": "1. मुख्य निकाल: {rows} नोंदींचे विश्लेषण{period}. {headline}.",
        "manager_p2": "2. सर्वोत्तम कामगिरी: {leader}.",
        "manager_p3": "3. सुचवलेला उपाय: {action}",
        "concept_example": "तुमच्या डेटासेटमधील ('{filename}') उदाहरण: {example}",
        "open_help": "'{filename}' साठी मुख्य माहिती आणि उपाय:\n• मुख्य निष्कर्ष: {headline}\n• उपाययोजना: {action}\nइतर सामान्य प्रश्नांसाठी थेट Google Gemini उत्तरे मिळवण्यासाठी .env मध्ये GEMINI_API_KEY जोडा.",
    },
}


SUMMARY_BITS = {
    "en": {
        "avg": "Average",
        "cols_analyzed": "columns analyzed",
        "top_seg": "'{val}' leads in {col} ({pct}% of entries)",
        "default_seg": "Key segments are tracked cleanly across the uploaded dataset",
        "default_action": "Focus on top-performing categories and review key metrics weekly.",
    },
    "hi": {
        "avg": "औसत",
        "cols_analyzed": "स्तंभों का विश्लेषण किया गया",
        "top_seg": "{col} में '{val}' सबसे आगे है ({pct}% रिकॉर्ड)",
        "default_seg": "डेटासेट में सभी मुख्य वर्ग सुव्यवस्थित रूप से दर्ज हैं",
        "default_action": "शीर्ष श्रेणियों पर ध्यान दें और साप्ताहिक मेट्रिक्स की समीक्षा करें।",
    },
    "kn": {
        "avg": "ಸರಾಸರಿ",
        "cols_analyzed": "ಕಾಲಂಗಳನ್ನು ವಿಶ್ಲೇಷಿಸಲಾಗಿದೆ",
        "top_seg": "{col} ನಲ್ಲಿ '{val}' ಮುಂಚೂಣಿಯಲ್ಲಿದೆ ({pct}% ದಾಖಲೆಗಳು)",
        "default_seg": "ಡೇಟಾಸೆಟ್‌ನಲ್ಲಿ ಪ್ರಮುಖ ವಿಭಾಗಗಳು ಸ್ಪಷ್ಟವಾಗಿ ದಾಖಲಾಗಿವೆ",
        "default_action": "ಪ್ರಮುಖ ವರ್ಗಗಳ ಮೇಲೆ ಗಮನ ಹರಿಸಿ ಮತ್ತು ನಿಯಮಿತವಾಗಿ ಪರಿಶೀಲಿಸಿ.",
    },
    "ta": {
        "avg": "சராசரி",
        "cols_analyzed": "நெடுவரிசைகள் பகுப்பாய்வு செய்யப்பட்டன",
        "top_seg": "{col} பிரிவில் '{val}' முன்னணியில் உள்ளது ({pct}% பதிவுகள்)",
        "default_seg": "தரவுத்தொகுப்பில் முக்கிய பிரிவுகள் தெளிவாகப் பதிவு செய்யப்பட்டுள்ளன",
        "default_action": "சிறந்த வகைகளில் கவனம் செலுத்தி வாரந்தோறும் கண்காணிக்கவும்.",
    },
    "te": {
        "avg": "సగటు",
        "cols_analyzed": "నిలువు వరుసలు విశ్లేషించబడ్డాయి",
        "top_seg": "{col} లో '{val}' ముందంజలో ఉంది ({pct}% రికార్డులు)",
        "default_seg": "డేటాసెట్‌లో ప్రధాన విభాగాలు స్పష్టంగా నమోదు చేయబడ్డాయి",
        "default_action": "అగ్ర వర్గాలపై దృష్టి సారించి వారానికొకసారి సమీక్షించండి.",
    },
    "mr": {
        "avg": "सरासरी",
        "cols_analyzed": "स्तंभांचे विश्लेषण केले",
        "top_seg": "{col} मध्ये '{val}' आघाडीवर आहे ({pct}% नोंदी)",
        "default_seg": "डेटासेटमधील सर्व मुख्य वर्ग स्पष्टपणे नोंदवले आहेत",
        "default_action": "सर्वोत्तम वर्गांवर लक्ष केंद्रित करा आणि नियमित आढावा घ्या.",
    },
}

CONCEPT_EXPLANATIONS = {
    "en": {
        "kpi": "A KPI (Key Performance Indicator) is simply a key scorecard number that shows how well a business is doing at a glance.",
        "bi": "Business Intelligence turns raw spreadsheet data into easy visuals, key numbers, and practical decisions so anyone can quickly see what is working and what needs attention.",
        "quality": "Data quality means how complete and trustworthy your file is. Missing entries can skew averages, and duplicate rows can accidentally count the same sale twice.",
        "outlier": "An outlier (or anomaly) is an unusually high or low number that stands far apart from most other entries — such as a rare bulk order or a typing mistake.",
        "avg_med": "Average (mean) is the total divided by the number of entries, while median is the exact middle value when all entries are sorted from lowest to highest.",
        "quality_ex": "{missing} missing cells and {dups} duplicate rows detected.",
        "outlier_ex": "'{col}' spans from {min_v} to {max_v} (average {mean_v}).",
        "avg_med_ex": "For '{col}', average is {mean_v} and middle value (median) is {med_v}.",
    },
    "hi": {
        "kpi": "KPI (मुख्य प्रदर्शन संकेतक) एक सरल स्कोरकार्ड नंबर है जो तुरंत बताता है कि व्यवसाय कैसा प्रदर्शन कर रहा है।",
        "bi": "बिज़नेस इंटेलिजेंस कच्चे डेटा को आसान चार्ट, मुख्य नंबर और व्यावहारिक निर्णयों में बदल देता है ताकि कोई भी आसानी से समझ सके कि क्या सही चल रहा है।",
        "quality": "डेटा गुणवत्ता का अर्थ है कि आपकी फ़ाइल कितनी पूरी और विश्वसनीय है। खाली मान औसत बदल सकते हैं और डुप्लिकेट पंक्तियाँ एक ही बिक्री को दो बार गिन सकती हैं।",
        "outlier": "आउटलायर एक असामान्य रूप से बहुत बड़ा या बहुत छोटा मान होता है जो सामान्य रिकॉर्ड से अलग दिखता है — जैसे कोई थोक ऑर्डर या टाइपिंग त्रुटि।",
        "avg_med": "औसत (Mean) कुल योग को रिकॉर्ड की संख्या से भाग देने पर मिलता है, जबकि माध्यिका (Median) क्रम में रखे मानों का ठीक बीच वाला मान है।",
        "quality_ex": "{missing} खाली मान और {dups} डुप्लिकेट पंक्तियाँ मिली हैं।",
        "outlier_ex": "'{col}' में मान {min_v} से {max_v} तक हैं (औसत {mean_v})।",
        "avg_med_ex": "'{col}' का औसत {mean_v} है और मध्य मान (माध्यिका) {med_v} है।",
    },
    "kn": {
        "kpi": "KPI (ಪ್ರಮುಖ ಕಾರ್ಯಕ್ಷಮತೆ ಸೂಚಕ) ಎಂಬುದು ವ್ಯಾಪಾರವು ಹೇಗೆ ನಡೆಯುತ್ತಿದೆ ಎಂಬುದನ್ನು ತಕ್ಷಣವೇ ತೋರಿಸುವ ಮುಖ್ಯ ಅಂಕಿಯಾಗಿದೆ.",
        "bi": "ಬಿಸಿನೆಸ್ ಇಂಟೆಲಿಜೆನ್ಸ್ ಕಚ್ಚಾ ಡೇಟಾವನ್ನು ಸುಲಭ ಚಾರ್ಟ್‌ಗಳು, ಪ್ರಮುಖ ಅಂಕಿಅಂಶಗಳು ಮತ್ತು ಪ್ರಾಯೋಗಿಕ ನಿರ್ಧಾರಗಳಾಗಿ ಪರಿವರ್ತಿಸುತ್ತದೆ.",
        "quality": "ಡೇಟಾ ಗುಣಮಟ್ಟ ಎಂದರೆ ನಿಮ್ಮ ಫೈಲ್ ಎಷ್ಟು ಪೂರ್ಣ ಮತ್ತು ನಂಬಲರ್ಹವಾಗಿದೆ ಎಂಬುದು. ಖಾಲಿ ಮೌಲ್ಯಗಳು ಸರಾಸರಿಯನ್ನು ಬದಲಿಸಬಹುದು ಮತ್ತು ನಕಲಿ ಸಾಲುಗಳು ದ್ವಿಗುಣ ಎಣಿಕೆ ಮಾಡಬಹುದು.",
        "outlier": "ಔಟ್‌ಲೈಯರ್ (ಅಸಾಮಾನ್ಯ ಮೌಲ್ಯ) ಎಂದರೆ ಉಳಿದ ದಾಖಲೆಗಳಿಗಿಂತ ಬಹಳ ಹೆಚ್ಚು ಅಥವಾ ಕಡಿಮೆ ಇರುವ ವಿಶೇಷ ಸಂಖ್ಯೆ.",
        "avg_med": "ಸರಾಸರಿ ಎಂದರೆ ಒಟ್ಟು ಮೊತ್ತವನ್ನು ದಾಖಲೆಗಳ ಸಂಖ್ಯೆಯಿಂದ ಭಾಗಿಸಿದಾಗ ಬರುವುದು; ಮಧ್ಯಮ (Median) ಎಂದರೆ ಕ್ರಮದಲ್ಲಿ ಜೋಡಿಸಿದಾಗ ಸರಿಯಾಗಿ ಮಧ್ಯದಲ್ಲಿರುವ ಮೌಲ್ಯ.",
        "quality_ex": "{missing} ಖಾಲಿ ಮೌಲ್ಯಗಳು ಮತ್ತು {dups} ನಕಲಿ ಸಾಲುಗಳು ಕಂಡುಬಂದಿವೆ.",
        "outlier_ex": "'{col}' ಮೌಲ್ಯಗಳು {min_v} ರಿಂದ {max_v} ವರೆಗೆ ಇವೆ (ಸರಾಸರಿ {mean_v}).",
        "avg_med_ex": "'{col}' ನ ಸರಾಸರಿ {mean_v} ಮತ್ತು ಮಧ್ಯಮ ಮೌಲ್ಯ {med_v} ಆಗಿದೆ.",
    },
    "ta": {
        "kpi": "KPI (முக்கிய செயல்திறன் குறிகாட்டி) என்பது வணிகம் எவ்வாறு செயல்படுகிறது என்பதை உடனடியாகக் காட்டும் முக்கிய மதிப்பெண் எண்ணாகும்.",
        "bi": "பிசினஸ் இன்டெலிஜென்ஸ் தரவை எளிய விளக்கப்படங்கள், முக்கிய எண்கள் மற்றும் நடைமுறை முடிவுகளாக மாற்றுகிறது.",
        "quality": "தரவு தரம் என்பது உங்கள் கோப்பு எவ்வளவு முழுமையானது மற்றும் நம்பகமானது என்பதைக் குறிக்கிறது. வெற்று மதிப்புகள் சராசரியை மாற்றும்; நகல் வரிசைகள் இரட்டிப்பு எண்ணிக்கையை ஏற்படுத்தும்.",
        "outlier": "அவுட்லையர் என்பது மற்ற பதிவுகளிலிருந்து மிகவும் அதிகமாகவோ குறைவாகவோ வேறுபட்டு நிற்கும் அசாதாரண மதிப்பாகும்.",
        "avg_med": "சராசரி என்பது மொத்தத்தை எண்ணிக்கையால் வகுப்பதாகும்; இடைநிலை (Median) என்பது வரிசைப்படுத்தப்பட்ட மதிப்புகளின் சரியான நடு மதிப்பாகும்.",
        "quality_ex": "{missing} வெற்று மதிப்புகள் மற்றும் {dups} நகல் வரிசைகள் கண்டறியப்பட்டன.",
        "outlier_ex": "'{col}' மதிப்புகள் {min_v} முதல் {max_v} வரை உள்ளன (சராசரி {mean_v}).",
        "avg_med_ex": "'{col}' சராசரி {mean_v} மற்றும் நடு மதிப்பு (இடைநிலை) {med_v} ஆகும்.",
    },
    "te": {
        "kpi": "KPI (కీలక పనితీరు సూచిక) అనేది వ్యాపారం ఎలా నడుస్తుందో వెంటనే చూపించే ముఖ్యమైన స్కోర్ సంఖ్య.",
        "bi": "బిజినెస్ ఇంటెలిజెన్స్ సాధారణ ఫైల్ డేటాను సులభమైన చార్ట్‌లు, ముఖ్య సంఖ్యలు మరియు ఆచరణాత్మక నిర్ణయాలుగా మారుస్తుంది.",
        "quality": "డేటా నాణ్యత అంటే మీ ఫైల్ ఎంత పూర్తిగా మరియు నమ్మకంగా ఉందో తెలియజేస్తుంది. ఖాళీ విలువలు సగటును మార్చగలవు మరియు నకిలీ వరుసలు ఒకే అమ్మకాన్ని రెండుసార్లు లెక్కించగలవు.",
        "outlier": "అవుట్‌లయర్ (అసాధారణ విలువ) అంటే సాధారణ రికార్డుల కంటే చాలా ఎక్కువ లేదా చాలా తక్కువగా ఉన్న విలువ.",
        "avg_med": "సగటు అంటే మొత్తాన్ని సంఖ్యతో భాగించడం; మధ్యస్థం (Median) అంటే వరుసగా అమర్చినప్పుడు ఖచ్చితంగా మధ్యలో ఉండే విలువ.",
        "quality_ex": "{missing} ఖాళీ విలువలు మరియు {dups} నకిలీ వరుసలు కనుగొనబడ్డాయి.",
        "outlier_ex": "'{col}' విలువలు {min_v} నుండి {max_v} వరకు ఉన్నాయి (సగటు {mean_v}).",
        "avg_med_ex": "'{col}' సగటు {mean_v} మరియు మధ్య విలువ (మధ్యస్థం) {med_v}.",
    },
    "mr": {
        "kpi": "KPI (मुख्य कार्यप्रदर्शन निर्देशक) म्हणजे व्यवसायाची कामगिरी एका दृष्टीक्षेपात दाखवणारा महत्त्वाचा आकडा.",
        "bi": "बिझनेस इंटेलिजन्स डेटाचे सोप्या चार्टमध्ये, महत्त्वाच्या आकड्यांमध्ये आणि योग्य निर्णयांमध्ये रूपांतर करते.",
        "quality": "डेटा गुणवत्ता म्हणजे तुमची फाईल किती पूर्ण आणि विश्वासार्ह आहे. गहाळ मूल्ये सरासरी बदलू शकतात आणि डुप्लिकेट ओळी दुहेरी मोजणी करू शकतात.",
        "outlier": "आउटलायर म्हणजे इतर नेहमीच्या नोंदींपेक्षा खूप मोठे किंवा खूप लहान असे असामान्य मूल्य.",
        "avg_med": "सरासरी म्हणजे एकूण बेरजेला संख्येने भागणे, तर मध्य (Median) म्हणजे चढत्या क्रमाने लावल्यावर मधोमध येणारी किंमत.",
        "quality_ex": "{missing} गहाळ मूल्ये आणि {dups} डुप्लिकेट ओळी आढळल्या आहेत.",
        "outlier_ex": "'{col}' मधील मूल्ये {min_v} ते {max_v} दरम्यान आहेत (सरासरी {mean_v}).",
        "avg_med_ex": "'{col}' ची सरासरी {mean_v} आणि मध्य मूल्य {med_v} आहे.",
    },
}


def _headline_summary(
    analytics: Dict[str, Any],
    kpi_label_fn: Callable,
    fmt_fn: Callable,
    lang: str,
    currency: str = "USD",
) -> str:
    S = SUMMARY_BITS.get(lang, SUMMARY_BITS["en"])
    kpis = analytics.get("kpis", [])
    if kpis:
        parts = []
        for k in kpis[:3]:
            col_hint = f"{k.get('key', '')} {k.get('label', '')} {k.get('source_column', '')}"
            is_num = k.get("kpi_type", "numeric") == "numeric" and isinstance(k.get("value"), (int, float))
            formatted = fmt_fn(k["value"], col_hint if is_num else "", currency)
            parts.append(f"{kpi_label_fn(k, lang)}: {formatted}")
        return ", ".join(parts)
    num_stats = analytics.get("numeric_statistics", [])
    if num_stats:
        s = num_stats[0]
        return f"{S['avg']} {s['column']}: {fmt_fn(s['mean'], s['column'], currency)}"
    return f"{analytics.get('column_count', 0)} {S['cols_analyzed']}"


def _top_segment_summary(analytics: Dict[str, Any], lang: str = "en") -> str:
    S = SUMMARY_BITS.get(lang, SUMMARY_BITS["en"])
    cat_info = analytics.get("categorical_information", [])
    for c in cat_info:
        vals = c.get("top_values", [])
        if vals:
            top = vals[0]
            return S["top_seg"].format(col=c["column"], val=top["value"], pct=top["percentage"])
    return S["default_seg"]


def build_plain_dataset_explanation(
    analytics: Dict[str, Any],
    kpi_label_fn: Callable,
    fmt_fn: Callable,
    solutions_fn: Callable,
    L: Dict[str, str],
    lang: str,
    currency: str = "USD",
) -> str:
    """Produces a clear, jargon-free explanation of the uploaded dataset for non-technical users."""
    P = PLAIN_OVERVIEW_TEXT.get(lang, PLAIN_OVERVIEW_TEXT["en"])
    filename = analytics.get("filename", "your file")
    row_count = analytics.get("row_count", 0)
    col_count = analytics.get("column_count", 0)
    cats = ", ".join(analytics.get("categorical_columns", [])[:4]) or "key groups"
    nums = ", ".join(analytics.get("numeric_columns", [])[:4]) or "measured figures"
    date_summary = analytics.get("date_summary", [])
    missing = analytics.get("missing_values", {}).get("total_missing_cells", 0)
    dups = analytics.get("duplicate_rows", 0)

    lines = [
        P["intro"].format(filename=filename, rows=f"{row_count:,}", cols=col_count),
        P["tracks"].format(cats=cats, nums=nums),
    ]
    if date_summary:
        d = date_summary[0]
        lines.append(P["period"].format(min_d=d["min_date"], max_d=d["max_date"], days=f"{d['date_range_days']:,}"))

    headline = _headline_summary(analytics, kpi_label_fn, fmt_fn, lang, currency=currency)
    lines.append(P["headline"].format(kpis=headline))

    if missing == 0 and dups == 0:
        lines.append(P["health_clean"])
    else:
        lines.append(P["health_issues"].format(missing=f"{missing:,}", dups=f"{dups:,}"))

    sols = solutions_fn(analytics, L, lang, currency=currency)
    if sols:
        clean_sol = sols[0].lstrip("• ").strip()
        lines.append(P["next_step"].format(sol=clean_sol))

    return "\n\n".join(lines)


def _explain_bi_concept(
    q: str,
    analytics: Dict[str, Any],
    kpi_label_fn: Callable,
    fmt_fn: Callable,
    lang: str,
    currency: str = "USD",
) -> Optional[str]:
    G = GENERAL_PROMPTS_TEXT.get(lang, GENERAL_PROMPTS_TEXT["en"])
    C = CONCEPT_EXPLANATIONS.get(lang, CONCEPT_EXPLANATIONS["en"])
    filename = analytics.get("filename", "your dataset")
    kpis = analytics.get("kpis", [])
    missing = analytics.get("missing_values", {}).get("total_missing_cells", 0)
    dups = analytics.get("duplicate_rows", 0)
    num_stats = analytics.get("numeric_statistics", [])

    # Never hijack metric/column queries like "What is total revenue and average revenue?"
    metric_words = ["revenue", "sales", "profit", "price", "cost", "amount", "discount", "orders", "quantity", "units", "total"]
    has_metric_query = any(re.search(rf"\b{w}\b", q) for w in metric_words)

    asks_definition = any(p in q for p in ["what is ", "what are ", "meaning of ", "explain kpi", "difference between", "why data quality", "क्या है", "अर्थ", "ಎಂದರೇನು", "ಅರ್ಥ", "என்றால் என்ன", "அர்த்தம்", "అంటే ఏమిటి", "అర్థం", "म्हणजे काय"])
    if not asks_definition:
        return None

    if "kpi" in q and not has_metric_query:
        if kpis:
            k0 = kpis[0]
            col_hint = f"{k0.get('key', '')} {k0.get('label', '')} {k0.get('source_column', '')}" if k0.get("kpi_type", "numeric") == "numeric" else ""
            ex = f"{kpi_label_fn(k0, lang)} = {fmt_fn(k0['value'], col_hint, currency)}"
        else:
            ex = C["kpi"]
        return f"{C['kpi']}\n\n{G['concept_example'].format(filename=filename, example=ex)}"

    if any(p in q for p in ["business intelligence", "what is bi", "genbi", "data analytics"]):
        headline = _headline_summary(analytics, kpi_label_fn, fmt_fn, lang, currency=currency)
        return f"{C['bi']}\n\n{G['concept_example'].format(filename=filename, example=headline)}"

    if any(p in q for p in ["what is data quality", "why data quality", "meaning of missing", "meaning of duplicate"]) and not has_metric_query:
        ex = C["quality_ex"].format(missing=f"{missing:,}", dups=f"{dups:,}")
        return f"{C['quality']}\n\n{G['concept_example'].format(filename=filename, example=ex)}"

    if any(p in q for p in ["what is outlier", "what is anomaly", "meaning of outlier"]) and not has_metric_query:
        if num_stats:
            s0 = num_stats[0]
            ex = C["outlier_ex"].format(
                col=s0["column"],
                min_v=fmt_fn(s0["min"], s0["column"], currency),
                max_v=fmt_fn(s0["max"], s0["column"], currency),
                mean_v=fmt_fn(s0["mean"], s0["column"], currency),
            )
        else:
            ex = C["outlier"]
        return f"{C['outlier']}\n\n{G['concept_example'].format(filename=filename, example=ex)}"

    if not has_metric_query and (
        "difference between mean and median" in q
        or any(p in q for p in ["what is average", "what is mean", "what is median", "meaning of average", "meaning of median"])
    ):
        if num_stats:
            s0 = num_stats[0]
            ex = C["avg_med_ex"].format(
                col=s0["column"],
                mean_v=fmt_fn(s0["mean"], s0["column"], currency),
                med_v=fmt_fn(s0["median"], s0["column"], currency),
            )
        else:
            ex = C["avg_med"]
        return f"{C['avg_med']}\n\n{G['concept_example'].format(filename=filename, example=ex)}"

    return None


def answer_general_or_conceptual_prompt(
    question: str,
    analytics: Dict[str, Any],
    kpi_label_fn: Callable,
    fmt_fn: Callable,
    solutions_fn: Callable,
    L: Dict[str, str],
    lang: str,
    currency: str = "USD",
) -> Optional[str]:
    """Handles greetings, manager briefings, BI concepts, and open-ended prompts across all 6 languages."""
    q = normalize_multilingual_query(question)
    G = GENERAL_PROMPTS_TEXT.get(lang, GENERAL_PROMPTS_TEXT["en"])
    S = SUMMARY_BITS.get(lang, SUMMARY_BITS["en"])
    filename = analytics.get("filename", "your dataset")
    row_count = analytics.get("row_count", 0)
    headline = _headline_summary(analytics, kpi_label_fn, fmt_fn, lang, currency=currency)

    # 1. Manager / client / presentation briefing (check before generic 'help me' greeting)
    if any(w in q for w in ["present", "presentation", "manager", "boss", "client", "meeting", "pitch", "viva", "stakeholder", "executive"]):
        date_summary = analytics.get("date_summary", [])
        period = f" ({date_summary[0]['min_date']} – {date_summary[0]['max_date']})" if date_summary else ""
        leader = _top_segment_summary(analytics, lang=lang)
        sols = solutions_fn(analytics, L, lang, currency=currency)
        action = sols[0].lstrip("• ").strip() if sols else S["default_action"]
        return "\n".join(
            [
                G["manager_title"].format(filename=filename),
                G["manager_p1"].format(rows=f"{row_count:,}", period=period, headline=headline),
                G["manager_p2"].format(leader=leader),
                G["manager_p3"].format(action=action),
            ]
        )

    # 2. Conceptual BI / analytics questions
    concept_reply = _explain_bi_concept(q, analytics, kpi_label_fn, fmt_fn, lang, currency=currency)
    if concept_reply:
        return concept_reply

    # 3. Greetings & capabilities
    q_raw_lower = question.strip().lower()
    if re.fullmatch(r"(hi|hello|hey|good morning|good afternoon|good evening|namaste|hii+|नमस्ते|नमस्कार|ನಮಸ್ಕಾರ|ಹಲೋ|வணக்கம்|నమస్కారం|హలో)[!.\s।]*", q_raw_lower) or any(
        p in q for p in ["who are you", "what can you do", "how can you help", "help me"]
    ):
        return (
            G["greeting"].format(filename=filename)
            + "\n\n"
            + G["quick_highlight"].format(rows=f"{row_count:,}", headline=headline)
        )

    return None


def build_open_ended_solution_reply(
    analytics: Dict[str, Any],
    kpi_label_fn: Callable,
    fmt_fn: Callable,
    solutions_fn: Callable,
    L: Dict[str, str],
    lang: str,
    currency: str = "USD",
) -> str:
    """Friendly, helpful fallback for any broad or external prompt when Gemini key isn't active."""
    G = GENERAL_PROMPTS_TEXT.get(lang, GENERAL_PROMPTS_TEXT["en"])
    S = SUMMARY_BITS.get(lang, SUMMARY_BITS["en"])
    filename = analytics.get("filename", "your dataset")
    headline = _headline_summary(analytics, kpi_label_fn, fmt_fn, lang, currency=currency)
    sols = solutions_fn(analytics, L, lang, currency=currency)
    action = sols[0].lstrip("• ").strip() if sols else S["default_action"]
    return G["open_help"].format(filename=filename, headline=headline, action=action)
