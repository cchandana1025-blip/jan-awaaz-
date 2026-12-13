"""
JAN AWAAZ - Civic Issue Reporting Platform
Languages : English, Hindi, Kannada, Tamil
Voice     : Listen (text-to-speech) + Speak (speech-to-text) for low-literacy users
Run       : streamlit run app.py
"""

import datetime as dt
import hashlib
import io
import os
import sqlite3
import uuid

import pandas as pd
import streamlit as st
from gtts import gTTS

try:
    import speech_recognition as sr
except ImportError:  # app still works without voice input
    sr = None

# --------------------------------------------------------------------------
# CONFIG
# --------------------------------------------------------------------------
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")  # change this!
DB_FILE = "civic.db"
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

st.set_page_config(page_title="Jan Awaaz", page_icon="📢", layout="wide")

# name -> (tts code, speech-recognition code, index in translation tuples)
LANGS = {
    "English": ("en", "en-IN", 0),
    "हिन्दी": ("hi", "hi-IN", 1),
    "ಕನ್ನಡ": ("kn", "kn-IN", 2),
    "தமிழ்": ("ta", "ta-IN", 3),
}

# --------------------------------------------------------------------------
# TRANSLATIONS  key -> (English, Hindi, Kannada, Tamil)
# --------------------------------------------------------------------------
T = {
    "app": ("Jan Awaaz", "जन आवाज़", "ಜನ ಧ್ವನಿ", "மக்கள் குரல்"),
    "tag": (
        "Report problems in your area. Get them fixed.",
        "अपने इलाके की समस्या बताइए, समाधान पाइए।",
        "ನಿಮ್ಮ ಪ್ರದೇಶದ ಸಮಸ್ಯೆಯನ್ನು ತಿಳಿಸಿ, ಪರಿಹಾರ ಪಡೆಯಿರಿ.",
        "உங்கள் பகுதியின் பிரச்சனையைத் தெரிவியுங்கள், தீர்வு பெறுங்கள்.",
    ),
    "nav_home": ("🏠 Home", "🏠 होम", "🏠 ಮುಖಪುಟ", "🏠 முகப்பு"),
    "nav_report": ("📝 Report a Problem", "📝 समस्या दर्ज करें", "📝 ಸಮಸ್ಯೆ ವರದಿ ಮಾಡಿ", "📝 பிரச்சனை பதிவு"),
    "nav_track": ("🔎 Track Status", "🔎 स्थिति देखें", "🔎 ಸ್ಥಿತಿ ನೋಡಿ", "🔎 நிலையை அறிய"),
    "nav_dash": ("📊 Public Dashboard", "📊 सार्वजनिक डैशबोर्ड", "📊 ಸಾರ್ವಜನಿಕ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್", "📊 பொது டாஷ்போர்டு"),
    "nav_help": ("☎️ Helplines", "☎️ हेल्पलाइन", "☎️ ಸಹಾಯವಾಣಿ", "☎️ உதவி எண்கள்"),
    "nav_admin": ("🛠️ Officer Login", "🛠️ अधिकारी लॉगिन", "🛠️ ಅಧಿಕಾರಿ ಲಾಗಿನ್", "🛠️ அதிகாரி உள்நுழைவு"),
    "listen": ("Listen", "सुनें", "ಕೇಳಿ", "கேளுங்கள்"),
    "offline": (
        "Voice needs an internet connection.",
        "आवाज़ के लिए इंटरनेट चाहिए।",
        "ಧ್ವನಿಗೆ ಇಂಟರ್ನೆಟ್ ಬೇಕು.",
        "குரலுக்கு இணையம் தேவை.",
    ),
    "home_voice": (
        "Welcome to Jan Awaaz. Step one, choose the problem. Step two, speak or type about it. "
        "Step three, submit and get a ticket number. Use the menu on the left to start.",
        "जन आवाज़ में आपका स्वागत है। पहला कदम, समस्या चुनें। दूसरा कदम, बोलकर या लिखकर बताएं। "
        "तीसरा कदम, भेजें और टिकट नंबर पाएं। शुरू करने के लिए बाएं मेन्यू का उपयोग करें।",
        "ಜನ ಧ್ವನಿಗೆ ಸ್ವಾಗತ. ಮೊದಲ ಹಂತ, ಸಮಸ್ಯೆಯನ್ನು ಆಯ್ಕೆ ಮಾಡಿ. ಎರಡನೇ ಹಂತ, ಮಾತನಾಡಿ ಅಥವಾ ಬರೆಯಿರಿ. "
        "ಮೂರನೇ ಹಂತ, ಸಲ್ಲಿಸಿ ಮತ್ತು ಟಿಕೆಟ್ ಸಂಖ್ಯೆ ಪಡೆಯಿರಿ. ಪ್ರಾರಂಭಿಸಲು ಎಡಭಾಗದ ಮೆನು ಬಳಸಿ.",
        "மக்கள் குரலுக்கு வரவேற்கிறோம். முதல் படி, பிரச்சனையைத் தேர்ந்தெடுங்கள். இரண்டாவது படி, பேசுங்கள் அல்லது எழுதுங்கள். "
        "மூன்றாவது படி, சமர்ப்பித்து டிக்கெட் எண்ணைப் பெறுங்கள். தொடங்க இடதுபுற மெனுவைப் பயன்படுத்துங்கள்.",
    ),
    "step1": ("1. Choose the problem", "1. समस्या चुनें", "1. ಸಮಸ್ಯೆ ಆಯ್ಕೆ ಮಾಡಿ", "1. பிரச்சனையைத் தேர்ந்தெடுங்கள்"),
    "step2": ("2. Speak or type", "2. बोलें या लिखें", "2. ಮಾತನಾಡಿ ಅಥವಾ ಬರೆಯಿರಿ", "2. பேசுங்கள் அல்லது எழுதுங்கள்"),
    "step3": ("3. Submit & get ticket", "3. भेजें और टिकट पाएं", "3. ಸಲ್ಲಿಸಿ, ಟಿಕೆಟ್ ಪಡೆಯಿರಿ", "3. சமர்ப்பித்து டிக்கெட் பெறுங்கள்"),
    "total": ("Total Reports", "कुल शिकायतें", "ಒಟ್ಟು ವರದಿಗಳು", "மொத்த புகார்கள்"),
    "pending": ("Pending", "लंबित", "ಬಾಕಿ", "நிலுவையில்"),
    "progress": ("In Progress", "प्रगति में", "ಪ್ರಗತಿಯಲ್ಲಿ", "செயலில்"),
    "resolved": ("Resolved", "हल हुई", "ಪರಿಹಾರವಾಗಿದೆ", "தீர்க்கப்பட்டது"),
    "pick_cat": ("Step 1: What is the problem?", "पहला कदम: समस्या क्या है?", "ಹಂತ 1: ಸಮಸ್ಯೆ ಏನು?", "படி 1: பிரச்சனை என்ன?"),
    "pick_voice": (
        "Choose the problem. The options are: ",
        "समस्या चुनें। विकल्प हैं: ",
        "ಸಮಸ್ಯೆಯನ್ನು ಆಯ್ಕೆ ಮಾಡಿ. ಆಯ್ಕೆಗಳು: ",
        "பிரச்சனையைத் தேர்ந்தெடுங்கள். தேர்வுகள்: ",
    ),
    "speak_title": (
        "Step 2: Tell us about it", "दूसरा कदम: हमें बताएं", "ಹಂತ 2: ನಮಗೆ ತಿಳಿಸಿ", "படி 2: எங்களிடம் சொல்லுங்கள்"
    ),
    "speak_hint": (
        "🎤 Press the mic, speak, then press stop",
        "🎤 माइक दबाएं, बोलें, फिर स्टॉप दबाएं",
        "🎤 ಮೈಕ್ ಒತ್ತಿ, ಮಾತನಾಡಿ, ನಂತರ ಸ್ಟಾಪ್ ಒತ್ತಿ",
        "🎤 மைக்கை அழுத்தி, பேசி, பின்னர் நிறுத்தவும்",
    ),
    "rec_ok": ("✅ We heard you. You can edit the text below.", "✅ हमने सुना। नीचे लिखा बदल सकते हैं।",
               "✅ ನಾವು ಕೇಳಿದೆವು. ಕೆಳಗಿನ ಪಠ್ಯವನ್ನು ಬದಲಿಸಬಹುದು.", "✅ கேட்டோம். கீழே உள்ள எழுத்தை மாற்றலாம்."),
    "rec_fail": ("Could not understand the voice. Please try again or type.",
                 "आवाज़ समझ नहीं आई। फिर कोशिश करें या लिखें।",
                 "ಧ್ವನಿ ಅರ್ಥವಾಗಲಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ ಅಥವಾ ಬರೆಯಿರಿ.",
                 "குரல் புரியவில்லை. மீண்டும் முயலவும் அல்லது எழுதவும்."),
    "describe": ("Describe the problem", "समस्या का विवरण", "ಸಮಸ್ಯೆಯ ವಿವರ", "பிரச்சனையின் விவரம்"),
    "area": ("Area / Landmark / Street", "इलाका / लैंडमार्क / गली", "ಪ್ರದೇಶ / ಗುರುತು / ಬೀದಿ", "பகுதி / அடையாளம் / தெரு"),
    "coords": ("Add map location (optional)", "नक्शे पर स्थान जोड़ें (वैकल्पिक)", "ನಕ್ಷೆ ಸ್ಥಳ ಸೇರಿಸಿ (ಐಚ್ಛಿಕ)", "வரைபட இடம் சேர்க்க (விருப்பம்)"),
    "photo": ("📷 Take / upload a photo (optional)", "📷 फोटो लें / अपलोड करें (वैकल्पिक)",
              "📷 ಫೋಟೋ ತೆಗೆಯಿರಿ / ಅಪ್‌ಲೋಡ್ ಮಾಡಿ (ಐಚ್ಛಿಕ)", "📷 புகைப்படம் எடுக்கவும் / பதிவேற்றவும் (விருப்பம்)"),
    "name": ("Your name (optional)", "आपका नाम (वैकल्पिक)", "ನಿಮ್ಮ ಹೆಸರು (ಐಚ್ಛಿಕ)", "உங்கள் பெயர் (விருப்பம்)"),
    "phone": ("Phone (optional)", "फ़ोन (वैकल्पिक)", "ಫೋನ್ (ಐಚ್ಛಿಕ)", "தொலைபேசி (விருப்பம்)"),
    "submit": ("✅ Submit Report", "✅ शिकायत भेजें", "✅ ವರದಿ ಸಲ್ಲಿಸಿ", "✅ புகாரை சமர்ப்பிக்கவும்"),
    "need": ("Please choose a problem and describe it or add the area.",
             "कृपया समस्या चुनें और विवरण या इलाका दें।",
             "ದಯವಿಟ್ಟು ಸಮಸ್ಯೆ ಆಯ್ಕೆ ಮಾಡಿ ಮತ್ತು ವಿವರ ಅಥವಾ ಪ್ರದೇಶ ನೀಡಿ.",
             "பிரச்சனையைத் தேர்ந்தெடுத்து விவரம் அல்லது பகுதியைச் சேர்க்கவும்."),
    "success": ("Your report has been submitted! Your ticket number is",
                "आपकी शिकायत दर्ज हो गई! आपका टिकट नंबर है",
                "ನಿಮ್ಮ ವರದಿ ಸಲ್ಲಿಸಲಾಗಿದೆ! ನಿಮ್ಮ ಟಿಕೆಟ್ ಸಂಖ್ಯೆ",
                "உங்கள் புகார் பதிவு செய்யப்பட்டது! உங்கள் டிக்கெட் எண்"),
    "keep": ("Please save this number to track your report.", "स्थिति देखने के लिए यह नंबर संभालकर रखें।",
             "ಸ್ಥಿತಿ ತಿಳಿಯಲು ಈ ಸಂಖ್ಯೆಯನ್ನು ಉಳಿಸಿಕೊಳ್ಳಿ.", "நிலையை அறிய இந்த எண்ணைச் சேமித்து வைக்கவும்."),
    "ticket": ("Ticket number", "टिकट नंबर", "ಟಿಕೆಟ್ ಸಂಖ್ಯೆ", "டிக்கெட் எண்"),
    "search": ("🔎 Search", "🔎 खोजें", "🔎 ಹುಡುಕಿ", "🔎 தேடு"),
    "nf": ("No report found with this number.", "इस नंबर की कोई शिकायत नहीं मिली।",
           "ಈ ಸಂಖ್ಯೆಯ ವರದಿ ಸಿಗಲಿಲ್ಲ.", "இந்த எண்ணில் புகார் இல்லை."),
    "status": ("Status", "स्थिति", "ಸ್ಥಿತಿ", "நிலை"),
    "date": ("Reported on", "दर्ज तिथि", "ವರದಿ ದಿನಾಂಕ", "பதிவு தேதி"),
    "officer_note": ("Officer note", "अधिकारी की टिप्पणी", "ಅಧಿಕಾರಿ ಟಿಪ್ಪಣಿ", "அதிகாரி குறிப்பு"),
    "by_cat": ("Reports by category", "श्रेणी के अनुसार शिकायतें", "ವರ್ಗದ ಪ್ರಕಾರ ವರದಿಗಳು", "வகை வாரியாக புகார்கள்"),
    "map": ("Problem map", "समस्या नक्शा", "ಸಮಸ್ಯೆ ನಕ್ಷೆ", "பிரச்சனை வரைபடம்"),
    "recent": ("Recent reports", "हाल की शिकायतें", "ಇತ್ತೀಚಿನ ವರದಿಗಳು", "சமீபத்திய புகார்கள்"),
    "metoo": ("👍 Me too", "👍 मेरे यहाँ भी", "👍 ನನ್ನಲ್ಲೂ ಇದೆ", "👍 எனக்கும்"),
    "empty": ("No reports yet.", "अभी कोई शिकायत नहीं।", "ಇನ್ನೂ ವರದಿಗಳಿಲ್ಲ.", "இன்னும் புகார்கள் இல்லை."),
    "help_title": ("Emergency & useful numbers", "आपातकालीन और ज़रूरी नंबर",
                   "ತುರ್ತು ಮತ್ತು ಉಪಯುಕ್ತ ಸಂಖ್ಯೆಗಳು", "அவசர மற்றும் பயனுள்ள எண்கள்"),
    "police": ("Police", "पुलिस", "ಪೊಲೀಸ್", "காவல்துறை"),
    "fire": ("Fire", "दमकल", "ಅಗ್ನಿಶಾಮಕ", "தீயணைப்பு"),
    "ambulance": ("Ambulance", "एम्बुलेंस", "ಆಂಬ್ಯುಲೆನ್ಸ್", "ஆம்புலன்ஸ்"),
    "women": ("Women Helpline", "महिला हेल्पलाइन", "ಮಹಿಳಾ ಸಹಾಯವಾಣಿ", "மகளிர் உதவி எண்"),
    "child": ("Child Helpline", "बाल हेल्पलाइन", "ಮಕ್ಕಳ ಸಹಾಯವಾಣಿ", "குழந்தைகள் உதவி எண்"),
    "all112": ("All-in-one Emergency", "एकीकृत आपातकालीन", "ಏಕೀಕೃತ ತುರ್ತು ಸೇವೆ", "ஒருங்கிணைந்த அவசர எண்"),
    "pw": ("Officer password", "अधिकारी पासवर्ड", "ಅಧಿಕಾರಿ ಪಾಸ್‌ವರ್ಡ್", "அதிகாரி கடவுச்சொல்"),
    "wrong": ("Wrong password", "गलत पासवर्ड", "ತಪ್ಪು ಪಾಸ್‌ವರ್ಡ್", "தவறான கடவுச்சொல்"),
    "update": ("Update", "अपडेट करें", "ನವೀಕರಿಸಿ", "புதுப்பி"),
    "saved": ("Updated ✔", "अपडेट हो गया ✔", "ನವೀಕರಿಸಲಾಗಿದೆ ✔", "புதுப்பிக்கப்பட்டது ✔"),
    "votes": ("people affected", "लोग प्रभावित", "ಜನ ಬಾಧಿತರು", "பாதிக்கப்பட்டவர்கள்"),
}

