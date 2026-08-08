import hashlib
import io

import streamlit as st
import speech_recognition as sr
from gtts import gTTS


def _answer(chat_service, customer, question):
    """Send the current question to the central chat service."""
    return chat_service.answer(
        customer["mobile"],
        customer["lan"],
        question,
    )


def _render_message(message):
    """Render one message in the conversation."""

    role = message["role"]

    with st.chat_message(
        "user" if role == "user" else "assistant",
        avatar="👤" if role == "user" else "🏦",
    ):
        st.markdown(message["content"])

        # User message metadata
        if role == "user":
            if message.get("voice"):
                st.caption("🎤 Voice transcription")
            return

        # --------------------------------------------------
        # DATA SOURCE
        # --------------------------------------------------

        intent = message.get("intent")

        if intent == "loan":
            st.caption(
                "🔐 Source: Structured customer data"
            )

        elif intent == "fund":
            st.caption(
                "📚 Source: Provided mutual-fund factsheet"
            )

        elif intent == "general":
            st.caption(
                "💬 General conversation"
            )

        # --------------------------------------------------
        # OBSERVABILITY
        # --------------------------------------------------

        meta = []

        latency = message.get("latency_ms")

        if latency is not None:
            meta.append(
                f"⚡ {latency} ms"
            )

        model = message.get("model")

        if model:
            meta.append(
                f"🧠 {model}"
            )

        input_tokens = message.get(
            "input_tokens",
            0,
        )

        output_tokens = message.get(
            "output_tokens",
            0,
        )

        meta.append(
            f"Tokens: {input_tokens} → {output_tokens}"
        )

        if meta:
            st.caption(
                " · ".join(meta)
            )

        # --------------------------------------------------
        # RAG RETRIEVAL EVIDENCE
        # --------------------------------------------------

        sources = message.get(
            "sources",
            [],
        )

        if sources:

            with st.expander(
                "📚 Retrieved evidence"
            ):

                for source in sources:

                    page = source.get(
                        "page",
                        "?",
                    )

                    score = source.get(
                        "score",
                        0,
                    )

                    st.write(
                        f"Page **{page}** · "
                        f"retrieval score `{score}`"
                    )


def _create_tts(text):
    """Generate speech audio for an assistant response."""

    if not text:
        return None

    try:

        buffer = io.BytesIO()

        tts = gTTS(
            text=text,
            lang="en",
        )

        tts.write_to_fp(buffer)

        buffer.seek(0)

        return buffer.getvalue()

    except Exception:

        return None


def _process_question(
    chat_service,
    customer,
    question,
):
    """Run a question through the central router."""

    with st.spinner("Thinking..."):

        return _answer(
            chat_service,
            customer,
            question,
        )


def _store_user_message(
    text,
    voice=False,
):
    """Add a user message to session chat history."""

    st.session_state.messages.append(
        {
            "role": "user",
            "content": text,
            "voice": voice,
        }
    )


def _store_result(result):
    """Add an assistant result to session chat history."""

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": result.get(
                "answer",
                "I'm sorry, I couldn't generate a response.",
            ),
            "intent": result.get(
                "intent"
            ),
            "sources": result.get(
                "sources",
                [],
            ),
            "model": result.get(
                "model"
            ),
            "latency_ms": result.get(
                "latency_ms"
            ),
            "input_tokens": result.get(
                "input_tokens",
                0,
            ),
            "output_tokens": result.get(
                "output_tokens",
                0,
            ),
        }
    )


def _render_chat_history():
    """Render the scrollable conversation history."""

    chat_window = st.container(
        height=520,
        border=True,
    )

    with chat_window:

        if not st.session_state.messages:

            with st.chat_message(
                "assistant",
                avatar="🏦",
            ):

                st.markdown(
                    "Hi! 👋 I'm your Bajaj Finserv AI Assistant."
                )

                st.markdown(
                    "I can help with your loan account, "
                    "the supplied mutual-fund factsheet, "
                    "and general questions."
                )

                st.caption(
                    "Try asking: "
                    "“What's my EMI?” · "
                    "“What is my outstanding balance?” · "
                    "“What is the Small Cap Fund risk?”"
                )

        for message in st.session_state.messages:

            _render_message(message)


