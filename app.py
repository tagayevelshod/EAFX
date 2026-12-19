)
18

19
MAX_MB = 10
20
TEXT_EXT = (".txt", ".py", ".md", ".csv", ".json", ".html", ".css", ".js")
21
ALLOWED = ["png", "jpg", "jpeg", "webp", "pdf", "txt", "py", "md", "csv", "json", "html", "css", "js"]
22
PLACEHOLDER = "Qanday yordam bera olaman?"
23

24
CHIPS = [
25
    ("✏️ Matn", "Menga matn yozishda yordam ber."),
26
    ("🎓 O'rganish", "Menga yangi narsani o'rganishda yordam ber."),
27
    ("</> Kod", "Menga dastur kodi yozishda yordam ber."),
28
    ("💡 G'oya", "Menga qiziqarli g'oyalar o'ylab top."),
29
]
30

31
st.set_page_config(page_title="EAFX", page_icon="✨")
32

33
LOGO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
34
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
35
<stop offset="0" stop-color="#6C8CFF"/><stop offset="1" stop-color="#9B5CF6"/>
36
</linearGradient></defs>
37
<path fill="url(#g)" d="M12 0C13 8 16 11 24 12C16 13 13 16 12 24C11 16 8 13 0 12C8 11 11 8 12 0Z"/>
38
</svg>"""
39
LOGO_B64 = base64.b64encode(LOGO_SVG.encode()).decode()
40

41
client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
42

43

44
# ---------- Chatlar bilan ishlash ----------
45
def new_chat():
46
    cid = uuid.uuid4().hex[:8]
47
    st.session_state.chats[cid] = {"title": "Yangi chat", "messages": []}
48
    st.session_state.current = cid
49

50

51
if "chats" not in st.session_state:
52
    st.session_state.chats = {}
53
    new_chat()
54
if "awaiting" not in st.session_state:
55
    st.session_state.awaiting = None
56

57

58
def current():
59
    return st.session_state.chats[st.session_state.current]
60

61

62
def export_json():
63
    data = {
64
        "chats": [
65
            {
66
                "title": c["title"],
67
                "messages": [
68
                    {"role": m["role"], "content": m["content"]} for m in c["messages"]
69
                ],
70
            }
71
            for c in st.session_state.chats.values()
72
            if c["messages"]
73
        ]
74
    }
75
    return json.dumps(data, ensure_ascii=False, indent=2)
76

77

78
def import_json(raw):
79
    data = json.loads(raw)
80
    for c in data.get("chats", []):
81
        msgs = [
82
            {"role": m["role"], "content": m["content"], "files": []}
83
            for m in c.get("messages", [])
84
            if m.get("role") in ("user", "assistant") and m.get("content")
85
        ]
86
        if msgs:
87
            cid = uuid.uuid4().hex[:8]
88
            st.session_state.chats[cid] = {"title": c.get("title", "Chat")[:32], "messages": msgs}
89

90

91
# ---------- Yon panel ----------
92
with st.sidebar:
93
    st.markdown(
94
        f"""
95
        <div style="display:flex;align-items:center;gap:10px;margin-bottom:10px;">
96
            <img src="data:image/svg+xml;base64,{LOGO_B64}" width="28" height="28">
97
            <span style="font-family:Georgia,'Times New Roman',serif;font-size:1.5rem;">EAFX</span>
98
        </div>
