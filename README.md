# 🛡️ TruthLayer AI

**Verify every claim before the world does.**

TruthLayer AI is an AI fact-checking platform that takes any PDF — a report,
pitch deck, article, or whitepaper — extracts every checkable factual claim,
searches the live web for evidence, and tells you exactly what's true,
what's outdated, and what's fabricated. It returns corrected facts,
confidence scores, and source citations for every claim, then packages the
whole thing into a downloadable report.

Built for a fact-checking assignment, designed like a real product.

---

## Why this is more than the assignment asks for

| Assignment asked for | TruthLayer AI also adds |
|---|---|
| Extract claims, verify against web search | Claims are **prioritized** (High/Medium/Low) so API budget goes to the numbers that matter most first |
| A verdict per claim | Confidence is **adjusted by source credibility**, not just the LLM's self-reported number |
| A dashboard | A custom dark "verification terminal" design system — not default Streamlit styling |
| — | **Parallelized verification** (ThreadPoolExecutor) so a 15-claim document doesn't take 15x as long |
| — | **Downloadable PDF + JSON report**, generated server-side |
| — | **Source credibility chips** (High/Medium/Low) per evidence link |
| — | A scripted **trap-document generator** for repeatable testing/demoing |
| — | Retry-with-backoff on flaky API calls, graceful handling of scanned/password-protected PDFs |

---

## Architecture

```
                ┌──────────────┐
   PDF Upload → │ pdf_processor│  PyMuPDF text extraction (per-page, cleaned)
                └──────┬───────┘
                       ↓
                ┌──────────────┐
                │claim_extractor│  Gemini 2.5 Flash → JSON claims + priority
                └──────┬───────┘
                       ↓
              ┌────────────────┐
              │  search.py     │  Tavily live web search → credibility-tagged evidence
              └────────┬───────┘
                       ↓
              ┌────────────────┐
              │  verifier.py   │  Gemini verdict per claim, parallel workers,
              │                │  credibility-adjusted confidence score
              └────────┬───────┘
                       ↓
              ┌────────────────┐
              │report_generator│  PDF / JSON export
              └────────┬───────┘
                       ↓
                 Streamlit dashboard (app.py)
```

---

## Project structure

```
fact-check-agent/
├── app.py                      # Streamlit dashboard — wires the whole pipeline together
├── config.py                   # All prompts, thresholds, and tunables in one place
├── pdf_processor.py            # PyMuPDF text extraction
├── claim_extractor.py          # Gemini claim-extraction agent + prioritization
├── search.py                   # Tavily web search + source credibility scoring
├── verifier.py                 # Gemini verification agent + parallel orchestration
├── report_generator.py         # PDF / JSON report export
├── style.py                    # Custom CSS design system + UI component helpers
├── utils.py                    # Shared dataclasses + robust JSON parsing
├── requirements.txt
├── .env.example
├── .gitignore
├── TESTING.md                  # Test scenarios + manual QA checklist
├── .streamlit/
│   └── config.toml             # Theme + server settings
└── test_pdfs/
    └── generate_trap_pdf.py    # Generates a seeded "trap document" for testing
```

---

## 1. Get your API keys (free)

| Service | Used for | Get a key |
|---|---|---|
| Google Gemini | Claim extraction + verification | https://aistudio.google.com/apikey |
| Tavily | Live web search | https://app.tavily.com |

Both have free tiers that are enough for testing this project.

---

## 2. Run it locally — Windows + VS Code, step by step

