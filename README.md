# AgriRAG-BD

A compact bilingual retrieval-augmented assistant for rice, potato, and soil-management questions in Bangladesh. It retrieves from public extension material, answers in বাংলা or English, cites the supporting passages, and abstains when the corpus does not support an answer.

The application is deployment-ready for Streamlit Community Cloud. A hosted link is not included because this environment has no deployment credentials; the exact remaining deployment step is documented below.

## Features

- Bangla/English detection and same-language answers
- Cross-lingual normalized E5 embeddings and cosine-similarity FAISS search
- Optional automatic or user-selected rice, potato, and soil filters
- Strict context-only prompt with validated inline citation IDs
- Retrieval-derived confidence, pre-LLM abstention, and latency reporting
- OpenAI Responses API default, with swappable Gemini and Groq clients and retries
- Session, daily, and input-length limits for public-demo cost control
- Reproducible acquisition, PDF/HTML parsing, Bangla OCR fallback, ingestion, and evaluation
- Persisted model manifest that refuses mismatched indexes

## Screenshots

Screenshot capture is prepared but not committed: the required in-app browser was unavailable in the build environment. Run the app, capture the home view and a Bangla abstention, and place them at `docs/images/app-home.png` and `docs/images/bangla-abstention.png` before publishing a portfolio page.

## Architecture

```mermaid
flowchart LR
    A[BRRI / DAE / FAO / IRRI / Plantwise] --> B[Fetch + verify]
    B --> C[PDF / HTML parse, OCR fallback]
    C --> D[Clean + language-aware chunks]
    D --> E[Normalized embeddings]
    E --> F[(FAISS index)]
    Q[Question] --> G[Language + crop detection]
    G --> F
    F --> H{Score ≥ threshold?}
    H -- No --> I[Abstain]
    H -- Yes --> J[Grounded prompt]
    J --> K[Gemini / Groq / OpenAI]
    K --> L[Cited answer]
    I --> M[(JSONL log)]
    L --> M
```

See [the architecture notes](docs/architecture.md) for implementation details.

## Quick start

Use Python 3.11. From a fresh clone:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Set your OpenAI API project key in `.env`:

```dotenv
LLM_PROVIDER=openai
LLM_MODEL=gpt-6.2-sol
OPENAI_API_KEY=your_api_project_key_here
OPENAI_REASONING_EFFORT=low
```

Then run:

```powershell
streamlit run app.py
```

The committed E5 index loads directly; document downloads and ingestion are not needed to run the app. `gpt-6.2-sol` is called through OpenAI's Responses API. Gemini and Groq remain supported alternatives. Never commit `.env` or `.streamlit/secrets.toml`.

Codex/ChatGPT usage credits are not API credits. The key must belong to an OpenAI API organization with an active API credit grant or billing balance; check the API organization billing page before deployment.

## Rebuild the corpus

Raw publisher files are intentionally ignored, while source records, accessible text for scanned pages, cleaned text, and the default index are versioned.

```powershell
python -m src.fetch_docs
python -m src.ingest
python eval/run_eval.py --models intfloat/multilingual-e5-small
pytest -q
```

Tesseract with `ben` and `eng` language data is optional locally. If an image-only BRRI document cannot be OCRed, ingestion uses the small, verified accessible-text extracts in `data/accessible_text/` instead of silently indexing garbage.

## Corpus

| Title | Publisher | Language | Crop |
|---|---|---:|---|
| ব্লাস্ট রোগ দমন করুন, অধিক ফলন ঘরে তুলুন | BRRI | বাংলা | Rice |
| Rice production and pest management flip charts | BRRI | বাংলা | Rice |
| Potato diseases information | DAE / BAMIS | English | Potato |
| Potato maturity, harvest and storage advisory | DAE / BAMIS | English | Potato |
| Potato late blight factsheet for Bangladesh | Plantwise / CABI | English | Potato |
| Soil salinity status in Bangladesh | SRDI / FAO | English | Soil |
| Soil-crop suitability classification for Bangladesh | FAO | English | Soil |
| Nutrient Manager for Rice in Bangladesh | IRRI | English | Rice |

