from flask import Flask, render_template, request, jsonify, session
from chatbot import get_response
from datasets import load_dataset
import os

app = Flask(__name__)
app.secret_key = os.urandom(24)  # Use a fixed secret_key in production!

# Load dataset once during app startup (optional, if needed in chatbot.py)
ds = load_dataset("DeepNLP/customer-service-ai-agent")

@app.route("/")
def home():
    # Initialize session context if not present
    if 'context' not in session:
        session['context'] = {}
    if 'history' not in session:
        session['history'] = []
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    user_msg = request.json.get("message", "").strip()
    if not user_msg:
        return jsonify({"response": "Please say something."})

    # Retrieve or initialize user context
    context = session.get('context', {})

    # Get chatbot response
    bot_reply, new_context = get_response(user_msg, context)

    # Save updated context
    session['context'] = new_context

    # Save conversation history
    if 'history' not in session:
        session['history'] = []
    session['history'].append({"user": user_msg, "bot": bot_reply})

    return jsonify({"response": bot_reply})

if __name__ == "__main__":
    app.run(debug=True)
