
import os
import json
import streamlit as st
from google import genai
from dotenv import load_dotenv
from pypdf import PdfReader

# ==========================================
# 1. SETUP
# ==========================================
load_dotenv(override=True)

st.set_page_config(
    page_title="StudyMate AI",
    page_icon="📚",
    layout="wide"
)

api_key = os.getenv("GEMINI_API_KEY", "").strip()

if not api_key:
    st.error("Gemini API key not found. Check your .env file.")
    st.stop()

client = genai.Client(api_key=api_key)

# Use the model recommended by your Gemini API error
MODEL = "gemini-3.5-flash-lite"


# ==========================================
# 2. SESSION STATE
# ==========================================
defaults = {
    "study_text": "",
    "filename": "",
    "messages": [],
    "quiz": [],
    "score": None,
    "quiz_submitted": False,
    "quiz_answers": {},
    "quizzes_completed": 0
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================
# 3. COLOR PALETTE AND UI
# ==========================================
st.markdown("""
<style>
.stApp {
    background: #F7F5EF;
    color: #343A40;
}

[data-testid="stSidebar"] {
    background: #FFFFFF;
    border-right: 1px solid #E4E7E1;
}

[data-testid="stHeader"] {
    background: #F7F5EF;
}

.main-title {
    color: #2F4F46;
    font-size: 38px;
    font-weight: 800;
    letter-spacing: -1px;
    margin-bottom: 0;
}

.subtitle {
    color: #718078;
    font-size: 16px;
    margin-top: 5px;
    margin-bottom: 22px;
}

.hero {
    background: #E6EEE8;
    border: 1px solid #D4E1D7;
    border-radius: 20px;
    padding: 25px;
    margin: 10px 0 24px 0;
}

.hero h2 {
    color: #2F4F46;
    font-size: 26px;
    margin: 0 0 8px 0;
}

.hero p {
    color: #52665C;
    font-size: 15px;
    line-height: 1.6;
    margin: 0;
}

.stat-card {
    background: #FFFFFF;
    border: 1px solid #E4E7E1;
    border-radius: 16px;
    padding: 18px;
    min-height: 110px;
}

.stat-label {
    color: #718078;
    font-size: 14px;
    margin-bottom: 8px;
}

.stat-value {
    color: #2F4F46;
    font-size: 25px;
    font-weight: 750;
}

.section-title {
    color: #2F4F46;
    font-size: 23px;
    font-weight: 700;
    margin: 22px 0 12px 0;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    border-bottom: 1px solid #DDE4DD;
}

.stTabs [data-baseweb="tab"] {
    background: #FFFFFF;
    color: #52665C;
    border: 1px solid #E4E7E1;
    border-radius: 10px 10px 0 0;
    padding: 11px 17px;
}

.stTabs [aria-selected="true"] {
    background: #52796F !important;
    color: #FFFFFF !important;
}

.stButton > button {
    background: #52796F;
    color: #FFFFFF;
    border: 1px solid #52796F;
    border-radius: 10px;
    font-weight: 600;
    padding: 10px 18px;
}

.stButton > button:hover {
    background: #2F4F46;
    color: #FFFFFF;
    border: 1px solid #2F4F46;
}

[data-testid="stChatMessage"] {
    background: #FFFFFF;
    border: 1px solid #E4E7E1;
    border-radius: 14px;
    padding: 12px;
    margin-bottom: 12px;
}

[data-testid="stFileUploader"] {
    background: #FFFFFF;
    border: 1px dashed #A8B9AD;
    border-radius: 14px;
    padding: 12px;
}

.stProgress > div > div {
    background: #52796F;
}

h1, h2, h3 {
    color: #2F4F46 !important;
}

p, label {
    color: #343A40;
}

.stRadio label {
    color: #343A40 !important;
}

.footer {
    color: #8A958D;
    text-align: center;
    font-size: 13px;
    padding: 28px 0 10px 0;
}
</style>
""", unsafe_allow_html=True)


# ==========================================
# 4. SIDEBAR: STUDY MATERIAL
# ==========================================
with st.sidebar:
    st.markdown("## 📚 StudyMate AI")
    st.caption("Your personal learning space")

    st.divider()

    st.markdown("### Your study notes")

    uploaded_file = st.file_uploader(
        "Upload a PDF",
        type=["pdf"],
        help="Upload your lecture notes or study material."
    )

    if uploaded_file:
        if st.session_state.filename != uploaded_file.name:
            try:
                reader = PdfReader(uploaded_file)

                extracted_text = "\n".join(
                    page.extract_text() or ""
                    for page in reader.pages
                )

                if extracted_text.strip():
                    st.session_state.study_text = extracted_text
                    st.session_state.filename = uploaded_file.name
                    st.session_state.messages = []
                    st.session_state.quiz = []
                    st.session_state.score = None
                    st.session_state.quiz_submitted = False
                    st.session_state.quiz_answers = {}

                    for key in list(st.session_state.keys()):
                        if key.startswith("quiz_answer_"):
                            del st.session_state[key]

                    st.success("Notes uploaded successfully!")

                else:
                    st.warning(
                        "No readable text found in this PDF. "
                        "It may contain scanned images."
                    )

            except Exception as e:
                st.error(f"Could not read PDF: {e}")

    if st.session_state.study_text:
        st.markdown("### Current material")
        st.success("Ready to study")

        st.caption(f"📄 {st.session_state.filename}")

        if st.button("Remove notes"):
            st.session_state.study_text = ""
            st.session_state.filename = ""
            st.session_state.messages = []
            st.session_state.quiz = []
            st.session_state.score = None
            st.session_state.quiz_submitted = False
            st.session_state.quiz_answers = {}
            st.rerun()

    st.divider()

    st.markdown("### Study tools")
    st.markdown("💬 Ask questions")
    st.markdown("📝 Practise with quizzes")
    st.markdown("📊 Check your progress")

    st.divider()
    st.caption("Learn at your own pace 🌱")


# ==========================================
# 5. HEADER
# ==========================================
st.markdown(
    '<div class="main-title">Good to see you! 👋</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Ready to learn something new today?'
    '</div>',
    unsafe_allow_html=True
)

st.markdown("""
<div class="hero">
    <h2>Make your study time count 🌱</h2>
    <p>
        Bring your notes, ask questions, practise what you learn,
        and build confidence one topic at a time.
    </p>
</div>
""", unsafe_allow_html=True)


# ==========================================
# 6. DASHBOARD CARDS
# ==========================================
material_status = (
    "Ready" if st.session_state.study_text else "Not uploaded"
)

question_count = len(st.session_state.quiz)

if st.session_state.score is not None and question_count > 0:
    accuracy = round(
        st.session_state.score / question_count * 100
    )
else:
    accuracy = 0

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-label">📖 Study Material</div>
        <div class="stat-value">{material_status}</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-label">📝 Quiz Questions</div>
        <div class="stat-value">{question_count}</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-label">🎯 Latest Accuracy</div>
        <div class="stat-value">{accuracy}%</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown(
    '<div class="section-title">What would you like to do?</div>',
    unsafe_allow_html=True
)


# ==========================================
# 7. TABS
# ==========================================
tab1, tab2, tab3 = st.tabs([
    "💬 Ask your notes",
    "📝 Practice quiz",
    "📊 My progress"
])


# ==========================================
# TAB 1: ASK AI
# ==========================================
with tab1:
    st.subheader("Ask your study buddy")
    st.caption(
        "Ask questions about the material you uploaded."
    )

    if not st.session_state.study_text:
        st.info(
            "Upload your study notes using the sidebar "
            "to start asking questions."
        )

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input(
        "What would you like to understand?"
    )

    if question:
        if not st.session_state.study_text:
            st.warning("Please upload your notes first.")

        else:
            st.session_state.messages.append({
                "role": "user",
                "content": question
            })

            with st.chat_message("user"):
                st.write(question)

            with st.chat_message("assistant"):
                with st.spinner("Thinking about your notes..."):
                    try:
                        prompt = (
                            "You are a friendly and helpful student tutor. "
                            "Answer the student's question using the study "
                            "notes below. Explain in simple, clear language "
                            "and use examples when helpful. If the notes "
                            "do not contain the answer, say so clearly.\n\n"
                            "STUDY NOTES:\n"
                            + st.session_state.study_text[:30000]
                            + "\n\nSTUDENT QUESTION:\n"
                            + question
                        )

                        response = client.models.generate_content(
                            model=MODEL,
                            contents=prompt
                        )

                        answer = response.text or (
                            "I couldn't generate an answer. "
                            "Please try asking another way."
                        )

                        st.markdown(answer)

                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": answer
                        })

                    except Exception as e:
                        st.error(f"AI error: {e}")