99
        """,
100
        unsafe_allow_html=True,
101
    )
102
    if st.button("＋ Yangi chat", use_container_width=True):
103
        if current()["messages"]:
104
            new_chat()
105
        st.rerun()
106

107
    saved = [(cid, c) for cid, c in st.session_state.chats.items() if c["messages"]]
108
    if saved:
109
        st.caption("Chatlar")
110
    for cid, chat in reversed(saved):
111
        col1, col2 = st.columns([5, 1])
112
        is_current = cid == st.session_state.current
113
        if col1.button(
114
            chat["title"],
115
            key=f"open_{cid}",
116
            use_container_width=True,
117
            type="primary" if is_current else "secondary",
118
        ):
119
            st.session_state.current = cid
120
            st.rerun()
121
        if col2.button("🗑", key=f"del_{cid}"):
122
            del st.session_state.chats[cid]
123
            if cid == st.session_state.current:
124
                new_chat()
125
            st.rerun()
126

127
    st.divider()
128
    if saved:
129
        st.download_button(
130
            "⬇️ Chatlarni saqlash",
131
            data=export_json(),
132
            file_name="eafx_chatlar.json",
133
            mime="application/json",
134
            use_container_width=True,
135
        )
136
    uploaded = st.file_uploader("Saqlangan chatlarni yuklash", type=["json"])
137
    if uploaded and st.session_state.get("last_import") != uploaded.file_id:
138
        try:
139
            import_json(uploaded.getvalue().decode("utf-8"))
140
            st.session_state.last_import = uploaded.file_id
141
            st.rerun()
142
        except Exception:
143
            st.error("Fayl noto'g'ri formatda.")
144
    st.caption(
145
        "Chatlar brauzer ochiq turganda saqlanadi. Yopishdan oldin «Chatlarni saqlash» ni bosing. "
146
        "Rasm va fayllar saqlanmaydi, faqat matn."
147
    )
148

149

150
# ---------- Yordamchi funksiyalar ----------
151
def file_to_part(f):
152
    if f["name"].lower().endswith(TEXT_EXT):
153
        text = f["data"].decode("utf-8", errors="replace")
154
        return types.Part(text=f"[Fayl: {f['name']}]\n{text}")
155
    return types.Part.from_bytes(data=f["data"], mime_type=f["mime"])
156

157

158
def show_message(msg):
159
    with st.chat_message(msg["role"]):
160
        for f in msg.get("files", []):
161
            if f["mime"] and f["mime"].startswith("image/"):
162
                st.image(f["data"], width=300)
163
            else:
164
                st.caption(f"📎 {f['name']}")
165
        st.markdown(msg["content"])
166

167

168
def build_contents():
169
    contents = []
170
    for m in current()["messages"]:
171
        parts = [file_to_part(f) for f in m.get("files", [])]
172
        parts.append(types.Part(text=m["content"]))
173
        contents.append(
174
            types.Content(role="user" if m["role"] == "user" else "model", parts=parts)
175
        )
176
    return contents
177

178

179
def submit(text, files):
180
    text = (text or "").strip()
181
    if any(len(f["data"]) > MAX_MB * 1024 * 1024 for f in files):
182
        st.error(f"Fayl juda katta. Eng ko'pi bilan {MAX_MB} MB bo'lishi kerak.")
183
        return
184
    if not text and files:
185
        text = "Bu faylni tahlil qilib, tushuntirib ber."
186
    if not text and not files:
187
        return
188
    chat = current()
189
    if not chat["messages"]:
190
        chat["title"] = (text or files[0]["name"])[:32]
191
    chat["messages"].append({"role": "user", "content": text, "files": files})
192
    st.session_state.awaiting = st.session_state.current
193
    st.rerun()
194

195

196
def read_input(key):
197
    prompt = st.chat_input(PLACEHOLDER, accept_file=True, file_type=ALLOWED, key=key)
198
    if prompt:
199
        files = [
200
            {"name": f.name, "data": f.getvalue(), "mime": f.type or "application/octet-stream"}
201
            for f in (prompt.files or [])
202
        ]
203
        submit(prompt.text, files)
204

205

206
# ---------- Asosiy ekran ----------
207
chat = current()
208

209
if not chat["messages"]:
210
    st.markdown(
211
        f"""
212
        <div style="display:flex;align-items:center;justify-content:center;gap:14px;margin:12vh 0 4px 0;">
213
            <img src="data:image/svg+xml;base64,{LOGO_B64}" width="46" height="46">
214
            <span style="font-family:Georgia,'Times New Roman',serif;font-size:2.4rem;font-weight:500;line-height:1.1;">Nima yangiliklar?</span>
215
        </div>
216
        <p style="text-align:center;color:gray;margin-bottom:22px;">EAFX · AI yordamchi</p>
217
        """,
218
        unsafe_allow_html=True,
219
    )
220
    with st.container():
221
        read_input("hero_input")
222

223
    cols = st.columns(len(CHIPS))
224
    for col, (label, text) in zip(cols, CHIPS):
225
        if col.button(label, use_container_width=True):
226
            submit(text, [])
227
else:
228
    st.markdown(
229
        f"""
230
        <div style="display:flex;align-items:center;justify-content:center;gap:10px;margin:6px 0 18px 0;">
231
            <img src="data:image/svg+xml;base64,{LOGO_B64}" width="30" height="30">
232
            <span style="font-family:Georgia,'Times New Roman',serif;font-size:1.7rem;font-weight:500;line-height:1;">EAFX</span>
233
        </div>
234
        """,
235
        unsafe_allow_html=True,
236
    )
237
    for msg in chat["messages"]:
238
        show_message(msg)
239
    read_input("chat_input")
240

241
    if st.session_state.awaiting == st.session_state.current and chat["messages"][-1]["role"] == "user":
242

243
        def stream_answer():
244
            for chunk in client.models.generate_content_stream(
245
                model=MODEL,
246
                contents=build_contents(),
247
                config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
248
            ):
249
                if chunk.text:
250
                    yield chunk.text
251

252
        with st.chat_message("assistant"):
253
            try:
254
                answer = st.write_stream(stream_answer())
255
            except Exception as e:
256
                answer = f"Xatolik yuz berdi: {e}"
257
                st.markdown(answer)
258

259
        chat["messages"].append({"role": "assistant", "content": answer})
260
        st.session_state.awaiting = None
261