### Step 1 — Open the project in VS Code
- Unzip the project folder anywhere, e.g. `C:\Projects\fact-check-agent`.
- Open VS Code → **File → Open Folder...** → select `fact-check-agent`.
- Open a terminal **inside VS Code**: **Terminal → New Terminal** (or `` Ctrl+` ``).
  Every command below runs in that terminal.

### Step 2 — Create a virtual environment
```powershell
python -m venv venv
```
If `python` isn't recognized, install Python 3.11+ from https://python.org and
make sure "Add python.exe to PATH" is checked during install, then restart VS Code.

### Step 3 — Activate it
```powershell
venv\Scripts\activate
```
If PowerShell blocks the script with an execution-policy error, run this once:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```
then try `venv\Scripts\activate` again. You'll know it worked when your
terminal prompt starts with `(venv)`.

> In VS Code, also pick the interpreter: **Ctrl+Shift+P → "Python: Select Interpreter"**
> → choose the one inside `.\venv\Scripts\python.exe`.

### Step 4 — Install dependencies
```powershell
pip install -r requirements.txt
```

### Step 5 — Add your API keys
```powershell
copy .env.example .env
```
Open the new `.env` file in VS Code and paste in your real keys:
```
GEMINI_API_KEY=your_real_key_here
TAVILY_API_KEY=your_real_key_here
```
Save the file. `.env` is already in `.gitignore`, so it will never be pushed to GitHub.

### Step 6 — (Optional) Generate a test PDF
```powershell
python test_pdfs/generate_trap_pdf.py
```
This creates `test_pdfs/trap_document.pdf`, seeded with fake stats, wrong
dates, and fabricated facts — perfect for a live demo.

### Step 7 — Run the app
```powershell
streamlit run app.py
```
VS Code will print a local URL, typically `http://localhost:8501`. It should
open automatically in your browser — if not, Ctrl+click the link in the
terminal. Upload a PDF (or `test_pdfs/trap_document.pdf`) and click
**Run Fact Check**.

### Step 8 — Stop the app
Click the terminal and press `Ctrl+C`. To come back later, just re-open the
terminal, run `venv\Scripts\activate` again, then `streamlit run app.py`.

---

## 3. Deploy it for free — Streamlit Community Cloud

### Step 1 — Push to GitHub
From the VS Code terminal, in the project folder:
```powershell
git init
git add .
git commit -m "Initial commit: TruthLayer AI"
```
Create a new empty repository on https://github.com/new (do **not** add a
README there — you already have one), then:
```powershell
git remote add origin https://github.com/<your-username>/fact-check-agent.git
git branch -M main
git push -u origin main
```
(You can also use the VS Code **Source Control** tab — the camera icon on the
left sidebar — instead of the `git` commands above, if you'd rather click than type.)

### Step 2 — Deploy
1. Go to https://share.streamlit.io and sign in with GitHub.
2. Click **New app**, pick your `fact-check-agent` repository and `main` branch.
3. Set **Main file path** to `app.py`.
4. Click **Advanced settings → Secrets** and paste:
   ```
   GEMINI_API_KEY = "your_real_key_here"
   TAVILY_API_KEY = "your_real_key_here"
   ```
5. Click **Deploy**.

### Step 3 — Verify public access
Streamlit Cloud gives you a public URL like
`https://your-app-name.streamlit.app`. Open it in an incognito/private
window to confirm it works without you being logged in, then upload the
trap document as a final smoke test.

---

## 4. API configuration reference

| Variable | Where it's read from | Required |
|---|---|---|
| `GEMINI_API_KEY` | `.env` locally, or sidebar input, or Streamlit Cloud secrets | Yes |
| `TAVILY_API_KEY` | `.env` locally, or sidebar input, or Streamlit Cloud secrets | Yes |

Keys can also be pasted directly into the sidebar at runtime — useful for a
live demo where you don't want to share your `.env`.

---

## 5. Testing

See [`TESTING.md`](./TESTING.md) for the full trap-document breakdown
(10 seeded test cases) and a manual QA checklist.

---

## 6. Future improvements

- Swap `fpdf2` for a templated HTML→PDF report for richer formatting (logos, charts).
- Add a vector store so previously-verified claims are answered instantly without a fresh API call.
- Support multi-document comparison (e.g. check a company's claims across three different reports).
- Add user accounts + history so past reports are saved and searchable.
- Stream verification results into the UI as each claim finishes, instead of waiting for the whole batch.

---

## Tech stack

Streamlit · Python · Gemini 2.5 Flash · Tavily Search API · PyMuPDF · fpdf2 · Plotly/pandas · Streamlit Community Cloud
