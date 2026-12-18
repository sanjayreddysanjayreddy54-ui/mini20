import re
from typing import List, Tuple

# Compound phrases handled BEFORE single-word rules so phrases like
# Marathi "गहाळ मूल्ये" ("missing values") or "डुप्लिकेट ओळी" ("duplicate rows")
# do not accidentally match single tokens inside them.
COMPOUND_TERM_MAP: List[Tuple[str, str]] = [
    # Missing-value compound phrases across all languages
    ("गहाळ मूल्ये", "missing"), ("गहाळ मूल्य", "missing"),
    ("रिकाम्या मूल्या", "missing"), ("रिकामी मूल्ये", "missing"),
    ("खाली मान", "missing"), ("अनुपलब्ध मान", "missing"), ("लापता मान", "missing"),
    ("अनुपलब्ध मूल्य", "missing"), ("खाली मूल्य", "missing"),
    ("விடுபட்ட மதிப்பு", "missing"), ("வெற்று மதிப்பு", "missing"),
    ("ಖಾಲಿ ಮೌಲ್ಯ", "missing"), ("ಕಾಣೆಯಾದ ಮೌಲ್ಯ", "missing"),
    ("ఖాళీ విలువ", "missing"), ("తప్పిపోయిన విలువ", "missing"),
    ("missing value", "missing"), ("missing values", "missing"),
    # Duplicate-row compound phrases
    ("डुप्लिकेट पंक्ति", "duplicate"), ("नकली पंक्ति", "duplicate"),
    ("डुप्लिकेट ओळी", "duplicate"), ("डुप्लिकेट ओळ", "duplicate"), ("दुबार ओळी", "duplicate"),
    ("நகல் வரிசை", "duplicate"), ("ನಕಲಿ ಸಾಲು", "duplicate"), ("నకిలీ వరుస", "duplicate"),
    ("duplicate row", "duplicate"), ("duplicate rows", "duplicate"),
    # Data-quality compound phrases
    ("डेटा गुणवत्ता", "quality"), ("डेटा की गुणवत्ता", "quality"), ("डाटा गुणवत्ता", "quality"),
    ("தரவு தரம்", "quality"), ("தரவுத் தரம்", "quality"),
    ("ಡೇಟಾ ಗುಣಮಟ್ಟ", "quality"), ("డేటా నాణ్యత", "quality"),
    # Row-count & column-count compound phrases
    ("कितनी पंक्ति", "row_count"), ("कितने पंक्ति", "row_count"), ("कुल पंक्ति", "row_count"),
    ("कितने रिकॉर्ड", "row_count"), ("कुल रिकॉर्ड", "row_count"),
    ("किती ओळी", "row_count"), ("एकूण ओळी", "row_count"), ("किती नोंदी", "row_count"),
    ("எத்தனை வரிசை", "row_count"), ("மொத்த வரிசை", "row_count"), ("எத்தனை பதிவு", "row_count"),
    ("ಎಷ್ಟು ಸಾಲು", "row_count"), ("ಒಟ್ಟು ಸಾಲು", "row_count"),
    ("ఎన్ని వరుస", "row_count"), ("మొత్తం వరుస", "row_count"),
    ("कितने स्तंभ", "col_list"), ("कितनी कॉलम", "col_list"), ("कितने कॉलम", "col_list"),
    ("किती स्तंभ", "col_list"), ("किती कॉलम", "col_list"),
    ("எத்தனை நெடுவரிசை", "col_list"), ("எத்தனை காலம்", "col_list"),
    ("ಎಷ್ಟು ಕಾಲಂ", "col_list"), ("ఎన్ని నిలువు వరుస", "col_list"),
    # Explicit dataset overview phrases
    ("सरल भाषा", "explain simple non-technical"), ("आसान भाषा", "explain simple non-technical"),
    ("सोप्या भाषेत", "explain simple non-technical"), ("साध्या भाषेत", "explain simple non-technical"),
    ("எளிய தமிழில்", "explain simple non-technical"), ("எளிய மொழியில்", "explain simple non-technical"),
    ("ಸರಳ ಕನ್ನಡ", "explain simple non-technical"), ("ಸುಲಭವಾಗಿ", "explain simple non-technical"),
    ("సులభమైన భాష", "explain simple non-technical"),
]

