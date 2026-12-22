# 🔍 Agentic Research Assistant

A multi-agent AI research pipeline that plans, searches, analyzes, and summarizes answers in real-time.

**[Live Demo](https://research-assistant-olive.vercel.app/)** • **[Backend API](https://research-assistant-api-1cvk.onrender.com/docs)**

---

## 🧠 Architecture

```
User Query → Planner → Router → [Web Search / Analysis / Tools] → Summarizer → Critic → Response
```

- **Planner** — breaks query into subtasks
- **Router** — decides which agent handles each subtask  
- **Researcher** — searches web via DuckDuckGo + Tavily fallback + Google scrape, pulls scholarly papers (PubMed, Semantic Scholar, OpenAlex, arXiv) when the planner marks a task as needing evidence, and renders JavaScript-heavy pages through a headless Selenium browser
- **Analyzer** — reasoning over findings
- **Tool Agent** — calculator, code sandbox, live currency, datetime, headless browser
- **Summarizer** — compiles structured markdown report
- **Critic** — reviews quality, sends back for revision if needed

---

## 🛠 Tech Stack

| Layer | Technology |
|---|---|
| LLM | Groq (LLaMA-3 70B) |
| Agent Graph | LangGraph |
| Backend | FastAPI + Uvicorn |
| Web Search | DuckDuckGo + Tavily + Google scrape fallback |
| Research Papers | PubMed (NCBI E-utilities), Semantic Scholar, OpenAlex, arXiv |
| Browser Automation | Selenium (headless Chrome, optional remote WebDriver) |
| Testing | pytest + Flask fixture server |
| Frontend | React + Vite, GSAP for motion |
| Deployment | Render (backend) + Vercel (frontend) |

---

## ✨ Features

- Real-time agent pipeline with live step-by-step streaming
- Multi-agent self-correction loop (Critic → Summarizer → Critic)
- Structured report cards — Summary, Key Findings, Comparison Table, Sources, Confidence
- User-isolated session history (localStorage based)
- Deep and Quick research modes
- 3-tier web search fallback (DDGS → Tavily → Google)
- Planner-driven paper search: tasks needing scientific evidence also pull papers, cited with author and year; casual and general questions skip it
- Rate-limit aware API clients: per-source throttling, retry with backoff, and a 24h result cache
- JavaScript-rendered page reading with headless Selenium: explicit waits, cookie-banner dismissal, driver reuse and recycling
- SSRF protection on agent-supplied URLs (private, loopback and link-local addresses are blocked)
- Five paper tools in the composer menu: novelty check, learning path, paper explainer (three levels), quiz with flashcards, and a related-work paragraph with an APA or IEEE reference list
- Editorial design system: warm paper and ink palette, one signal color, Inter Tight type, hairline rules, numbered sections, a dark live-pipeline panel, GSAP motion, a custom cursor and an intro sequence
- Command palette (Ctrl/⌘ K), keyboard shortcuts, and light, dark or system themes
- A full Settings drawer where every option works and is saved in the browser

---

## 🚀 Local Setup

### Backend
```bash
cd backend
pip install -r requirements.txt

# Create .env file
LLM_PROVIDER=ollama        # or groq
GROQ_API_KEY=your_key      # if using groq
TAVILY_KEY=your_key

# Optional: paper search keys (all work without a key, but with lower limits)
SEMANTIC_SCHOLAR=your_key
OPEN_ALEX_KEY=your_key     # OpenAlex is skipped when this is not set
NCBI_API_KEY=your_key      # PubMed: 10 requests/sec with a key, 3 without
PAPER_SEARCH=true          # set to false to turn paper search off
SCHOLAR_LIMIT=20           # research tool calls allowed per client...
SCHOLAR_WINDOW_SECONDS=600 # ...in this many seconds

# Optional: headless browser for JavaScript-heavy pages
USE_SELENIUM=true
CHROME_BIN=/path/to/chrome            # if Chrome is not auto-detected
SELENIUM_REMOTE_URL=http://host:4444  # use a remote Selenium Grid instead of local Chrome
SELENIUM_TIMEOUT=12                   # page load timeout in seconds

python server.py
```

### Frontend
```bash
cd research-frontend
npm install

# Create .env.local
VITE_API_URL=http://localhost:8000

npm run dev
```

---

## 🧪 Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest -rs
```

Unit tests cover content extraction and URL validation. Integration tests start a small Flask fixture server that serves a JavaScript-rendered page, a static page and a cookie-consent page, then check that plain `requests` sees only the empty shell while the Selenium renderer returns the full content. They run against a local Chrome and are skipped automatically when none is available.

---

## ⚙️ Settings

All settings are saved in the browser and apply instantly.

| Group | Options |
|---|---|
| Appearance | Theme (system, light, dark), accent color, text size, typeface, density, reading width, contrast |
| Motion and effects | Animations (system, full, reduced), custom cursor, intro animation |
| Research | Starting tool, web research depth, papers in answers (auto, always, off), answer language (English or Hinglish), default citation style, explanation level and list size |
| Chat | Send key, stream progress, auto-scroll, timestamps, pipeline panel, confirm before deleting |
| Your data | Export chats as Markdown or JSON, clear history, reset settings, storage used |

The settings are defined once in `settings/schema.js`. The panel, the defaults and the validation are all generated from that file, so adding an option is a few lines.

---

## 🧰 Research tools

Pick a tool from the mode menu next to the input box. Each one searches the paper sources above and works from titles and abstracts.

| Tool | Input | Output |
|---|---|---|
| Novelty check | Your idea or abstract | Verdict, closest prior work with overlap and differences, open gaps, next steps |
| Learning path | A topic | 3 to 7 papers in reading order, basics to advanced, with a one-line reason for each |
| Explain a paper | arXiv or DOI link, title, or abstract | Explanation at simple, undergrad or expert level, plus key terms |
| Quiz me | Same as above | Multiple-choice questions with instant feedback, and flashcards |
| Related work | A description of your work | One cited paragraph and a reference list built from the paper records, not written by the model |

How it stays honest:

- The model only sees papers the search returned, and it must cite them by number. Citations that point outside that list are dropped.
- Reference lists are formatted in code from paper metadata, so authors, years and DOIs are never invented.
- Quiz options are shuffled on the server, and invalid questions are discarded.
- Every result says it is based on abstracts, and the novelty check states that finding no prior work does not prove novelty.

API: `POST /scholar` with `{tool, input, level, style, count, session_id, user_id}`. It returns the structured result and a markdown copy that is saved to the chat history. Requests are limited per client (`SCHOLAR_LIMIT` per `SCHOLAR_WINDOW_SECONDS`, default 20 per 10 minutes).

---

## 📚 Data sources

Paper metadata and abstracts come from [PubMed](https://pubmed.ncbi.nlm.nih.gov/) (NCBI E-utilities; see the [NCBI disclaimer and copyright notice](https://www.ncbi.nlm.nih.gov/About/disclaimer.html)), [Semantic Scholar](https://www.semanticscholar.org/), [OpenAlex](https://openalex.org/) and [arXiv](https://arxiv.org/). Thank you to arXiv for use of its open access interoperability.

---

## 🌐 Deployment

- **Backend** — Render (free tier) with cron-job.org keep-alive ping every 14 min. The browser renderer is off by default there because headless Chrome does not fit in 512 MB; set `USE_SELENIUM=true` with `SELENIUM_REMOTE_URL` to point it at a remote Selenium Grid
- **Frontend** — Vercel (free tier) with SPA routing via vercel.json

---

## 📁 Project Structure

```
├── backend/
│   ├── agents/          # Planner, Router, Researcher, Analyzer, Critic, etc.
│   ├── graph/           # LangGraph state machine builder
│   ├── memory/          # Session management
│   ├── tools/           # LLM, web search, paper search, headless browser, calculator, code sandbox, currency
│   ├── scholar/         # Research tools: novelty, learning path, explain, quiz, related work
│   ├── tests/           # pytest suite + Flask fixture server
│   ├── server.py        # FastAPI app
│   ├── main.py          # Graph runner + SSE streamer
│   └── state.py         # AgentState TypedDict
└── research-frontend/
    ├── src/
    │   ├── api/         # client.js, parser.js
    │   ├── components/  # Sidebar, ChatPanel, ReportCard, AgentActivity
    │   ├── scholar/     # Mode menu, tool tiles and result views for the research tools
    │   └── App.jsx
    └── vite.config.js
```

---

## 👤 Author

**Nimish Bagwale** — B.Tech CS (2027) | AI/ML & SDE  
[GitHub](https://github.com/nimishbagwale) • [LinkedIn](https://linkedin.com/in/nimish-bagwale-554676286)