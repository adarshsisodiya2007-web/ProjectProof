# ProjectProof

ProjectProof is an AI-powered project demo and interview practice app for students and internship applicants. Paste a project README or upload a `.md` file to get:

- A concise **Summary** and detected **Technologies**
- **5 tailored interview questions** with interactive answer feedback
- A deterministic **README Checklist** covering Setup Instructions, Architecture, Usage, and Demo Link (with suggestions that do not invent project details)

## Features

- **Nebius Token Factory integration** via its OpenAI-compatible Chat Completions API
- **Offline Demo Mode** clearly labeled whenever no API key is configured (or when toggled manually) — demo output is never presented as live AI output
- **Prompt-injection guardrails** that wrap README content and student answers inside delimited untrusted data blocks with closing-tag escaping
- **No database, login, or complex tooling** — lightweight local setup with Python, FastAPI, HTML, CSS, and vanilla JavaScript

## Project Structure

```text
.
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI routes and static file serving
│   ├── config.py        # Environment variable loading (Nebius key, base URL, model)
│   ├── schemas.py       # Pydantic request/response validation models
│   ├── checklist.py     # Deterministic README section checker
│   ├── demo.py          # Clearly labeled offline Demo Mode generator
│   └── ai_client.py     # Nebius Token Factory OpenAI-compatible client
├── static/
│   ├── index.html       # Input screen and tabbed results screen
│   ├── styles.css       # Responsive UI styling
│   └── app.js           # File upload, API calls, tabs, loading/empty/error states
├── sample/
│   └── sample_readme.md # Sample student project README for quick testing
├── tests/
│   ├── __init__.py
│   ├── test_checklist.py
│   └── test_api.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Setup & Run (Windows PowerShell)

1. **Create and activate a virtual environment:**

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   *(If PowerShell blocks script execution, run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once.)*

2. **Install dependencies:**

   ```powershell
   pip install -r requirements.txt
   ```

3. **Configure environment variables (optional for Demo Mode):**

   ```powershell
   Copy-Item .env.example .env
   ```

   - **Demo Mode (no API key needed):** Leave `NEBIUS_API_KEY=` empty in `.env`.
   - **Live AI Mode:** Set `NEBIUS_API_KEY`, `NEBIUS_BASE_URL`, and `NEBIUS_MODEL` in `.env`. The API key is read only on the backend and is never sent to the browser.

   ```env
   NEBIUS_API_KEY=your_nebius_api_key
   NEBIUS_BASE_URL=https://api.tokenfactory.nebius.com/v1
   NEBIUS_MODEL=meta-llama/Meta-Llama-3.1-70B-Instruct
   PROJECTPROOF_DEMO_MODE=false
   ```

4. **Start the server:**

   ```powershell
   uvicorn app.main:app --reload
   ```

   *(If `uvicorn.exe` fails to launch on Windows, run `python -m uvicorn app.main:app --reload` instead.)*

5. **Open the app:**

   Visit `http://127.0.0.1:8000` in your browser. Click **Load sample README** to test with `sample/sample_readme.md`, or upload any `.md` file from your laptop.

   Never commit your `.env` file or paste real API keys into GitHub.

## Running Tests

```powershell
python -m pytest -v
```
