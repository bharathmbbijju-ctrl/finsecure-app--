"""AI assistant tab for FinSecure (Streamlit)."""
import os

import streamlit as st
from google import genai
from google.genai import types

RULES = (
    "You are the FinSecure assistant. Answer questions about personal finance "
    "and online fraud safety in short, simple language. Amounts are in Indian "
    "rupees. Never ask for passwords, OTPs, PINs or card numbers."
)


def render_chatbot(user_id):
    st.subheader("AI assistant")
    st.caption("Don't type passwords, OTPs or card numbers here.")

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        st.info("Set GEMINI_API_KEY in the terminal, then restart the app.")
        return

    # Each user gets a separate chat history.
    history = st.session_state.setdefault(f"chat_{user_id}", [])
    box = st.container(height=400)
    for msg in history:
        box.chat_message(msg["role"]).write(msg["text"])

    question = st.chat_input("Ask about money or online safety", key="ai_input")
    if not question:
        return

    box.chat_message("user").write(question)
    turns = history[-10:] + [{"role": "user", "text": question}]
    contents = [
        types.Content(
            role="model" if t["role"] == "assistant" else "user",
            parts=[types.Part(text=t["text"])],
        )
        for t in turns
    ]
    try:
        with st.spinner("Thinking..."):
            client = genai.Client(api_key=api_key)
            response = client.models.generate_content(
                model="gemini-3.5-flash",
                contents=contents,
                config=types.GenerateContentConfig(system_instruction=RULES),
            )
    except Exception as err:
        print("Gemini error:", err)
        st.error("The AI request failed. Check the terminal for details.")
        return

    answer = response.text or "I couldn't answer that. Try rephrasing."
    box.chat_message("assistant").write(answer)
    history.append({"role": "user", "text": question})
    history.append({"role": "assistant", "text": answer})