# category key -> (emoji, (en, hi, kn, ta))
CATEGORIES = {
    "road": ("🕳️", ("Road / Potholes", "सड़क / गड्ढे", "ರಸ್ತೆ / ಗುಂಡಿ", "சாலை / குழி")),
    "water": ("🚰", ("Water Supply", "पानी की समस्या", "ನೀರಿನ ಸಮಸ್ಯೆ", "தண்ணீர் பிரச்சனை")),
    "garbage": ("🗑️", ("Garbage", "कचरा", "ಕಸ", "குப்பை")),
    "light": ("💡", ("Street Light", "स्ट्रीट लाइट", "ಬೀದಿ ದೀಪ", "தெருவிளக்கு")),
    "drain": ("🌊", ("Drain / Sewage", "नाली / सीवर", "ಚರಂಡಿ", "வடிகால்")),
    "electric": ("⚡", ("Electricity", "बिजली", "ವಿದ್ಯುತ್", "மின்சாரம்")),
    "park": ("🌳", ("Park / Public Place", "पार्क / सार्वजनिक स्थान", "ಉದ್ಯಾನ", "பூங்கா")),
    "other": ("📌", ("Other", "अन्य", "ಇತರೆ", "மற்றவை")),
}

STATUSES = {
    "Pending": ("🟠", "pending", 0.15),
    "In Progress": ("🔵", "progress", 0.6),
    "Resolved": ("🟢", "resolved", 1.0),
}

