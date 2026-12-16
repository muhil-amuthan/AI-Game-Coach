<div align="center">

# 🎮 AI Game Coach

## 🔗 Project Links

- **Live Demo:** Not publicly deployed yet. Use the local setup instructions in this README.
- **Source Code:** [GitHub Repository](https://github.com/muhil-amuthan/AI-Game-Coach)
- **Portfolio:** [Muhil Amuthan Portfolio](https://muhil-dev.vercel.app)


## 🔗 Project Links

- **Live Demo:** Not publicly deployed yet. Use the local setup instructions in this README.
- **Source Code:** [GitHub Repository](https://github.com/muhil-amuthan/AI-Game-Coach)
- **Portfolio:** [Muhil Amuthan Portfolio](https://muhil-dev.vercel.app)


**Your personal AI-powered gaming coach.**

Get practical, game-aware advice, build better habits, and keep your coaching conversations available between visits.

[Features](#-features) · [Tech Stack](#-tech-stack) · [Run Locally](#-run-locally) · [Deployment](#-deployment) · [API](#-api-reference)

</div>

---

## ✨ Features

- **Game-aware coaching** for Chess, FPS, MOBA, RPG, Racing, Strategy, Fighting, Puzzle, and General gaming.
- **Gemini integration** configured through environment variables, with a built-in fallback response when no API key is available.
- **Account and guest access** with JWT-protected user routes and a five-message guest allowance per session.
- **Persistent accounts and chat logs** stored in SQLite.
- **Conversation context** saved in SQLite so recent AI context can be restored after a backend process restarts. The coach keeps up to 20 exchanges (40 messages) per session.
- **Legacy history migration** that imports a user's recent saved chat logs into the conversation context when needed.
- **Quick tips** tailored to the selected game.
- **Profile statistics and leaderboard** backed by the database.
- **Clear Chat** to delete the selected user's saved chat history and AI conversation context.

---

## 🧰 Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.10+, Flask 3 |
| Authentication | Flask-JWT-Extended, Flask-Bcrypt |
| AI | Google Gemini (google-generativeai) |
| Database | SQLite (sqlite3) |
| Frontend | HTML, CSS, JavaScript |
| Deployment | Render (backend), Vercel (frontend) |

---

## 📁 Project Structure

~~~text
AI-Game-Coach/
├── AI_Game_Coach/
│   ├── backend/
│   │   ├── app.py
│   │   ├── coach_agent.py
│   │   ├── database.py
│   │   ├── requirements.txt
│   │   └── .env.example
│   └── frontend/
│       ├── index.html
│       ├── login.html
│       ├── dashboard.html
│       └── assets/
├── render.yaml
├── vercel.json
└── README.md
~~~

---

## 🚀 Run Locally

### 1. Clone the repository

~~~bash
git clone https://github.com/muhil-amuthan/AI-Game-Coach.git
cd AI-Game-Coach
~~~

The active development branch is **development**:

~~~bash
git switch development
~~~

### 2. Set up the backend

~~~bash
cd AI_Game_Coach/backend
python -m venv .venv
~~~

Activate the virtual environment:

**Windows (PowerShell):**
~~~powershell
.venv\Scripts\Activate.ps1
~~~

**macOS / Linux:**
~~~bash
source .venv/bin/activate
~~~

Install dependencies:

~~~bash
pip install -r requirements.txt
~~~

### 3. Configure environment variables

Copy **.env.example** to **.env** and set your local values.

At minimum, use unique development secrets for:

- **SECRET_KEY**
- **JWT_SECRET_KEY**

To enable Gemini responses, add your API key:

- **GEMINI_API_KEY**
- **GEMINI_MODEL** (defaults to **gemini-3.6-flash** in the current code)

Get an API key from [Google AI Studio](https://aistudio.google.com/app/apikey).

Do not commit your real **.env** file or API keys. The repository's **.gitignore** excludes environment files while keeping **.env.example**.

### 4. Start the backend

~~~bash
python app.py
~~~

The API runs at **http://localhost:5000**.

Check the health endpoint:

~~~text
http://localhost:5000/api/health
~~~

### 5. Start the frontend

Open a second terminal:

~~~bash
cd AI_Game_Coach/frontend
python -m http.server 8080
~~~

Visit **http://localhost:8080** in your browser. If you deploy the frontend and backend separately, configure the frontend to use your deployed backend API URL.

---

## 🌐 Deployment

### Backend — Render

This repository includes a **render.yaml** Blueprint configuration.

1. Open [Render](https://render.com/) and create a new Blueprint.
2. Connect this GitHub repository and select the **development** branch if that is the branch you deploy.
3. Review the settings detected from **render.yaml**.
4. Add **GEMINI_API_KEY** in the Render environment settings if you want Gemini-powered responses.
5. Deploy and check **https://YOUR-BACKEND-URL/api/health**.

The Blueprint sets the backend root directory to **AI_Game_Coach/backend** and uses Gunicorn to run the Flask app.

**Important — SQLite hosting:** The application stores its SQLite database at **DATABASE_PATH**, or by default in **AI_Game_Coach/backend/instance/**. A hosting platform's temporary filesystem may be cleared during redeploys or restarts. Attach persistent storage and point **DATABASE_PATH** to that mounted disk, or migrate to a managed database, before relying on hosted data for long-term retention.

### Frontend — Vercel

1. Import the repository into [Vercel](https://vercel.com/).
2. Configure the project to serve the frontend in **AI_Game_Coach/frontend** (or use the repository's existing Vercel configuration).
3. Deploy the site.
4. Configure the frontend API URL to point to your Render backend.
5. Confirm that the frontend origin is allowed by the backend's CORS configuration.

---

## 🔌 API Reference

Base URL for local development: **http://localhost:5000**

| Method | Endpoint | Authentication | Purpose |
|---|---|---|---|
| GET | /api/health | No | Backend and database health |
| POST | /api/register | No | Create an account |
| POST | /api/login | No | Log in and receive a JWT |
| POST | /api/logout | JWT | Log out from the client session |
| GET | /api/user/profile | JWT | Profile and statistics |
| GET | /api/user/history | JWT | Saved chat logs |
| POST | /api/coach/chat | JWT | Authenticated coaching chat |
| POST | /api/coach/chat/guest | No | Guest coaching (five-message limit) |
| POST | /api/coach/clear | JWT | Clear saved chat and AI context |
| GET | /api/coach/tips/<game_type> | No | Game-specific quick tips |
| GET | /api/leaderboard | No | Top users by messages sent |

### Example: health check

~~~bash
curl http://localhost:5000/api/health
~~~

### Example: authenticated coaching request

~~~bash
curl -X POST http://localhost:5000/api/coach/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -d '{"message":"How can I improve my decision-making?","game_type":"chess"}'
~~~

---

## ⚙️ Environment Variables

| Variable | Purpose |
|---|---|
| SECRET_KEY | Flask signing secret; required in production |
| JWT_SECRET_KEY | JWT signing secret; required in production |
| GEMINI_API_KEY | Optional Google Gemini API key |
| GEMINI_MODEL | Gemini model name; current code default is gemini-3.6-flash |
| CORS_ORIGINS | Allowed frontend origins |
| FRONTEND_URL | Frontend URL used by deployment configuration |
| DATABASE_PATH | Optional SQLite database file path |
| PORT | Server port; commonly supplied by the host |

See **AI_Game_Coach/backend/.env.example** for the template.

---

## 🗺️ Roadmap

- [ ] Add automated backend tests for authentication, guest limits, and chat flows.
- [ ] Add a managed database option for production deployments.
- [ ] Add streaming AI responses.
- [ ] Add voice input for coaching conversations.
- [ ] Expand game categories and coaching workflows.
- [ ] Add Docker-based local development.

---

## 🔐 Security Notes

- Keep real API keys and production secrets out of Git.
- Use unique, strong **SECRET_KEY** and **JWT_SECRET_KEY** values in production.
- Restrict CORS to the frontend origins you actually use.
- Use persistent storage for SQLite when deploying on a host with an ephemeral filesystem.
- Never share JWT access tokens or private environment variables.

---

## 📄 License

No license file is currently included. Add a license before redistributing or accepting external contributions under specific terms.

---

<div align="center">

**Built to help players learn, practice, and play smarter.** 🎮

</div>
