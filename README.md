# QuizGenius AI 🧠✨

### AI-Powered Multi-Format Quiz Generation Platform

[![Python](https://img.shields.io/badge/Python-3.10--3.12-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0.3-black.svg?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB.svg?logo=react&logoColor=black)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-8-646CFF.svg?logo=vite&logoColor=white)](https://vitejs.dev/)
[![Google Gemini](https://img.shields.io/badge/Google%20Gemini%20API-Supported-orange.svg?logo=google&logoColor=white)](https://ai.google.dev/)
[![SQLite](https://img.shields.io/badge/SQLite3-Database-003B57.svg?logo=sqlite&logoColor=white)](https://www.sqlite.org/)

**QuizGenius AI** is a full-stack portfolio project that generates multiple-choice quizzes from **topics**, **study notes**, **PDF documents**, and **DOCX files** using the Google Gemini API—with a built-in local **Demo Mode** fallback when no API key is configured.

---

## 📋 Overview

Built as a personal full-stack portfolio application, QuizGenius AI helps students, educators, and self-learners turn topics or study materials into interactive timed quizzes with instant scoring, answer explanations, PDF report exports, performance charts, and history tracking. The application pairs a **Flask + SQLite** REST API backend with a **React + Vite** frontend.

---

## 🌟 Key Features

- **Multi-Format Quiz Generation**
  - **Topic**: Generate MCQs from any topic prompt (1–30 questions via API; 5, 10, 15, or 20 in the UI).
  - **Text / Notes**: Paste study notes (minimum 50 characters) to create targeted quizzes.
  - **PDF Upload**: Extract text from `.pdf` files (up to 5 MB) using PyMuPDF (`fitz`).
  - **DOCX Upload**: Extract text from `.docx` paragraphs and tables (up to 5 MB) using `python-docx`.
- **Built-in Demo Mode**
  - Automatically activates when `GEMINI_API_KEY` is missing, blank, left as placeholder, or if a Gemini API call/JSON parse fails, generating unique questions and shuffled options locally.
- **Interactive Quiz Player**
  - Countdown timer (60 seconds per question) with automatic submission when time expires.
  - Question flagging, progress bar, and clickable question navigation palette.
  - Autosaves answers, flags, and timer start time in `localStorage`.
- **Results, Review & Export**
  - Instant score, accuracy percentage, completion time, and pass/fail status (60% passing threshold).
  - Question-by-question review showing selected answer, correct answer, and explanation.
  - Copy individual questions to clipboard, print results, or download a formatted PDF report (`jsPDF`).
  - Confetti celebration animation (`canvas-confetti`) on passing scores.
- **Dashboard, History & Achievements**
  - Summary cards: **Total Quizzes**, **Highest Score**, **Average Accuracy**, and **Average Score**.
  - Custom SVG line chart showing accuracy over the last 7 days.
  - Searchable, difficulty-filterable quiz history with review, retake, and delete actions.
  - Profile page with total study time and 4 unlockable badges: **Quiz Rookie**, **Gemini Master**, **Einstein Status**, and **Speed Runner**.
- **Admin Dashboard**
  - View platform metrics (users, quizzes, average accuracy, API request counts), manage users and quizzes, and inspect the 20 most recent API log entries.
- **Light & Dark Glassmorphic Theme**
  - Toggleable theme persisted in `localStorage`.
- **Unified Launcher Scripts**
  - Start both backend and frontend together using `run.py`, `run.bat` / `start.bat`, or `run.ps1`.

---

## 🛠️ Technologies Used

### Backend (`backend/requirements.txt`)
- **Python** (3.10–3.12 recommended; see prerequisites note below)
- **Flask** `3.0.3` & **flask-cors** `4.0.1`
- **SQLite3** (Python standard library)
- **PyJWT** `2.8.0` & **Werkzeug** (password hashing via `generate_password_hash` / `check_password_hash`, bundled with Flask)
- **google-generativeai** `0.7.2`
- **PyMuPDF** `1.24.9` (`fitz` — PDF text extraction)
- **python-docx** `1.1.2` (DOCX text extraction)
- **python-dotenv** `1.0.1` (loads `backend/.env`)
- **cryptography** `42.0.5` (pinned dependency in `requirements.txt`)

### Frontend (`frontend/package.json`)
- **React** `^19.2.8` & **React DOM** `^19.2.8`
- **Vite** `^8.2.0` & **@vitejs/plugin-react** `^6.0.4`
- **lucide-react** `^0.420.0` (icons)
- **canvas-confetti** `^1.9.3` (passing celebration animation)
- **jspdf** `^2.5.1` (client-side PDF report export)
- **oxlint** `^1.75.0` (linter)
- **Vanilla CSS** design system with custom light/dark CSS variables and SVG charts
- Native **Fetch API** client (`frontend/src/services/api.js`)

> **Note:** `framer-motion` is listed in `frontend/package.json` but is not currently imported in `frontend/src/`.

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    U[User Browser] --> FE["React + Vite Frontend\n(http://localhost:5173)"]
    FE -->|"REST JSON / Multipart\nJWT Bearer Token"| BE["Flask REST API\n(http://localhost:5000)"]
    BE --> AUTH["JWT & RBAC\n(utils/auth.py)"]
    BE --> PARSE["Document Parser\nPyMuPDF / python-docx"]
    BE --> AI["Gemini Client\n(utils/gemini_client.py)"]
    AI -->|"With API Key"| GEMINI["Google Gemini API\n(gemini-2.5-flash / gemini-1.5-flash)"]
    AI -->|"No Key / Fallback"| DEMO["Local Demo Mode Engine"]
    BE --> DB[("SQLite Database\nbackend/quiz_genius.db")]
```

---

## 📁 Project Structure

```text
AI-Quiz-Generator/
├── backend/
│   ├── database/
│   │   ├── db_manager.py     # SQLite connection helper, init & env-based admin seeding
│   │   └── schema.sql        # Schema for users, quizzes, questions, api_logs
│   ├── uploads/
│   │   └── .gitkeep          # Temporary upload directory (cleaned after parsing)
│   ├── utils/
│   │   ├── auth.py           # JWT generation/verification & route decorators
│   │   ├── file_parser.py    # PDF (PyMuPDF) and DOCX (python-docx) text extractors
│   │   └── gemini_client.py  # Gemini API integration & Demo Mode fallback
│   ├── .env.example          # Safe environment variable template
│   ├── app.py                # Flask REST API entry point
│   └── requirements.txt      # Python dependencies
├── frontend/
│   ├── public/               # Static assets
│   ├── src/
│   │   ├── assets/           # Bundled image/SVG assets
│   │   ├── components/       # Button, GlassCard, Modal, Navbar, Skeleton, SVGCharts, Toast
│   │   ├── hooks/            # useAuth, useTheme contexts
│   │   ├── pages/            # LandingPage, Login, Register, Dashboard, QuizGenerate,
│   │   │                     # QuizPlay, QuizResult, History, Profile, AdminPanel
│   │   ├── services/
│   │   │   └── api.js        # Fetch-based REST API client
│   │   ├── App.css
│   │   ├── App.jsx           # Client-side view controller & layout
│   │   ├── index.css         # Theme variables, glassmorphism styles & animations
│   │   └── main.jsx          # React entry point
│   ├── .gitignore
│   ├── .oxlintrc.json        # Oxlint configuration
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
├── .gitignore                # Repository ignore rules
├── README.md                 # Project documentation
├── run.bat                   # Windows double-click launcher
├── run.ps1                   # PowerShell launcher
├── run.py                    # Cross-platform Python launcher
└── start.bat                 # Windows launcher copy
```

---

## ✅ Prerequisites

- **Python 3.10–3.12** recommended (some pinned packages in `backend/requirements.txt`, such as `pymupdf==1.24.9` and `cryptography==42.0.5`, may not have prebuilt wheels on newer Python releases like 3.14).
- **Node.js 20+** and **npm**
- *(Optional)* A **Google Gemini API key** from [Google AI Studio](https://aistudio.google.com/) (not required for Demo Mode)

---

## 🚀 Setup Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/ichinmai-m/QuizGenius-AI.git
cd AI-Quiz-Generator
```

### 2. Backend Setup

```bash
cd backend
python -m venv venv

# Activate virtual environment:
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# Windows (CMD):
venv\Scripts\activate.bat
# macOS / Linux:
source venv/bin/activate

pip install -r requirements.txt
cd ..
```

### 3. Frontend Setup

```bash
cd frontend
npm install
cd ..
```

### 4. Environment Variable Configuration

Copy `backend/.env.example` to `backend/.env` and update the values:

```bash
# macOS / Linux / Git Bash:
cp backend/.env.example backend/.env

# Windows (PowerShell):
Copy-Item backend\.env.example backend\.env
```

Variables in `backend/.env`:

```env
SECRET_KEY=your_strong_random_secret_key
GEMINI_API_KEY=your_gemini_api_key_here
# Optional initial admin account (created on first startup if both email & password are set)
# ADMIN_NAME=Admin
# ADMIN_EMAIL=your_admin_email_here
# ADMIN_PASSWORD=your_strong_admin_password_here
# Optional Flask server settings (defaults shown)
# FLASK_HOST=127.0.0.1
# FLASK_DEBUG=false
```

Generate a strong `SECRET_KEY` with:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

| Variable | Required | Default | Description |
|---|---|---|---|
| `SECRET_KEY` | **Yes** | None (app fails fast if missing, placeholder, or < 32 chars) | HMAC-SHA256 signing key for JWT tokens |
| `GEMINI_API_KEY` | Optional | Empty (triggers Demo Mode) | Google Gemini API key for live quiz generation |
| `ADMIN_NAME` | Optional | `Admin` | Display name for the initial admin user |
| `ADMIN_EMAIL` | Optional | Empty | Email for the initial admin account (must be paired with `ADMIN_PASSWORD`) |
| `ADMIN_PASSWORD` | Optional | Empty | Password for the initial admin account (min 8 characters; never printed to logs) |
| `FLASK_HOST` | Optional | `127.0.0.1` | Host interface Flask binds to |
| `FLASK_DEBUG` | Optional | `false` | Enables Flask debug mode when set to `true` |

> Never commit `backend/.env` to GitHub. It is already ignored by `.gitignore`.

---

## ▶️ Running the Application

### Option A: Unified Runner (Recommended)

From the project root directory:

- **Cross-platform (Python):**
  ```bash
  python run.py
  ```
- **Windows (PowerShell):**
  ```powershell
  .\run.ps1
  ```
- **Windows (Double-click):** `run.bat` (or `start.bat`)

The launcher starts:
- **Backend API**: `http://localhost:5000`
- **Frontend App**: `http://localhost:5173`

It automatically opens `http://localhost:5173` in your default browser.

### Option B: Manual (Two Terminals)

**Terminal 1 — Backend:**
```bash
cd backend
# Activate venv first, then:
python app.py
```

**Terminal 2 — Frontend:**
```bash
cd frontend
npm run dev
```

### Frontend Production Build & Lint

```bash
cd frontend
npm run build
npm run lint
```

---

## 🧭 How to Use

1. Open `http://localhost:5173`.
2. Click **Sign Up** to create a user account (minimum 6-character password).
3. **Log In** to access your **Dashboard**.
4. Click **Generate New Quiz** (or use **Quick Generate** on the Dashboard).
5. Choose an input mode (**Topic**, **Text**, **PDF**, or **DOCX**), pick a difficulty (**Easy**, **Medium**, **Hard**) and question count (**5**, **10**, **15**, or **20**), and submit.
6. Complete the timed quiz using the question palette and optional flagging, then click **Submit Quiz** (or wait for auto-submit when time expires).
7. Review explanations, copy questions, print, or **Download PDF**.
8. Track progress in **History** and unlock badges in **Profile**.
9. Admin users can open the **Admin** tab to view analytics, users, quizzes, and API logs.

---

## 🧪 Demo Mode

If `GEMINI_API_KEY` is not set, is blank, or remains set to `your_gemini_api_key_here`, the backend automatically runs in **Demo Mode** (`backend/utils/gemini_client.py`):

- **Curated Question Banks** (matched using regex word boundaries to prevent false substring hits such as `"digital"` matching `"git"`):
  - **Computer Networks** (10 questions)
  - **Git & Distributed Version Control** (8 questions)
  - **JavaScript Core Concepts** (6 questions)
  - **Python Programming** (6 questions)
  - **Databases & SQL** (5 questions)
  - **Operating Systems** (5 questions)
  - **Data Structures & Algorithms** (5 questions)
- **Other Topics & Longer Notes:** For uncatalogued topics, Demo Mode extracts unique sentences from longer passages and/or draws from **30 distinct topic-based study-prompt templates** to reach the requested question count.
- **Unique Questions & Shuffled Options:** Produces unique question text (no repetitive `Part N` duplicates) and 4 distinct, deterministically shuffled options per question with a matching `correct_answer` and explanation.
- **Overflow Handling:** When the requested count exceeds a curated bank's size (up to the API limit of 30 questions), remaining slots are filled with distinct topic-based templates rather than repeating earlier questions.
- **Logging & Fallback:** Logs each request in `api_logs` with `status = 'demo_mode_success'` and `0` prompt/completion tokens. Runtime Gemini API or JSON parse errors also fall back to Demo Mode (`gemini_fallback: ...` or `parse_fallback`).

> **Verification Note:** Live Gemini API calls were **not** tested during repository preparation because no API key or internet access was configured in the inspection environment.

---

## 🔑 Gemini API Setup

1. Obtain an API key from [Google AI Studio](https://aistudio.google.com/).
2. Add it to `backend/.env`:
   ```env
   GEMINI_API_KEY=your_actual_key
   ```
3. Restart the Flask backend.
4. `backend/utils/gemini_client.py` attempts `gemini-2.5-flash` first and falls back to `gemini-1.5-flash`, requesting structured JSON output (`response_mime_type="application/json"`).

> Note: This project currently pins `google-generativeai==0.7.2`. If you encounter model availability or SDK warnings, verify supported models in Google AI Studio or consider upgrading to Google's newer `google-genai` SDK.

---

## 🗄️ Database Information

On backend startup, `init_db()` (`backend/database/db_manager.py`) automatically creates `backend/quiz_genius.db` from `backend/database/schema.sql` with SQLite foreign keys enabled (`PRAGMA foreign_keys = ON;`).

| Table | Purpose |
|---|---|
| `users` | User accounts, hashed passwords, admin flag (`is_admin`), join timestamp |
| `quizzes` | Quiz attempts linked to `users` (`ON DELETE CASCADE`), score, accuracy, time taken |
| `questions` | Questions, 4 options, correct answer, explanation, and user answer linked to `quizzes` (`ON DELETE CASCADE`) |
| `api_logs` | Request type, token counts, and generation status linked to `users` (`ON DELETE SET NULL`) |

The local database file (`backend/quiz_genius.db`) is ignored by `.gitignore` so user data is not committed.

---

## 📡 API Endpoints Overview

All endpoints are served from `http://localhost:5000`. Protected routes require `Authorization: Bearer <token>`.

| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `POST` | `/register` | Create a new user account | No |
| `POST` | `/login` | Authenticate and receive a 24-hour JWT token | No |
| `POST` | `/logout` | Client-side logout confirmation | No |
| `POST` | `/generate-topic` | Generate a quiz from a topic prompt (1–30 questions) | Yes |
| `POST` | `/generate-text` | Generate a quiz from raw text (min 50 chars, 1–30 questions) | Yes |
| `POST` | `/upload-pdf` | Generate a quiz from an uploaded PDF (max 5 MB, 1–30 questions) | Yes |
| `POST` | `/upload-docx` | Generate a quiz from an uploaded DOCX (max 5 MB, 1–30 questions) | Yes |
| `POST` | `/submit` | Submit answers, evaluate score, and return explanations | Yes |
| `GET` | `/history` | List user quizzes (optional `search` and `difficulty` query params) | Yes |
| `GET` | `/history/<quiz_id>` | Retrieve detailed breakdown of a user's quiz | Yes |
| `DELETE` | `/history/<quiz_id>` | Delete a user's quiz and its questions | Yes |
| `GET` | `/dashboard` | User stats, 5 recent quizzes, and 7-day accuracy series | Yes |
| `GET` | `/profile` | User profile info, aggregate stats, and badge status | Yes |
| `GET` | `/admin/analytics` | System-wide metrics and 20 most recent API logs | Admin Only |
| `GET` | `/admin/users` | List all registered users (without passwords) | Admin Only |
| `DELETE` | `/admin/users/<user_id>` | Delete a user and cascade-delete their quizzes | Admin Only |
| `GET` | `/admin/quizzes` | List all quizzes with user details | Admin Only |
| `DELETE` | `/admin/quizzes/<quiz_id>` | Delete any quiz record | Admin Only |

---

## 🔒 Security Considerations

This project is suitable for local development and portfolio demonstration. Before deploying publicly or in production, address the following:

- **Initial Admin Account:** No hardcoded admin account or password is created automatically. Configure `ADMIN_EMAIL` and `ADMIN_PASSWORD` (minimum 8 characters) in `backend/.env` to bootstrap an administrator account safely on startup. Credentials are never printed to the console. Remove `ADMIN_PASSWORD` from `.env` after initial setup if no longer needed.
- **JWT `SECRET_KEY`:** The backend requires a non-placeholder `SECRET_KEY` environment variable (at least 32 characters; rejects the previously published default via SHA-256 hash check) and refuses to start without one. Never commit `backend/.env`.
- **CORS Policy:** `backend/app.py` currently enables permissive `CORS(app)` for local development. Restrict allowed origins in production.
- **Token Storage:** The frontend stores the JWT token in `localStorage`, which is accessible to scripts if an XSS vulnerability exists.
- **Debug Mode & Binding:** The Flask server defaults to `FLASK_HOST=127.0.0.1` and `FLASK_DEBUG=false`. Do not enable debug mode on untrusted networks.
- **File Uploads:** Uploaded PDF/DOCX files are stored temporarily with UUID-prefixed sanitized filenames and deleted in a `finally` block after parsing, with a 5 MB request size limit and extension check.
- **Production WSGI:** Use a production WSGI server (such as Gunicorn or Waitress) instead of Flask's built-in development server.

---

## 📸 Screenshots

Screenshots are not yet included in this repository. Add captured images under a `docs/screenshots/` folder and replace the placeholders below:

- **Landing Page**: `<!-- Add screenshot: docs/screenshots/landing.png -->`
- **Dashboard & Weekly Chart**: `<!-- Add screenshot: docs/screenshots/dashboard.png -->`
- **Quiz Generator**: `<!-- Add screenshot: docs/screenshots/generate.png -->`
- **Quiz Player**: `<!-- Add screenshot: docs/screenshots/play.png -->`
- **Results & PDF Export**: `<!-- Add screenshot: docs/screenshots/results.png -->`
- **Admin Dashboard**: `<!-- Add screenshot: docs/screenshots/admin.png -->`
