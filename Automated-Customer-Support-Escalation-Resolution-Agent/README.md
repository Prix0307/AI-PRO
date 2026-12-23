# Automated Customer Support Escalation & Resolution Agent

A complete Flask + SQLite college project that accepts customer complaints, classifies intent and sentiment, predicts priority, generates AI-assisted replies, and escalates risky or unresolved complaints to human agents.

## Features

- Customer registration and login
- Complaint submission with category and priority
- Complaint ID generation
- AI intent detection, sentiment analysis, priority prediction, auto response, and suggested solution
- AI chat assistant with escalation after 2 AI replies
- Automatic escalation for negative/angry/high-risk complaints and keywords such as refund, fraud, legal, hacked, payment failed, and account blocked
- Admin login, search, filters, agent assignment, status update, close complaint
- Analytics dashboard using Chart.js
- CSV and PDF report exports
- Responsive UI, dark mode, validation, and flash error handling
- SQLite database with seeded sample data

## Demo Credentials

Customer: `aarav@example.com` / `customer123`

Admin: `admin` / `admin123`

## Installation

```bash
cd Automated-Customer-Support-Escalation-Resolution-Agent
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python database.py
python app.py
```

Open `http://127.0.0.1:5000`.

## Optional OpenAI Setup

The project runs without an API key using local rule-based NLP. To enable OpenAI-generated responses:

```bash
set OPENAI_API_KEY=your_api_key_here
set OPENAI_MODEL=gpt-4o-mini
python app.py
```

## Main Files

- `app.py`: Flask routes and workflow control
- `database.py`: SQLite schema and sample data
- `models.py`: database helper functions
- `ai_engine.py`: NLP and optional OpenAI response generation
- `escalation.py`: escalation decision rules
- `templates/`: frontend pages
- `static/`: CSS and JavaScript
- `docs/diagrams.md`: Mermaid diagrams
- `PROJECT_REPORT.md`: complete college project report

## Database Tables

Users, Complaints, Chat History, Support Agents, Escalations, Admin.
