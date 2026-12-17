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

st.set_page_config(page_title="EAFX", page_icon="🤖")
st.title("🤖 EAFX")
st.caption("EAFX AI yordamchi. Savol yozing yoki rasm/fayl biriktiring.")

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

if "messages" not in st.session_state:
    st.session_state.messages = []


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


for msg in st.session_state.messages:
    show_message(msg)

prompt = st.chat_input(
    "Xabar yozing yoki fayl biriktiring...",
    accept_file=True,
    file_type=ALLOWED,
)

if prompt:
    text = (prompt.text or "").strip()
    files = [
        {"name": f.name, "data": f.getvalue(), "mime": f.type or "application/octet-stream"}
        for f in (prompt.files or [])
    ]

    if any(len(f["data"]) > MAX_MB * 1024 * 1024 for f in files):
        st.error(f"Fayl juda katta. Eng ko'pi bilan {MAX_MB} MB bo'lishi kerak.")
        st.stop()

    if not text and files:
        text = "Bu faylni tahlil qilib, tushuntirib ber."

    if text or files:
        user_msg = {"role": "user", "content": text, "files": files}
        st.session_state.messages.append(user_msg)
        show_message(user_msg)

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