# Regional words/stems & Speech-to-Text loanwords across Hindi, Kannada, Tamil, Telugu, Marathi.
MULTILINGUAL_TERM_MAP: List[Tuple[str, str]] = [
    # Greetings
    ("नमस्ते", "hello"), ("नमस्कार", "hello"), ("हलो", "hello"), ("हेलो", "hello"),
    ("ಹಲೋ", "hello"), ("ನಮಸ್ಕಾರ", "hello"), ("வணக்கம்", "hello"), ("ஹலோ", "hello"),
    ("నమస్కారం", "hello"), ("హలో", "hello"),
    # Dataset / File
    ("डेटासेट", "dataset"), ("डेटा सेट", "dataset"), ("डाटासेट", "dataset"), ("डाटा सेट", "dataset"),
    ("डेटा", "dataset"), ("डाटा", "dataset"), ("फाइल", "file"), ("फ़ाइल", "file"),
    ("ಡೇಟಾಸೆಟ್", "dataset"), ("ಡೇಟಾ ಸೆಟ್", "dataset"), ("ಡೇಟಾ", "dataset"), ("ಫೈಲ್", "file"),
    ("தரவுத்தொகுப்", "dataset"), ("தரவு", "dataset"), ("டேட்டாசெட்", "dataset"), ("டேட்டா செட்", "dataset"), ("கோப்பு", "file"),
    ("డేటాసెట్", "dataset"), ("డేటా సెట్ట", "dataset"), ("డేటా సెట్", "dataset"), ("డేటా శెట్టినా", "dataset"),
    ("డేటా", "dataset"), ("ఫైల్", "file"),
    ("फाईल", "file"), ("माहिती", "overview detail"),
    # Explain / Summarize / Show / Why
    ("समझा", "explain simple"), ("बता", "explain"), ("दिखा", "show"), ("विवरण", "explain overview"),
    ("सारांश", "summary overview"), ("सरल", "simple non-technical"), ("आसान", "simple non-technical"),
    ("क्यों", "why reason"), ("कारण", "reason why"), ("वजह", "reason why"),
    ("ವಿವರಿಸಿ", "explain simple"), ("ವಿವರಣೆ", "explain overview"), ("ತಿಳಿಸಿ", "explain"),
    ("ತೋರಿಸಿ", "show"), ("ಸರಳ", "simple non-technical"), ("ಸುಲಭ", "simple non-technical"), ("ಸಾರಾಂಶ", "summary overview"),
    ("ಏಕೆ", "why reason"), ("ಕಾರಣ", "reason why"),
    ("விளக்", "explain simple"), ("சொல்லு", "explain"), ("கூறு", "explain"),
    ("காட்", "show"), ("காண்பி", "show"), ("தெரிவி", "explain"),
    ("எளிய", "simple non-technical"), ("சுருக்க", "summary overview"), ("விவர", "explain detail"),
    ("ஏன்", "why reason"), ("காரணம்", "reason why"),
    ("వివరించ", "explain simple"), ("చెప్ప", "explain"), ("చూపించ", "show"),
    ("వివరా", "explain detail"), ("సరళ", "simple non-technical"), ("సులభ", "simple non-technical"),
    ("సారాంశ", "summary overview"), ("ఎందుకు", "why reason"), ("కారణం", "reason why"),
    ("समजा", "explain simple"), ("सांग", "explain"), ("दाखव", "show"),
    ("सोप्या", "simple non-technical"), ("सोपे", "simple non-technical"), ("साध्या", "simple non-technical"),
    ("आढावा", "overview summary"), ("का", "why"),
    # Aggregations
    ("कुल", "total sum"), ("संपूर्ण", "total sum"), ("टोटल", "total sum"),
    ("ಒಟ್ಟು", "total sum"), ("மொத்த", "total sum"), ("டோட்டல்", "total sum"),
    ("మొత్తం", "total sum"), ("ఒట్టు", "total sum"), ("एकूण", "total sum"),
    ("औसत", "average mean"), ("एवरेज", "average mean"),
    ("ಸರಾಸರಿ", "average mean"), ("சராசரி", "average mean"), ("ஆவரேஜ்", "average mean"),
    ("సగటు", "average mean"), ("सरासरी", "average mean"), ("एव्हरेज", "average mean"),
    ("माध्यिका", "median"), ("ಮಧ್ಯಮ", "median"), ("இடைநிலை", "median"),
    ("మధ్యస్థ", "median"), ("मध्य मूल्य", "median"), ("मध्य किंमत", "median"), ("मध्ये", "in"),
    ("कितन", "how many total"), ("ಎಷ್ಟು", "how many total"),
    ("எத்தனை", "how many count"), ("எவ்வளவு", "how many total"),
    ("ఎన్ని", "how many count"), ("ఎంత", "how many total"), ("किती", "how many total"),
    # Highest / Top / Best vs Lowest / Worst
    ("सबसे अधिक", "highest top"), ("सबसे ज्यादा", "highest top"), ("सबसे ज़्यादा", "highest top"),
    ("ज्यादा", "highest"), ("ज़्यादा", "highest"), ("सर्वाधिक", "highest top"),
    ("शीर्ष", "top highest"), ("सर्वोत्तम", "best top"), ("अधिकतम", "highest maximum"),
    ("टॉप", "top highest"), ("बेस्ट", "best top"), ("हाईएस्ट", "highest top"),
    ("सबसे कम", "lowest minimum"), ("न्यूनतम", "lowest minimum"), ("खराब", "worst lowest"), ("कमजोर", "lowest worst"),
    ("ಅತಿ ಹೆಚ್ಚು", "highest top"), ("ಹೆಚ್ಚು", "highest"), ("ಗರಿಷ್ಠ", "highest maximum"),
    ("ಅಗ್ರ", "top highest"), ("ಆಗ್ರ", "top highest"), ("ಟಾಪ್", "top highest"),
    ("ಉತ್ತಮ", "best top"), ("ಕನಿಷ್ಠ", "lowest minimum"), ("ಅತ್ಯಂತ ಕಡಿಮೆ", "lowest worst"), ("ಅತಿ ಕಡಿಮೆ", "lowest minimum"), ("ದುರ್ಬಲ", "lowest worst"),
    ("அதிகபட்ச", "highest maximum"), ("அதிகமான", "highest top"), ("அதிக", "highest top"),
    ("உயர்ந்த", "highest top"), ("சிறந்த", "top best"), ("முன்னணி", "top best"),
    ("டாப்", "top highest"), ("பெஸ்ட்", "best top"),
    ("குறைந்தபட்ச", "lowest minimum"), ("குறைந்த", "lowest worst"), ("பலவீன", "lowest worst"),
    ("అత్యధిక", "highest top"), ("గరిష్ట", "highest maximum"), ("అగ్ర", "top highest"),
    ("టాప్", "top highest"), ("ఉత్తమ", "best top"), ("అత్యల్ప", "lowest minimum"), ("తక్కువ", "lowest worst"), ("బలహీన", "lowest worst"),
    ("सर्वात जास्त", "highest top"), ("जास्त", "highest"), ("कमाल", "highest maximum"),
    ("किमान", "lowest minimum"), ("सर्वात कमी", "lowest minimum"), ("कमी", "lowest worst"), ("कमकुवत", "lowest worst"),
    # Which / Compare
    ("कौन", "which"), ("किस", "which"), ("तुलना", "compare"), ("अंतर", "compare difference"),
    ("ಯಾವ", "which"), ("ಹೋಲಿಸಿ", "compare"), ("ಹೋಲಿಕೆ", "compare"), ("ವ್ಯತ್ಯಾಸ", "compare difference"), ("ಪ್ರಕಾರ", "by"),
    ("எந்த", "which"), ("எது", "which"), ("ஒப்பி", "compare"), ("வேறுபாடு", "compare difference"),
    ("ఏ", "which"), ("ఏది", "which"), ("ఏవి", "which"), ("పోల్చ", "compare"), ("తేడా", "compare difference"),
    ("कोणता", "which"), ("कोणती", "which"), ("कोणते", "which"), ("कोणत्या", "which"), ("फरक", "compare difference"),
    # Rows & Columns
    ("पंक्ति", "row"), ("कतार", "row"), ("रिकॉर्ड", "records"),
    ("स्तंभ", "col_list"), ("कॉलम", "col_list"),
    ("ಸಾಲು", "row"), ("ಕಾಲಂ", "col_list"), ("ದಾಖಲೆ", "records"),
    ("வரிசை", "row"), ("நெடுவரிசை", "col_list"), ("காலம்", "col_list"), ("பதிவு", "records"),
    ("వరుస", "row"), ("నిలువు వరుస", "col_list"), ("రికార్డు", "records"),
    ("ओळ", "row"), ("नोंद", "records"),
    # Business Metrics across all 5 Indic scripts
    ("राजस्व", "revenue"), ("आमदनी", "revenue"), ("आय", "revenue"), ("रेवेन्यू", "revenue"), ("रिवेन्यू", "revenue"),
    ("बिक्री", "sales"), ("सेल्स", "sales"),
    ("मुनाफा", "profit"), ("मुनाफ़ा", "profit"), ("लाभ", "profit"), ("प्रॉफिट", "profit"),
    ("मार्जिन", "margin"), ("लागत", "cost"), ("खर्च", "cost"), ("टैक्स", "tax"),
    ("ऑर्डर", "orders"), ("कीमत", "price"), ("प्राइस", "price"), ("मात्रा", "quantity"), ("क्वांटिटी", "quantity"),
    ("छूट", "discount"), ("डिस्काउंट", "discount"),
    ("ಆದಾಯ", "revenue"), ("ರೆವೆನ್ಯೂ", "revenue"), ("ಮಾರಾಟ", "sales"), ("ಸೇಲ್ಸ್", "sales"),
    ("ಲಾಭ", "profit"), ("ಮಾರ್ಜಿನ್", "margin"), ("ವೆಚ್ಚ", "cost"), ("ತೆರಿಗೆ", "tax"),
    ("ಆರ್ಡರ್", "orders"), ("ಬೆಲೆ", "price"), ("ಪ್ರಮಾಣ", "quantity"), ("ರಿಯಾಯಿತಿ", "discount"), ("ತಳ್ಳುபடி", "discount"),
    ("வருவாய்", "revenue"), ("வருமான", "revenue"), ("ரெவென்யூ", "revenue"), ("ரெவன்யூ", "revenue"),
    ("விற்பனை", "sales"), ("சேல்ஸ்", "sales"),
    ("லாப", "profit"), ("ப்ராஃபிட்", "profit"), ("பிராபிட்", "profit"), ("மார்ஜின்", "margin"),
    ("செலவு", "cost"), ("வரி", "tax"),
    ("ஆர்டர்", "orders"), ("விலை", "price"), ("ப்ரைஸ்", "price"),
    ("அளவு", "quantity"), ("குவான்டிட்டி", "quantity"), ("தள்ளுபடி", "discount"),
    ("ఆదాయం", "revenue"), ("రెవెన్యూ", "revenue"), ("అమ్మకా", "sales"), ("అమ్మకం", "sales"), ("సేల్స్", "sales"),
    ("లాభం", "profit"), ("మార్జిన్", "margin"), ("ఖర్చు", "cost"), ("పన్ను", "tax"),
    ("ఆర్డర్", "orders"), ("ధర", "price"), ("పరిమాణం", "quantity"), ("తగ్గింపు", "discount"), ("డిస్కౌంట్", "discount"),
    ("महसूल", "revenue"), ("उत्पन्न", "revenue"), ("रेव्हेन्यू", "revenue"),
    ("विक्री", "sales"), ("नफा", "profit"), ("फायदा", "profit"), ("प्रॉफिट", "profit"),
    ("किंमत", "price"), ("प्राईस", "price"), ("प्रमाण", "quantity"), ("सवलत", "discount"),
    # Business Dimensions
    ("श्रेणी", "category"), ("वर्ग", "category"), ("कैटेगरी", "category"), ("कॅटेगरी", "category"), ("கேட்டகிரி", "category"),
    ("उत्पाद", "product"), ("उत्पादन", "product"), ("प्रोडक्ट", "product"), ("प्रॉडक्ट", "product"), ("ப்ராடக்ட்", "product"),
    ("क्षेत्र", "region"), ("रीजन", "region"), ("रिजन", "region"),
    ("प्रांत", "region"), ("प्रदेश", "region"), ("विभाग", "region"),
    ("प्रദേശ", "region"), ("ಪ್ರದೇಶ", "region"), ("ರೀಜನ್", "region"), ("ಪುರಾತನ", "region"),
    ("பகுதி", "region"), ("பிராந்திய", "region"), ("மண்டல", "region"), ("ரீஜியன்", "region"), ("ரீஜன்", "region"), ("இடங்க", "region"),
    ("ప్రాంత", "region"), ("రీజన్", "region"), ("రీసన్", "region"), ("ప్లేసెస్", "region"),
    ("शहर", "city"), ("सिटी", "city"), ("ನಗರ", "city"), ("நகர", "city"), ("சிட்டி", "city"), ("నగర", "city"),
    ("राज्य", "state"), ("ರಾಜ್ಯ", "state"), ("மாநில", "state"), ("రాష్ట్ర", "state"),
    ("ग्राहक", "customer"), ("कस्टमर", "customer"), ("ಗ್ರಾಹಕ", "customer"), ("வாடிக்கையாளர்", "customer"), ("కస్టమర్", "customer"),
    ("माध्यम", "channel"), ("चैनल", "channel"), ("चॅनेल", "channel"), ("சேனல்", "channel"), ("ಚಾನೆಲ್", "channel"), ("ఛానెల్", "channel"),
    ("स्टोर", "store"), ("दुकान", "store"), ("ಸ್ಟೋರ್", "store"), ("மಳಿಗೆ", "store"), ("கடை", "store"), ("స్టోర్", "store"),
    ("भुगतान", "payment"), ("पेमेंट", "payment"), ("ಪಾವತಿ", "payment"), ("கட்டணம்", "payment"), ("చెల్లింపు", "payment"),
    ("வகை", "category"), ("தயாரிப்", "product"), ("பொருள்", "product"),
    ("వర్గం", "category"), ("ఉత్పత్తి", "product"),
    ("ವರ್ಗ", "category"), ("ಉತ್ಪನ್ನ", "product"),
    ("रिटर्न", "return"), ("वापसी", "return"), ("ವಾಪಸ್", "return"), ("திரும்ப", "return"), ("రిటర్న్", "return"),
    # Time periods across all 5 Indic scripts
    ("महीना", "month monthly"), ("महीने", "month monthly"), ("माह", "month monthly"), ("मासिक", "monthly"),
    ("तिमाही", "quarter"), ("साल", "year yearly"), ("वर्ष", "year yearly"),
    ("ತಿಂಗಳು", "month monthly"), ("ಮಾಸಿಕ", "monthly"), ("ವರ್ಷ", "year yearly"),
    ("மாதம்", "month monthly"), ("மாத", "month monthly"), ("ஆண்டு", "year yearly"), ("வருடம்", "year yearly"),
    ("నెల", "month monthly"), ("సంవత్సరం", "year yearly"), ("త్రైమాసిక", "quarter"),
    ("महिना", "month monthly"), ("महिन्या", "month monthly"), ("वार्षिक", "yearly"),
    # Common Indian directions & major cities (mapped cleanly so filter queries work in regional scripts!)
    ("दक्षिण", "south"), ("उत्तर", "north"), ("पूर्व", "east"), ("पश्चिम", "west"),
    ("தெற்கு", "south"), ("வடக்கு", "north"), ("கிழக்கு", "east"), ("மேற்கு", "west"),
    ("ದಕ್ಷಿಣ", "south"), ("ಉತ್ತರ", "north"), ("ಪೂರ್ವ", "east"), ("ಪಶ್ಚಿಮ", "west"),
    ("దక్షిణ", "south"), ("ఉత్తర", "north"), ("తూర్పు", "east"), ("పడమర", "west"),
    ("चेन्नई", "chennai"), ("சென்னை", "chennai"), ("చెన్నై", "chennai"), ("ಚೆನ್ನೈ", "chennai"),
    ("बेंगलुरु", "bengaluru bangalore"), ("बंगलौर", "bengaluru bangalore"),
    ("ಬೆಂಗಳೂರು", "bengaluru bangalore"), ("பெங்களூரு", "bengaluru bangalore"), ("బెంగళూరు", "bengaluru bangalore"),
    ("मुंबई", "mumbai"), ("ಮುಂಬೈ", "mumbai"), ("மும்பை", "mumbai"), ("ముంబై", "mumbai"),
    ("दिल्ली", "delhi"), ("ದೆಹಲಿ", "delhi"), ("டெல்லி", "delhi"), ("ఢిల్లీ", "delhi"),
    ("कोलकाता", "kolkata"), ("ಕೋಲ್ಕತ್ತಾ", "kolkata"), ("கொல்கத்தா", "kolkata"), ("కోల్‌కతా", "kolkata"), ("కోల్కతా", "kolkata"),
    ("हैदराबाद", "hyderabad"), ("ಹೈದರಾಬಾದ್", "hyderabad"), ("ஹைதராபாத்", "hyderabad"), ("హైదరాబాద్", "hyderabad"),
    ("पुणे", "pune"), ("ಪುಣೆ", "pune"), ("புனே", "pune"), ("పుణె", "pune"),
    ("अहमदाबाद", "ahmedabad"), ("जयपुर", "jaipur"), ("सूरत", "surat"), ("लखनऊ", "lucknow"),
    ("ऑनलाइन", "online"), ("ಆನ್‌ಲೈನ್", "online"), ("ஆன்லைன்", "online"), ("ఆన్లైన్", "online"), ("ऑनलाईन", "online"),
    ("रिटेल", "retail"), ("ರಿಟೇಲ್", "retail"), ("ரீடெய்ல்", "retail"), ("రిటైల్", "retail"),
    ("मार्केटप्लेस", "marketplace"), ("ಮಾರ್ಕೆಟ್‌ಪ್ಲೇಸ್", "marketplace"),
    # Data Quality / Outliers / Correlation / Charts / Trends / Solutions
    ("खाली", "missing"), ("अनुपलब्ध", "missing"), ("लापता", "missing"), ("गहाळ", "missing"), ("मिसिंग", "missing"),
    ("ಖಾಲಿ", "missing"), ("ಕಾಣೆಯಾದ", "missing"), ("விடுபட்ட", "missing"), ("வெற்று", "missing"),
    ("ఖాళీ", "missing"), ("తప్పిపోయిన", "missing"), ("లేని", "missing"),
    ("गुणवत्ता", "quality"), ("क्वालिटी", "quality"),
    ("डुप्लिकेट", "duplicate"), ("नकली", "duplicate"), ("दुबार", "duplicate"),
    ("ನಕಲಿ", "duplicate"), ("நகல்", "duplicate"), ("டூப்ளிகேட்", "duplicate"), ("నకిలీ", "duplicate"),
    ("आउटलायर", "outlier"), ("असामान्य", "outlier anomaly"),
    ("ಔಟ್‌ಲೈಯರ್", "outlier"), ("ಅಸಾಮಾನ್ಯ", "outlier anomaly"),
    ("அவுட்லையர்", "outlier"), ("அசாதாரண", "outlier anomaly"),
    ("అవుట్‌లయర్", "outlier"), ("అసాధారణ", "outlier anomaly"),
    ("सहसंबंध", "correlation"), ("ಸಂಬಂಧ", "correlation"), ("தொடர்பு", "correlation"), ("సహసంబంధం", "correlation"),
    ("चार्ट", "chart"), ("ग्राफ", "chart graph"),
    ("ಚಾರ್ಟ್", "chart"), ("ಗ್ರಾಫ್", "chart graph"),
    ("விளக்கப்பட", "chart"), ("வரைபட", "chart graph"), ("சார்ட்", "chart"),
    ("చార్ట్", "chart"), ("గ్రాఫ్", "chart graph"), ("आलेख", "chart graph"),
    ("रुझान", "trend"), ("ट्रेंड", "trend"), ("भविष्य", "predict future"), ("पूर्वानुमान", "forecast predict"),
    ("ಪ್ರವೃತ್ತಿ", "trend"), ("ಭವಿಷ್ಯ", "predict future"), ("ಮುನ್ಸೂಚನೆ", "forecast predict"),
    ("போக்கு", "trend"), ("எதிர்கால", "predict future"), ("முன்னறிவி", "forecast predict"), ("ட்ரெண்ட்", "trend"),
    ("ధోరణి", "trend"), ("ట్రెండ్", "trend"), ("భవిష్యత్తు", "predict future"), ("అంచనా", "forecast predict"),
    ("वेळेचा कल", "trend"), ("अंदाज", "forecast predict"), ("भाकीत", "forecast predict"),
    ("समाधान", "solution"), ("उपाय", "solution action"), ("सुझाव", "recommend suggest"), ("सुधार", "improve"), ("बढ़ा", "increase grow"),
    ("ಪರಿಹಾರ", "solution"), ("ಸಲಹೆ", "recommend suggest"), ("ಸುಧಾರಣೆ", "improve"), ("ಹೆಚ್ಚಿಸ", "increase grow"),
    ("தீர்வு", "solution"), ("பரிந்துரை", "recommend suggest"), ("மேம்படுத்", "improve"), ("அதிகரி", "increase grow"),
    ("పరిష్కార", "solution"), ("సలహా", "recommend suggest"), ("మెరుగుపరచ", "improve"), ("పెంచ", "increase grow"),
    ("शिफारस", "recommend suggest"), ("सल्ला", "recommend suggest"), ("सुधारणा", "improve"), ("वाढव", "increase grow"),
    ("मैनेजर", "manager"), ("प्रबंधक", "manager"), ("प्रेजेंटेशन", "presentation"), ("ಮ್ಯಾನೇಜರ್", "manager"), ("ಪ್ರೆಸೆಂಟೇಶನ್", "presentation"),
    ("மேலாளர்", "manager"), ("మేనేజర్", "manager"), ("मॅनेजर", "manager"),
    ("केपीआई", "kpi"), ("ಕೆಪಿಐ", "kpi"), ("கேபிಐ", "kpi"), ("కేపీఐ", "kpi"), ("केपीआय", "kpi"),
    # Transliterated Indian English (Hindi / Marathi / Tamil / Telugu / Kannada)
    ("kya hai", "what is"), ("kitna", "how many total"), ("kitni", "how many total"), ("kiti", "how many total"),
    ("kul", "total"), ("ekun", "total"), ("motha", "total"), ("mottha", "total"), ("mottam", "total"),
    ("ausat", "average"), ("sarasari", "average"), ("sagatu", "average"),
    ("sabse jyada", "highest top"), ("sabse zyada", "highest top"), ("sabse kam", "lowest minimum"),
    ("sarvat jast", "highest top"), ("sarvat kami", "lowest minimum"),
    ("bikri", "sales"), ("vikri", "sales"), ("munafa", "profit"), ("nafa", "profit"),
    ("samjhao", "explain simple"), ("samajavun", "explain simple"), ("sanga", "explain"),
    ("upay", "solution"), ("samadhan", "solution"), ("sudhar", "improve"),
    ("yavudhu", "which"), ("chepu", "explain"), ("cheppu", "explain"),
    ("enna", "what"), ("ethana", "how many count"), ("evvalavu", "how many total"), ("edhu", "which"),
]

