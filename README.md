# 🎙️ Voice-Activated Personal Assistant (Python)

A voice assistant that can **set reminders**, **check the weather**, and **read the news**.

## Setup
```bash
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # then edit your keys
python assistant.py
```

If you don't have a mic, set `TYPED_MODE=true` in `.env` to type commands instead.
