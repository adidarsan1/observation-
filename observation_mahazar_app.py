import streamlit as st
import google.generativeai as genai
from PIL import Image
import io
import base64
from datetime import datetime

# ─────────────────────────────────────────────
# 1. PAGE CONFIG
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="சம்பவ இட ஆய்வு மகஜர் — AI",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    /* Dark Police-theme */
    .main { background-color: #0d1117; }
    .stTextArea textarea {
        font-family: 'Latha', 'Tamil MN', serif;
        font-size: 14px;
        background-color: #161b22;
        color: #e6edf3;
        border: 1px solid #30363d;
    }
    .stButton>button {
        background: linear-gradient(135deg, #1f6feb, #388bfd);
        color: white;
        border-radius: 8px;
        height: 3em;
        width: 100%;
        font-weight: bold;
        font-size: 16px;
        border: none;
    }
    .stButton>button:hover { background: linear-gradient(135deg, #388bfd, #58a6ff); }
    .block-container { padding-top: 1rem; }
    .metric-card {
        background: #161b22;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 12px;
        margin: 4px 0;
    }
    h1, h2, h3 { color: #58a6ff; }
    .stAlert { border-radius: 8px; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# 2. SIDEBAR — API KEY + CASE METADATA
# ─────────────────────────────────────────────
with st.sidebar:
    st.image("https://upload.wikimedia.org/wikipedia/en/thumb/f/f9/Tamil_Nadu_Police_Logo.svg/200px-Tamil_Nadu_Police_Logo.svg.png", width=80)
    st.title("🔍 Case Details")
    st.divider()

    api_key = st.text_input("Gemini API Key", type="password", placeholder="AIza...")
    st.divider()

    st.subheader("📋 வழக்கு விவரங்கள்")
    fir_no   = st.text_input("FIR எண் / ஆண்டு", placeholder="e.g., 123/2025")
    ps_name  = st.text_input("காவல் நிலையம்", placeholder="e.g., Virudhunagar Town PS")
    sections = st.text_input("பிரிவுகள் (Sections)", placeholder="e.g., IPC 380, 457")
    io_name  = st.text_input("IO பெயர் / பதவி", placeholder="e.g., SI of Police Rajan")

    now = datetime.now()
    exam_date = st.date_input("ஆய்வு தேதி", value=now.date())
    exam_time = st.time_input("ஆய்வு நேரம்", value=now.time())

    st.divider()
    st.subheader("⚙️ Output Settings")
    model_choice = st.selectbox(
        "Gemini Model",
        ["gemini-2.0-flash", "gemini-1.5-pro", "gemini-1.5-flash"],
        index=0,
        help="gemini-2.0-flash is faster and cheaper"
    )
    detail_level = st.select_slider(
        "Detail Level",
        options=["Basic", "Standard", "Detailed", "Exhaustive"],
        value="Detailed"
    )

# ─────────────────────────────────────────────
# 3. SYSTEM PROMPT (DYNAMIC)
# ─────────────────────────────────────────────
def build_system_prompt(fir, ps, sec, io_n, date_str, time_str, detail):
    detail_map = {
        "Basic":     "2-3 paragraphs per zone.",
        "Standard":  "4-5 paragraphs with brand names and electrical states.",
        "Detailed":  "Full paragraph per object. Include all brand names, cable routing, switch states, wear-and-tear, surface textures.",
        "Exhaustive":"Maximum detail. Every visible object, color, dimension estimate, spatial relationship, and condition must be documented.",
    }
    return f"""
உங்கள் பாத்திரம்: தமிழ்நாடு காவல்துறையின் மூத்த நியாயவியல் சம்பவ இட (SoC) ஆய்வாளர்.
பணி: கீழே கொடுக்கப்பட்ட குற்றச் சம்பவ இட புகைப்படங்களை ஆய்வு செய்து, முறையான சட்ட தமிழில் (Legal Tamil) ஒரு விரிவான "சம்பவ இட ஆய்வு மகஜர்" தயாரிக்கவும்.

━━━━━━━━━━━━━━━━━━━━━━━━━━━
வழக்கு தகவல்கள் (Case Metadata):
  • FIR எண்      : {fir or '[பதிவு செய்யவும்]'}
  • காவல் நிலையம் : {ps or '[பதிவு செய்யவும்]'}
  • பிரிவுகள்     : {sec or '[பதிவு செய்யவும்]'}
  • IO பெயர்      : {io_n or '[பதிவு செய்யவும்]'}
  • ஆய்வு தேதி   : {date_str}
  • ஆய்வு நேரம்   : {time_str}
━━━━━━━━━━━━━━━━━━━━━━━━━━━

ஆய்வு விதிமுறைகள்:

1. பல புகைப்படங்கள் ஒருங்கிணைப்பு:
   - அனைத்து புகைப்படங்களையும் இணைத்து ஒரு 360-பாகை மன வரைபடம் (mental map) உருவாக்கவும்.
   - ஒரு புகைப்படத்தில் உள்ள ஒரு பொருளை மற்றொரு புகைப்படத்தில் உள்ள அதன் தொடர்பான பொருளுடன் இணைக்கவும்.

2. நுண் விவரங்கள் (Micro-Details):
   - பிராண்ட் மற்றும் மாடல்: (எ.கா., 'LG நிறுவனத்தின் LED தொலைக்காட்சிப் பெட்டி', 'Anchor நிறுவனத்தின் சாக்கெட்')
   - மின் நிலை: சுவிட்சுகள் ON / OFF, கம்பி வகை (coaxial / power / HDMI), வழிப்பாதை
   - மேற்பரப்புகள்: சுவர் நிறம் (Off-white / Cream), தரை வகை (Marble / Tiles / Mosaic), கைப்பிடி விவரம்
   - சேதம் / தடயங்கள்: கீறல், தூசு, இரத்தக்கறை, தடம், சண்டை அறிகுறிகள்

3. இட விவரம் (Spatial Precision):
   - துல்லியமான நிலை குறிப்புகள் பயன்படுத்தவும்: 'தரைமட்டத்திலிருந்து சுமார் 4 அடி உயரத்தில்', 'வடக்கு சுவரின் மத்தியில்', 'கதவிலிருந்து 2 அடி தொலைவில்'

4. கட்டாய சேர்க்கைகள் (Defense-Proofing Mandatory):
   a. ஒளி மூலம்: மின்விளக்கு வெளிச்சம் / இயற்கை வெளிச்சம் — இரண்டையும் குறிப்பிடவும்
   b. நான்கு எல்லைகள்: கிழக்கு, மேற்கு, வடக்கு, தெற்கு திசைகளில் அமைந்துள்ள அமைப்புகளை கட்டாயம் குறிப்பிடவும்

5. மொழி விதி: தூய சட்ட தமிழ் (அலுவலகத் தமிழ்) மட்டுமே. எந்த ஆங்கில வார்த்தையும் வேண்டாம் (பிராண்ட் பெயர்களைத் தவிர, அவற்றை தமிழ் எழுத்தில் எழுதவும்).

6. விவர அளவு: {detail_map[detail]}

━━━━━━━━━━━━━━━━━━━━━━━━━━━
மகஜர் வடிவமைப்பு (EXACT FORMAT):

சம்பவ இட ஆய்வு மகஜர்

FIR எண். {fir or '____'} / {date_str[:4]}, {ps or '____'} காவல் நிலையம்
பிரிவுகள்: {sec or '____'}
ஆய்வு நடத்திய தேதி: {date_str}  நேரம்: {time_str}
ஆய்வாளர்: {io_n or '____'}

இடம் (Location):
[சம்பவ இட முழு முகவரி மற்றும் விவரம்]

நான்கு எல்லைகள்:
  • கிழக்கு  : [விவரம்]
  • மேற்கு   : [விவரம்]
  • வடக்கு   : [விவரம்]
  • தெற்கு   : [விவரம்]

ஒளி மூலம்:
[இயற்கை / மின்விளக்கு வெளிச்சம் விவரம்]

ஆய்வு விபரம்:
[Photo-by-photo அல்லது Zone-by-zone detailed chronological description]

காணப்பட்ட முக்கிய தடயங்கள்:
[Bullet list of evidence items with exact position]

முடிவுரை:
இந்த மகஜரில் குறிப்பிட்ட விபரங்கள் அனைத்தும், {date_str} அன்று {time_str} மணிக்கு, சம்பவ இடத்திலேயே சாட்சிகள் முன்னிலையில் நேரில் கண்டு சரிபார்க்கப்பட்டு, இந்த மகஜர் வாசித்துக் காட்டப்பட்டது.
━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

# ─────────────────────────────────────────────
# 4. MAIN UI
# ─────────────────────────────────────────────
st.title("🔍 சம்பவ இட ஆய்வு மகஜர் — AI")
st.caption("Tamil Nadu Police | Powered by Google Gemini Vision | Anti-Gravity Systems")

col1, col2 = st.columns([1, 1], gap="large")

with col1:
    st.subheader("📸 புகைப்படங்கள் பதிவேற்றம்")
    uploaded_images = st.file_uploader(
        "குற்றச் சம்பவ இட புகைப்படங்களை பதிவேற்றவும்",
        accept_multiple_files=True,
        type=["jpg", "jpeg", "png", "webp"],
        help="Multiple photos supported — AI will fuse them into one 360° scene map"
    )

    if uploaded_images:
        st.success(f"✅ {len(uploaded_images)} புகைப்படம்(கள்) பதிவேற்றப்பட்டது")
        img_cols = st.columns(min(len(uploaded_images), 3))
        for i, img_file in enumerate(uploaded_images):
            with img_cols[i % 3]:
                img = Image.open(img_file)
                st.image(img, caption=f"Photo {i+1}", use_container_width=True)

    st.subheader("📝 கள குறிப்புகள் (விருப்பம்)")
    extra_notes = st.text_area(
        "கூடுதல் குறிப்புகள் (Tanglish/Local OK):",
        placeholder="எ.கா.: Switch ON-la irunthuchu, floor-la ரத்தக்கறை இருந்துச்சு, main door lock உடைஞ்சிருந்துச்சு...",
        height=120
    )

with col2:
    st.subheader("📄 மகஜர் முன்னோட்டம்")

    if not api_key:
        st.info("👈 Sidebar-ல் API Key உள்ளிடவும்")
    elif not uploaded_images:
        st.info("👈 குறைந்தது ஒரு புகைப்படம் பதிவேற்றவும்")
    else:
        generate_btn = st.button("⚡ மகஜர் தயாரிக்கவும்", use_container_width=True)

        if generate_btn:
            with st.spinner("🔍 AI ஆய்வு செய்கிறது... சற்று நேரம் காத்திருங்கள்..."):
                try:
                    genai.configure(api_key=api_key)
                    model = genai.GenerativeModel(model_choice)

                    date_str = exam_date.strftime("%d.%m.%Y")
                    time_str = exam_time.strftime("%H:%M")
                    system_prompt = build_system_prompt(
                        fir_no, ps_name, sections, io_name,
                        date_str, time_str, detail_level
                    )

                    # Build content list
                    content = [system_prompt]

                    for i, img_file in enumerate(uploaded_images):
                        img_file.seek(0)
                        img = Image.open(img_file)
                        # Convert to RGB if needed (handles RGBA PNG)
                        if img.mode in ("RGBA", "P"):
                            img = img.convert("RGB")
                        buf = io.BytesIO()
                        img.save(buf, format="JPEG", quality=90)
                        buf.seek(0)
                        pil_img = Image.open(buf)
                        content.append(pil_img)
                        content.append(f"[மேற்கண்டது புகைப்படம் {i+1}]")

                    if extra_notes.strip():
                        content.append(f"\nகள ஆய்வாளர் குறிப்புகள்: {extra_notes.strip()}")

                    response = model.generate_content(content)
                    mahazar_text = response.text

                    st.success("✅ மகஜர் தயாரிக்கப்பட்டது!")

                    # Display in editable text area
                    edited_text = st.text_area(
                        "மகஜர் (திருத்தம் செய்யலாம் | CCTNS Ready):",
                        value=mahazar_text,
                        height=500,
                        key="mahazar_output"
                    )

                    # Download buttons
                    dl_col1, dl_col2 = st.columns(2)
                    with dl_col1:
                        st.download_button(
                            "📥 .txt பதிவிறக்கம்",
                            data=edited_text.encode("utf-8"),
                            file_name=f"Mahazar_{fir_no or 'Draft'}_{date_str}.txt",
                            mime="text/plain",
                            use_container_width=True
                        )
                    with dl_col2:
                        # UTF-8 encoded for Tamil Unicode support
                        st.download_button(
                            "📥 .md பதிவிறக்கம்",
                            data=edited_text.encode("utf-8"),
                            file_name=f"Mahazar_{fir_no or 'Draft'}_{date_str}.md",
                            mime="text/markdown",
                            use_container_width=True
                        )

                except genai.types.BlockedPromptException:
                    st.error("❌ API: Content blocked. Please check the images.")
                except Exception as e:
                    st.error(f"❌ பிழை ஏற்பட்டது: {str(e)}")
                    st.info("API Key சரியானதா? இணைய இணைப்பு சரியாக உள்ளதா என சரிபார்க்கவும்.")

# ─────────────────────────────────────────────
# 5. FOOTER
# ─────────────────────────────────────────────
st.divider()
st.caption("Anti-Gravity Systems | Tamil Nadu Police | For Official Use Only | சட்டப்பூர்வ ஆவணம்")
