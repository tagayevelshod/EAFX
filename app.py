import streamlit as st
from google import genai
from google.genai import types

# Model nomi o'zgargan bo'lsa, shu yerni yangilang (aistudio.google.com da ko'rinadi)
MODEL = "gemini-3.5-flash-lite"

SYSTEM_PROMPT = (
    "Sening isming EAFX. Sen o'zbek tilida javob beradigan do'stona va aniq yordamchi AI'san. "
    "Foydalanuvchi qaysi tilda yozsa, o'sha tilda javob ber. "
    "Javoblaring qisqa, tushunarli va foydali bo'lsin."
)

st.set_page_config(page_title="EAFX", page_icon="🤖")
st.title("🤖 EAFX")
st.caption("EAFX AI yordamchi. Savolingizni yozing, men yordam beraman.")

# API kalit Streamlit Secrets'dan olinadi (kodda yozilmaydi)
client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt = st.chat_input("Xabaringizni yozing...")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    contents = [
        types.Content(
            role="user" if m["role"] == "user" else "model",
            parts=[types.Part(text=m["content"])],
        )
        for m in st.session_state.messages
    ]

    with st.chat_message("assistant"):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=contents,
                config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
            )
            answer = response.text
        except Exception as e:
            answer = f"Xatolik yuz berdi: {e}"
        st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})