# --------------------------------------------------------------------------
# HELPERS
# --------------------------------------------------------------------------
if "lang" not in st.session_state:
    st.session_state.lang = "English"


def L():
    return LANGS[st.session_state.lang]


def t(key):
    return T[key][L()[2]]


def cat_name(key):
    return CATEGORIES[key][1][L()[2]]


def status_name(s):
    return f"{STATUSES[s][0]} {t(STATUSES[s][1])}"


@st.cache_data(show_spinner=False)
def tts_bytes(text: str, lang_code: str) -> bytes:
    buf = io.BytesIO()
    gTTS(text=text, lang=lang_code).write_to_fp(buf)
    return buf.getvalue()


def listen_button(text: str, key: str):
    """Big 'Listen' button that reads text aloud in the chosen language."""
    if st.button(f"🔊 {t('listen')}", key=key):
        try:
            st.audio(tts_bytes(text, L()[0]), format="audio/mp3", autoplay=True)
        except Exception:
            st.warning(t("offline"))


def transcribe(audio_bytes: bytes, sr_lang: str):
    r = sr.Recognizer()
    with sr.AudioFile(io.BytesIO(audio_bytes)) as src:
        audio = r.record(src)
    return r.recognize_google(audio, language=sr_lang)


# --------------------------------------------------------------------------
# DATABASE
# --------------------------------------------------------------------------
def db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as c:
        c.execute(
            """CREATE TABLE IF NOT EXISTS reports(
                id TEXT PRIMARY KEY, created TEXT, category TEXT, description TEXT,
                area TEXT, lat REAL, lon REAL, photo TEXT, name TEXT, phone TEXT,
                status TEXT DEFAULT 'Pending', votes INTEGER DEFAULT 1, note TEXT DEFAULT '')"""
        )