# Lightweight phonetic table across Devanagari, Kannada, Tamil, Telugu for matching dynamic proper nouns
_INDIC_CHAR_MAP = {
    # Devanagari (Hindi / Marathi)
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
    "ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u", "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ृ": "ri",
    "ं": "n", "ँ": "n", "ः": "h", "्": "", "ॉ": "o", "ॅ": "e",
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "f", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh",
    "ष": "sh", "स": "s", "ह": "h", "ळ": "l", "क्ष": "ksh", "ज्ञ": "gy", "ड़": "d", "ज़": "z", "फ़": "f",
    # Kannada
    "ಅ": "a", "ಆ": "a", "ಇ": "i", "ಈ": "i", "ಉ": "u", "ಊ": "u", "ಎ": "e", "ಏ": "e", "ಐ": "ai", "ಒ": "o", "ಓ": "o", "ಔ": "au",
    "ಾ": "a", "ಿ": "i", "ೀ": "i", "ು": "u", "ೂ": "u", "ೆ": "e", "ೇ": "e", "ೈ": "ai", "ೊ": "o", "ೋ": "o", "ೌ": "au", "್": "", "ಂ": "n",
    "ಕ": "k", "ಖ": "kh", "ಗ": "g", "ಘ": "gh", "ಚ": "ch", "ಛ": "ch", "ಜ": "j", "ಝ": "jh", "ಟ": "t", "ಠ": "th", "ಡ": "d", "ಢ": "dh", "ಣ": "n",
    "ತ": "t", "ಥ": "th", "ದ": "d", "ಧ": "dh", "ನ": "n", "ಪ": "p", "ಫ": "f", "ಬ": "b", "ಭ": "bh", "ಮ": "m", "ಯ": "y", "ರ": "r", "ಲ": "l", "ವ": "v", "ಶ": "sh", "ಷ": "sh", "ಸ": "s", "ಹ": "h", "ಳ": "l",
    # Tamil
    "அ": "a", "ஆ": "a", "இ": "i", "ஈ": "i", "உ": "u", "ஊ": "u", "எ": "e", "ஏ": "e", "ஐ": "ai", "ஒ": "o", "ஓ": "o", "ஔ": "au",
    "ா": "a", "ி": "i", "ீ": "i", "ு": "u", "ூ": "u", "ெ": "e", "ே": "e", "ை": "ai", "ொ": "o", "ோ": "o", "ௌ": "au", "்": "",
    "க": "k", "ங": "ng", "ச": "ch", "ஜ": "j", "ஞ": "n", "ட": "t", "ண": "n", "த": "t", "ந": "n", "ன": "n", "ப": "p", "ம": "m", "ய": "y", "ர": "r", "ற": "r", "ல": "l", "ள": "l", "ழ": "zh", "வ": "v", "ஷ": "sh", "ஸ": "s", "ஹ": "h",
    # Telugu
    "అ": "a", "ఆ": "a", "ఇ": "i", "ఈ": "i", "ఉ": "u", "ఊ": "u", "ఎ": "e", "ఏ": "e", "ఐ": "ai", "ఒ": "o", "ఓ": "o", "ఔ": "au",
    "ా": "a", "ి": "i", "ీ": "i", "ు": "u", "ూ": "u", "ె": "e", "ే": "e", "ై": "ai", "ొ": "o", "ో": "o", "ౌ": "au", "్": "", "ం": "n",
    "క": "k", "ఖ": "kh", "గ": "g", "ఘ": "gh", "చ": "ch", "ఛ": "ch", "జ": "j", "ఝ": "jh", "ట": "t", "ఠ": "th", "డ": "d", "ఢ": "dh", "ణ": "n",
    "త": "t", "థ": "th", "ద": "d", "ధ": "dh", "న": "n", "ప": "p", "ఫ": "f", "బ": "b", "భ": "bh", "మ": "m", "య": "y", "ర": "r", "ల": "l", "వ": "v", "శ": "sh", "ష": "sh", "స": "s", "హ": "h", "ళ": "l",
}