def _handle_voice(
    chat_service,
    customer,
):
    """
    Process a new voice recording once.

    Audio hash prevents the same recording from being
    processed repeatedly during Streamlit reruns.
    """

    audio = st.audio_input(
        "Record a question",
        label_visibility="collapsed",
    )

    if audio is None:
        return

    # ------------------------------------------------------
    # Prevent duplicate processing on Streamlit reruns.
    # ------------------------------------------------------

    audio_bytes = audio.getvalue()

    audio_hash = hashlib.sha256(
        audio_bytes
    ).hexdigest()

    if (
        st.session_state.get("processed_audio_hash")
        == audio_hash
    ):
        return

    st.session_state.processed_audio_hash = audio_hash

    try:

        recognizer = sr.Recognizer()

        audio_file = io.BytesIO(
            audio_bytes
        )

        with sr.AudioFile(audio_file) as source:

            audio_data = recognizer.record(
                source
            )

        transcript = recognizer.recognize_google(
            audio_data
        ).strip()

        if not transcript:

            st.warning(
                "I couldn't detect any speech. "
                "Please try again."
            )

            return

        # --------------------------------------------------
        # Show transcript
        # --------------------------------------------------

        st.info(
            f"🎤 **You said:** {transcript}"
        )

        # --------------------------------------------------
        # Store user message
        # --------------------------------------------------

        _store_user_message(
            transcript,
            voice=True,
        )

        # --------------------------------------------------
        # Current question ONLY.
        #
        # We deliberately do not concatenate old messages.
        # Loan and fund questions must remain deterministic.
        # --------------------------------------------------

        result = _process_question(
            chat_service,
            customer,
            transcript,
        )

        # --------------------------------------------------
        # Store assistant response
        # --------------------------------------------------

        _store_result(
            result
        )

        # --------------------------------------------------
        # Generate TTS
        # --------------------------------------------------

        st.session_state.last_tts = _create_tts(
            result.get(
                "answer",
                "",
            )
        )

        st.rerun()

    except sr.UnknownValueError:

        st.error(
            "I couldn't understand the recording. "
            "Please speak clearly and try again."
        )

    except sr.RequestError:

        st.error(
            "Speech recognition is temporarily unavailable."
        )

    except Exception as exc:

        st.error(
            f"Voice processing failed: {exc}"
        )


def render_chat(
    chat_service,
    customer,
):
    """
    Main chat interface.

    Layout:

        ┌─────────────────────────────┐
        │      Conversation history   │
        │                             │
        │ 👤 User                     │
        │ 🏦 Assistant                │
        │                             │
        └─────────────────────────────┘

              🎤 Voice input
              🔊 Voice response

        💬 Native chat input
    """

    st.subheader(
        "💬 Financial Assistant"
    )

    st.caption(
        "Ask naturally. Switch between loan, "
        "mutual-fund and general questions."
    )

    # ======================================================
    # 1. CHAT HISTORY
    # ======================================================

    _render_chat_history()

    # ======================================================
    # 2. VOICE INPUT
    # ======================================================

    st.markdown(
        "##### 🎤 Voice input"
    )

    st.caption(
        "Record your question and it will be "
        "transcribed into the conversation."
    )

    _handle_voice(
        chat_service,
        customer,
    )

    # ======================================================
    # 3. LATEST VOICE RESPONSE
    # ======================================================

    if st.session_state.get(
        "last_tts"
    ):

        st.caption(
            "🔊 Assistant voice response"
        )

        st.audio(
            st.session_state.last_tts,
            format="audio/mp3",
        )

    # ======================================================
    # 4. NATIVE CHAT INPUT
    # ======================================================
    #
    # IMPORTANT:
    # This is intentionally the final interactive
    # component in this function.
    #
    # Streamlit pins st.chat_input() to the bottom,
    # giving us the normal ChatGPT-style composer.
    # ======================================================

    prompt = st.chat_input(
        "Message your Bajaj Finserv assistant..."
    )

    if prompt is None:
        return

    prompt = prompt.strip()

    if not prompt:
        return

    # ------------------------------------------------------
    # Store current user message
    # ------------------------------------------------------

    _store_user_message(
        prompt,
        voice=False,
    )

    # ------------------------------------------------------
    # Process ONLY the current question.
    #
    # No previous-question concatenation.
    # ------------------------------------------------------

    result = _process_question(
        chat_service,
        customer,
        prompt,
    )

    # ------------------------------------------------------
    # Store assistant response
    # ------------------------------------------------------

    _store_result(
        result
    )

    # ------------------------------------------------------
    # Typed question means previous voice playback
    # should no longer be shown.
    # ------------------------------------------------------

    st.session_state.last_tts = None

    st.rerun()