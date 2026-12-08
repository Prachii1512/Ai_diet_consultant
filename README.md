# Desi Diet AI

Free AI-powered Indian diet consultant. Personalised diet plans, a meal-photo nutrition scanner, and a diet-only chatbot.

## Features
- JWT authentication (HTTP-only cookies + CSRF protection)
- Three-layer input validation: HTML5/JS, Pydantic schemas, and medical safety rules
- AI diet plans (Gemini) returned as structured JSON and stored per user
- Meal scanner using Gemini Vision, with confidence checks and a calorie-vs-macro consistency check
- Chatbot restricted to nutrition topics

## Tech stack
Flask, Flask-SQLAlchemy (SQLite), Flask-JWT-Extended, Pydantic, Jinja2, Google Gemini API, Pillow, pytest

## Run locally
```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env         # add your own GEMINI_API_KEY
python run.py
pytest
```

## Disclaimer
General guidance only. Not a substitute for medical advice.