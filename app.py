
import hashlib
import hmac
import io
import json
import os
import time

import streamlit as st
from dotenv import load_dotenv

import github_store
import llm
import rag


# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

load_dotenv()

st.set_page_config(
    page_title="مساعد دليل باكيتة",
    page_icon="📘",
    layout="centered",
    initial_sidebar_state="collapsed"
)


# ==========================================
# 2. ARABIC RTL STYLING
# ==========================================

st.markdown("""
<style>

/* Main application */
.stApp {
    direction: rtl;
    text-align: right;
}

/* Sidebar */
[data-testid="stSidebar"] {
    direction: rtl;
    text-align: right;
}

/* Markdown content */
[data-testid="stMarkdownContainer"] {
    direction: rtl;
    text-align: right;
    unicode-bidi: plaintext;
    line-height: 1.6;
    overflow-wrap: anywhere;
    word-break: break-word;
}

[data-testid="stMarkdownContainer"] p {
    margin: 0 0 0.4rem 0;
}

[data-testid="stMarkdownContainer"] ol,
[data-testid="stMarkdownContainer"] ul {
    margin: 0.3rem 0 0.6rem 0;
    padding-right: 1.4rem;
    padding-left: 0;
}

[data-testid="stMarkdownContainer"] li {
    margin: 0.2rem 0;
}

/* Text inputs */
div[data-testid="stTextInput"] input,
div[data-testid="stTextArea"] textarea {
    direction: rtl !important;
    text-align: right !important;
    unicode-bidi: plaintext !important;
}

/* Text area */
div[data-testid="stTextArea"] textarea {
    line-height: 1.7 !important;
}

/* Horizontal layout - Arabic ordering */
div[data-testid="stHorizontalBlock"] {
    direction: rtl;
}

/* Buttons */
div[data-testid="stButton"] button {
    direction: rtl;
    text-align: center;
}

/* Audio input */
div[data-testid="stAudioInput"] {
    direction: rtl;
    min-width: 0 !important;
}

/* Audio input container */
div[data-testid="stAudioInput"] button {
    direction: rtl;
}

/* Code and preformatted text */
pre, code {
    direction: ltr !important;
    text-align: left !important;
    unicode-bidi: isolate !important;
    white-space: pre-wrap !important;
    overflow-wrap: anywhere !important;
}

/* Expanders */
[data-testid="stExpander"] {
    direction: rtl;
    text-align: right;
}

/* Captions */
[data-testid="stCaptionContainer"] {
    direction: rtl;
    text-align: right;
}

@media (max-width: 768px) {
    [data-testid="stSidebar"] {
        width: 85vw !important;
        max-width: 22rem !important;
        min-width: 0 !important;
        overflow-x: hidden;
        overflow-y: auto;
        z-index: 1001;
    }

    [data-testid="stSidebar"][aria-expanded="false"] {
        width: 0 !important;
        max-width: 0 !important;
        transform: translateX(-100%);
        visibility: hidden;
        pointer-events: none;
    }

    [data-testid="stSidebar"][aria-expanded="true"] {
        transform: translateX(0);
        visibility: visible;
        pointer-events: auto;
    }

    [data-testid="stSidebar"] > div,
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
        width: 100%;
        min-width: 0;
        max-width: 100%;
        overflow-wrap: anywhere;
        word-break: break-word;
    }

    [data-testid="stMain"],
    [data-testid="stMainBlockContainer"] {
        min-width: 0;
        max-width: 100%;
    }

    div[data-testid="stHorizontalBlock"] {
        flex-wrap: wrap;
        align-items: stretch;
    }

    div[data-testid="stHorizontalBlock"] > div {
        min-width: 0;
        flex: 1 1 100%;
    }

    div[data-testid="stButton"],
    div[data-testid="stAudioInput"] {
        width: 100%;
        min-width: 0;
        max-width: 100%;
    }

    div[data-testid="stAudioInput"] > div,
    div[data-testid="stAudioInput"] button {
        min-width: 0;
        max-width: 100%;
    }

    div[data-testid="stButton"] button {
        width: 100%;
        min-height: 2.5rem;
        height: auto;
        white-space: normal;
        overflow-wrap: anywhere;
    }
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# 3. CONFIGURATION
# ==========================================

def config():

    cfg = {
        "GROQ_MODELS": "openai/gpt-oss-120b,qwen/qwen3.8-27b,openai/gpt-oss-20b",
        "GEMINI_MODEL": "gemini-3.1-flash-lite",
        "GITHUB_BRANCH": "main"
    }

    for k in [
        *cfg,
        "GROQ_API_KEY",
        "GEMINI_API_KEY",
        "GITHUB_TOKEN",
        "GITHUB_REPO",
        "APP_PASSWORD",
        "ADMIN_PIN"
    ]:

        try:
            value = st.secrets.get(k)

        except FileNotFoundError:
            value = None

        cfg[k] = str(
            value or os.getenv(k) or cfg.get(k, "")
        )

    return cfg


# ==========================================
# 4. PASSWORD CHECK
# ==========================================

def check(secret, typed):

    if st.session_state.get("fails", 0) >= 5:

        st.error("محاولات كثيرة. أعد تحميل الصفحة بعد قليل.")
        return False

    ok = (
        bool(secret)
        and hmac.compare_digest(
            secret.encode(),
            typed.encode()
        )
    )

    if not ok:

        time.sleep(2)

        st.session_state.fails = (
            st.session_state.get("fails", 0) + 1
        )

        st.error("الرقم السري غير صحيح.")

    return ok


# ==========================================
# 5. LOAD RAG INDEX
# ==========================================

@st.cache_data
def load_index(mtime):

    return json.loads(
        rag.INDEX_PATH.read_text(encoding="utf-8")
    )


@st.cache_resource
def get_bm25(version, _sections):

    return rag.BM25(_sections)


@st.cache_data(show_spinner=False, max_entries=300)
def cached_answer(question, version, _sections, _cfg):

    return llm.answer(question, _sections, _cfg)


# ==========================================
# 6. INITIALIZATION
# ==========================================

cfg = config()

# Audio widget version.
# Changing this value creates a fresh microphone widget.

if "audio_widget_version" not in st.session_state:
    st.session_state.audio_widget_version = 0

if "audio_digest" not in st.session_state:
    st.session_state.audio_digest = None

if "question" not in st.session_state:
    st.session_state.question = ""


# ==========================================
# 7. APPLICATION TITLE
# ==========================================

st.title("مساعد دليل لوحة تحكم المورد")


# ==========================================
# 8. LOGIN
# ==========================================

if not st.session_state.get("logged_in"):

    if not cfg["APP_PASSWORD"]:

        st.error("اضبط APP_PASSWORD في Secrets أولًا.")
        st.stop()

    typed = st.text_input(
        "كلمة مرور الدخول",
        type="password"
    )

    if (
        st.button("دخول", type="primary")
        and check(cfg["APP_PASSWORD"], typed)
    ):

        st.session_state.logged_in = True
        st.rerun()

    st.stop()


# ==========================================
# 9. ADMIN SIDEBAR
# ==========================================

with st.sidebar:

    st.header("تحديث الدليل")

    pin = st.text_input(
        "رقم المسؤول (PIN)",
        type="password"
    )

    pdf = st.file_uploader(
        "ملف PDF الجديد",
        type="pdf"
    )

    if st.button(
        "استبدال الدليل",
        disabled=not (pdf and pin)
    ) and check(cfg["ADMIN_PIN"], pin):

        try:

            with st.spinner("جاري قراءة الملف..."):

                index = rag.build_index(
                    io.BytesIO(pdf.getvalue())
                )

                rag.save_index(index)

            st.cache_data.clear()
            st.cache_resource.clear()

            st.session_state.pop("answer", None)

            st.success(
                f"تم التحديث: {len(index['sections'])} قسم."
            )

        except Exception as e:

            st.error(f"لم يتم تغيير الدليل: {e}")

        else:

            if cfg["GITHUB_TOKEN"] and cfg["GITHUB_REPO"]:

                try:

                    github_store.push(
                        rag.INDEX_PATH.read_text(
                            encoding="utf-8"
                        ),
                        cfg
                    )

                    st.success("تم الحفظ على GitHub.")

                except Exception as e:

                    st.warning(
                        f"التحديث مؤقت، فشل الحفظ على GitHub: {e}"
                    )

            else:

                st.warning(
                    "GitHub غير مضبوط: التحديث قد يضيع عند إعادة التشغيل."
                )


# ==========================================
# 10. CHECK DOCUMENT
# ==========================================

if not rag.INDEX_PATH.exists():

    st.info(
        "لا يوجد دليل بعد. ارفع ملف PDF من القائمة الجانبية."
    )

    st.stop()


index = load_index(
    rag.INDEX_PATH.stat().st_mtime_ns
)


# ==========================================
# 11. QUESTION INPUT + MICROPHONE
# ==========================================

st.markdown("### اسأل عن دليل المورد")

# Microphone and text box in one horizontal row.
# In RTL layout, the microphone is placed on the right.

mic_col, text_col = st.columns(
    [0.16, 0.84],
    gap="small"
)

with mic_col:

    st.markdown(
        "<div style='height: 30px'></div>",
        unsafe_allow_html=True
    )

    audio = st.audio_input(
        "تسجيل صوتي",
        key=f"voice_input_{st.session_state.audio_widget_version}",
        label_visibility="collapsed"
    )


# ==========================================
# 12. AUDIO TRANSCRIPTION
# ==========================================

if audio:

    audio_bytes = audio.getvalue()

    digest = hashlib.sha1(
        audio_bytes
    ).hexdigest()

    if digest != st.session_state.audio_digest:

        try:

            with st.spinner("جاري تحويل الصوت إلى نص..."):

                transcribed_text = llm.transcribe(
                    audio_bytes,
                    cfg
                )

            # Keep the converted text only.
            st.session_state.question = transcribed_text

            # Remember the processed recording.
            st.session_state.audio_digest = digest

            # Create a new microphone widget.
            # This removes the previous recording and its player.
            st.session_state.audio_widget_version += 1

            st.rerun()

        except Exception as e:

            st.warning(
                "تعذر تحويل الصوت. يمكنك كتابة سؤالك يدويًا أو المحاولة مرة أخرى."
            )

            st.caption(f"تفاصيل الخطأ: {e}")


# ==========================================
# 13. TEXT QUESTION
# ==========================================

with text_col:

    question = st.text_area(
        "سؤالك",
        key="question",
        placeholder="اكتب سؤالك هنا أو استخدم الميكروفون...",
        height=100,
        label_visibility="collapsed"
    )


# ==========================================
# 14. SEND QUESTION
# ==========================================

if st.button(
    "إرسال",
    type="primary",
    use_container_width=True
):

    q = " ".join(question.split())[:500]

    st.session_state.pop("answer", None)

    if q:

        found = get_bm25(
            index["version"],
            index["sections"]
        ).search(q)


        try:

            with st.spinner("جاري البحث في الدليل..."):

                st.session_state.answer = (
                    cached_answer(
                        q,
                        index["version"],
                        found,
                        cfg
                    )
                    if found
                    else llm.NOT_FOUND
                )

        except llm.AllBusy as e:

            st.error(
                "الخدمة المجانية مشغولة أو وصلت للحد. حاول بعد دقيقة."
            )

            st.caption(
                f"تفاصيل للدعم: {e}"
            )

            if found:

                st.subheader("أقرب أجزاء من الدليل")

                for s in found[:3]:

                    with st.expander(
                        f'{s["title"]} (ص {s["pages"][0]})'
                    ):

                        st.text(s["text"])


# ==========================================
# 15. DISPLAY ANSWER
# ==========================================

if reply := st.session_state.get("answer"):

    st.markdown("---")

    st.subheader("الإجابة")

    st.markdown(reply)

    st.caption(
        "للنسخ: اضغط أيقونة النسخ أعلى المربع."
    )

    st.code(
        reply.replace("**", ""),
        language=None,
        wrap_lines=True
    )
