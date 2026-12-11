"""Rich multilingual (English + Hindi + Gujarati) seed dataset for ExamSetu.

Covers:
- Competitive Exams: Bank PRO, Bank Clerk, Patwari, Gramsevak, Teacher (TGT), Teacher (PGT),
  JEE, NEET, CTET, General GK across States (Gujarat, Rajasthan, MP, National).
- School Exams: CBSE, GBSE, RBSE, MPBSE for Classes 5 to 12 (including Class 11 & 12 Streams:
  Science, Commerce, Humanities).
- Question Formats: Objective (Text + Photo Recognition), True/False, One Word, Matching, Fill in the Blank.
"""

import sqlite3
from pathlib import Path
from urllib.parse import quote


def _svg_data_uri(svg_markup: str) -> str:
    return "data:image/svg+xml;utf8," + quote(svg_markup.strip())


# Crisp vector illustrations for Photo Recognition objective questions
IMG_RIGHT_TRIANGLE = _svg_data_uri(
    """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 200">
    <rect width="320" height="200" rx="14" fill="#f8fafc"/>
    <polygon points="60,160 240,160 60,45" fill="#e0e7ff" stroke="#4f46e5" stroke-width="4"/>
    <rect x="60" y="142" width="18" height="18" fill="none" stroke="#4f46e5" stroke-width="3"/>
    <text x="42" y="108" font-family="sans-serif" font-size="16" font-weight="bold" fill="#1e293b">3 cm</text>
    <text x="135" y="182" font-family="sans-serif" font-size="16" font-weight="bold" fill="#1e293b">4 cm</text>
    <text x="155" y="92" font-family="sans-serif" font-size="16" font-weight="bold" fill="#dc2626">?</text>
    </svg>"""
)

IMG_SERIES_CIRCUIT = _svg_data_uri(
    """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 200">
    <rect width="320" height="200" rx="14" fill="#f8fafc"/>
    <rect x="50" y="45" width="220" height="110" rx="8" fill="none" stroke="#334155" stroke-width="3"/>
    <rect x="115" y="33" width="90" height="24" rx="4" fill="#fef3c7" stroke="#d97706" stroke-width="2.5"/>
    <text x="142" y="50" font-family="sans-serif" font-size="14" font-weight="bold" fill="#92400e">R = 4Ω</text>
    <circle cx="160" cy="155" r="18" fill="#dbeafe" stroke="#2563eb" stroke-width="2.5"/>
    <text x="144" y="160" font-family="sans-serif" font-size="13" font-weight="bold" fill="#1d4ed8">12V</text>
    <circle cx="270" cy="100" r="14" fill="#ecfdf5" stroke="#059669" stroke-width="2.5"/>
    <text x="265" y="105" font-family="sans-serif" font-size="14" font-weight="bold" fill="#047857">A</text>
    <text x="88" y="104" font-family="sans-serif" font-size="13" fill="#475569">Find Ammeter Reading (I)</text>
    </svg>"""
)

IMG_PLANT_CELL_CHLOROPLAST = _svg_data_uri(
    """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 200">
    <rect width="320" height="200" rx="14" fill="#f0fdf4"/>
    <rect x="45" y="25" width="230" height="150" rx="22" fill="#dcfce7" stroke="#15803d" stroke-width="5"/>
    <rect x="57" y="37" width="206" height="126" rx="14" fill="#f7fee7" stroke="#4ade80" stroke-width="2"/>
    <ellipse cx="135" cy="100" rx="42" ry="26" fill="#bae6fd" stroke="#0284c7" stroke-width="2.5"/>
    <circle cx="210" cy="76" r="20" fill="#fde68a" stroke="#d97706" stroke-width="2.5"/>
    <ellipse cx="195" cy="132" rx="22" ry="11" fill="#16a34a" stroke="#14532d" stroke-width="2"/>
    <line x1="195" y1="132" x2="275" y2="148" stroke="#dc2626" stroke-width="2.5"/>
    <text x="278" y="152" font-family="sans-serif" font-size="15" font-weight="bold" fill="#dc2626">X</text>
    <text x="72" y="190" font-family="sans-serif" font-size="12" fill="#166534">Identify green organelle marked X</text>
    </svg>"""
)

IMG_TRAFFIC_NO_ENTRY = _svg_data_uri(
    """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 200">
    <rect width="320" height="200" rx="14" fill="#f8fafc"/>
    <circle cx="160" cy="95" r="62" fill="#dc2626"/>
    <rect x="112" y="83" width="96" height="24" rx="4" fill="#ffffff"/>
    <text x="86" y="182" font-family="sans-serif" font-size="13" font-weight="bold" fill="#334155">Identify this road/traffic sign</text>
    </svg>"""
)

IMG_INDIA_GUJARAT_MAP = _svg_data_uri(
    """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 200">
    <rect width="320" height="200" rx="14" fill="#eff6ff"/>
    <path d="M80,65 L145,55 L175,85 L155,118 L175,145 L140,160 L110,130 L72,115 L92,92 Z" fill="#fde68a" stroke="#b45309" stroke-width="3"/>
    <circle cx="132" cy="98" r="6" fill="#dc2626"/>
    <text x="144" y="102" font-family="sans-serif" font-size="13" font-weight="bold" fill="#991b1b">?</text>
    <text x="65" y="184" font-family="sans-serif" font-size="12" font-weight="bold" fill="#1e3a8a">Westernmost State of India (Longest Coastline)</text>
    </svg>"""
)

IMG_PH_SCALE = _svg_data_uri(
    """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 200">
    <rect width="320" height="200" rx="14" fill="#f8fafc"/>
    <rect x="25" y="75" width="75" height="36" fill="#ef4444"/><rect x="100" y="75" width="45" height="36" fill="#f59e0b"/>
    <rect x="145" y="75" width="30" height="36" fill="#22c55e"/>
    <rect x="175" y="75" width="55" height="36" fill="#3b82f6"/><rect x="230" y="75" width="65" height="36" fill="#7c3aed"/>
    <text x="32" y="99" font-family="sans-serif" font-size="14" font-weight="bold" fill="#fff">0 - 4</text>
    <text x="155" y="99" font-family="sans-serif" font-size="14" font-weight="bold" fill="#fff">7</text>
    <text x="242" y="99" font-family="sans-serif" font-size="14" font-weight="bold" fill="#fff">11-14</text>
    <line x1="160" y1="45" x2="160" y2="72" stroke="#0f172a" stroke-width="3"/>
    <text x="115" y="38" font-family="sans-serif" font-size="14" font-weight="bold" fill="#0f172a">Pure Water (pH = ?)</text>
    </svg>"""
)

IMG_BAR_CHART = _svg_data_uri(
    """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 200">
    <rect width="320" height="200" rx="14" fill="#f8fafc"/>
    <line x1="50" y1="160" x2="285" y2="160" stroke="#334155" stroke-width="2.5"/>
    <line x1="50" y1="30" x2="50" y2="160" stroke="#334155" stroke-width="2.5"/>
    <rect x="75" y="100" width="35" height="60" fill="#6366f1"/><text x="80" y="94" font-family="sans-serif" font-size="12" font-weight="bold">30</text><text x="83" y="176" font-family="sans-serif" font-size="11">Q1</text>
    <rect x="130" y="70" width="35" height="90" fill="#0ea5e9"/><text x="135" y="64" font-family="sans-serif" font-size="12" font-weight="bold">45</text><text x="138" y="176" font-family="sans-serif" font-size="11">Q2</text>
    <rect x="185" y="50" width="35" height="110" fill="#10b981"/><text x="190" y="44" font-family="sans-serif" font-size="12" font-weight="bold">55</text><text x="193" y="176" font-family="sans-serif" font-size="11">Q3</text>
    <rect x="240" y="80" width="35" height="80" fill="#f59e0b"/><text x="245" y="74" font-family="sans-serif" font-size="12" font-weight="bold">40</text><text x="248" y="176" font-family="sans-serif" font-size="11">Q4</text>
    </svg>"""
)


def get_seed_users() -> list[tuple[str, str, str, str, str, str]]:
    """Return (username, display_name, mobile_number, role, preferred_medium, password)."""
    return [
        ("admin", "Exam Admin", "9000000001", "admin", "en", "admin123"),
        ("student1", "Aarav Sharma", "9000000002", "student", "en", "student123"),
        ("student2", "प्रिया वर्मा", "9000000003", "student", "hi", "student123"),
    ]


def _q(
    author_id: int,
    qtype: str,
    exam_category: str,
    exam_name: str,
    subject: str,
    topic: str,
    en: dict | None,
    hi: dict | None = None,
    gu: dict | None = None,
    *,
    state_name: str = "All",
    grade: str = "All",
    stream: str = "All",
    difficulty: str = "medium",
    status: str = "verified",
    verified_by: int | None = None,
    image_data: str | None = None,
) -> dict:
    langs = [lang for lang, content in (("en", en), ("hi", hi), ("gu", gu)) if content is not None]
    return {
        "author_id": author_id,
        "qtype": qtype,
        "exam_category": exam_category,
        "exam_name": exam_name,
        "state_name": state_name,
        "grade": grade,
        "stream": stream,
        "subject": subject,
        "topic": topic,
        "difficulty": difficulty,
        "available_mediums": ",".join(langs) or "en",
        "image_data": image_data,
        "status": status,
        "verified_by": verified_by if status == "verified" else None,
        "content_en": en,
        "content_hi": hi,
        "content_gu": gu,
    }


def load_cbse_it_pyq_rows() -> list[tuple[str, str, str, str, str, str, str, str]]:
    """Parse CBSE Class 10 IT (402) PYQ rows from sql/cbse_it_class10_20yr_pyq.sql."""
    sql_path = Path(__file__).resolve().parent / "sql" / "cbse_it_class10_20yr_pyq.sql"
    if not sql_path.is_file():
        return []
    raw_sql = sql_path.read_text(encoding="utf-8")
    sqlite_sql = raw_sql.replace("INT PRIMARY KEY AUTO_INCREMENT", "INTEGER PRIMARY KEY AUTOINCREMENT")
    sqlite_sql = sqlite_sql.replace(") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;", ");")
    mem = sqlite3.connect(":memory:")
    try:
        mem.executescript(sqlite_sql)
        return mem.execute(
            "SELECT chapter_name, question_with_year, option_a, option_b, option_c, option_d, correct_answer, explanation "
            "FROM cbse_it_class10_20yr_pyq ORDER BY question_no ASC"
        ).fetchall()
    finally:
        mem.close()


def _load_cbse_it_class10_pyqs(author_id: int) -> list[dict]:
    """Convert CBSE Class 10 IT (402) PYQ rows into pending ExamSetu question dicts."""
    letter_to_idx = {"A": 0, "B": 1, "C": 2, "D": 3}
    items = []
    for chapter, question, opt_a, opt_b, opt_c, opt_d, ans_letter, explanation in load_cbse_it_pyq_rows():
        idx = letter_to_idx.get(str(ans_letter).strip().upper(), 0)
        items.append(
            _q(
                author_id,
                "objective",
                "school_exam",
                "CBSE",
                "it_402",
                chapter,
                {
                    "prompt": question,
                    "options": [opt_a, opt_b, opt_c, opt_d],
                    "correctIndex": idx,
                    "explanation": explanation,
                },
                grade="Class 10",
                stream="All",
                difficulty="medium",
                status="pending",
            )
        )
    return items