Full URLs, retrieval dates, license notes, byte sizes, and SHA-256 hashes are recorded in `data/sources.csv`. Publisher copyright remains with each source; attribution is preserved in every indexed passage.

The shipped E5 index contains 8 documents and 81 passages: 5 rice, 18 potato, and 58 soil; 4 Bangla and 77 English. Only the relevant crop-suitability chapter (pages 32–44) of the longer FAO report is indexed.

## Evaluation

The 24-question set has 20 in-scope questions (8 Bangla, 12 English), three deliberate cross-lingual cases, and four out-of-scope questions. The calibrated E5 threshold is `0.83`, selected to make all four out-of-scope examples abstain. Retrieval results do not make paid LLM calls.

| Embedding model | hit@5 | Bangla | English | Cross-lingual | OOS abstention | In-scope answered | Citation-ID validity* | Mean retrieval | p95 retrieval | Index load |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| multilingual-e5-small (`0.83`) | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 70.0% | 100.0% | 37.3 ms | 34.7 ms | 15,369.0 ms |
| Qwen3-Embedding-0.6B (`0.36`) | 95.0% | 87.5% | 100.0% | 66.7% | 100.0% | 90.0% | 100.0% | 671.5 ms | 1,045.4 ms | 6,118.3 ms |

\*Citation-ID validity uses a deterministic cited fixture and the production validator; it does not measure LLM faithfulness.

E5 is the deployment default because it had stronger retrieval hit rates, roughly 18× lower mean query latency in this CPU run, and a much smaller model footprint suitable for Streamlit Community Cloud. Its conservative threshold means several valid but weaker questions abstain. Qwen answered more in-scope cases at its calibrated cutoff but missed one Bangla-to-English expected-source case and was much slower. The complete per-question report is in `eval/results.md`. Answer faithfulness still needs human review with the configured LLM.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `LLM_PROVIDER` | `openai` | `openai`, `gemini`, or `groq` |
| `LLM_MODEL` | `gpt-6.2-sol` | Generation model |
| `OPENAI_REASONING_EFFORT` | `low` | OpenAI reasoning effort |
| `EMBEDDING_MODEL` | `intfloat/multilingual-e5-small` | E5 or `Qwen/Qwen3-Embedding-0.6B` |
| `TOP_K` | `5` | Retrieved passages |
| `ABSTAIN_THRESHOLD` | E5 `0.83`; Qwen `0.36` | Optional minimum top cosine override |
| `SESSION_QUERY_LIMIT` | `20` | Queries per browser session |
| `DAILY_QUERY_LIMIT` | `200` | Shared single-instance daily limit |
| `MAX_QUERY_CHARS` | `600` | Input cap |

## Deployment

The selected target is Streamlit Community Cloud because E5 is the default. Push this repository, create an app with `app.py` as the entry point, and add these secrets in the dashboard:

```toml
LLM_PROVIDER = "openai"
LLM_MODEL = "gpt-6.2-sol"
OPENAI_API_KEY = "..."
OPENAI_REASONING_EFFORT = "low"
```

No ingestion runs at deployment. The app caches both the embedding model and committed FAISS index. For Qwen, use Hugging Face Spaces instead and set the same variables in Space secrets; do not commit the temporary Qwen index unless it is intentionally selected as the deployment default.

## Limitations and safety

- The assistant covers only its small rice, potato, and soil corpus; advice can be incomplete or outdated.
- Chemical-control text is source-grounded, but users should confirm current product registration, labels, dose, protective equipment, and local DAE guidance before applying pesticides.
- Four Bangla passages are accessible-text extracts from image-only BRRI PDFs because local OCR was unavailable.
- Daily limits use a local JSON file and are suitable for a single free-tier process, not a multi-instance service.
- A valid retrieval does not guarantee the LLM summarizes perfectly. Inline IDs are validated, but human evaluation remains necessary.
- Runtime logs contain question text. Deployers should publish a privacy notice and define retention before public use.

## Development status

`pytest -q` passes all tests. The repository contains no API keys, downloaded raw documents, or runtime query logs. A live demo and remote GitHub repository require owner credentials; everything needed for either deployment is prepared. UI screenshot capture additionally requires an available browser connection.

