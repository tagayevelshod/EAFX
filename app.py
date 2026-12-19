import base64
import json
import uuid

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
RECENT_COUNT = 8
TEXT_EXT = (".txt", ".py", ".md", ".csv", ".json", ".html", ".css", ".js")
ALLOWED = ["png", "jpg", "jpeg", "webp", "pdf", "txt", "py", "md", "csv", "json", "html", "css", "js"]
PLACEHOLDER = "Qanday yordam bera olaman?"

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

SIDEBAR_CSS = """
<style>
[data-testid="stSidebar"] .stButton > button,
[data-testid="stSidebar"] [data-testid="stPopover"] > div > button {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    color: inherit !important;
    font-weight: 400;
    justify-content: flex-start;
    padding: 0.4rem 0.6rem;
    width: 100%;
}
[data-testid="stSidebar"] .stButton > button:hover,
[data-testid="stSidebar"] [data-testid="stPopover"] > div > button:hover {
    background: rgba(128, 128, 128, 0.15) !important;
}
[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: rgba(128, 128, 128, 0.22) !important;
}
[data-testid="stSidebar"] .stButton > button p {
    text-align: left;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}
</style>
"""

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])


# ---------- Chatlar bilan ishlash ----------
def new_chat():
    cid = uuid.uuid4().hex[:8]
    st.session_state.chats[cid] = {"title": "Yangi chat", "messages": []}
    st.session_state.current = cid


if "chats" not in st.session_state:
    st.session_state.chats = {}
    new_chat()
if "awaiting" not in st.session_state:
    st.session_state.awaiting = None
if "show_search" not in st.session_state:
    st.session_state.show_search = False
if "show_all" not in st.session_state:
    st.session_state.show_all = False


def current():
    return st.session_state.chats[st.session_state.current]