def get_seed_questions(admin_id: int, s1_id: int, s2_id: int) -> list[dict]:
    """Return comprehensive multilingual seed questions across competitive and school exams."""
    return [
        # =====================================================================
        # GENERAL GK (National / Multi-state Competitive) - 10+ questions
        # =====================================================================
        _q(
            admin_id, "objective", "competitive", "General GK", "gk", "Indian Constitution",
            {
                "prompt": "Which Article of the Indian Constitution abolishes 'Untouchability'?",
                "options": ["Article 14", "Article 17", "Article 19", "Article 21"],
                "correctIndex": 1,
                "explanation": "Article 17 abolishes untouchability and forbids its practice in any form.",
            },
            {
                "prompt": "भारतीय संविधान का कौन सा अनुच्छेद 'अस्पृश्यता' का अंत करता है?",
                "options": ["अनुच्छेद 14", "अनुच्छेद 17", "अनुच्छेद 19", "अनुच्छेद 21"],
                "correctIndex": 1,
                "explanation": "अनुच्छेद 17 अस्पृश्यता को समाप्त करता है और इसके आचरण को दंडनीय बनाता है।",
            },
            {
                "prompt": "ભારતીય બંધારણનો કયો અનુચ્છેદ 'અસ્પૃશ્યતા' નાબૂદ કરે છે?",
                "options": ["અનુચ્છેદ 14", "અનુચ્છેદ 17", "અનુચ્છેદ 19", "અનુચ્છેદ 21"],
                "correctIndex": 1,
                "explanation": "અનુચ્છેદ 17 અસ્પૃશ્યતા નાબૂદ કરે છે અને તેના પાલન પર પ્રતિબંધ મૂકે છે.",
            },
            state_name="National", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "competitive", "General GK", "gk", "Indian Geography",
            {
                "prompt": "Look at the highlighted map image. Which Indian state has the longest coastline?",
                "options": ["Maharashtra", "Gujarat", "Tamil Nadu", "Andhra Pradesh"],
                "correctIndex": 1,
                "explanation": "Gujarat has the longest coastline in India (approx. 1,600 km).",
            },
            {
                "prompt": "दिए गए मानचित्र को देखकर बताएं कि भारत के किस राज्य की तटरेखा सबसे लंबी है?",
                "options": ["महाराष्ट्र", "गुजरात", "तमिलनाडु", "आंध्र प्रदेश"],
                "correctIndex": 1,
                "explanation": "गुजरात की तटरेखा भारत में सबसे लंबी (लगभग 1,600 किमी) है।",
            },
            {
                "prompt": "આપેલા નકશાનું અવલોકન કરી જણાવો કે ભારતના કયા રાજ્યનો દરિયાકિનારો સૌથી લાંબો છે?",
                "options": ["મહારાષ્ટ્ર", "ગુજરાત", "તમિલનાડુ", "આંધ્રપ્રદેશ"],
                "correctIndex": 1,
                "explanation": "ગુજરાત ભારતનો સૌથી લાંબો દરિયાકિનારો (લગભગ 1,600 કિમી) ધરાવે છે.",
            },
            state_name="National", difficulty="easy", verified_by=admin_id, image_data=IMG_INDIA_GUJARAT_MAP,
        ),
        _q(
            s1_id, "objective", "competitive", "General GK", "gk", "Indian Geography",
            {
                "prompt": "Through how many Indian states does the Tropic of Cancer pass?",
                "options": ["6 states", "7 states", "8 states", "9 states"],
                "correctIndex": 2,
                "explanation": "It passes through 8 states: Gujarat, Rajasthan, MP, Chhattisgarh, Jharkhand, West Bengal, Tripura, and Mizoram.",
            },
            {
                "prompt": "कर्क रेखा भारत के कितने राज्यों से होकर गुजरती है?",
                "options": ["6 राज्य", "7 राज्य", "8 राज्य", "9 राज्य"],
                "correctIndex": 2,
                "explanation": "कर्क रेखा भारत के 8 राज्यों (गुजरात, राजस्थान, म.प्र., छत्तीसगढ़, झारखंड, प. बंगाल, त्रिपुरा, मिजोरम) से गुजरती है।",
            },
            {
                "prompt": "કર્કવૃત્ત ભારતના કેટલા રાજ્યોમાંથી પસાર થાય છે?",
                "options": ["6 રાજ્યો", "7 રાજ્યો", "8 રાજ્યો", "9 રાજ્યો"],
                "correctIndex": 2,
                "explanation": "કર્કવૃત્ત ગુજરાત, રાજસ્થાન, મધ્યપ્રદેશ સહિત ભારતના 8 રાજ્યોમાંથી પસાર થાય છે.",
            },
            state_name="National", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "competitive", "General GK", "gk", "Road Safety & Symbols",
            {
                "prompt": "Photo Recognition: What does the shown traffic sign indicate?",
                "options": ["Speed Limit", "No Entry", "Hospital Ahead", "One Way"],
                "correctIndex": 1,
                "explanation": "A red circle with a horizontal white bar indicates 'No Entry'.",
            },
            {
                "prompt": "चित्र पहचान: दिखाया गया ट्रैफिक संकेत क्या दर्शाता है?",
                "options": ["गति सीमा", "प्रवेश निषेध (No Entry)", "आगे अस्पताल", "एकतरफा मार्ग"],
                "correctIndex": 1,
                "explanation": "लाल वृत्त के बीच सफेद क्षैतिज पट्टी 'प्रवेश निषेध' (No Entry) दर्शाती है।",
            },
            {
                "prompt": "ફોટો ઓળખ: દર્શાવેલ ટ્રાફિક ચિહ્ન શું દર્શાવે છે?",
                "options": ["ઝડપ મર્યાદા", "પ્રવેશ બંધ (No Entry)", "આગળ હોસ્પિટલ", "એકમાર્ગી રસ્તો"],
                "correctIndex": 1,
                "explanation": "લાલ વર્તુળમાં સફેદ આડી પટ્ટી 'પ્રવેશ બંધ' (No Entry) સૂચવે છે.",
            },
            state_name="National", difficulty="easy", verified_by=admin_id, image_data=IMG_TRAFFIC_NO_ENTRY,
        ),
        _q(
            admin_id, "true_false", "competitive", "General GK", "polity", "Indian Parliament",
            {
                "prompt": "The Rajya Sabha is a permanent house and cannot be dissolved.",
                "correctBool": True,
                "explanation": "Under Article 83(1), Rajya Sabha is not subject to dissolution; one-third of its members retire every two years.",
            },
            {
                "prompt": "राज्यसभा एक स्थायी सदन है और इसे भंग नहीं किया जा सकता।",
                "correctBool": True,
                "explanation": "अनुच्छेद 83(1) के अनुसार राज्यसभा कभी भंग नहीं होती, इसके एक-तिहाई सदस्य हर दो वर्ष में सेवानिवृत्त होते हैं।",
            },
            {
                "prompt": "રાજ્યસભા એક કાયમી ગૃહ છે અને તેનું વિસર્જન થઈ શકતું નથી.",
                "correctBool": True,
                "explanation": "અનુચ્છેદ 83(1) મુજબ રાજ્યસભા કાયમી ગૃહ છે; દર બે વર્ષે તેના એક તૃતીયાંશ સભ્યો નિવૃત્ત થાય છે.",
            },
            state_name="National", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "one_word", "competitive", "General GK", "gk", "Space & Science",
            {
                "prompt": "Which Indian space agency launched Chandrayaan-3? (Abbreviation)",
                "answer": "ISRO",
                "acceptableAnswers": ["isro"],
                "hint": "Indian Space Research Organisation",
                "explanation": "ISRO successfully landed Chandrayaan-3 near the lunar south pole in August 2023.",
            },
            {
                "prompt": "चंद्रयान-3 किस भारतीय अंतरिक्ष एजेंसी द्वारा लॉन्च किया गया था? (संक्षिप्त नाम)",
                "answer": "ISRO",
                "acceptableAnswers": ["isro", "इसरो"],
                "hint": "भारतीय अंतरिक्ष अनुसंधान संगठन",
                "explanation": "ISRO ने अगस्त 2023 में चंद्रयान-3 को चंद्रमा के दक्षिणी ध्रुव के पास उतारा।",
            },
            {
                "prompt": "ચંદ્રયાન-3 કઈ ભારતીય અવકાશ સંસ્થા દ્વારા લોન્ચ કરવામાં આવ્યું હતું? (ટૂંકું નામ)",
                "answer": "ISRO",
                "acceptableAnswers": ["isro", "ઇસરો"],
                "hint": "ઇન્ડિયન સ્પેસ રિસર્ચ ઓર્ગેનાઇઝેશન",
                "explanation": "ISRO એ ઓગસ્ટ 2023 માં ચંદ્રયાન-3 સફળતાપૂર્વક ચંદ્ર પર ઉતાર્યું હતું.",
            },
            state_name="National", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "matching", "competitive", "General GK", "gk", "National Symbols & Days",
            {
                "prompt": "Match the National Days with their dates:",
                "pairs": [
                    {"left": "Republic Day", "right": "26 January"},
                    {"left": "National Science Day", "right": "28 February"},
                    {"left": "Teachers' Day (India)", "right": "5 September"},
                ],
                "explanation": "26 Jan is Republic Day, 28 Feb commemorates Raman Effect, and 5 Sep honors Dr. S. Radhakrishnan.",
            },
            {
                "prompt": "राष्ट्रीय दिवसों का उनकी तिथियों से मिलान करें:",
                "pairs": [
                    {"left": "गणतंत्र दिवस", "right": "26 जनवरी"},
                    {"left": "राष्ट्रीय विज्ञान दिवस", "right": "28 फरवरी"},
                    {"left": "शिक्षक दिवस", "right": "5 सितंबर"},
                ],
                "explanation": "26 जनवरी गणतंत्र दिवस, 28 फरवरी रमन प्रभाव दिवस और 5 सितंबर शिक्षक दिवस है।",
            },
            {
                "prompt": "રાષ્ટ્રીય દિવસોને તેમની તારીખ સાથે જોડો:",
                "pairs": [
                    {"left": "પ્રજાસત્તાક દિન", "right": "26 જાન્યુઆરી"},
                    {"left": "રાષ્ટ્રીય વિજ્ઞાન દિવસ", "right": "28 ફેબ્રુઆરી"},
                    {"left": "શિક્ષક દિન", "right": "5 સપ્ટેમ્બર"},
                ],
                "explanation": "26 જાન્યુઆરી પ્રજાસત્તાક દિન, 28 ફેબ્રુઆરી રાષ્ટ્રીય વિજ્ઞાન દિવસ અને 5 સપ્ટેમ્બર શિક્ષક દિન છે.",
            },
            state_name="National", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "fill_blank", "competitive", "General GK", "polity", "Fundamental Rights",
            {
                "prompt": "The Right to Education (Article 21A) provides free education to children aged 6 to ____ years.",
                "answer": "14",
                "acceptableAnswers": ["14", "fourteen"],
                "hint": "Two digits after 13",
                "explanation": "86th Constitutional Amendment (2002) inserted Article 21A for ages 6 to 14 years.",
            },
            {
                "prompt": "शिक्षा का अधिकार (अनुच्छेद 21A) 6 से ____ वर्ष के बच्चों को निःशुल्क शिक्षा प्रदान करता है।",
                "answer": "14",
                "acceptableAnswers": ["14", "चौदह"],
                "hint": "13 के बाद की संख्या",
                "explanation": "86वें संविधान संशोधन द्वारा 6 से 14 वर्ष के बच्चों के लिए शिक्षा का मौलिक अधिकार जोड़ा गया।",
            },
            {
                "prompt": "શિક્ષણનો અધિકાર (અનુચ્છેદ 21A) 6 થી ____ વર્ષના બાળકોને મફત શિક્ષણ આપે છે.",
                "answer": "14",
                "acceptableAnswers": ["14", "ચૌદ"],
                "hint": "13 પછીની સંખ્યા",
                "explanation": "86મા બંધારણીય સુધારાથી 6 થી 14 વર્ષના બાળકોને મફત અને ફરજિયાત શિક્ષણનો અધિકાર મળ્યો.",
            },
            state_name="National", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            s2_id, "objective", "competitive", "General GK", "history", "Freedom Movement",
            {
                "prompt": "Who founded the 'Brahmo Samaj' in 1828?",
                "options": ["Swami Vivekananda", "Raja Ram Mohan Roy", "Dayananda Saraswati", "Ishwar Chandra Vidyasagar"],
                "correctIndex": 1,
                "explanation": "Raja Ram Mohan Roy founded Brahmo Samaj in Calcutta in 1828.",
            },
            {
                "prompt": "1828 में 'ब्रह्म समाज' की स्थापना किसने की थी?",
                "options": ["स्वामी विवेकानंद", "राजा राममोहन राय", "दयानंद सरस्वती", "ईश्वर चंद्र विद्यासागर"],
                "correctIndex": 1,
                "explanation": "राजा राममोहन राय ने 1828 में कलकत्ता में ब्रह्म समाज की स्थापना की थी।",
            },
            {
                "prompt": "1828 માં 'બ્રહ્મો સમાજ'ની સ્થાપના કોણે કરી હતી?",
                "options": ["સ્વામી વિવેકાનંદ", "રાજા રામમોહન રોય", "દયાનંદ સરસ્વતી", "ઈશ્વરચંદ્ર વિદ્યાસાગર"],
                "correctIndex": 1,
                "explanation": "રાજા રામમોહન રોયે 1828માં કોલકાતામાં બ્રહ્મો સમાજની સ્થાપના કરી હતી.",
            },
            state_name="National", difficulty="medium", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "competitive", "General GK", "gk", "Freshwater Lakes",
            {
                "prompt": "Which is the largest freshwater lake in India?",
                "options": ["Chilika Lake", "Wular Lake", "Sambhar Lake", "Pulicat Lake"],
                "correctIndex": 1,
                "explanation": "Wular Lake in Jammu & Kashmir is the largest freshwater lake in India.",
            },
            {
                "prompt": "भारत की सबसे बड़ी मीठे पानी की झील कौन सी है?",
                "options": ["चिल्का झील", "वुलर झील", "सांभर झील", "पुलिकट झील"],
                "correctIndex": 1,
                "explanation": "जम्मू-कश्मीर में स्थित वुलर झील भारत की सबसे बड़ी मीठे पानी की झील है।",
            },
            {
                "prompt": "ભારતનું સૌથી મોટું મીઠા પાણીનું સરોવર કયું છે?",
                "options": ["ચિલ્કા સરોવર", "વુલર સરોવર", "સાંભર સરોવર", "પુલિકટ સરોવર"],
                "correctIndex": 1,
                "explanation": "જમ્મુ-કાશ્મીરમાં આવેલું વુલર સરોવર ભારતનું સૌથી મોટું મીઠા પાણીનું સરોવર છે.",
            },
            state_name="National", difficulty="easy", verified_by=admin_id,
        ),

        # =====================================================================
        # BANK PRO & BANK CLERK (Reasoning, Math, Banking Awareness, English, Computer)
        # =====================================================================
        _q(
            admin_id, "objective", "competitive", "Bank PRO", "math", "Data Interpretation",
            {
                "prompt": "Photo Recognition: Based on the quarterly sales bar chart, what is the average sales across Q1 to Q4?",
                "options": ["40.0", "42.5", "45.0", "47.5"],
                "correctIndex": 1,
                "explanation": "Total = 30 + 45 + 55 + 40 = 170. Average = 170 / 4 = 42.5.",
            },
            {
                "prompt": "चित्र पहचान: दिए गए बार चार्ट के अनुसार Q1 से Q4 तक औसत बिक्री क्या है?",
                "options": ["40.0", "42.5", "45.0", "47.5"],
                "correctIndex": 1,
                "explanation": "कुल = 30 + 45 + 55 + 40 = 170; औसत = 170 / 4 = 42.5।",
            },
            {
                "prompt": "ફોટો ઓળખ: આપેલા બાર ચાર્ટ મુજબ Q1 થી Q4 નું સરેરાશ વેચાણ કેટલું છે?",
                "options": ["40.0", "42.5", "45.0", "47.5"],
                "correctIndex": 1,
                "explanation": "કુલ = 30 + 45 + 55 + 40 = 170; સરેરાશ = 170 / 4 = 42.5.",
            },
            state_name="National", difficulty="medium", verified_by=admin_id, image_data=IMG_BAR_CHART,
        ),
        _q(
            admin_id, "objective", "competitive", "Bank PRO", "banking_awareness", "RBI & Monetary Policy",
            {
                "prompt": "Which rate is the interest rate at which the Reserve Bank of India lends short-term funds to commercial banks?",
                "options": ["Reverse Repo Rate", "Repo Rate", "CRR", "SLR"],
                "correctIndex": 1,
                "explanation": "Repo Rate is the rate at which RBI lends money to commercial banks against government securities.",
            },
            {
                "prompt": "वह ब्याज दर क्या कहलाती है जिस पर RBI वाणिज्यिक बैंकों को अल्पकालिक ऋण देता है?",
                "options": ["रिवर्स रेपो दर", "रेपो दर (Repo Rate)", "CRR", "SLR"],
                "correctIndex": 1,
                "explanation": "रेपो दर वह दर है जिस पर भारतीय रिज़र्व बैंक बैंकों को अल्पकालिक ऋण प्रदान करता है।",
            },
            {
                "prompt": "RBI વાણિજ્યિક બેંકોને ટૂંકા ગાળાનું ધિરાણ કયા વ્યાજ દરે આપે છે?",
                "options": ["રિવર્સ રેપો રેટ", "રેપો રેટ", "CRR", "SLR"],
                "correctIndex": 1,
                "explanation": "રેપો રેટ એ દર છે જેના પર RBI વાણિજ્યિક બેંકોને ટૂંકા ગાળાનું ધિરાણ આપે છે.",
            },
            state_name="National", difficulty="medium", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "competitive", "Bank PRO", "reasoning", "Number Series",
            {
                "prompt": "Find the next number in the series: 7, 14, 28, 56, ?",
                "options": ["98", "112", "104", "120"],
                "correctIndex": 1,
                "explanation": "Each term is multiplied by 2: 56 × 2 = 112.",
            },
            {
                "prompt": "श्रृंखला में अगला पद ज्ञात कीजिए: 7, 14, 28, 56, ?",
                "options": ["98", "112", "104", "120"],
                "correctIndex": 1,
                "explanation": "प्रत्येक संख्या पिछली संख्या की दोगुनी है: 56 × 2 = 112।",
            },
            {
                "prompt": "શ્રેણીમાં આગળની સંખ્યા શોધો: 7, 14, 28, 56, ?",
                "options": ["98", "112", "104", "120"],
                "correctIndex": 1,
                "explanation": "દરેક પદ અગાઉના પદના બમણું છે: 56 × 2 = 112.",
            },
            state_name="National", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "competitive", "Bank Clerk", "computer", "Networking & Protocols",
            {
                "prompt": "Which protocol is used for secure encrypted communication on the Web?",
                "options": ["FTP", "HTTP", "HTTPS", "SMTP"],
                "correctIndex": 2,
                "explanation": "HTTPS uses TLS/SSL encryption over HTTP.",
            },
            {
                "prompt": "वेब पर सुरक्षित एन्क्रिप्टेड संचार के लिए किस प्रोटोकॉल का उपयोग किया जाता है?",
                "options": ["FTP", "HTTP", "HTTPS", "SMTP"],
                "correctIndex": 2,
                "explanation": "HTTPS, HTTP के ऊपर TLS/SSL एन्क्रिप्शन का उपयोग करता है।",
            },
            {
                "prompt": "વેબ પર સુરક્ષિત એન્ક્રિપ્ટેડ સંચાર માટે કયો પ્રોટોકોલ વપરાય છે?",
                "options": ["FTP", "HTTP", "HTTPS", "SMTP"],
                "correctIndex": 2,
                "explanation": "HTTPS સુરક્ષિત સંચાર માટે TLS/SSL એન્ક્રિપ્શનનો ઉપયોગ કરે છે.",
            },
            state_name="National", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "one_word", "competitive", "Bank Clerk", "banking_awareness", "Banking Codes",
            {
                "prompt": "How many characters are there in an IFSC code used in Indian banking?",
                "answer": "11",
                "acceptableAnswers": ["11", "eleven"],
                "hint": "First 4 letters + 0 + 6 branch characters",
                "explanation": "IFSC is an 11-character alphanumeric code.",
            },
            {
                "prompt": "भारतीय बैंकिंग में उपयोग होने वाले IFSC कोड में कुल कितने अक्षर/अंक होते हैं?",
                "answer": "11",
                "acceptableAnswers": ["11", "ग्यारह"],
                "hint": "प्रथम 4 अक्षर + 0 + 6 शाखा कोड",
                "explanation": "IFSC कोड 11 अल्फ़ान्यूमेरिक वर्णों का होता है।",
            },
            {
                "prompt": "ભારતીય બેંકિંગમાં વપરાતા IFSC કોડમાં કુલ કેટલા અક્ષરો/અંકો હોય છે?",
                "answer": "11",
                "acceptableAnswers": ["11", "અગિયાર"],
                "hint": "પ્રથમ 4 અક્ષર + 0 + 6 શાખા કોડ",
                "explanation": "IFSC કોડ 11 અક્ષરોનો આલ્ફાન્યૂમેરિક કોડ હોય છે.",
            },
            state_name="National", difficulty="easy", verified_by=admin_id,
        ),

        # =====================================================================
        # PATWARI & GRAMSEVAK (Gujarat, Rajasthan, MP State GK + Rural Economy + Math)
        # =====================================================================
        _q(
            admin_id, "objective", "competitive", "Patwari", "rural_economy", "Panchayati Raj",
            {
                "prompt": "Which Constitutional Amendment gave constitutional status to Panchayati Raj Institutions?",
                "options": ["42nd Amendment", "73rd Amendment", "74th Amendment", "86th Amendment"],
                "correctIndex": 1,
                "explanation": "The 73rd Constitutional Amendment Act, 1992 added Part IX and the 11th Schedule.",
            },
            {
                "prompt": "किस संविधान संशोधन ने पंचायती राज संस्थाओं को संवैधानिक दर्जा दिया?",
                "options": ["42वां संशोधन", "73वां संशोधन", "74वां संशोधन", "86वां संशोधन"],
                "correctIndex": 1,
                "explanation": "73वें संविधान संशोधन अधिनियम, 1992 ने भाग IX और 11वीं अनुसूची जोड़ी।",
            },
            {
                "prompt": "કયા બંધારણીય સુધારા દ્વારા પંચાયતી રાજ સંસ્થાઓને બંધારણીય દરજ્જો મળ્યો?",
                "options": ["42મો સુધારો", "73મો સુધારો", "74મો સુધારો", "86મો સુધારો"],
                "correctIndex": 1,
                "explanation": "73મા બંધારણીય સુધારા અધિનિયમ, 1992 દ્વારા ભાગ IX અને 11મી અનુસૂચિ ઉમેરાઈ.",
            },
            state_name="Rajasthan", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "competitive", "Patwari", "state_gk", "Rajasthan State GK",
            {
                "prompt": "From which district of Rajasthan was the three-tier Panchayati Raj system inaugurated in 1959?",
                "options": ["Jaipur", "Nagaur", "Udaipur", "Jodhpur"],
                "correctIndex": 1,
                "explanation": "PM Jawaharlal Nehru inaugurated Panchayati Raj in Nagaur on 2 October 1959.",
            },
            {
                "prompt": "1959 में राजस्थान के किस जिले से त्रि-स्तरीय पंचायती राज व्यवस्था का शुभारंभ हुआ था?",
                "options": ["जयपुर", "नागौर", "उदयपुर", "जोधपुर"],
                "correctIndex": 1,
                "explanation": "2 अक्टूबर 1959 को पं. नेहरू ने नागौर से पंचायती राज का शुभारंभ किया।",
            },
            {
                "prompt": "1959માં રાજસ્થાનના કયા જિલ્લામાંથી ત્રિ-સ્તરીય પંચાયતી રાજ વ્યવસ્થાનો પ્રારંભ થયો હતો?",
                "options": ["જયપુર", "નાગૌર", "ઉદયપુર", "જોધપુર"],
                "correctIndex": 1,
                "explanation": "2 ઓક્ટોબર 1959ના રોજ નાગૌરથી પંચાયતી રાજનો પ્રારંભ થયો હતો.",
            },
            state_name="Rajasthan", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "competitive", "Patwari", "state_gk", "Gujarat State GK",
            {
                "prompt": "Which river is known as the 'Lifeline of Gujarat'?",
                "options": ["Sabarmati", "Narmada", "Tapi", "Mahi"],
                "correctIndex": 1,
                "explanation": "Narmada (Sardar Sarovar Project) is called the Lifeline of Gujarat.",
            },
            {
                "prompt": "किस नदी को 'गुजरात की जीवनरेखा' कहा जाता है?",
                "options": ["साबरमती", "नर्मदा", "तापी", "माही"],
                "correctIndex": 1,
                "explanation": "नर्मदा नदी (सरदार सरोवर परियोजना) को गुजरात की जीवनरेखा कहा जाता है।",
            },
            {
                "prompt": "કઈ નદીને 'ગુજરાતની જીવાદોરી' કહેવામાં આવે છે?",
                "options": ["સાબરમતી", "નર્મદા", "તાપી", "મહી"],
                "correctIndex": 1,
                "explanation": "નર્મદા નદી (સરદાર સરોવર યોજના) ને ગુજરાતની જીવાદોરી કહેવામાં આવે છે.",
            },
            state_name="Gujarat", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "competitive", "Patwari", "state_gk", "MP State GK",
            {
                "prompt": "Which city in Madhya Pradesh is famous for the Bhimbetka Rock Shelters (UNESCO site)?",
                "options": ["Raisen", "Indore", "Gwalior", "Jabalpur"],
                "correctIndex": 0,
                "explanation": "Bhimbetka Rock Shelters are located in Raisen district of Madhya Pradesh.",
            },
            {
                "prompt": "मध्यप्रदेश के किस जिले में भीमबेटका की गुफाएं (UNESCO विश्व धरोहर) स्थित हैं?",
                "options": ["रायसेन", "इंदौर", "ग्वालियर", "जबलपुर"],
                "correctIndex": 0,
                "explanation": "भीमबेटका शैल आश्रय मध्यप्रदेश के रायसेन जिले में स्थित हैं।",
            },
            {
                "prompt": "મધ્યપ્રદેશના કયા જિલ્લામાં ભીમબેટકાની ગુફાઓ (UNESCO સ્થળ) આવેલી છે?",
                "options": ["રાયસેન", "ઈન્દોર", "ગ્વાલિયર", "જબલપુર"],
                "correctIndex": 0,
                "explanation": "ભીમબેટકાની પ્રાગૈતિહાસિક ગુફાઓ મધ્યપ્રદેશના રાયસેન જિલ્લામાં આવેલી છે.",
            },
            state_name="MP", difficulty="medium", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "competitive", "Gramsevak", "rural_economy", "Village Governance",
            {
                "prompt": "Who acts as the Secretary of the Gram Panchayat in India?",
                "options": ["Sarpanch", "Gram Sevak / Panchayat Secretary", "Tehsildar", "Block Pramukh"],
                "correctIndex": 1,
                "explanation": "The Gram Sevak / Panchayat Secretary maintains records and acts as secretary of the Gram Panchayat.",
            },
            {
                "prompt": "भारत में ग्राम पंचायत के सचिव के रूप में कौन कार्य करता है?",
                "options": ["सरपंच", "ग्राम सेवक / पंचायत सचिव", "तहसीलदार", "ब्लॉक प्रमुख"],
                "correctIndex": 1,
                "explanation": "ग्राम सेवक / पंचायत सचिव ग्राम पंचायत के अभिलेखों का रखरखाव व सचिवीय कार्य करता है।",
            },
            {
                "prompt": "ભારતમાં ગ્રામ પંચાયતના સચિવ તરીકે કોણ કાર્ય કરે છે?",
                "options": ["સરપંચ", "ગ્રામ સેવક / તલાટી કમ મંત્રી", "મામલતદાર", "તાલુકા પ્રમુખ"],
                "correctIndex": 1,
                "explanation": "ગ્રામ સેવક / તલાટી કમ મંત્રી ગ્રામ પંચાયતના દફતર અને સચિવ તરીકેની કામગીરી સંભાળે છે.",
            },
            state_name="Gujarat", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "one_word", "competitive", "Patwari", "math", "Land Measurement",
            {
                "prompt": "How many square meters are equal to 1 Hectare?",
                "answer": "10000",
                "acceptableAnswers": ["10000", "10,000"],
                "hint": "100 m × 100 m",
                "explanation": "1 Hectare = 10,000 square meters.",
            },
            {
                "prompt": "1 हेक्टेयर में कितने वर्ग मीटर होते हैं?",
                "answer": "10000",
                "acceptableAnswers": ["10000", "10,000"],
                "hint": "100 मीटर × 100 मीटर",
                "explanation": "1 हेक्टेयर = 10,000 वर्ग मीटर।",
            },
            {
                "prompt": "1 હેક્ટરમાં કેટલા ચોરસ મીટર હોય છે?",
                "answer": "10000",
                "acceptableAnswers": ["10000", "10,000"],
                "hint": "100 મીટર × 100 મીટર",
                "explanation": "1 હેક્ટર = 10,000 ચોરસ મીટર થાય છે.",
            },
            state_name="MP", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "competitive", "Patwari", "computer", "MS Excel & Office",
            {
                "prompt": "In MS Excel, every formula must begin with which symbol?",
                "options": ["#", "=", "@", "$"],
                "correctIndex": 1,
                "explanation": "In MS Excel, formulas always begin with an equals (=) sign.",
            },
            {
                "prompt": "MS Excel में प्रत्येक फॉर्मूला किस चिह्न से शुरू होना चाहिए?",
                "options": ["#", "=", "@", "$"],
                "correctIndex": 1,
                "explanation": "MS Excel में हर फॉर्मूला '=' (बराबर) चिह्न से शुरू होता है।",
            },
            {
                "prompt": "MS Excel માં દરેક ફોર્મ્યુલા કયા ચિહ્નથી શરૂ થવી જોઈએ?",
                "options": ["#", "=", "@", "$"],
                "correctIndex": 1,
                "explanation": "MS Excel માં દરેક ફોર્મ્યુલા '=' ચિહ્નથી શરૂ થાય છે.",
            },
            state_name="Rajasthan", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "true_false", "competitive", "Patwari", "rural_economy", "Revenue Records",
            {
                "prompt": "Khasra / Jamabandi is an official land and crop cultivation register maintained at village level.",
                "correctBool": True,
                "explanation": "Khasra/Jamabandi records land parcels, ownership, and crop details maintained by the Patwari.",
            },
            {
                "prompt": "खसरा / जमाबंदी ग्राम स्तर पर रखा जाने वाला आधिकारिक भूमि एवं फसल अभिलेख है।",
                "correctBool": True,
                "explanation": "पटवारी द्वारा खसरा/जमाबंदी में भूमि स्वामित्व एवं फसल का विवरण दर्ज किया जाता है।",
            },
            {
                "prompt": "ખસરા / 7-12 ઉતારો ગ્રામ્ય સ્તરે રાખવામાં આવતો સત્તાવાર જમીન અને પાકનો દસ્તાવેજ છે.",
                "correctBool": True,
                "explanation": "તલાટી / પટવારી દ્વારા જમીન અને પાકની વિગતો આ દસ્તાવેજમાં નોંધવામાં આવે છે.",
            },
            state_name="MP", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "matching", "competitive", "Patwari", "computer", "Keyboard Shortcuts",
            {
                "prompt": "Match each keyboard shortcut with its function:",
                "pairs": [
                    {"left": "Ctrl + C", "right": "Copy"},
                    {"left": "Ctrl + V", "right": "Paste"},
                    {"left": "Ctrl + Z", "right": "Undo"},
                ],
                "explanation": "Ctrl+C copies, Ctrl+V pastes, and Ctrl+Z undoes the last action.",
            },
            {
                "prompt": "प्रत्येक कीबोर्ड शॉर्टकट को उसके कार्य से मिलाएं:",
                "pairs": [
                    {"left": "Ctrl + C", "right": "कॉपी (Copy)"},
                    {"left": "Ctrl + V", "right": "पेस्ट (Paste)"},
                    {"left": "Ctrl + Z", "right": "अन्डू (Undo)"},
                ],
                "explanation": "Ctrl+C से कॉपी, Ctrl+V से पेस्ट और Ctrl+Z से Undo होता है।",
            },
            {
                "prompt": "દરેક કીબોર્ડ શોર્ટકટને તેના કાર્ય સાથે જોડો:",
                "pairs": [
                    {"left": "Ctrl + C", "right": "કોપી (Copy)"},
                    {"left": "Ctrl + V", "right": "પેસ્ટ (Paste)"},
                    {"left": "Ctrl + Z", "right": "અન્ડૂ (Undo)"},
                ],
                "explanation": "Ctrl+C કોપી, Ctrl+V પેસ્ટ અને Ctrl+Z અન્ડૂ માટે વપરાય છે.",
            },
            state_name="Gujarat", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "fill_blank", "competitive", "Patwari", "hindi", "हिंदी समास",
            {
                "prompt": "'राजपुत्र' शब्द में ____ तत्पुरुष समास है।",
                "answer": "संबंध",
                "acceptableAnswers": ["संबंध", "sambandh"],
                "hint": "राजा का पुत्र",
                "explanation": "'राजा का पुत्र' में 'का' विभक्ति के कारण संबंध तत्पुरुष समास है।",
            },
            {
                "prompt": "'राजपुत्र' शब्द में ____ तत्पुरुष समास है।",
                "answer": "संबंध",
                "acceptableAnswers": ["संबंध", "sambandh"],
                "hint": "राजा का पुत्र",
                "explanation": "'राजा का पुत्र' में 'का' विभक्ति के कारण संबंध तत्पुरुष समास है।",
            },
            {
                "prompt": "'રાજપુત્ર' શબ્દમાં ____ તત્પુરુષ સમાસ છે.",
                "answer": "સંબંધ",
                "acceptableAnswers": ["સંબંધ", "संबंध", "sambandh"],
                "hint": "રાજાનો પુત્ર",
                "explanation": "'રાજાનો પુત્ર' માં 'નો' વિભક્તિ હોવાથી સંબંધ તત્પુરુષ સમાસ છે.",
            },
            state_name="MP", difficulty="medium", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "competitive", "Patwari", "gk", "State Capitals & Borders",
            {
                "prompt": "Which state shares its border with both Gujarat and Madhya Pradesh?",
                "options": ["Bihar", "Rajasthan", "Odisha", "Assam"],
                "correctIndex": 1,
                "explanation": "Rajasthan borders Gujarat to the southwest and Madhya Pradesh to the southeast.",
            },
            {
                "prompt": "कौन सा राज्य गुजरात और मध्यप्रदेश दोनों के साथ अपनी सीमा साझा करता है?",
                "options": ["बिहार", "राजस्थान", "ओडिशा", "असम"],
                "correctIndex": 1,
                "explanation": "राजस्थान गुजरात और मध्यप्रदेश दोनों राज्यों से सीमा साझा करता है।",
            },
            {
                "prompt": "કયું રાજ્ય ગુજરાત અને મધ્યપ્રદેશ બંને સાથે સરહદ ધરાવે છે?",
                "options": ["બિહાર", "રાજસ્થાન", "ઓડિશા", "આસામ"],
                "correctIndex": 1,
                "explanation": "રાજસ્થાન ગુજરાત અને મધ્યપ્રદેશ બંને રાજ્યોની સરહદે આવેલું છે.",
            },
            state_name="Rajasthan", difficulty="easy", verified_by=admin_id,
        ),

        # =====================================================================
        # TEACHER (TGT / PGT) & CTET
        # =====================================================================
        _q(
            admin_id, "objective", "competitive", "CTET", "pedagogy", "Child Development",
            {
                "prompt": "Who proposed the theory of 'Zone of Proximal Development' (ZPD)?",
                "options": ["Jean Piaget", "Lev Vygotsky", "B.F. Skinner", "Howard Gardner"],
                "correctIndex": 1,
                "explanation": "Lev Vygotsky introduced the socio-cultural theory and ZPD.",
            },
            {
                "prompt": "'समीपस्थ विकास का क्षेत्र' (ZPD) का सिद्धांत किसने प्रतिपादित किया?",
                "options": ["जीन पियाजे", "लेव वायगोत्स्की", "बी.एफ. स्किनर", "हॉवर्ड गार्डनर"],
                "correctIndex": 1,
                "explanation": "लेव वायगोत्स्की ने सामाजिक-सांस्कृतिक सिद्धांत और ZPD की अवधारणा दी।",
            },
            {
                "prompt": "'ઝોન ઓફ પ્રોક્સિમલ ડેવલપમેન્ટ' (ZPD) નો સિદ્ધાંત કોણે આપ્યો?",
                "options": ["જીન પિયાજે", "લેવ વાયગોત્સ્કી", "બી.એફ. સ્કિનર", "હોવર્ડ ગાર્ડનર"],
                "correctIndex": 1,
                "explanation": "લેવ વાયગોત્સ્કીએ સામાજિક-સાંસ્કૃતિક સિદ્ધાંત અને ZPD ની વિભાવના આપી.",
            },
            state_name="National", difficulty="medium", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "competitive", "Teacher (TGT)", "pedagogy", "NEP 2020",
            {
                "prompt": "What is the new curricular structure introduced under India's National Education Policy (NEP) 2020?",
                "options": ["10+2", "5+3+3+4", "6+3+3", "8+2+2"],
                "correctIndex": 1,
                "explanation": "NEP 2020 replaces 10+2 with the 5+3+3+4 pedagogical structure.",
            },
            {
                "prompt": "राष्ट्रीय शिक्षा नीति (NEP) 2020 के अंतर्गत नई शैक्षणिक संरचना क्या है?",
                "options": ["10+2", "5+3+3+4", "6+3+3", "8+2+2"],
                "correctIndex": 1,
                "explanation": "NEP 2020 में 10+2 के स्थान पर 5+3+3+4 संरचना लागू की गई है।",
            },
            {
                "prompt": "રાષ્ટ્રીય શિક્ષણ નીતિ (NEP) 2020 હેઠળ નવું અભ્યાસક્રમ માળખું શું છે?",
                "options": ["10+2", "5+3+3+4", "6+3+3", "8+2+2"],
                "correctIndex": 1,
                "explanation": "NEP 2020 માં 10+2 ને બદલે 5+3+3+4 માળખું અમલમાં આવ્યું છે.",
            },
            state_name="National", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "true_false", "competitive", "Teacher (PGT)", "pedagogy", "Assessment Methods",
            {
                "prompt": "Formative assessment is conducted during the learning process to provide ongoing feedback.",
                "correctBool": True,
                "explanation": "Formative assessment monitors student learning continuously to improve teaching and learning.",
            },
            {
                "prompt": "रचनात्मक मूल्यांकन (Formative Assessment) शिक्षण प्रक्रिया के दौरान निरंतर सुधार हेतु किया जाता है।",
                "correctBool": True,
                "explanation": "रचनात्मक मूल्यांकन सीखने की प्रक्रिया के बीच फीडबैक देने के लिए किया जाता है।",
            },
            {
                "prompt": "રચનાત્મક મૂલ્યાંકન (Formative Assessment) શીખવાની પ્રક્રિયા દરમિયાન સતત પ્રતિસાદ માટે કરવામાં આવે છે.",
                "correctBool": True,
                "explanation": "રચનાત્મક મૂલ્યાંકન અભ્યાસ દરમિયાન સુધારણા માટે કરવામાં આવે છે.",
            },
            state_name="National", difficulty="easy", verified_by=admin_id,
        ),

        # =====================================================================
        # JEE & NEET (Physics, Chemistry, Mathematics, Biology)
        # =====================================================================
        _q(
            admin_id, "objective", "competitive", "JEE", "physics", "Current Electricity",
            {
                "prompt": "Photo Recognition: In the given circuit (12V cell, R = 4Ω), what current does the ideal ammeter A read?",
                "options": ["2 A", "3 A", "4 A", "48 A"],
                "correctIndex": 1,
                "explanation": "By Ohm's Law, I = V / R = 12V / 4Ω = 3 A.",
            },
            {
                "prompt": "चित्र पहचान: दिए गए परिपथ (12V सेल, R = 4Ω) में आदर्श एमीटर A का पाठ्यांक क्या होगा?",
                "options": ["2 A", "3 A", "4 A", "48 A"],
                "correctIndex": 1,
                "explanation": "ओम के नियम से I = V / R = 12 / 4 = 3 A।",
            },
            {
                "prompt": "ફોટો ઓળખ: આપેલા પરિપથમાં (12V બેટરી, R = 4Ω) આદર્શ એમીટર A નું વાંચન કેટલું હશે?",
                "options": ["2 A", "3 A", "4 A", "48 A"],
                "correctIndex": 1,
                "explanation": "ઓહમના નિયમ મુજબ I = V / R = 12 / 4 = 3 A.",
            },
            state_name="National", difficulty="easy", verified_by=admin_id, image_data=IMG_SERIES_CIRCUIT,
        ),
        _q(
            admin_id, "objective", "competitive", "JEE", "math", "Calculus",
            {
                "prompt": "What is the derivative of sin(2x) with respect to x?",
                "options": ["cos(2x)", "2 cos(2x)", "-2 cos(2x)", "2 sin(2x)"],
                "correctIndex": 1,
                "explanation": "Using the chain rule, d/dx[sin(2x)] = 2 cos(2x).",
            },
            {
                "prompt": "x के सापेक्ष sin(2x) का अवकलज (derivative) क्या है?",
                "options": ["cos(2x)", "2 cos(2x)", "-2 cos(2x)", "2 sin(2x)"],
                "correctIndex": 1,
                "explanation": "शृंखला नियम से d/dx[sin(2x)] = 2 cos(2x)।",
            },
            {
                "prompt": "x ની સાપેક્ષે sin(2x) નું વિકલન શું થાય?",
                "options": ["cos(2x)", "2 cos(2x)", "-2 cos(2x)", "2 sin(2x)"],
                "correctIndex": 1,
                "explanation": "ચેઈન રૂલ મુજબ d/dx[sin(2x)] = 2 cos(2x).",
            },
            state_name="National", difficulty="medium", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "competitive", "JEE", "chemistry", "Atomic Structure",
            {
                "prompt": "Which quantum number determines the shape of an atomic orbital?",
                "options": ["Principal (n)", "Azimuthal (l)", "Magnetic (m)", "Spin (s)"],
                "correctIndex": 1,
                "explanation": "The azimuthal (subsidiary) quantum number l determines the orbital shape (s, p, d, f).",
            },
            {
                "prompt": "कौन सी क्वांटम संख्या परमाणु कक्षक (orbital) का आकार निर्धारित करती है?",
                "options": ["मुख्य (n)", "द्विगंशी / एज़िमुथल (l)", "चुंबकीय (m)", "चक्रण (s)"],
                "correctIndex": 1,
                "explanation": "द्विगंशी क्वांटम संख्या (l) कक्षक की आकृति (s, p, d, f) निर्धारित करती है।",
            },
            {
                "prompt": "કયો ક્વોન્ટમ આંક પરમાણ્વીય કક્ષક (orbital) નો આકાર નક્કી કરે છે?",
                "options": ["મુખ્ય (n)", "ગૌણ / એઝિમુથલ (l)", "ચુંબકીય (m)", "સ્પિન (s)"],
                "correctIndex": 1,
                "explanation": "ગૌણ ક્વોન્ટમ આંક (l) કક્ષકનો આકાર (s, p, d, f) દર્શાવે છે.",
            },
            state_name="National", difficulty="medium", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "competitive", "NEET", "biology", "Cell Biology",
            {
                "prompt": "Photo Recognition: Identify the green double-membrane organelle marked 'X' in the plant cell diagram.",
                "options": ["Mitochondria", "Chloroplast", "Golgi Body", "Lysosome"],
                "correctIndex": 1,
                "explanation": "Chloroplast contains chlorophyll and performs photosynthesis in plant cells.",
            },
            {
                "prompt": "चित्र पहचान: पादप कोशिका आरेख में 'X' द्वारा चिह्नित हरे अंगक की पहचान कीजिए।",
                "options": ["माइटोकॉन्ड्रिया", "हरितलवक (Chloroplast)", "गॉल्जीकाय", "लाइसोसोम"],
                "correctIndex": 1,
                "explanation": "हरितलवक (Chloroplast) में क्लोरोफिल होता है जो प्रकाश संश्लेषण करता है।",
            },
            {
                "prompt": "ફોટો ઓળખ: વનસ્પતિ કોષની આકૃતિમાં 'X' થી દર્શાવેલ લીલી અંગિકા ઓળખો.",
                "options": ["કણાભસૂત્ર", "હરિતકણ (Chloroplast)", "ગોલ્ગીકાય", "લાયસોસોમ"],
                "correctIndex": 1,
                "explanation": "હરિતકણ (Chloroplast) માં હરિતદ્રવ્ય હોય છે જે પ્રકાશસંશ્લેષણ કરે છે.",
            },
            state_name="National", difficulty="easy", verified_by=admin_id, image_data=IMG_PLANT_CELL_CHLOROPLAST,
        ),
        _q(
            admin_id, "objective", "competitive", "NEET", "biology", "Human Physiology",
            {
                "prompt": "Which chamber of the human heart pumps oxygenated blood into the aorta?",
                "options": ["Right Atrium", "Right Ventricle", "Left Atrium", "Left Ventricle"],
                "correctIndex": 3,
                "explanation": "The Left Ventricle has the thickest muscular wall and pumps oxygenated blood to the body via the aorta.",
            },
            {
                "prompt": "मानव हृदय का कौन सा कक्ष ऑक्सीजनयुक्त रक्त को महाधमनी (Aorta) में पंप करता है?",
                "options": ["दायां आलिंद", "दायां निलय", "बायां आलिंद", "बायां निलय"],
                "correctIndex": 3,
                "explanation": "बायां निलय (Left Ventricle) ऑक्सीजनयुक्त रक्त को महाधमनी के माध्यम से पूरे शरीर में भेजता है।",
            },
            {
                "prompt": "માનવ હૃદયનો કયો ખંડ ઓક્સિજનયુક્ત રુધિરને મહાધમનીમાં પંપ કરે છે?",
                "options": ["જમણું કર્ણક", "જમણું ક્ષેપક", "ડાબું કર્ણક", "ડાબું ક્ષેપક"],
                "correctIndex": 3,
                "explanation": "ડાબું ક્ષેપક (Left Ventricle) ઓક્સિજનયુક્ત રુધિરને મહાધમની દ્વારા શરીરમાં મોકલે છે.",
            },
            state_name="National", difficulty="medium", verified_by=admin_id,
        ),

        # =====================================================================
        # SCHOOL EXAMS — CLASSES 5 TO 10 (CBSE, GBSE, RBSE, MPBSE)
        # =====================================================================
        _q(
            admin_id, "objective", "school_exam", "CBSE", "science", "Acids, Bases & Salts",
            {
                "prompt": "Photo Recognition: On the pH scale shown, what is the pH value of pure neutral water at 25°C?",
                "options": ["2", "5", "7", "12"],
                "correctIndex": 2,
                "explanation": "Pure water is neutral and has a pH of exactly 7 at 25°C.",
            },
            {
                "prompt": "चित्र पहचान: दिखाए गए pH स्केल के अनुसार 25°C पर शुद्ध उदासीन जल का pH मान क्या होता है?",
                "options": ["2", "5", "7", "12"],
                "correctIndex": 2,
                "explanation": "शुद्ध जल उदासीन होता है और 25°C पर इसका pH मान 7 होता है।",
            },
            {
                "prompt": "ફોટો ઓળખ: દર્શાવેલ pH માપક્રમ મુજબ 25°C તાપમાને શુદ્ધ તટસ્થ પાણીનું pH મૂલ્ય કેટલું હોય છે?",
                "options": ["2", "5", "7", "12"],
                "correctIndex": 2,
                "explanation": "શુદ્ધ પાણી તટસ્થ છે અને 25°C પર તેનું pH મૂલ્ય 7 હોય છે.",
            },
            grade="Class 10", difficulty="easy", verified_by=admin_id, image_data=IMG_PH_SCALE,
        ),
        _q(
            admin_id, "objective", "school_exam", "CBSE", "math", "Triangles & Pythagoras",
            {
                "prompt": "Photo Recognition: In the right-angled triangle shown (legs 3 cm and 4 cm), find the hypotenuse.",
                "options": ["5 cm", "6 cm", "7 cm", "12 cm"],
                "correctIndex": 0,
                "explanation": "By Pythagoras theorem: √(3² + 4²) = √(9 + 16) = √25 = 5 cm.",
            },
            {
                "prompt": "चित्र पहचान: दिखाए गए समकोण त्रिभुज (भुजाएं 3 सेमी और 4 सेमी) का कर्ण ज्ञात कीजिए।",
                "options": ["5 सेमी", "6 सेमी", "7 सेमी", "12 सेमी"],
                "correctIndex": 0,
                "explanation": "पाइथागोरस प्रमेय से √(3² + 4²) = √25 = 5 सेमी।",
            },
            {
                "prompt": "ફોટો ઓળખ: આપેલા કાટકોણ ત્રિકોણમાં (બાજુઓ 3 સેમી અને 4 સેમી) કર્ણની લંબાઈ શોધો.",
                "options": ["5 સેમી", "6 સેમી", "7 સેમી", "12 સેમી"],
                "correctIndex": 0,
                "explanation": "પાયથાગોરસ પ્રમેય મુજબ √(3² + 4²) = √25 = 5 સેમી.",
            },
            grade="Class 10", difficulty="easy", verified_by=admin_id, image_data=IMG_RIGHT_TRIANGLE,
        ),
        _q(
            admin_id, "objective", "school_exam", "CBSE", "science", "Light - Reflection & Refraction",
            {
                "prompt": "Which mirror is commonly used as a rear-view mirror in vehicles?",
                "options": ["Plane mirror", "Concave mirror", "Convex mirror", "Parabolic mirror"],
                "correctIndex": 2,
                "explanation": "A convex mirror gives an erect, diminished image with a wider field of view.",
            },
            {
                "prompt": "वाहनों में पश्च-दृश्य (Rear-view) दर्पण के रूप में किस दर्पण का उपयोग होता है?",
                "options": ["समतल दर्पण", "अवतल दर्पण", "उत्तल दर्पण", "परवलयिक दर्पण"],
                "correctIndex": 2,
                "explanation": "उत्तल दर्पण सीधा, छोटा प्रतिबिंब और विस्तृत दृष्टि क्षेत्र देता है।",
            },
            {
                "prompt": "વાહનોમાં પાછળનું દ્રશ્ય જોવા (Rear-view mirror) માટે કયો અરીસો વપરાય છે?",
                "options": ["સમતલ અરીસો", "અંતર્ગોળ અરીસો", "બહિર્ગોળ અરીસો", "પરવલયાકાર અરીસો"],
                "correctIndex": 2,
                "explanation": "બહિર્ગોળ અરીસો સીધું, નાનું પ્રતિબિંબ અને વિશાળ દ્રષ્ટિક્ષેત્ર આપે છે.",
            },
            grade="Class 10", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "one_word", "school_exam", "CBSE", "science", "Carbon & its Compounds",
            {
                "prompt": "What is the functional group present in Ethanol (CH₃CH₂OH)?",
                "answer": "Alcohol",
                "acceptableAnswers": ["alcohol", "-oh", "hydroxyl"],
                "hint": "-OH group",
                "explanation": "Ethanol contains the hydroxyl (-OH) functional group, known as Alcohol.",
            },
            {
                "prompt": "एथेनॉल (CH₃CH₂OH) में कौन सा क्रियात्मक समूह उपस्थित होता है?",
                "answer": "ऐल्कोहॉल",
                "acceptableAnswers": ["ऐल्कोहॉल", "alcohol", "-oh", "हाइड्रॉक्सिल"],
                "hint": "-OH समूह",
                "explanation": "एथेनॉल में -OH (ऐल्कोहॉल / हाइड्रॉक्सिल) क्रियात्मक समूह होता है।",
            },
            {
                "prompt": "ઇથેનોલ (CH₃CH₂OH) માં કયો ક્રિયાશીલ સમૂહ હાજર હોય છે?",
                "answer": "આલ્કોહોલ",
                "acceptableAnswers": ["આલ્કોહોલ", "alcohol", "-oh"],
                "hint": "-OH સમૂહ",
                "explanation": "ઇથેનોલમાં -OH (આલ્કોહોલ) ક્રિયાશીલ સમૂહ હોય છે.",
            },
            grade="Class 10", difficulty="medium", verified_by=admin_id,
        ),
        _q(
            admin_id, "matching", "school_exam", "CBSE", "science", "Electricity",
            {
                "prompt": "Match the electrical quantity with its SI unit:",
                "pairs": [
                    {"left": "Electric Current", "right": "Ampere"},
                    {"left": "Potential Difference", "right": "Volt"},
                    {"left": "Resistance", "right": "Ohm"},
                ],
                "explanation": "Current is measured in Ampere (A), Voltage in Volt (V), Resistance in Ohm (Ω).",
            },
            {
                "prompt": "विद्युत राशि का उसके SI मात्रक से मिलान करें:",
                "pairs": [
                    {"left": "विद्युत धारा", "right": "एम्पीयर"},
                    {"left": "विभवांतर", "right": "वोल्ट"},
                    {"left": "प्रतिरोध", "right": "ओम"},
                ],
                "explanation": "धारा का मात्रक एम्पीयर, विभवांतर का वोल्ट और प्रतिरोध का ओम है।",
            },
            {
                "prompt": "વિદ્યુત રાશિને તેના SI એકમ સાથે જોડો:",
                "pairs": [
                    {"left": "વિદ્યુત પ્રવાહ", "right": "એમ્પિયર"},
                    {"left": "વિદ્યુત સ્થિતિમાનનો તફાવત", "right": "વોલ્ટ"},
                    {"left": "અવરોધ", "right": "ઓહમ"},
                ],
                "explanation": "પ્રવાહનો એકમ એમ્પિયર, વોલ્ટેજનો વોલ્ટ અને અવરોધનો એકમ ઓહમ છે.",
            },
            grade="Class 10", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "true_false", "school_exam", "CBSE", "science", "Chemical Reactions",
            {
                "prompt": "Respiration is an exothermic process because energy is released during the breakdown of glucose.",
                "correctBool": True,
                "explanation": "During respiration, glucose combines with oxygen to release energy, making it exothermic.",
            },
            {
                "prompt": "श्वसन एक ऊष्माक्षेपी (Exothermic) अभिक्रिया है क्योंकि ग्लूकोज़ के विघटन से ऊर्जा मुक्त होती है।",
                "correctBool": True,
                "explanation": "श्वसन के दौरान ग्लूकोज़ के ऑक्सीकरण से ऊर्जा निकलती है, अतः यह ऊष्माक्षेपी प्रक्रिया है।",
            },
            {
                "prompt": "શ્વસન એ ઉષ્માક્ષેપક (Exothermic) પ્રક્રિયા છે કારણ કે ગ્લુકોઝના વિઘટનથી ઊર્જા મુક્ત થાય છે.",
                "correctBool": True,
                "explanation": "શ્વસન દરમિયાન ગ્લુકોઝનું ઓક્સિડેશન થઈ ઊર્જા મુક્ત થાય છે.",
            },
            grade="Class 10", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "fill_blank", "school_exam", "CBSE", "science", "Control & Coordination",
            {
                "prompt": "The gap between two adjacent neurons across which nerve impulses pass is called a ____.",
                "answer": "Synapse",
                "acceptableAnswers": ["synapse"],
                "hint": "Starts with S",
                "explanation": "A synapse is the microscopic junction between the axon terminal of one neuron and the dendrite of the next.",
            },
            {
                "prompt": "दो तंत्रिका कोशिकाओं (Neurons) के मध्य के सूक्ष्म रिक्त स्थान को ____ कहते हैं।",
                "answer": "सिनेप्स",
                "acceptableAnswers": ["सिनेप्स", "synapse"],
                "hint": "अंतर्ग्रथन / Synapse",
                "explanation": "दो न्यूरॉन के बीच की संधि को सिनेप्स (Synapse) कहते हैं।",
            },
            {
                "prompt": "બે ચેતાકોષો વચ્ચેના સૂક્ષ્મ અવકાશને ____ કહેવામાં આવે છે.",
                "answer": "ચેતોપાગમ",
                "acceptableAnswers": ["ચેતોપાગમ", "synapse", "સિનેપ્સ"],
                "hint": "Synapse",
                "explanation": "બે ચેતાકોષો વચ્ચેના જોડાણને ચેતોપાગમ (Synapse) કહેવાય છે.",
            },
            grade="Class 10", difficulty="medium", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "school_exam", "CBSE", "computer", "Networking & Web",
            {
                "prompt": "What does 'HTML' stand for in web development?",
                "options": [
                    "Hyper Text Markup Language",
                    "High Transfer Machine Language",
                    "Hyper Tool Multi Language",
                    "Home Text Marking Language",
                ],
                "correctIndex": 0,
                "explanation": "HTML stands for Hyper Text Markup Language.",
            },
            {
                "prompt": "वेब विकास में 'HTML' का पूर्ण रूप क्या है?",
                "options": [
                    "Hyper Text Markup Language",
                    "High Transfer Machine Language",
                    "Hyper Tool Multi Language",
                    "Home Text Marking Language",
                ],
                "correctIndex": 0,
                "explanation": "HTML का पूरा नाम Hyper Text Markup Language है।",
            },
            {
                "prompt": "વેબ ડેવલપમેન્ટમાં 'HTML' નું પૂરું નામ શું છે?",
                "options": [
                    "Hyper Text Markup Language",
                    "High Transfer Machine Language",
                    "Hyper Tool Multi Language",
                    "Home Text Marking Language",
                ],
                "correctIndex": 0,
                "explanation": "HTML એટલે Hyper Text Markup Language.",
            },
            grade="Class 10", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "school_exam", "GBSE", "science", "Life Processes",
            {
                "prompt": "Which gas is released by green plants during photosynthesis?",
                "options": ["Carbon dioxide", "Nitrogen", "Oxygen", "Hydrogen"],
                "correctIndex": 2,
                "explanation": "Green plants release oxygen as a byproduct during photosynthesis.",
            },
            {
                "prompt": "प्रकाश संश्लेषण के दौरान हरे पौधे कौन सी गैस मुक्त करते हैं?",
                "options": ["कार्बन डाइऑक्साइड", "नाइट्रोजन", "ऑक्सीजन", "हाइड्रोजन"],
                "correctIndex": 2,
                "explanation": "प्रकाश संश्लेषण में हरे पौधे ऑक्सीजन गैस मुक्त करते हैं।",
            },
            {
                "prompt": "પ્રકાશસંશ્લેષણ દરમિયાન લીલી વનસ્પતિ કયો વાયુ મુક્ત કરે છે?",
                "options": ["કાર્બન ડાયોક્સાઇડ", "નાઇટ્રોજન", "ઓક્સિજન", "હાઇડ્રોજન"],
                "correctIndex": 2,
                "explanation": "પ્રકાશસંશ્લેષણ પ્રક્રિયામાં લીલી વનસ્પતિ ઓક્સિજન વાયુ મુક્ત કરે છે.",
            },
            grade="Class 10", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "school_exam", "GBSE", "social_science", "Heritage of India",
            {
                "prompt": "In which district of Gujarat is the ancient Harappan dockyard site 'Lothal' located?",
                "options": ["Kutch", "Ahmedabad", "Surat", "Rajkot"],
                "correctIndex": 1,
                "explanation": "Lothal is situated in Dholka taluka of Ahmedabad district, Gujarat.",
            },
            {
                "prompt": "प्राचीन हड़प्पा बंदरगाह स्थल 'लोथल' गुजरात के किस जिले में स्थित है?",
                "options": ["कच्छ", "अहमदाबाद", "सूरत", "राजकोट"],
                "correctIndex": 1,
                "explanation": "लोथल गुजरात के अहमदाबाद जिले की धोलका तहसील में स्थित है।",
            },
            {
                "prompt": "પ્રાચીન હડપ્પીય બંદર 'લોથલ' ગુજરાતના કયા જિલ્લામાં આવેલું છે?",
                "options": ["કચ્છ", "અમદાવાદ", "સુરત", "રાજકોટ"],
                "correctIndex": 1,
                "explanation": "લોથલ ગુજરાતના અમદાવાદ જિલ્લાના ધોળકા તાલુકામાં આવેલું છે.",
            },
            grade="Class 10", difficulty="medium", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "school_exam", "RBSE", "math", "Number Systems",
            {
                "prompt": "What is the LCM of 12 and 18?",
                "options": ["6", "24", "36", "72"],
                "correctIndex": 2,
                "explanation": "Prime factors: 12 = 2² × 3, 18 = 2 × 3². LCM = 2² × 3² = 36.",
            },
            {
                "prompt": "12 और 18 का लघुत्तम समापवर्त्य (LCM) क्या होगा?",
                "options": ["6", "24", "36", "72"],
                "correctIndex": 2,
                "explanation": "12 = 2² × 3 और 18 = 2 × 3², अतः LCM = 36।",
            },
            {
                "prompt": "12 અને 18 નો લઘુતમ સાધારણ અવયવી (LCM) કેટલો થાય?",
                "options": ["6", "24", "36", "72"],
                "correctIndex": 2,
                "explanation": "12 = 2² × 3 અને 18 = 2 × 3², તેથી LCM = 36.",
            },
            grade="Class 8", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "school_exam", "MPBSE", "english", "Grammar - Tenses",
            {
                "prompt": "Choose the correct verb form: 'She ____ to school every morning.'",
                "options": ["go", "goes", "going", "gone"],
                "correctIndex": 1,
                "explanation": "With third-person singular subject ('She') in simple present tense, use 'goes'.",
            },
            {
                "prompt": "सही क्रिया रूप चुनें: 'She ____ to school every morning.'",
                "options": ["go", "goes", "going", "gone"],
                "correctIndex": 1,
                "explanation": "एकवचन कर्ता 'She' के साथ सामान्य वर्तमान काल में 'goes' का प्रयोग होता है।",
            },
            {
                "prompt": "યોગ્ય ક્રિયાપદ પસંદ કરો: 'She ____ to school every morning.'",
                "options": ["go", "goes", "going", "gone"],
                "correctIndex": 1,
                "explanation": "સાદા વર્તમાનકાળમાં ત્રીજા પુરુષ એકવચન 'She' સાથે 'goes' વપરાય છે.",
            },
            grade="Class 6", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "true_false", "school_exam", "CBSE", "math", "Fractions & Decimals",
            {
                "prompt": "The sum of all interior angles of a triangle is 180 degrees.",
                "correctBool": True,
                "explanation": "By the angle sum property of a triangle, all three interior angles add up to 180°.",
            },
            {
                "prompt": "किसी त्रिभुज के सभी अंतः कोणों का योग 180 डिग्री होता है।",
                "correctBool": True,
                "explanation": "त्रिभुज के कोण योग गुणधर्म के अनुसार तीनों कोणों का योग 180° होता है।",
            },
            {
                "prompt": "ત્રિકોણના ત્રણેય અંતઃકોણોનો સરવાળો 180 અંશ થાય છે.",
                "correctBool": True,
                "explanation": "ત્રિકોણના ખૂણાઓના સરવાળાના ગુણધર્મ મુજબ સરવાળો 180° થાય છે.",
            },
            grade="Class 7", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "school_exam", "CBSE", "computer", "Computer Basics",
            {
                "prompt": "Which device is known as the 'Brain of the Computer'?",
                "options": ["Monitor", "Keyboard", "CPU", "Printer"],
                "correctIndex": 2,
                "explanation": "The CPU (Central Processing Unit) executes instructions and processes data.",
            },
            {
                "prompt": "किस उपकरण को 'कंप्यूटर का मस्तिष्क' कहा जाता है?",
                "options": ["मॉनिटर", "कीबोर्ड", "CPU", "प्रिंटर"],
                "correctIndex": 2,
                "explanation": "CPU (सेंट्रल प्रोसेसिंग यूनिट) कंप्यूटर का मस्तिष्क कहलाता है।",
            },
            {
                "prompt": "કયા ઉપકરણને 'કોમ્પ્યુટરનું મગજ' કહેવામાં આવે છે?",
                "options": ["મોનિટર", "કીબોર્ડ", "CPU", "પ્રિન્ટર"],
                "correctIndex": 2,
                "explanation": "CPU (સેન્ટ્રલ પ્રોસેસિંગ યુનિટ) ને કોમ્પ્યુટરનું મગજ કહેવાય છે.",
            },
            grade="Class 5", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "school_exam", "RBSE", "hindi", "हिंदी व्याकरण",
            {
                "prompt": "'विद्या + आलय' की संधि से कौन सा शब्द बनता है?",
                "options": ["विद्यालय", "विध्यालय", "विद्याल्य", "विदयालय"],
                "correctIndex": 0,
                "explanation": "आ + आ = आ (दीर्घ स्वर संधि), अतः 'विद्यालय' सही शब्द है।",
            },
            {
                "prompt": "'विद्या + आलय' की संधि से कौन सा शब्द बनता है?",
                "options": ["विद्यालय", "विध्यालय", "विद्याल्य", "विदयालय"],
                "correctIndex": 0,
                "explanation": "दीर्घ स्वर संधि (आ + आ = आ) से 'विद्यालय' बनता है।",
            },
            {
                "prompt": "'વિદ્યા + આલય' ની સંધિથી કયો શબ્દ બને છે?",
                "options": ["વિદ્યાલય", "વિધ્યાલય", "વિદ્યાલ્ય", "વિદયાલય"],
                "correctIndex": 0,
                "explanation": "દીર્ઘ સ્વર સંધિથી 'વિદ્યાલય' શબ્દ બને છે.",
            },
            grade="Class 9", difficulty="easy", verified_by=admin_id,
        ),

        # =====================================================================
        # SCHOOL EXAMS — CLASSES 11 & 12 (Science, Commerce, Humanities)
        # =====================================================================
        _q(
            admin_id, "objective", "school_exam", "CBSE", "physics", "Laws of Motion",
            {
                "prompt": "What is the SI unit of Force?",
                "options": ["Joule", "Watt", "Newton", "Pascal"],
                "correctIndex": 2,
                "explanation": "Force = mass × acceleration; its SI unit is kg·m/s², called Newton (N).",
            },
            {
                "prompt": "बल (Force) का SI मात्रक क्या है?",
                "options": ["जूल", "वाट", "न्यूटन", "पास्कल"],
                "correctIndex": 2,
                "explanation": "बल का SI मात्रक न्यूटन (N) है।",
            },
            {
                "prompt": "બળ (Force) નો SI એકમ કયો છે?",
                "options": ["જૂલ", "વોટ", "ન્યુટન", "પાસ્કલ"],
                "correctIndex": 2,
                "explanation": "બળનો SI એકમ ન્યુટન (N) છે.",
            },
            grade="Class 11", stream="Science", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "school_exam", "GBSE", "chemistry", "Chemical Bonding",
            {
                "prompt": "What is the hybridization of the carbon atom in Methane (CH₄)?",
                "options": ["sp", "sp²", "sp³", "dsp²"],
                "correctIndex": 2,
                "explanation": "Carbon in CH₄ forms 4 sigma bonds with tetrahedral geometry, hence sp³ hybridized.",
            },
            {
                "prompt": "मीथेन (CH₄) में कार्बन परमाणु का संकरण (Hybridization) क्या है?",
                "options": ["sp", "sp²", "sp³", "dsp²"],
                "correctIndex": 2,
                "explanation": "CH₄ में कार्बन 4 सिग्मा बंध बनाता है, अतः संकरण sp³ है।",
            },
            {
                "prompt": "મિથેન (CH₄) માં કાર્બન પરમાણુનું સંકરણ (Hybridization) શું છે?",
                "options": ["sp", "sp²", "sp³", "dsp²"],
                "correctIndex": 2,
                "explanation": "CH₄ માં કાર્બન 4 સિગ્મા બંધ બનાવે છે, તેથી સંકરણ sp³ છે.",
            },
            grade="Class 11", stream="Science", difficulty="medium", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "school_exam", "CBSE", "math", "Matrices & Determinants",
            {
                "prompt": "If A is a 2×2 identity matrix, what is the determinant |A|?",
                "options": ["0", "1", "2", "4"],
                "correctIndex": 1,
                "explanation": "The determinant of any identity matrix is always 1.",
            },
            {
                "prompt": "यदि A एक 2×2 तत्समक आव्यूह (Identity Matrix) है, तो सारणिक |A| का मान क्या होगा?",
                "options": ["0", "1", "2", "4"],
                "correctIndex": 1,
                "explanation": "किसी भी तत्समक आव्यूह का सारणिक सदैव 1 होता है।",
            },
            {
                "prompt": "જો A એ 2×2 એકમ શ્રેણિક (Identity Matrix) હોય, તો નિશ્ચાયક |A| ની કિંમત કેટલી થાય?",
                "options": ["0", "1", "2", "4"],
                "correctIndex": 1,
                "explanation": "કોઈપણ એકમ શ્રેણિકનો નિશ્ચાયક હંમેશા 1 હોય છે.",
            },
            grade="Class 12", stream="Science", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "school_exam", "CBSE", "biology", "Molecular Basis of Inheritance",
            {
                "prompt": "In DNA, Adenine (A) always pairs with which nitrogenous base?",
                "options": ["Cytosine (C)", "Guanine (G)", "Thymine (T)", "Uracil (U)"],
                "correctIndex": 2,
                "explanation": "By Chargaff's base-pairing rule in DNA, Adenine pairs with Thymine via 2 hydrogen bonds.",
            },
            {
                "prompt": "DNA में एडेनिन (A) सदैव किस नाइट्रोजनी क्षार के साथ युग्म बनाता है?",
                "options": ["साइटोसिन (C)", "ग्वानिन (G)", "थाइमिन (T)", "यूरेसिल (U)"],
                "correctIndex": 2,
                "explanation": "DNA में एडेनिन (A) थाइमिन (T) के साथ दो हाइड्रोजन बंधों से जुड़ता है।",
            },
            {
                "prompt": "DNA માં એડેનાઇન (A) હંમેશા કયા નાઇટ્રોજન બેઇઝ સાથે જોડાય છે?",
                "options": ["સાયટોસિન (C)", "ગ્વાનીન (G)", "થાઇમિન (T)", "યુરેસિલ (U)"],
                "correctIndex": 2,
                "explanation": "DNA માં એડેનાઇન (A) થાઇમિન (T) સાથે બે હાઇડ્રોજન બંધથી જોડાય છે.",
            },
            grade="Class 12", stream="Science", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "school_exam", "CBSE", "accountancy", "Accounting Principles",
            {
                "prompt": "Which fundamental accounting equation is always true?",
                "options": [
                    "Assets = Liabilities - Capital",
                    "Assets = Liabilities + Capital",
                    "Capital = Assets + Liabilities",
                    "Liabilities = Assets + Capital",
                ],
                "correctIndex": 1,
                "explanation": "Total Assets of a business always equal Liabilities plus Owner's Capital.",
            },
            {
                "prompt": "निम्नलिखित में से कौन सा मूल लेखांकन समीकरण सदैव सत्य है?",
                "options": [
                    "संपत्ति = दायित्व - पूंजी",
                    "संपत्ति = दायित्व + पूंजी",
                    "पूंजी = संपत्ति + दायित्व",
                    "दायित्व = संपत्ति + पूंजी",
                ],
                "correctIndex": 1,
                "explanation": "संपत्ति (Assets) = दायित्व (Liabilities) + पूंजी (Capital)।",
            },
            {
                "prompt": "નીચેનામાંથી કયું મૂળભૂત હિસાબી સમીકરણ હંમેશા સાચું છે?",
                "options": [
                    "મિલકતો = દેવાં - મૂડી",
                    "મિલકતો = દેવાં + મૂડી",
                    "મૂડી = મિલકતો + દેવાં",
                    "દેવાં = મિલકતો + મૂડી",
                ],
                "correctIndex": 1,
                "explanation": "મિલકતો (Assets) = દેવાં (Liabilities) + મૂડી (Capital).",
            },
            grade="Class 11", stream="Commerce", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "school_exam", "MPBSE", "economics", "Macroeconomics",
            {
                "prompt": "Which institution is the sole authority to issue currency notes (except ₹1 note) in India?",
                "options": ["State Bank of India", "Ministry of Finance", "Reserve Bank of India", "NITI Aayog"],
                "correctIndex": 2,
                "explanation": "RBI has the monopoly of note issue in India (except ₹1 notes and coins).",
            },
            {
                "prompt": "भारत में ₹1 के नोट को छोड़कर अन्य सभी करेंसी नोट जारी करने का एकमात्र अधिकार किसके पास है?",
                "options": ["भारतीय स्टेट बैंक", "वित्त मंत्रालय", "भारतीय रिज़र्व बैंक (RBI)", "नीति आयोग"],
                "correctIndex": 2,
                "explanation": "भारत में ₹1 के नोट और सिक्कों को छोड़कर सभी नोट RBI जारी करता है।",
            },
            {
                "prompt": "ભારતમાં ₹1 ની નોટ સિવાયની તમામ ચલણી નોટો બહાર પાડવાનો એકાધિકાર કોની પાસે છે?",
                "options": ["સ્ટેટ બેંક ઓફ ઈન્ડિયા", "નાણા મંત્રાલય", "ભારતીય રિઝર્વ બેંક (RBI)", "નીતિ આયોગ"],
                "correctIndex": 2,
                "explanation": "₹1 ની નોટ અને સિક્કા સિવાયની તમામ નોટો RBI દ્વારા બહાર પાડવામાં આવે છે.",
            },
            grade="Class 12", stream="Commerce", difficulty="easy", verified_by=admin_id,
        ),
        _q(
            admin_id, "objective", "school_exam", "RBSE", "history", "Indus Valley Civilization",
            {
                "prompt": "Kalibangan, a major Indus Valley site famous for ploughed fields, is located in which state?",
                "options": ["Gujarat", "Rajasthan", "Haryana", "Punjab"],
                "correctIndex": 1,
                "explanation": "Kalibangan is located in Hanumangarh district of Rajasthan.",
            },
            {
                "prompt": "जुते हुए खेत के साक्ष्य के लिए प्रसिद्ध सिंधु घाटी स्थल 'कालीबंगा' किस राज्य में स्थित है?",
                "options": ["गुजरात", "राजस्थान", "हरियाणा", "पंजाब"],
                "correctIndex": 1,
                "explanation": "कालीबंगा राजस्थान के हनुमानगढ़ जिले में स्थित है।",
            },
            {
                "prompt": "ખેડાયેલા ખેતરના પુરાવા માટે પ્રસિદ્ધ સિંધુ ખીણનું સ્થળ 'કાલીબંગા' કયા રાજ્યમાં આવેલું છે?",
                "options": ["ગુજરાત", "રાજસ્થાન", "હરિયાણા", "પંજાબ"],
                "correctIndex": 1,
                "explanation": "કાલીબંગા રાજસ્થાનના હનુમાનગઢ જિલ્લામાં આવેલું છે.",
            },
            grade="Class 12", stream="Humanities", difficulty="medium", verified_by=admin_id,
        ),

        # =====================================================================
        # PENDING STUDENT SUBMISSIONS (For Admin Verification Testing)
        # =====================================================================
        _q(
            s1_id, "objective", "competitive", "Bank Clerk", "reasoning", "Coding-Decoding",
            {
                "prompt": "If CAT = 24 and DOG = 26, then what is the value of BAT?",
                "options": ["21", "23", "25", "27"],
                "correctIndex": 1,
                "explanation": "Sum of alphabet positions: B(2) + A(1) + T(20) = 23.",
            },
            {
                "prompt": "यदि CAT = 24 और DOG = 26 है, तो BAT का मान क्या होगा?",
                "options": ["21", "23", "25", "27"],
                "correctIndex": 1,
                "explanation": "वर्णमाला के क्रम का योग: B(2) + A(1) + T(20) = 23।",
            },
            {
                "prompt": "જો CAT = 24 અને DOG = 26 હોય, તો BAT ની કિંમત કેટલી થશે?",
                "options": ["21", "23", "25", "27"],
                "correctIndex": 1,
                "explanation": "મૂળાક્ષરોના ક્રમનો સરવાળો: B(2) + A(1) + T(20) = 23.",
            },
            state_name="National", difficulty="easy", status="pending",
        ),
        _q(
            s2_id, "true_false", "school_exam", "GBSE", "science", "Metals and Non-Metals",
            {
                "prompt": "Mercury is a metal that remains liquid at room temperature.",
                "correctBool": True,
                "explanation": "Mercury (Hg) is the only metal that is liquid at standard room temperature.",
            },
            {
                "prompt": "पारा (Mercury) एक ऐसी धातु है जो कमरे के तापमान पर द्रव अवस्था में रहती है।",
                "correctBool": True,
                "explanation": "पारा (Hg) सामान्य तापमान पर द्रव अवस्था में पाई जाने वाली एकमात्र धातु है।",
            },
            {
                "prompt": "પારો (Mercury) એક એવી ધાતુ છે જે ઓરડાના તાપમાને પ્રવાહી અવસ્થામાં રહે છે.",
                "correctBool": True,
                "explanation": "પારો (Hg) સામાન્ય તાપમાને પ્રવાહી અવસ્થામાં રહેતી એકમાત્ર ધાતુ છે.",
            },
            grade="Class 10", difficulty="easy", status="pending",
        ),

        # =====================================================================
        # ADDITIONAL PENDING QUESTIONS FOR ADMIN CONFIRMATION (incl. Class 11 & 12 IP)
        # =====================================================================
        _q(
            s1_id, "objective", "school_exam", "CBSE", "ip", "Python Lists & Data Structures",
            {
                "prompt": "Which built-in Python list method adds a single element to the end of a list?",
                "options": ["append()", "insert()", "extend()", "pop()"],
                "correctIndex": 0,
                "explanation": "list.append(x) adds a single item x to the end of the list, whereas extend() adds elements from an iterable.",
            },
            {
                "prompt": "Python में सूची (List) के अंत में एक नया तत्व जोड़ने के लिए किस विधि (method) का उपयोग किया जाता है?",
                "options": ["append()", "insert()", "extend()", "pop()"],
                "correctIndex": 0,
                "explanation": "list.append(x) सूची के अंत में एक तत्व जोड़ता है, जबकि extend() किसी iterable के सभी तत्व जोड़ता है।",
            },
            {
                "prompt": "Python માં લિસ્ટ (List) ના અંતે એક નવું ઘટક ઉમેરવા માટે કઈ મેથડ (method) નો ઉપયોગ થાય છે?",
                "options": ["append()", "insert()", "extend()", "pop()"],
                "correctIndex": 0,
                "explanation": "list.append(x) લિસ્ટના અંતે એક ઘટક ઉમેરે છે.",
            },
            grade="Class 11", stream="All", difficulty="easy", status="pending",
        ),
        _q(
            s1_id, "objective", "school_exam", "CBSE", "ip", "Database Concepts (RDBMS)",
            {
                "prompt": "In a relational database table, which key uniquely identifies every row (tuple) and cannot contain NULL values?",
                "options": ["Foreign Key", "Primary Key", "Composite Attribute", "Alternate Attribute"],
                "correctIndex": 1,
                "explanation": "A Primary Key uniquely identifies each record in a table and enforces both uniqueness and NOT NULL.",
            },
            {
                "prompt": "रिलेशनल डेटाबेस तालिका में कौन सी कुंजी (Key) प्रत्येक पंक्ति की विशिष्ट पहचान करती है और NULL मान नहीं रख सकती?",
                "options": ["Foreign Key", "Primary Key", "Composite Attribute", "Alternate Attribute"],
                "correctIndex": 1,
                "explanation": "Primary Key तालिका के प्रत्येक रिकॉर्ड की अद्वितीय पहचान करती है और इसमें NULL मान नहीं हो सकता।",
            },
            {
                "prompt": "રિલેશનલ ડેટાબેઝ ટેબલમાં કઈ કી (Key) દરેક પંક્તિની અનન્ય ઓળખ કરે છે અને NULL મૂલ્ય ધરાવી શકતી નથી?",
                "options": ["Foreign Key", "Primary Key", "Composite Attribute", "Alternate Attribute"],
                "correctIndex": 1,
                "explanation": "Primary Key ટેબલની દરેક રેકોર્ડને અનન્ય રીતે ઓળખે છે અને તેમાં NULL મૂલ્ય હોઈ શકતું નથી.",
            },
            grade="Class 11", stream="All", difficulty="easy", status="pending",
        ),
        _q(
            s2_id, "true_false", "school_exam", "GBSE", "ip", "SQL & MySQL Basics",
            {
                "prompt": "In SQL, the DISTINCT keyword is used with SELECT to remove duplicate rows from the query output.",
                "correctBool": True,
                "explanation": "True. SELECT DISTINCT column_name FROM table_name returns only unique values without duplicates.",
            },
            {
                "prompt": "SQL में SELECT के साथ DISTINCT कीवर्ड का उपयोग क्वेरी परिणाम से डुप्लिकेट पंक्तियों को हटाने के लिए किया जाता है।",
                "correctBool": True,
                "explanation": "सत्य। SELECT DISTINCT क्वेरी के आउटपुट से दोहराव वाली पंक्तियों को हटाकर केवल अद्वितीय मान दिखाता है।",
            },
            {
                "prompt": "SQL માં SELECT સાથે DISTINCT કીવર્ડનો ઉપયોગ ક્વેરી પરિણામમાંથી ડુપ્લિકેટ પંક્તિઓ દૂર કરવા માટે થાય છે.",
                "correctBool": True,
                "explanation": "ખરું. SELECT DISTINCT માત્ર અનન્ય મૂલ્યો પરત કરે છે અને ડુપ્લિકેટ દૂર કરે છે.",
            },
            grade="Class 11", stream="All", difficulty="easy", status="pending",
        ),
        _q(
            s1_id, "objective", "school_exam", "CBSE", "ip", "Data Handling with Pandas",
            {
                "prompt": "In Python Pandas, which data structure represents a 2-dimensional labeled table with rows and columns?",
                "options": ["Series", "DataFrame", "Tuple", "Set"],
                "correctIndex": 1,
                "explanation": "A Pandas Series is 1-dimensional, while a Pandas DataFrame is a 2-dimensional labeled tabular data structure.",
            },
            {
                "prompt": "Python Pandas में कौन सा डेटा स्ट्रक्चर पंक्तियों और स्तंभों वाली द्वि-आयामी (2D) लेबल की गई तालिका को दर्शाता है?",
                "options": ["Series", "DataFrame", "Tuple", "Set"],
                "correctIndex": 1,
                "explanation": "Pandas में Series 1-आयामी होती है, जबकि DataFrame पंक्तियों और स्तंभों वाला 2-आयामी डेटा स्ट्रक्चर है।",
            },
            {
                "prompt": "Python Pandas માં કયું ડેટા સ્ટ્રક્ચર હરોળ અને કૉલમ સાથેનું દ્વિ-પરિમાણીય (2D) ટેબલ દર્શાવે છે?",
                "options": ["Series", "DataFrame", "Tuple", "Set"],
                "correctIndex": 1,
                "explanation": "Pandas માં Series એક-પરિમાણીય (1D) છે, જ્યારે DataFrame દ્વિ-પરિમાણીય (2D) ટેબલ છે.",
            },
            grade="Class 12", stream="All", difficulty="easy", status="pending",
        ),
        _q(
            s2_id, "one_word", "school_exam", "CBSE", "ip", "Data Visualization (Matplotlib)",
            {
                "prompt": "Name the matplotlib.pyplot function used to plot a vertical bar chart in Python.",
                "answer": "bar",
                "acceptableAnswers": ["bar", "bar()", "plt.bar", "plt.bar()"],
                "hint": "3-letter word",
                "explanation": "matplotlib.pyplot.bar(x, height) draws a vertical bar chart, while barh() draws a horizontal bar chart.",
            },
            {
                "prompt": "Python में ऊर्ध्वाधर बार चार्ट बनाने के लिए उपयोग किए जाने वाले matplotlib.pyplot फ़ंक्शन का नाम लिखें।",
                "answer": "bar",
                "acceptableAnswers": ["bar", "bar()", "plt.bar", "plt.bar()"],
                "hint": "3 अक्षरों का अंग्रेजी शब्द",
                "explanation": "matplotlib.pyplot.bar() ऊर्ध्वाधर बार चार्ट बनाता है।",
            },
            {
                "prompt": "Python માં ઊભો બાર ચાર્ટ દોરવા માટે વપરાતા matplotlib.pyplot ફંક્શનનું નામ લખો.",
                "answer": "bar",
                "acceptableAnswers": ["bar", "bar()", "plt.bar", "plt.bar()"],
                "hint": "3 અક્ષરનો અંગ્રેજી શબ્દ",
                "explanation": "matplotlib.pyplot.bar() ઊભો બાર ચાર્ટ દોરવા માટે વપરાય છે.",
            },
            grade="Class 12", stream="All", difficulty="medium", status="pending",
        ),
        _q(
            s1_id, "fill_blank", "school_exam", "GBSE", "ip", "Societal Impacts & Cyber Safety",
            {
                "prompt": "The trail of data a person leaves behind while using the internet is called a ______.",
                "answer": "digital footprint",
                "acceptableAnswers": ["digital footprint", "Digital Footprint", "digital footprints"],
                "hint": "Starts with digital ...",
                "explanation": "Every website visit, post, or search creates an active or passive digital footprint online.",
            },
            {
                "prompt": "इंटरनेट का उपयोग करते समय किसी व्यक्ति द्वारा पीछे छोड़े गए डेटा के निशान को ______ कहा जाता है।",
                "answer": "digital footprint",
                "acceptableAnswers": ["digital footprint", "Digital Footprint", "डिजिटल फुटप्रिंट"],
                "hint": "Digital f...",
                "explanation": "ऑनलाइन गतिविधि से बनने वाले डेटा के निशान को डिजिटल फुटप्रिंट (Digital Footprint) कहते हैं।",
            },
            {
                "prompt": "ઇન્ટરનેટનો ઉપયોગ કરતી વખતે વ્યક્તિ દ્વારા પાછળ છોડવામાં આવતા ડેટાના નિશાનને ______ કહેવાય છે.",
                "answer": "digital footprint",
                "acceptableAnswers": ["digital footprint", "Digital Footprint", "ડિજિટલ ફૂટપ્રિન્ટ"],
                "hint": "Digital f...",
                "explanation": "ઓનલાઇન પ્રવૃત્તિઓ દ્વારા બનતા ડેટાના નિશાનને ડિજિટલ ફૂટપ્રિન્ટ કહે છે.",
            },
            grade="Class 12", stream="All", difficulty="easy", status="pending",
        ),
        _q(
            s1_id, "objective", "school_exam", "CBSE", "physics", "Laws of Motion",
            {
                "prompt": "What is the SI unit of Force?",
                "options": ["Joule", "Newton", "Watt", "Pascal"],
                "correctIndex": 1,
                "explanation": "Force = mass × acceleration (kg·m/s²), whose SI unit is the Newton (N).",
            },
            {
                "prompt": "बल (Force) का SI मात्रक क्या है?",
                "options": ["जूल", "न्यूटन", "वाट", "पास्कल"],
                "correctIndex": 1,
                "explanation": "बल = द्रव्यमान × त्वरण (kg·m/s²), जिसका SI मात्रक न्यूटन (N) है।",
            },
            {
                "prompt": "બળ (Force) નો SI એકમ કયો છે?",
                "options": ["જૂલ", "ન્યૂટન", "વોટ", "પાસ્કલ"],
                "correctIndex": 1,
                "explanation": "બળ = દળ × પ્રવેગ (kg·m/s²), જેનો SI એકમ ન્યૂટન (N) છે.",
            },
            grade="Class 11", stream="Science", difficulty="easy", status="pending",
        ),
        _q(
            s2_id, "objective", "school_exam", "CBSE", "accountancy", "Accounting Ratios",
            {
                "prompt": "What is the standard ideal Current Ratio (Current Assets : Current Liabilities)?",
                "options": ["1:1", "2:1", "3:1", "1:2"],
                "correctIndex": 1,
                "explanation": "A Current Ratio of 2:1 is traditionally considered ideal, indicating current assets are twice current liabilities.",
            },
            {
                "prompt": "मानक आदर्श चालू अनुपात (Current Ratio) क्या माना जाता है?",
                "options": ["1:1", "2:1", "3:1", "1:2"],
                "correctIndex": 1,
                "explanation": "2:1 का चालू अनुपात आदर्श माना जाता है, जिसका अर्थ है कि चालू संपत्तियाँ चालू देनदारियों से दोगुनी हैं।",
            },
            {
                "prompt": "આદર્શ ચાલુ ગુણોત્તર (Current Ratio) સામાન્ય રીતે કેટલો ગણાય છે?",
                "options": ["1:1", "2:1", "3:1", "1:2"],
                "correctIndex": 1,
                "explanation": "2:1 નો ચાલુ ગુણોત્તર આદર્શ ગણાય છે, એટલે કે ચાલુ મિલકતો ચાલુ દેવા કરતા બમણી હોય છે.",
            },
            grade="Class 12", stream="Commerce", difficulty="easy", status="pending",
        ),
        _q(
            s1_id, "one_word", "school_exam", "CBSE", "political_science", "Indian Constitution",
            {
                "prompt": "Which Part of the Indian Constitution deals with Fundamental Rights?",
                "answer": "Part III",
                "acceptableAnswers": ["Part III", "Part 3", "III", "3"],
                "hint": "Articles 12 to 35",
                "explanation": "Part III (Articles 12 to 35) of the Indian Constitution guarantees Fundamental Rights.",
            },
            {
                "prompt": "भारतीय संविधान का कौन सा भाग मौलिक अधिकारों से संबंधित है?",
                "answer": "भाग 3",
                "acceptableAnswers": ["भाग 3", "भाग III", "Part III", "Part 3", "3"],
                "hint": "अनुच्छेद 12 से 35",
                "explanation": "भारतीय संविधान का भाग 3 (अनुच्छेद 12 से 35) मौलिक अधिकारों का वर्णन करता है।",
            },
            {
                "prompt": "ભારતીય બંધારણનો કયો ભાગ મૂળભૂત અધિકારો સાથે સંબંધિત છે?",
                "answer": "ભાગ 3",
                "acceptableAnswers": ["ભાગ 3", "ભાગ III", "Part III", "Part 3", "3"],
                "hint": "અનુચ્છેદ 12 થી 35",
                "explanation": "ભારતીય બંધારણનો ભાગ 3 (અનુચ્છેદ 12 થી 35) મૂળભૂત અધિકારોની ખાતરી આપે છે.",
            },
            grade="Class 12", stream="Humanities", difficulty="easy", status="pending",
        ),
        _q(
            s2_id, "objective", "competitive", "Patwari", "state_gk", "Geography of India & Gujarat",
            {
                "prompt": "Which Indian state has the longest mainland coastline?",
                "options": ["Maharashtra", "Tamil Nadu", "Gujarat", "Andhra Pradesh"],
                "correctIndex": 2,
                "explanation": "Gujarat has the longest coastline among Indian states (approx. 1,600 km).",
            },
            {
                "prompt": "भारत के किस राज्य की मुख्य भूमि की तटरेखा सबसे लंबी है?",
                "options": ["महाराष्ट्र", "तमिलनाडु", "गुजरात", "आंध्र प्रदेश"],
                "correctIndex": 2,
                "explanation": "गुजरात की तटरेखा भारत के सभी राज्यों में सबसे लंबी (लगभग 1,600 किमी) है।",
            },
            {
                "prompt": "ભારતના કયા રાજ્યનો દરિયાકિનારો સૌથી લાંબો છે?",
                "options": ["મહારાષ્ટ્ર", "તામિલનાડુ", "ગુજરાત", "આંધ્ર પ્રદેશ"],
                "correctIndex": 2,
                "explanation": "ગુજરાત ભારતમાં સૌથી લાંબો (આશરે 1,600 કિમી) દરિયાકિનારો ધરાવે છે.",
            },
            state_name="Gujarat", difficulty="easy", status="pending",
        ),
        _q(
            s1_id, "true_false", "competitive", "Bank PRO", "banking_awareness", "Monetary Policy",
            {
                "prompt": "Repo Rate is the interest rate at which the Reserve Bank of India (RBI) lends short-term funds to commercial banks.",
                "correctBool": True,
                "explanation": "True. Commercial banks borrow from RBI against government securities at the Repo Rate.",
            },
            {
                "prompt": "रेपो दर (Repo Rate) वह ब्याज दर है जिस पर भारतीय रिज़र्व बैंक (RBI) वाणिज्यिक बैंकों को अल्पकालिक ऋण देता है।",
                "correctBool": True,
                "explanation": "सत्य। वाणिज्यिक बैंक सरकारी प्रतिभूतियों के बदले RBI से रेपो दर पर अल्पकालिक उधार लेते हैं।",
            },
            {
                "prompt": "રેપો રેટ એ વ્યાજ દર છે જેના પર ભારતીય રિઝર્વ બેંક (RBI) વાણિજ્યિક બેંકોને ટૂંકા ગાળાની લોન આપે છે.",
                "correctBool": True,
                "explanation": "ખરું. વાણિજ્યિક બેંકો RBI પાસેથી રેપો રેટ પર ટૂંકા ગાળાનું ધિરાણ મેળવે છે.",
            },
            state_name="National", difficulty="easy", status="pending",
        ),
        _q(
            s2_id, "fill_blank", "competitive", "JEE", "chemistry", "Ionic Equilibrium",
            {
                "prompt": "At 25°C (298 K), the pH value of pure neutral water is ______.",
                "answer": "7",
                "acceptableAnswers": ["7", "7.0", "seven"],
                "hint": "Neutral point on the 0-14 scale",
                "explanation": "At 298 K, [H+] = 10^-7 M in pure water, so pH = -log(10^-7) = 7.",
            },
            {
                "prompt": "25°C (298 K) पर शुद्ध उदासीन जल का pH मान ______ होता है।",
                "answer": "7",
                "acceptableAnswers": ["7", "7.0", "सात"],
                "hint": "0-14 स्केल का मध्य बिंदु",
                "explanation": "298 K पर शुद्ध जल में [H+] = 10^-7 M होता है, इसलिए pH = 7 होता है।",
            },
            {
                "prompt": "25°C (298 K) તાપમાને શુદ્ધ તટસ્થ પાણીનું pH મૂલ્ય ______ હોય છે.",
                "answer": "7",
                "acceptableAnswers": ["7", "7.0", "સાત"],
                "hint": "0-14 સ્કેલનું મધ્યબિંદુ",
                "explanation": "298 K તાપમાને શુદ્ધ પાણીમાં [H+] = 10^-7 M હોવાથી pH = 7 થાય છે.",
            },
            state_name="National", difficulty="easy", status="pending",
        ),
        *_load_cbse_it_class10_pyqs(s1_id),
    ]
