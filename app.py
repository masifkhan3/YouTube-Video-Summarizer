import streamlit as st
import re
from urllib.parse import urlparse, parse_qs
from groq import Groq
from youtube_transcript_api import YouTubeTranscriptApi


# -------------------------------
# PAGE CONFIGURATION
# -------------------------------

st.set_page_config(
    page_title="YouTube AI Summarizer",
    page_icon="🎬",
    layout="wide"
)

st.title("🎬 YouTube Video Summarizer")
st.caption("Powered by Groq AI | Fast AI Video Analysis")


# -------------------------------
# GROQ API CONFIGURATION
# -------------------------------

try:
    api_key = st.secrets["GROQ_API_KEY"]
    client = Groq(api_key=api_key)

except Exception:
    st.error("Groq API key is missing. Add it in Streamlit Secrets.")
    st.stop()


MODEL = "openai/gpt-oss-20b"


# -------------------------------
# EXTRACT YOUTUBE VIDEO ID
# -------------------------------

def get_video_id(url):

    parsed_url = urlparse(url)

    if parsed_url.hostname in ["youtu.be", "www.youtu.be"]:
        return parsed_url.path.strip("/")

    if parsed_url.hostname in [
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com"
    ]:

        if parsed_url.path == "/watch":
            return parse_qs(parsed_url.query).get("v", [None])[0]

        if parsed_url.path.startswith(("/embed/", "/shorts/")):
            return parsed_url.path.split("/")[2]

    raise ValueError("Please enter a valid YouTube URL.")


# -------------------------------
# GET YOUTUBE TRANSCRIPT
# -------------------------------

def get_transcript(video_id):

    youtube = YouTubeTranscriptApi()

    transcript = youtube.fetch(
        video_id,
        languages=["en", "ur"]
    )

    return " ".join(
        snippet.text for snippet in transcript
    )


# -------------------------------
# AI SUMMARY FUNCTION
# -------------------------------

def generate_summary(transcript):

    prompt = f"""
    You are an expert video summarizer.

    Analyze the following YouTube transcript.

    Provide a clear and professional summary using these sections:

    1. OVERVIEW
    Explain the main purpose and subject of the video.

    2. KEY POINTS
    List the most important ideas and lessons.

    3. CONCLUSION
    Explain the final message and key takeaway.

    Use simple, understandable language.
    Do not invent information not present in the transcript.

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


# -------------------------------
# FOLLOW-UP QUESTION FUNCTION
# -------------------------------

def ask_question(transcript, question, history):

    messages = [
        {
            "role": "system",
            "content": f"""
            You are a helpful YouTube video assistant.

            Answer questions using the video transcript below.
            If the answer is not available in the transcript,
            clearly say so. Do not invent facts.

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


# -------------------------------
# USER INPUT
# -------------------------------

st.subheader("📺 Enter Video Details")

input_method = st.radio(
    "Choose input method:",
    ["YouTube URL", "Paste Transcript"],
    horizontal=True
)

transcript = ""

if input_method == "YouTube URL":

    youtube_url = st.text_input(
        "Enter YouTube Video URL",
        placeholder="https://www.youtube.com/watch?v=..."
    )

    if st.button("Get Transcript", type="primary"):

        if youtube_url:

            try:
                video_id = get_video_id(youtube_url)

                with st.spinner("Fetching YouTube transcript..."):

                    transcript = get_transcript(video_id)

                    st.session_state.transcript = transcript
                    st.session_state.summary = None
                    st.session_state.chat_history = []

                st.success("Transcript extracted successfully!")

            except Exception as e:
                st.error(
                    "Could not retrieve transcript. "
                    "The video may not have captions, or YouTube "
                    "may be blocking automated requests. "
                    "Try pasting the transcript instead."
                )

        else:
            st.warning("Please enter a YouTube URL.")

else:

    pasted_transcript = st.text_area(
        "Paste your YouTube transcript here",
        height=250,
        placeholder="Paste video transcript..."
    )

    if st.button("Use Transcript", type="primary"):

        if pasted_transcript.strip():

            st.session_state.transcript = pasted_transcript.strip()
            st.session_state.summary = None
            st.session_state.chat_history = []

            st.success("Transcript loaded successfully!")

        else:
            st.warning("Please paste a transcript.")


# -------------------------------
# GENERATE SUMMARY
# -------------------------------

if "transcript" in st.session_state:

    transcript = st.session_state.transcript

    with st.expander("View Transcript"):
        st.write(transcript)

    st.divider()

    if st.button("✨ Generate AI Summary", type="primary"):

        if len(transcript) > 80000:
            st.warning(
                "Transcript is long. Only the first 80,000 "
                "characters will be summarized."
            )

        try:

            with st.spinner("AI is analyzing your video..."):

                summary = generate_summary(
                    transcript[:80000]
                )

                st.session_state.summary = summary
                st.session_state.chat_history = []

        except Exception as e:
            st.error(f"Summary generation failed: {e}")


# -------------------------------
# DISPLAY SUMMARY
# -------------------------------

if st.session_state.get("summary"):

    st.header("📋 Video Summary")

    st.markdown(st.session_state.summary)

    st.download_button(
        "⬇️ Download Summary",
        data=st.session_state.summary,
        file_name="youtube_summary.txt",
        mime="text/plain"
    )

    st.divider()

    # -------------------------------
    # FOLLOW-UP QUESTIONS
    # -------------------------------

    st.header("💬 Ask Questions About This Video")

    for message in st.session_state.chat_history:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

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
                    st.error(f"Unable to answer: {e}")


# -------------------------------
# FOOTER
# -------------------------------

st.divider()

st.caption(
    "Built with Python, Streamlit and Groq AI"
)