def all_reports() -> pd.DataFrame:
    with db() as c:
        return pd.read_sql_query("SELECT * FROM reports ORDER BY created DESC", c)


init_db()

# --------------------------------------------------------------------------
# STYLE
# --------------------------------------------------------------------------
st.markdown(
    """
<style>
#MainMenu, footer {visibility:hidden;}
html, body, [class*="css"] {font-size:18px;}
.hero{background:linear-gradient(135deg,#1e3c72 0%,#2a5298 50%,#ff9933 120%);
      padding:2.2rem 2rem;border-radius:20px;color:white;margin-bottom:1.2rem;
      box-shadow:0 8px 24px rgba(30,60,114,.25);}
.hero h1{margin:0;font-size:2.6rem;color:white;}
.hero p{margin:.4rem 0 0;font-size:1.25rem;opacity:.95;}
.step{background:white;border-radius:16px;padding:1.2rem;text-align:center;
      box-shadow:0 4px 14px rgba(0,0,0,.08);border-top:5px solid #ff9933;height:100%;}
.step .ico{font-size:3rem;}
.step .txt{font-weight:700;color:#1e3c72;margin-top:.3rem;}
.card{background:white;border-radius:14px;padding:1rem 1.2rem;margin-bottom:.8rem;
      box-shadow:0 2px 10px rgba(0,0,0,.08);border-left:6px solid #2a5298;color:#222;}
.ticket{background:#e8f5e9;border:2px dashed #2e7d32;border-radius:16px;
        padding:1.2rem;text-align:center;color:#1b5e20;}
.ticket .num{font-size:2.4rem;font-weight:800;letter-spacing:2px;}
div.stButton>button{border-radius:14px;font-weight:600;min-height:3.2rem;}
div[data-testid="stMetric"]{background:white;border-radius:14px;padding:1rem;
      box-shadow:0 2px 10px rgba(0,0,0,.08);}
@media (prefers-color-scheme: dark){
  .step,.card,div[data-testid="stMetric"]{background:#1f2430;color:#eee;}
  .step .txt{color:#9ec1ff;}
}
</style>
""",
    unsafe_allow_html=True,
)