def export_json():
    data = {
        "chats": [
            {
                "title": c["title"],
                "messages": [
                    {"role": m["role"], "content": m["content"]} for m in c["messages"]
                ],
            }
            for c in st.session_state.chats.values()
            if c["messages"]
        ]
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def import_json(raw):
    data = json.loads(raw)
    for c in data.get("chats", []):
        msgs = [
            {"role": m["role"], "content": m["content"], "files": []}
            for m in c.get("messages", [])
            if m.get("role") in ("user", "assistant") and m.get("content")
        ]
        if msgs:
            cid = uuid.uuid4().hex[:8]
            st.session_state.chats[cid] = {"title": c.get("title", "Chat")[:32], "messages": msgs}


# ---------- Yon panel (Claude uslubida) ----------
with st.sidebar:
    st.markdown(SIDEBAR_CSS, unsafe_allow_html=True)
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;gap:10px;margin:4px 0 12px 6px;">
            <img src="data:image/svg+xml;base64,{LOGO_B64}" width="28" height="28">
            <span style="font-family:Georgia,'Times New Roman',serif;font-size:1.5rem;">EAFX</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("＋  Yangi chat", key="menu_new", use_container_width=True):
        if current()["messages"]:
            new_chat()
        st.rerun()

    if st.button("🔍  Qidirish", key="menu_search", use_container_width=True):
        st.session_state.show_search = not st.session_state.show_search
        st.rerun()

    query = ""
    if st.session_state.show_search:
        query = st.text_input(
            "Qidirish", placeholder="Chatlarni qidirish...", label_visibility="collapsed"
        ).strip().lower()

    saved = [(cid, c) for cid, c in st.session_state.chats.items() if c["messages"]]
    saved.reverse()  # yangilari tepada
    if query:
        saved = [(cid, c) for cid, c in saved if query in c["title"].lower()]

    st.markdown(
        "<div style='margin:18px 0 4px 8px;font-size:0.85rem;opacity:0.6;'>Chatlar</div>",
        unsafe_allow_html=True,
    )

    if not saved:
        st.caption("Hozircha chat yo'q." if not query else "Hech narsa topilmadi.")

    visible = saved if (st.session_state.show_all or query) else saved[:RECENT_COUNT]
    for cid, chat in visible:
        col1, col2 = st.columns([5, 1])
        is_current = cid == st.session_state.current
        if col1.button(
            chat["title"],
            key=f"open_{cid}",
            use_container_width=True,
            type="primary" if is_current else "secondary",
        ):
            st.session_state.current = cid
            st.rerun()
        with col2.popover("⋯"):
            if st.button("🗑  O'chirish", key=f"del_{cid}", use_container_width=True):
                del st.session_state.chats[cid]
                if cid == st.session_state.current:
                    new_chat()
                st.rerun()

    if len(saved) > RECENT_COUNT and not query:
        label = "Kamroq ko'rsatish" if st.session_state.show_all else "Hammasini ko'rsatish"
        if st.button(label, key="toggle_all"):
            st.session_state.show_all = not st.session_state.show_all
            st.rerun()

    st.divider()
    with st.expander("💾  Saqlash va yuklash"):
        if any(c["messages"] for c in st.session_state.chats.values()):
            st.download_button(
                "⬇️ Chatlarni saqlash",
                data=export_json(),
                file_name="eafx_chatlar.json",
                mime="application/json",
                use_container_width=True,
            )
        uploaded = st.file_uploader("Saqlangan chatlarni yuklash", type=["json"])
        if uploaded and st.session_state.get("last_import") != uploaded.file_id:
            try:
                import_json(uploaded.getvalue().decode("utf-8"))
                st.session_state.last_import = uploaded.file_id
                st.rerun()
            except Exception:
                st.error("Fayl noto'g'ri formatda.")
        st.caption(
            "Chatlar brauzer ochiq turganda saqlanadi. Yopishdan oldin «Chatlarni saqlash» ni bosing. "
            "Rasm va fayllar saqlanmaydi, faqat matn."
        )


# ---------- Yordamchi funksiyalar ----------
def file_to_part(f):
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
    for m in current()["messages"]:
        parts = [file_to_part(f) for f in m.get("files", [])]
        parts.append(types.Part(text=m["content"]))
        contents.append(
            types.Content(role="user" if m["role"] == "user" else "model", parts=parts)
        )
    return contents


def submit(text, files):
    text = (text or "").strip()
    if any(len(f["data"]) > MAX_MB * 1024 * 1024 for f in files):
        st.error(f"Fayl juda katta. Eng ko'pi bilan {MAX_MB} MB bo'lishi kerak.")
        return
    if not text and files:
        text = "Bu faylni tahlil qilib, tushuntirib ber."
    if not text and not files:
        return
    chat = current()
    if not chat["messages"]:
        chat["title"] = (text or files[0]["name"])[:32]
    chat["messages"].append({"role": "user", "content": text, "files": files})
    st.session_state.awaiting = st.session_state.current
    st.rerun()


def read_input(key):
    prompt = st.chat_input(PLACEHOLDER, accept_file=True, file_type=ALLOWED, key=key)
    if prompt:
        files = [
            {"name": f.name, "data": f.getvalue(), "mime": f.type or "application/octet-stream"}
            for f in (prompt.files or [])
        ]
        submit(prompt.text, files)


# ---------- Asosiy ekran ----------
chat = current()

if not chat["messages"]:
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
        if col.button(label, key=f"chip_{label}", use_container_width=True):
            submit(text, [])
else:
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;justify-content:center;gap:10px;margin:6px 0 18px 0;">
            <img src="data:image/svg+xml;base64,{LOGO_B64}" width="30" height="30">
            <span style="font-family:Georgia,'Times New Roman',serif;font-size:1.7rem;font-weight:500;line-height:1;">EAFX</span>
                    </div>
        """,
        unsafe_allow_html=True,
    )
    for msg in chat["messages"]:
        show_message(msg)
    read_input("chat_input")

    if st.session_state.awaiting == st.session_state.current and chat["messages"][-1]["role"] == "user":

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

        chat["messages"].append({"role": "assistant", "content": answer})
        st.session_state.awaiting = None
