# Founders Intelligence Agent

Minimal scaffold for the Founders Intelligence Agent (Python).

Run locally (CLI):

```bash
python main.py
```

Run FastAPI server:

```bash
python main.py serve
# or
uvicorn main:app --reload
```

The FastAPI backend serves the API at `http://localhost:8000/api`.

AI configuration
----------------
Set `GROQ_API_KEY` in your environment to enable Groq-powered classification, scoring, summarization, and reply generation. If it is missing, the app falls back to built-in heuristic rules.

API key
-------
If you want to protect the HTTP API, set an environment variable `API_KEY` before running the server. Include the header `x-api-key: <your-key>` in requests.

Sample data
-----------
Add `data/sample_emails.json` (included) to customize the example emails returned by the `fetch_emails` tool.
