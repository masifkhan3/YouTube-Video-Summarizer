import streamlit as st
import os
from urllib.parse import urlparse, parse_qs
from groq import Groq
from youtube_transcript_api import YouTubeTranscriptApi


# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="YouTube AI Summarizer",
    page_icon="🎬",
    layout="wide"
)

st.title("🎬 YouTube Video Summarizer")

st.markdown(
    "### Summarize YouTube videos instantly using Groq AI"
)


# ==========================================
# 2. GROQ API CONFIGURATION
# ==========================================

try:
    api_key = st.secrets.get("GROQ_API_KEY", None)
except Exception:
    api_key = None

# Optional environment variable fallback
if not api_key:
    api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    st.error(
        "Groq API key is missing. "
        "Please configure GROQ_API_KEY in Streamlit Secrets."
    )
    st.stop()

client = Groq(api_key=api_key)

MODEL = "openai/gpt-oss-20b"


# ==========================================
# 3. SESSION STATE
# ==========================================

if "transcript" not in st.session_state:
    st.session_state.transcript = ""

if "summary" not in st.session_state:
    st.session_state.summary = ""

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


# ==========================================
# 4. EXTRACT YOUTUBE VIDEO ID
# ==========================================

def get_video_id(url):

    parsed = urlparse(url)

    if parsed.hostname in ["youtu.be", "www.youtu.be"]:
        return parsed.path.strip("/")

    if parsed.hostname in [
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com"
    ]:

        if parsed.path == "/watch":
            return parse_qs(parsed.query).get("v", [None])[0]

        if parsed.path.startswith(("/embed/", "/shorts/")):
            return parsed.path.split("/")[2]

    raise ValueError("Invalid YouTube URL")


# ==========================================
# 5. EXTRACT TRANSCRIPT
# ==========================================

def get_transcript(video_id):

    youtube = YouTubeTranscriptApi()

    transcript = youtube.fetch(
        video_id,
        languages=["en", "ur"]
    )

    return " ".join(
        item.text for item in transcript
    )


# ==========================================
# 6. GENERATE VIDEO SUMMARY
# ==========================================

def generate_summary(transcript):

    prompt = f"""
    You are an expert YouTube video summarizer.

    Analyze the following transcript.

    Create a professional summary with these sections:

    1. OVERVIEW
    Explain the main topic and purpose of the video.

    2. KEY POINTS
    Highlight the most important points.
    Use clear bullet points.

    3. CONCLUSION
    Explain the final message and key takeaway.

    Use simple and understandable language.

    Do not invent information.
    Only use information from the transcript.

    TRANSCRIPT:
    {transcript}
    """

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    return response.choices[0].message.content


# ==========================================
# 7. FOLLOW-UP QUESTIONS
# ==========================================

def ask_question(transcript, question, history):

    messages = [
        {
            "role": "system",
            "content": f"""
            You are an intelligent YouTube video assistant.

            Answer questions based on the transcript.

            If information is unavailable,
            clearly mention that it is not covered.

            Do not invent facts.

            VIDEO TRANSCRIPT:
            {transcript[:80000]}
            """
        }
    ]

    messages.extend(history)

    messages.append({
        "role": "user",
        "content": question
    })

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages
    )

    return response.choices[0].message.content


# ==========================================
# 8. INPUT SECTION
# ==========================================

st.divider()

st.subheader("📺 Select Your Input Method")

input_method = st.radio(
    "Choose input:",
    ["YouTube URL", "Paste Transcript"],
    horizontal=True
)


# ==========================================
# 9. YOUTUBE URL INPUT
# ==========================================

if input_method == "YouTube URL":

    youtube_url = st.text_input(
        "Paste YouTube Video Link",
        placeholder="https://www.youtube.com/watch?v=..."
    )

    if st.button("Get Transcript", type="primary"):

        if youtube_url:

            try:

                video_id = get_video_id(youtube_url)

                with st.spinner(
                    "Extracting YouTube transcript..."
                ):

                    transcript = get_transcript(video_id)

                    if not transcript.strip():
                        raise ValueError("Transcript is empty.")

                    st.session_state.transcript = transcript
                    st.session_state.summary = ""
                    st.session_state.chat_history = []

                st.success(
                    "Transcript extracted successfully!"
                )

            except Exception:
                st.error(
                    "Unable to extract transcript. "
                    "The video may not have captions or "
                    "YouTube may be blocking the request. "
                    "Please try another video or paste "
                    "the transcript manually."
                )

        else:

            st.warning("Please enter a YouTube URL.")


# ==========================================
# 10. PASTE TRANSCRIPT INPUT
# ==========================================

else:

    pasted_transcript = st.text_area(
        "Paste your video transcript",
        height=250,
        placeholder="Paste transcript here..."
    )

    if st.button("Load Transcript", type="primary"):

        if pasted_transcript.strip():

            st.session_state.transcript = (
                pasted_transcript.strip()
            )

            st.session_state.summary = ""
            st.session_state.chat_history = []

            st.success("Transcript loaded successfully!")

        else:

            st.warning("Please paste a transcript.")


# ==========================================
# 11. DISPLAY TRANSCRIPT
# ==========================================

if st.session_state.transcript:

    st.divider()

    with st.expander("📄 View Video Transcript"):

        st.write(st.session_state.transcript)


# ==========================================
# 12. GENERATE SUMMARY BUTTON
# ==========================================

if st.session_state.transcript:

    if st.button(
        "✨ Generate AI Summary",
        type="primary"
    ):

        try:

            with st.spinner(
                "Groq AI is analyzing your video..."
            ):

                summary = generate_summary(
                    st.session_state.transcript[:80000]
                )

                st.session_state.summary = summary
                st.session_state.chat_history = []

        except Exception as e:

            st.error(f"Summary Error: {e}")


# ==========================================
# 13. DISPLAY SUMMARY
# ==========================================

if st.session_state.summary:

    st.divider()

    st.header("📋 Video Summary")

    st.markdown(st.session_state.summary)

    st.download_button(
        label="⬇️ Download Summary",
        data=st.session_state.summary,
        file_name="youtube_summary.txt",
        mime="text/plain"
    )


# ==========================================
# 14. ASK QUESTIONS ABOUT VIDEO
# ==========================================

if st.session_state.summary:

    st.divider()

    st.header("💬 Ask Questions About This Video")

    st.caption(
        "You can ask follow-up questions about "
        "the video content."
    )

    # Display chat history

    for message in st.session_state.chat_history:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])


    # Chat input

    question = st.chat_input(
        "Ask anything about this video..."
    )

    if question:

        st.session_state.chat_history.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):

            st.markdown(question)

        with st.chat_message("assistant"):

            with st.spinner("Thinking..."):

                try:

                    answer = ask_question(
                        st.session_state.transcript,
                        question,
                        st.session_state.chat_history[:-1]
                    )

                    st.markdown(answer)

                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": answer
                    })

                except Exception as e:

                    st.error(f"Chat Error: {e}")

                    st.session_state.chat_history.pop()


# ==========================================
# 15. FOOTER
# ==========================================

st.divider()

st.markdown(
    """
    <div style="text-align:center;">
        <p>🚀 Powered by Groq AI & Streamlit</p>
        <p>YouTube Video Summarizer | Python Project</p>
    </div>
    """,
    unsafe_allow_html=True
)
