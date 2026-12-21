# AgriRAG-BD

AgriRAG-BD is a bilingual agricultural question-answering application for Bangladesh. It answers বাংলা and English questions about rice, potato, and soil management using a retrieval-augmented generation (RAG) pipeline.

## What this project does

1. Accepts an agricultural question in Bangla or English.
2. Detects the language and optional crop category.
3. Searches a FAISS index built from public BRRI, DAE, FAO, IRRI, SRDI, and Plantwise documents.
4. Sends only the relevant retrieved passages to the configured LLM.
5. Returns a same-language answer with inline citations, confidence, and latency.
6. Refuses unsupported or non-agricultural questions instead of guessing.

The repository already contains the default E5 FAISS index, so normal users do not need to download or ingest the source documents before running the app.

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
    J --> K[OpenAI / Gemini / Groq]
    K --> L[Cited answer]
    I --> M[(JSONL log)]
    L --> M
```

See [the architecture notes](docs/architecture.md) for implementation details.

## Requirements

- Python 3.11
- Internet access on the first run to download the E5 embedding model
- An OpenAI API Platform key with available API credits

Codex/ChatGPT usage credits are separate from API Platform credits. Never commit `.env` or `.streamlit/secrets.toml`.

## How to run on Windows

### 1. Create a virtual environment

```powershell
py -3.11 -m venv .venv
```

### 2. Install dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Create the local configuration

```powershell
Copy-Item .env.example .env
```

Open `.env` and add your OpenAI API project key:

```dotenv
LLM_PROVIDER=openai
LLM_MODEL=gpt-6.2-sol
OPENAI_API_KEY=your_api_project_key_here
OPENAI_REASONING_EFFORT=low
```

### 4. Start the application

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open `http://localhost:8501` if the browser does not open automatically. The first startup can take longer while the embedding model is downloaded and cached.

### 5. Try these questions

- `ধানের ব্লাস্ট রোগের লক্ষণ ও দমন পদ্ধতি কী?`
- `আলুর নাবি ধসা রোগের অনুকূল আবহাওয়া কী?`
- `How should harvested potatoes be cured and stored?`
- `Who won the football World Cup?` — expected to abstain

## Project structure

```text
app.py                  Streamlit user interface
src/config.py           Environment configuration
src/fetch_docs.py       Public document downloader
src/ingest.py           Parsing, cleaning, chunking, and indexing
src/embeddings.py       E5 and Qwen embedding adapters
src/rag_chain.py        Retrieval, confidence, abstention, and citations
src/llm.py              OpenAI, Gemini, and Groq clients
src/lang.py             Language, crop, and scope detection
src/limits.py           Query limits
data/                   Source metadata and processed text
index/e5-small/         Committed default FAISS index
eval/                   Evaluation questions, runner, and results
tests/                  Automated tests
docs/architecture.md    Detailed architecture notes
```

## Rebuild the corpus

Raw publisher files are intentionally ignored, while source records, accessible text for scanned pages, cleaned text, and the default index are versioned.

```powershell
python -m src.fetch_docs
python -m src.ingest
python eval/run_eval.py --models intfloat/multilingual-e5-small
python -m pytest -q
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

The 24-question set has 20 in-scope questions (8 Bangla, 12 English), three deliberate cross-lingual cases, and four out-of-scope questions. The calibrated E5 threshold is `0.79`, combined with an agricultural scope gate so out-of-scope questions still abstain. Retrieval evaluation does not make paid LLM calls.

| Embedding model | hit@5 | Bangla | English | Cross-lingual | OOS abstention | In-scope answered | Citation-ID validity* | Mean retrieval | p95 retrieval | Index load |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| multilingual-e5-small (`0.79`) | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 90.0% | 100.0% | 34.1 ms | 49.3 ms | 12,582.5 ms |
| Qwen3-Embedding-0.6B (`0.36`) | 95.0% | 87.5% | 100.0% | 66.7% | 100.0% | 90.0% | 100.0% | 809.4 ms | 1,119.4 ms | 6,124.7 ms |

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
| `ABSTAIN_THRESHOLD` | E5 `0.79`; Qwen `0.36` | Optional minimum top cosine override |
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

The test suite currently passes all 16 tests. The repository contains no API keys, downloaded raw documents, or runtime query logs. A live deployment still requires repository-hosting and Streamlit Cloud credentials.

