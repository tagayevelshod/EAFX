import base64

import streamlit as st
from google import genai
from google.genai import types

# Model nomi o'zgarsa, shu yerni yangilang (xato matnida yangi nom yoziladi)
MODEL = "gemini-3.5-flash-lite"

SYSTEM_PROMPT = (
    "Sening isming EAFX. Sen o'zbek tilida javob beradigan do'stona va aniq yordamchi AI'san. "
    "Foydalanuvchi qaysi tilda yozsa, o'sha tilda javob ber. "
    "Kod so'ralsa, to'liq va ishlaydigan kod yoz. "
    "Rasm yoki fayl berilsa, uni diqqat bilan o'qib, tushuntir."
)

MAX_MB = 10
TEXT_EXT = (".txt", ".py", ".md", ".csv", ".json", ".html", ".css", ".js")
ALLOWED = ["png", "jpg", "jpeg", "webp", "pdf", "txt", "py", "md", "csv", "json", "html", "css", "js"]
PLACEHOLDER = "Qanday yordam bera olaman?"

# Boshlang'ich ekrandagi tezkor tugmalar: (nomi, yuboriladigan matn)
CHIPS = [
    ("✏️ Matn", "Menga matn yozishda yordam ber."),
    ("🎓 O'rganish", "Menga yangi narsani o'rganishda yordam ber."),
    ("</> Kod", "Menga dastur kodi yozishda yordam ber."),
    ("💡 G'oya", "Menga qiziqarli g'oyalar o'ylab top."),
]

st.set_page_config(page_title="EAFX", page_icon="✨")

LOGO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#6C8CFF"/><stop offset="1" stop-color="#9B5CF6"/>
</linearGradient></defs>
<path fill="url(#g)" d="M12 0C13 8 16 11 24 12C16 13 13 16 12 24C11 16 8 13 0 12C8 11 11 8 12 0Z"/>
</svg>"""
LOGO_B64 = base64.b64encode(LOGO_SVG.encode()).decode()

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

if "messages" not in st.session_state:
    st.session_state.messages = []
if "awaiting" not in st.session_state:
    st.session_state.awaiting = False


def file_to_part(f):
    """Faylni Gemini tushunadigan qismga aylantiradi."""
    if f["name"].lower().endswith(TEXT_EXT):
        text = f["data"].decode("utf-8", errors="replace")
        return types.Part(text=f"[Fayl: {f['name']}]\n{text}")
    return types.Part.from_bytes(data=f["data"], mime_type=f["mime"])


def show_message(msg):
    with st.chat_message(msg["role"]):
        for f in msg.get("files", []):
            if f["mime"] and f["mime"].startswith("image/"):
                st.image(f["data"], width=300)
            else:
                st.caption(f"📎 {f['name']}")
        st.markdown(msg["content"])


def build_contents():
    contents = []
    for m in st.session_state.messages:
        parts = [file_to_part(f) for f in m.get("files", [])]
        parts.append(types.Part(text=m["content"]))
        contents.append(
            types.Content(role="user" if m["role"] == "user" else "model", parts=parts)
        )
    return contents


def submit(text, files):
    """Foydalanuvchi xabarini saqlaydi va javob yaratishni boshlaydi."""
    text = (text or "").strip()
    if any(len(f["data"]) > MAX_MB * 1024 * 1024 for f in files):
        st.error(f"Fayl juda katta. Eng ko'pi bilan {MAX_MB} MB bo'lishi kerak.")
        return
    if not text and files:
        text = "Bu faylni tahlil qilib, tushuntirib ber."
    if not text and not files:
        return
    st.session_state.messages.append({"role": "user", "content": text, "files": files})
    st.session_state.awaiting = True
    st.rerun()


def read_input(key):
    prompt = st.chat_input(PLACEHOLDER, accept_file=True, file_type=ALLOWED, key=key)
    if prompt:
        files = [
            {"name": f.name, "data": f.getvalue(), "mime": f.type or "application/octet-stream"}
            for f in (prompt.files or [])
        ]
        submit(prompt.text, files)


has_chat = bool(st.session_state.messages)

if not has_chat:
    # ---- Boshlang'ich ekran (Claude uslubida) ----
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;justify-content:center;gap:14px;margin:12vh 0 4px 0;">
            <img src="data:image/svg+xml;base64,{LOGO_B64}" width="46" height="46">
            <span style="font-family:Georgia,'Times New Roman',serif;font-size:2.4rem;font-weight:500;line-height:1.1;">Nima yangiliklar?</span>
        </div>
        <p style="text-align:center;color:gray;margin-bottom:22px;">EAFX · AI yordamchi</p>
        """,
        unsafe_allow_html=True,
    )
    with st.container():
        read_input("hero_input")

    cols = st.columns(len(CHIPS))
    for col, (label, text) in zip(cols, CHIPS):
        if col.button(label, use_container_width=True):
            submit(text, [])
else:
    # ---- Oddiy chat ko'rinishi ----
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;justify-content:center;gap:10px;margin:6px 0 18px 0;">
            <img src="data:image/svg+xml;base64,{LOGO_B64}" width="30" height="30">
            <span style="font-family:Georgia,'Times New Roman',serif;font-size:1.7rem;font-weight:500;line-height:1;">EAFX</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    for msg in st.session_state.messages:
        show_message(msg)
    read_input("chat_input")

    if st.session_state.awaiting:

        def stream_answer():
            for chunk in client.models.generate_content_stream(
                model=MODEL,
                contents=build_contents(),
                config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
            ):
                if chunk.text:
                    yield chunk.text

        with st.chat_message("assistant"):
            try:
                answer = st.write_stream(stream_answer())
            except Exception as e:
                answer = f"Xatolik yuz berdi: {e}"
                st.markdown(answer)

        st.session_state.messages.append({"role": "assistant", "content": answer})
        st.session_state.awaiting = False