# --------------------------------------------------------------------------
# SIDEBAR
# --------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 📢 Jan Awaaz")
    st.radio(
        "🌐 Language / भाषा / ಭಾಷೆ / மொழி",
        list(LANGS.keys()),
        key="lang",
    )
    PAGES = ["home", "report", "track", "dash", "help", "admin"]
    page = st.radio(
        "Menu",
        PAGES,
        format_func=lambda p: t(f"nav_{p}"),
        label_visibility="collapsed",
    )
    st.caption("Voice features need internet / आवाज़ के लिए इंटरनेट चाहिए")

st.markdown(
    f"""<div class="hero"><h1>📢 {t('app')}</h1><p>{t('tag')}</p></div>""",
    unsafe_allow_html=True,
)

# --------------------------------------------------------------------------
# PAGE: HOME
# --------------------------------------------------------------------------
if page == "home":
    listen_button(t("home_voice"), "home_listen")

    df = all_reports()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(t("total"), len(df))
    c2.metric(status_name("Pending"), int((df.status == "Pending").sum()) if len(df) else 0)
    c3.metric(status_name("In Progress"), int((df.status == "In Progress").sum()) if len(df) else 0)
    c4.metric(status_name("Resolved"), int((df.status == "Resolved").sum()) if len(df) else 0)

    st.write("")
    s1, s2, s3 = st.columns(3)
    for col, ico, key in [(s1, "🕳️💡🗑️", "step1"), (s2, "🎤⌨️", "step2"), (s3, "🎫", "step3")]:
        col.markdown(
            f'<div class="step"><div class="ico">{ico}</div><div class="txt">{t(key)}</div></div>',
            unsafe_allow_html=True,
        )

