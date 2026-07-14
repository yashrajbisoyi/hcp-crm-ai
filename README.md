# AI-First HCP CRM

An AI-powered Healthcare Professional (HCP) Customer Relationship Management (CRM) application that automatically extracts structured interaction details from natural language conversations using Large Language Models (Groq + LangGraph).

## 🚀 Features

- AI-powered interaction logging
- Automatic extraction of HCP details
- Sentiment analysis
- Material tracking
- Follow-up management
- SQLite database support
- FastAPI backend
- React + Vite frontend
- LangGraph workflow integration
- Groq LLM integration

## 🛠️ Tech Stack

### Frontend
- React
- Vite
- Redux Toolkit
- Axios

### Backend
- FastAPI
- SQLAlchemy
- LangGraph
- LangChain
- Groq API
- SQLite

## 📂 Project Structure

```
hcp-crm-ai/
│
├── backend/
│   ├── app/
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   ├── public/
│   └── package.json
│
├── docs/
└── README.md
```

## ⚙️ Prerequisites

- Python 3.12
- Node.js 18+
- Git
- Groq API Key

## 🔧 Backend Setup

```bash
cd backend

python -m venv venv

# Windows
venv\Scripts\activate

pip install -r requirements.txt
```

Create a `.env` file using `.env.example`.

Example:

```env
GROQ_API_KEY=YOUR_GROQ_API_KEY

GROQ_PRIMARY_MODEL=llama-3.3-70b-versatile
GROQ_FALLBACK_MODEL=llama-3.1-8b-instant

DATABASE_URL=sqlite:///./hcp_crm.db
```

Run the backend:

```bash
uvicorn app.main:app --reload
```

Backend URL:

```
http://127.0.0.1:8000
```

---

## 💻 Frontend Setup

```bash
cd frontend

npm install

npm run dev
```

Frontend URL:

```
http://localhost:5173
```

---

## 📌 Usage

1. Start the backend server.
2. Start the frontend server.
3. Open the application in your browser.
4. Enter a natural language interaction.
5. Click **Log**.
6. The AI extracts:
   - HCP Name
   - Interaction Type
   - Date
   - Topics
   - Materials Shared
   - Sentiment

---

## 📷 Demo

Example input:

```
Met Dr. John Smith today. We discussed Prodo-X for diabetes treatment. The doctor showed positive interest and requested clinical trial results. I shared the product brochure and scheduled a follow-up meeting next week.
```

The AI automatically extracts and fills the interaction form.

---

## 👨‍💻 Author

**Yashraj Bisoyi**

KIIT University

B.Tech Computer Science & Engineering