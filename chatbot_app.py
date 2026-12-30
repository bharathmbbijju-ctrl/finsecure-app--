"""Fin Secure chatbot.
Install:  pip install -U google-genai flask
Run:      python chatbot_app.py   (after setting GEMINI_API_KEY)
"""
import os

from flask import Flask, jsonify, render_template_string, request
from google import genai
from google.genai import types

app = Flask(__name__)

API_KEY = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=API_KEY) if API_KEY else None

RULES = (
    "You are the Fin Secure assistant. Answer questions about personal finance "
    "and online fraud safety in short, simple language. Never ask for passwords, "
    "OTPs, PINs or card numbers. Say when the user should contact their bank."
)

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fin Secure assistant</title>
<style>
  :root { color-scheme: light dark; --bg:#eef4f2; --card:#fff; --text:#10261f; --accent:#0f6b53; }
  @media (prefers-color-scheme: dark) { :root { --bg:#0d1a16; --card:#162822; --text:#e7f2ee; } }
  body { margin:0; background:var(--bg); color:var(--text); font-family:system-ui,sans-serif; }
  main { max-width:600px; margin:auto; height:100dvh; display:flex; flex-direction:column; padding:16px; box-sizing:border-box; }
  h1 { font-size:1.3rem; margin:0 0 12px; }
  #log { flex:1; overflow-y:auto; display:flex; flex-direction:column; gap:10px; }
  .msg { padding:10px 14px; border-radius:12px; background:var(--card); white-space:pre-wrap; max-width:85%; }
  .me { align-self:flex-end; background:var(--accent); color:#fff; }
  form { display:flex; gap:8px; margin-top:12px; }
  input { flex:1; padding:12px; border-radius:8px; border:1px solid var(--accent); background:var(--card); color:var(--text); }
  button { padding:12px 20px; border:0; border-radius:8px; background:var(--accent); color:#fff; cursor:pointer; }
  button:disabled { opacity:.5; }
</style>
</head>
<body>
<main>
  <h1>Fin Secure assistant</h1>
  <div id="log" aria-live="polite"><div class="msg">Ask me about money or online safety. Don't share OTPs or card numbers.</div></div>
  <form id="form">
    <input id="text" placeholder="Type your question" maxlength="1000" autocomplete="off" required>
    <button id="btn">Send</button>
  </form>
</main>
<script>
const log = document.getElementById("log");
const text = document.getElementById("text");
const btn = document.getElementById("btn");
const history = [];

function add(message, mine) {
  const div = document.createElement("div");
  div.className = mine ? "msg me" : "msg";
  div.textContent = message;
  log.appendChild(div);
  log.scrollTop = log.scrollHeight;
  return div;
}

document.getElementById("form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const question = text.value.trim();
  if (!question) return;
  add(question, true);
  text.value = "";
  btn.disabled = true;
  const bubble = add("Thinking...");
  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({message: question, history: history})
    });
    const data = await res.json();
    bubble.textContent = data.reply || data.error;
    if (data.reply) {
      history.push({role: "user", text: question}, {role: "model", text: data.reply});
    }
  } catch (err) {
    bubble.textContent = "Couldn't reach the server. Check that it is still running.";
  }
  btn.disabled = false;
  text.focus();
});
</script>
</body>
</html>"""


@app.route("/")
def home():
    return render_template_string(PAGE)


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()[:1000]
    if not message:
        return jsonify(error="Please type a question."), 400
    if client is None:
        return jsonify(error="GEMINI_API_KEY is not set. Set it and restart."), 500

    # Send the last few turns so the bot remembers the conversation.
    turns = data.get("history", [])[-10:] + [{"role": "user", "text": message}]
    contents = [
        types.Content(role=t["role"], parts=[types.Part(text=t["text"])])
        for t in turns
    ]
    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=contents,
            config=types.GenerateContentConfig(system_instruction=RULES),
        )
    except Exception as err:
        print("Gemini error:", err)
        return jsonify(error="The AI request failed. See the terminal for details."), 502
    return jsonify(reply=response.text or "I couldn't answer that. Try rephrasing.")


if __name__ == "__main__":
    app.run(debug=True)