# --------------------------------------------------------------------------
# PAGE: REPORT
# --------------------------------------------------------------------------
elif page == "report":
    if "cat" not in st.session_state:
        st.session_state.cat = None
    if "desc" not in st.session_state:
        st.session_state.desc = ""

    # ---- Step 1: category buttons
    st.subheader(t("pick_cat"))
    listen_button(t("pick_voice") + ", ".join(cat_name(k) for k in CATEGORIES), "cat_listen")
    keys = list(CATEGORIES)
    for row in range(2):
        cols = st.columns(4)
        for i, col in enumerate(cols):
            k = keys[row * 4 + i]
            emoji = CATEGORIES[k][0]
            if col.button(
                f"{emoji}  {cat_name(k)}",
                key=f"cat_{k}",
                use_container_width=True,
                type="primary" if st.session_state.cat == k else "secondary",
            ):
                st.session_state.cat = k
                st.rerun()
    if st.session_state.cat:
        st.success(f"{CATEGORIES[st.session_state.cat][0]} {cat_name(st.session_state.cat)}")

    st.divider()

    # ---- Step 2: voice + text
    st.subheader(t("speak_title"))
    if sr is not None and hasattr(st, "audio_input"):
        audio = st.audio_input(t("speak_hint"))
        if audio is not None:
            data = audio.getvalue()
            h = hashlib.md5(data).hexdigest()
            if st.session_state.get("last_audio") != h:
                st.session_state.last_audio = h
                try:
                    with st.spinner("..."):
                        text = transcribe(data, L()[1])
                    st.session_state.desc = text
                    st.session_state.rec_status = "ok"
                except Exception:
                    st.session_state.rec_status = "fail"
            if st.session_state.get("rec_status") == "ok":
                st.success(t("rec_ok"))
            elif st.session_state.get("rec_status") == "fail":
                st.error(t("rec_fail"))
    else:
        st.info("Voice input needs: pip install SpeechRecognition  and  Streamlit >= 1.40")

    st.text_area(t("describe"), key="desc", height=130)
    area = st.text_input(t("area"))

    with st.expander(t("coords")):
        cc1, cc2 = st.columns(2)
        lat = cc1.number_input("Latitude", value=13.1005, format="%.5f")
        lon = cc2.number_input("Longitude", value=77.5963, format="%.5f")
        use_coords = st.checkbox("📍 " + t("coords"))

    photo = st.file_uploader(t("photo"), type=["jpg", "jpeg", "png"])
    n1, n2 = st.columns(2)
    name = n1.text_input(t("name"))
    phone = n2.text_input(t("phone"))

    st.divider()
    st.subheader(t("step3"))
    if st.button(t("submit"), type="primary", use_container_width=True):
        desc = st.session_state.desc.strip()
        if not st.session_state.cat or not (desc or area.strip()):
            st.error(t("need"))
        else:
            tid = "CIV-" + uuid.uuid4().hex[:6].upper()
            photo_path = ""
            if photo is not None:
                ext = photo.name.split(".")[-1]
                photo_path = os.path.join(UPLOAD_DIR, f"{tid}.{ext}")
                with open(photo_path, "wb") as f:
                    f.write(photo.getbuffer())
            with db() as c:
                c.execute(
                    "INSERT INTO reports(id,created,category,description,area,lat,lon,photo,name,phone)"
                    " VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (
                        tid,
                        dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
                        st.session_state.cat,
                        desc,
                        area.strip(),
                        lat if use_coords else None,
                        lon if use_coords else None,
                        photo_path,
                        name.strip(),
                        phone.strip(),
                    ),
                )
            st.balloons()
            st.markdown(
                f'<div class="ticket">{t("success")}<div class="num">{tid}</div>{t("keep")}</div>',
                unsafe_allow_html=True,
            )
            spoken = f"{t('success')} {' '.join(tid.replace('-', ' '))}. {t('keep')}"
            try:
                st.audio(tts_bytes(spoken, L()[0]), format="audio/mp3", autoplay=True)
            except Exception:
                pass
            st.session_state.cat = None
            st.session_state.pop("last_audio", None)
            st.session_state.pop("rec_status", None)