def transliterate_indic_tokens(text: str) -> List[str]:
    """Converts Indic-script tokens into approximate Latin stems for dynamic dataset value matching."""
    tokens = re.findall(r"[\u0900-\u0D7F]+", text or "")
    latin_tokens: List[str] = []
    for tok in tokens:
        # Strip common attached case suffixes before transliterating
        cleaned = re.sub(r"(ನಲ್ಲಿ|ಯಲ್ಲಿ|ದಲ್ಲಿ|ಗಳಲ್ಲಿ|க்கு|இல்|யில்|லோ|లో|కు|ని|मध्ये|तील|चे|ची|चा)$", "", tok)
        out = "".join(_INDIC_CHAR_MAP.get(ch, "") for ch in cleaned)
        out = re.sub(r"(.)\1+", r"\1", out).strip()
        if len(out) >= 3:
            latin_tokens.append(out)
    return latin_tokens


def normalize_multilingual_query(question: str) -> str:
    """
    Normalizes regional-script and transliterated questions (Hindi, Kannada, Tamil,
    Telugu, Marathi) by expanding compound domain phrases first and then individual
    analytical stems into canonical English tokens for the query engine.
    """
    raw_lower = question.strip().lower()
    working = raw_lower
    mapped_tokens: List[str] = []

    for phrase, canonical in COMPOUND_TERM_MAP:
        if phrase in working:
            mapped_tokens.append(canonical)
            working = working.replace(phrase, " ")

    # Boundary treats Indic letters and combining vowel marks (U+0900-U+0D7F) as word characters
    # so vowel signs like ा/ि/ி/ు never create false mid-word boundaries.
    for term, canonical in MULTILINGUAL_TERM_MAP:
        if re.search(rf"(?<![\w\u0900-\u0D7F]){re.escape(term)}", working):
            mapped_tokens.append(canonical)

    if not mapped_tokens:
        return raw_lower

    return f"{raw_lower} {' '.join(mapped_tokens)}"