# ==========================================
# TAB 2: PRACTICE QUIZ
# ==========================================
with tab2:
    st.subheader("Practice what you learned")
    st.caption(
        "Create a quiz from your notes and check your understanding."
    )

    col1, col2 = st.columns(2)

    with col1:
        count = st.slider(
            "Number of questions",
            min_value=3,
            max_value=10,
            value=5
        )

    with col2:
        difficulty = st.selectbox(
            "Choose difficulty",
            ["Easy", "Medium", "Hard"]
        )

    if st.button("Create my quiz 🌱"):
        if not st.session_state.study_text:
            st.warning("Upload your notes first.")

        else:
            with st.spinner("Preparing your questions..."):
                try:
                    prompt = f"""
Create {count} {difficulty} multiple-choice
questions using only the study notes below.

Return valid JSON in this exact structure:
{{
  "questions": [
    {{
      "question": "Question text",
      "options": {{
        "A": "Option A",
        "B": "Option B",
        "C": "Option C",
        "D": "Option D"
      }},
      "answer": "A",
      "explanation": "Explanation"
    }}
  ]
}}

The answer must be A, B, C, or D.
Make sure each question has exactly four options.

STUDY NOTES:
{st.session_state.study_text[:25000]}
"""

                    response = client.models.generate_content(
                        model=MODEL,
                        contents=prompt,
                        config={
                            "response_mime_type": "application/json"
                        }
                    )

                    data = json.loads(response.text)
                    questions = data.get("questions", [])

                    if not questions:
                        st.error("No questions were generated.")

                    else:
                        st.session_state.quiz = questions
                        st.session_state.score = None
                        st.session_state.quiz_submitted = False
                        st.session_state.quiz_answers = {}

                        for key in list(st.session_state.keys()):
                            if key.startswith("quiz_answer_"):
                                del st.session_state[key]

                        st.success("Your practice quiz is ready!")

                except Exception as e:
                    st.error(f"Quiz error: {e}")

    if st.session_state.quiz:
        st.divider()
        st.markdown("### Your questions")

        for i, q in enumerate(st.session_state.quiz):
            st.markdown(f"**Question {i + 1}**")
            st.write(q["question"])

            options = list(q["options"].keys())

            selected = st.radio(
                "Choose your answer",
                options,
                format_func=lambda x, opts=q["options"]: (
                    f"{x}. {opts[x]}"
                ),
                key=f"quiz_answer_{i}",
                disabled=st.session_state.quiz_submitted
            )

            st.session_state.quiz_answers[i] = selected

            st.divider()

        if not st.session_state.quiz_submitted:
            if st.button("Check my answers"):
                score = sum(
                    st.session_state.quiz_answers.get(i) == q["answer"]
                    for i, q in enumerate(st.session_state.quiz)
                )

                st.session_state.score = score
                st.session_state.quiz_submitted = True
                st.rerun()

        if st.session_state.quiz_submitted:
            total = len(st.session_state.quiz)
            score = st.session_state.score

            st.markdown("### Your result")

            st.metric(
                "Your score",
                f"{score}/{total}"
            )

            for i, q in enumerate(st.session_state.quiz):
                user_answer = st.session_state.quiz_answers.get(i)
                correct_answer = q["answer"]

                if user_answer == correct_answer:
                    st.success(f"Question {i + 1}: Correct!")
                else:
                    st.error(
                        f"Question {i + 1}: Correct answer is "
                        f"{correct_answer}. "
                        f"{q['options'][correct_answer]}"
                    )

                st.info(q["explanation"])

            if st.button("Try another quiz"):
                st.session_state.quiz = []
                st.session_state.score = None
                st.session_state.quiz_submitted = False
                st.session_state.quiz_answers = {}

                for key in list(st.session_state.keys()):
                    if key.startswith("quiz_answer_"):
                        del st.session_state[key]

                st.rerun()