# --------------------------------------------------------------------------
# PAGE: TRACK
# --------------------------------------------------------------------------
elif page == "track":
    tid = st.text_input(t("ticket"), placeholder="CIV-XXXXXX").strip().upper()
    if st.button(t("search"), type="primary") and tid:
        with db() as c:
            row = c.execute("SELECT * FROM reports WHERE id=?", (tid,)).fetchone()
        if not row:
            st.error(t("nf"))
        else:
            st.markdown(
                f"""<div class="card"><b>{CATEGORIES[row['category']][0]} {cat_name(row['category'])}</b><br>
                {row['description']}<br>📍 {row['area']}<br>
                🗓️ {t('date')}: {row['created']}<br>
                <b>{t('status')}: {status_name(row['status'])}</b></div>""",
                unsafe_allow_html=True,
            )
            st.progress(STATUSES[row["status"]][2])
            if row["note"]:
                st.info(f"💬 {t('officer_note')}: {row['note']}")
            if row["photo"] and os.path.exists(row["photo"]):
                st.image(row["photo"], width=300)
            listen_button(f"{t('status')}: {t(STATUSES[row['status']][1])}", "track_listen")

# --------------------------------------------------------------------------
# PAGE: DASHBOARD
# --------------------------------------------------------------------------
elif page == "dash":
    df = all_reports()
    if df.empty:
        st.info(t("empty"))
    else:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader(t("by_cat"))
            counts = df["category"].map(cat_name).value_counts()
            st.bar_chart(counts)
        with c2:
            st.subheader(t("map"))
            geo = df.dropna(subset=["lat", "lon"]).rename(columns={"lon": "longitude", "lat": "latitude"})
            if geo.empty:
                st.caption("📍 —")
            else:
                st.map(geo[["latitude", "longitude"]])

        st.subheader(t("recent"))
        for _, r in df.head(15).iterrows():
            a, b = st.columns([5, 1])
            a.markdown(
                f"""<div class="card"><b>{CATEGORIES[r['category']][0]} {cat_name(r['category'])}</b>
                &nbsp;•&nbsp; {status_name(r['status'])}<br>{r['description'][:160]}<br>
                📍 {r['area']} &nbsp;|&nbsp; 👥 {r['votes']} {t('votes')}</div>""",
                unsafe_allow_html=True,
            )
            voted = st.session_state.setdefault("voted", set())
            if b.button(t("metoo"), key=f"vote_{r['id']}", disabled=r["id"] in voted):
                with db() as c:
                    c.execute("UPDATE reports SET votes=votes+1 WHERE id=?", (r["id"],))
                voted.add(r["id"])
                st.rerun()

