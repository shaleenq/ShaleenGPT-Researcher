# Shaleen GPT Researcher

A production-grade, resumable wrapper around **GPT Researcher** to generate ~**20,000-word** high-quality research reports.

## What you get
- Section-by-section generation targeting ~20k words
- Resumable runs (keeps artifacts in `runs/<run-id>/`)
- Two-pass writing (draft -> critic -> rewrite)
- Global editor pass for coherence
- Factcheck checklist output
- Exports: Markdown + DOCX

> Note: LLM provider limits still apply (e.g., Groq free tier). Resumable runs make limits manageable. For “no API caps,” use a local provider like Ollama.

---

## 1) Setup

### Create venv + install
```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .
```

### Configure environment
Copy `.env.example` to `.env` and fill in keys / provider.

```bash
cp .env.example .env
```

---

## 2) Run

```bash
superreport --topic "Your research question here" --source web_search
```

Resume a run:
```bash
superreport --topic "Same topic" --run-id 20260301_120501 --source web_search
```

Outputs:
- `runs/<run-id>/` (outline, per-section drafts, compiled draft, edited report, checklist)
- `output/<run-id>.md`
- `output/<run-id>.docx` (simple converter)

---

## 3) Provider notes

### Groq (cloud)
Set `GROQ_API_KEY` and LLM variables in `.env`.

### Ollama (local)
Install Ollama and pull a model, e.g.:
```bash
ollama pull llama3
```
Then use the Ollama lines in `.env.example`.

---

## 4) Troubleshooting

### Import error: `from backend.report_type import DetailedReport`
GPT Researcher’s internal paths can vary by version. If you see an import error:
- Check where `DetailedReport` lives in your installed GPT Researcher package
- Update `src/superreport/pipeline.py` import accordingly

---

## License
You are responsible for complying with the licenses of GPT Researcher and any model/provider you use.
