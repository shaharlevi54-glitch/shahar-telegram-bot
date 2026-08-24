import os
import json
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"
LIST_FILE = "shopping_list.json"


def load_list():
    if os.path.exists(LIST_FILE):
        with open(LIST_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_list(items):
    with open(LIST_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


def extract_items(text):
    """זיהוי בסיסי: מחפשת מילת מפתח כמו 'תוסיפי לי' ומפצלת את מה שאחריה לפריטים."""
    triggers = ["תוסיפי לי", "תוסיפי", "תוסיף לי", "תוסיף"]
    for t in triggers:
        if t in text:
            after = text.split(t, 1)[1]
            after = after.replace("לרשימת קניות", "").replace("לרשימה", "")
            parts = [p.strip() for p in after.replace(" ו", ",").split(",")]
            return [p for p in parts if p]
    return []


def send_telegram_message(chat_id, text):
    if not BOT_TOKEN:
        print("Missing TELEGRAM_BOT_TOKEN env var — cannot reply.")
        return
    try:
        requests.post(
            f"{TELEGRAM_API}/sendMessage",
            json={"chat_id": chat_id, "text": text},
            timeout=10,
        )
    except Exception as e:
        print("Failed to send Telegram message:", e)


@app.route("/", methods=["GET"])
def health():
    return "OK - Shahar's webhook bot is alive", 200


@app.route("/telegram-webhook", methods=["POST"])
def telegram_webhook():
    update = request.get_json(force=True, silent=True) or {}
    message = update.get("message", {})
    text = message.get("text", "")
    chat_id = message.get("chat", {}).get("id")

    if not text or chat_id is None:
        return jsonify({"ok": True})

    items = extract_items(text)
    if items:
        current = load_list()
        current.extend(items)
        save_list(current)
        reply = f"✅ התקבל בהצלחה! הוספתי לרשימת הקניות: {', '.join(items)}."
    else:
        reply = "קיבלתי, אבל לא זיהיתי פריטים ברורים להוספה. נסי לכתוב למשל: 'תוסיפי לי חלב ולחם'."

    send_telegram_message(chat_id, reply)
    return jsonify({"ok": True})


@app.route("/list", methods=["GET"])
def get_list():
    return jsonify(load_list())


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8765))
    app.run(host="0.0.0.0", port=port)