# --------------------------------------------------------------------------
# PAGE: HELPLINES
# --------------------------------------------------------------------------
elif page == "help":
    st.subheader(t("help_title"))
    lines = [("🚓", "police", "100"), ("🚒", "fire", "101"), ("🚑", "ambulance", "108"),
             ("👩", "women", "1091"), ("🧒", "child", "1098"), ("🆘", "all112", "112")]
    cols = st.columns(3)
    for i, (ico, key, num) in enumerate(lines):
        cols[i % 3].markdown(
            f'<div class="step"><div class="ico">{ico}</div><div class="txt">{t(key)}</div>'
            f'<div style="font-size:2rem;font-weight:800;color:#d32f2f">{num}</div></div>',
            unsafe_allow_html=True,
        )
    st.write("")
    listen_button(
        t("help_title") + ". " + ". ".join(f"{t(k)}: {' '.join(n)}" for _, k, n in lines),
        "help_listen",
    )

# --------------------------------------------------------------------------
# PAGE: ADMIN
# --------------------------------------------------------------------------
elif page == "admin":
    pw = st.text_input(t("pw"), type="password")
    if pw:
        if pw != ADMIN_PASSWORD:
            st.error(t("wrong"))
        else:
            df = all_reports()
            if df.empty:
                st.info(t("empty"))
            else:
                st.download_button("⬇️ CSV", df.to_csv(index=False), "reports.csv", "text/csv")
                for _, r in df.iterrows():
                    with st.expander(f"{r['id']} — {CATEGORIES[r['category']][0]} {cat_name(r['category'])} — {r['status']}"):
                        st.write(r["description"])
                        st.caption(f"📍 {r['area']} | 🗓️ {r['created']} | 👤 {r['name']} {r['phone']}")
                        if r["photo"] and os.path.exists(r["photo"]):
                            st.image(r["photo"], width=250)
                        s = st.selectbox(
                            t("status"), list(STATUSES), index=list(STATUSES).index(r["status"]),
                            key=f"s_{r['id']}",
                        )
                        n = st.text_input(t("officer_note"), value=r["note"] or "", key=f"n_{r['id']}")
                        if st.button(t("update"), key=f"u_{r['id']}"):
                            with db() as c:
                                c.execute("UPDATE reports SET status=?, note=? WHERE id=?", (s, n, r["id"]))
                            st.success(t("saved"))