# ==========================================
# TAB 3: PERFORMANCE
# ==========================================
with tab3:
    st.subheader("Your learning progress")
    st.caption("Every practice session helps you improve.")

    if st.session_state.score is not None:
        total = len(st.session_state.quiz)
        score = st.session_state.score

        if total:
            percentage = round(score / total * 100)
        else:
            percentage = 0

        col1, col2 = st.columns(2)

        with col1:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-label">Latest Quiz Score</div>
                <div class="stat-value">{score}/{total}</div>
            </div>
            """, unsafe_allow_html=True)

        with col2:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-label">Your Accuracy</div>
                <div class="stat-value">{percentage}%</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("### Quiz accuracy")
        st.progress(percentage / 100)

        if percentage >= 80:
            st.success(
                "You're doing well! Keep practising to maintain your progress."
            )
        elif percentage >= 50:
            st.info(
                "You're making progress. Review the explanations "
                "and practise again."
            )
        else:
            st.warning(
                "Keep going. Revisit your notes and try another quiz."
            )

    else:
        st.info(
            "Complete a practice quiz to see your score and accuracy here."
        )


# ==========================================
# 8. FOOTER
# ==========================================
st.markdown("""
<div class="footer">
    StudyMate AI · A little learning every day goes a long way 🌱
</div>
""", unsafe_allow_html=True)
