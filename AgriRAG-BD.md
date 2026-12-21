# AgriRAG-BD: Bilingual Agricultural RAG Assistant

Plan for autonomous execution by Codex. The owner does no manual work. Codex finds and downloads the documents, builds, tests, documents and pushes the project.

---

## 1. Objective

A lightweight Streamlit app that answers rice, potato and soil-management questions in Bangla or English. Answers are grounded in retrieved agricultural extension documents, carry source citations, and are logged with confidence and latency.

Skills this project demonstrates: LangChain, RAG pipelines, Hugging Face embeddings, LLM API integration, Bangla NLP, citation-backed question answering, evaluation.

## 2. Operating Rules for Codex

1. Work fully autonomously. Do not ask the owner to download, copy or edit anything.
2. The only external input is the LLM API key, read from environment variable or `.env`. Never hard-code or commit it. Commit `.env.example` only.
3. Keep the LLM provider swappable through `LLM_PROVIDER` (`gemini`, `groq`, `openai`) and `LLM_MODEL`. Implement whichever provider has a key present.
4. Only use publicly available documents. Record every source in `data/sources.csv`.
5. Do not invent facts, URLs or citations. If a document cannot be fetched, skip it and try another source.
6. Keep the code small and readable. No unnecessary frameworks.
7. Verify each stage runs before moving to the next, and fix failures without asking.

## 3. Stack

| Layer | Choice |
|---|---|
| Orchestration | `langchain`, `langchain-community`, `langchain-text-splitters` |
| Vector store | `faiss-cpu` (fallback: `chromadb`) |
| Embeddings | Configurable via `EMBEDDING_MODEL`. Two supported options: `Qwen/Qwen3-Embedding-0.6B` (higher quality, heavier) and `intfloat/multilingual-e5-small` (lightweight). Both through `sentence-transformers`. Prefix handling per model (see Phase 3) |
| LLM | Gemini, Groq or OpenAI through one wrapper |
| PDF/HTML parsing | `pymupdf`, `beautifulsoup4`, `requests`; OCR fallback `pytesseract` with `ben` language data |
| UI | `streamlit` |
| Config | `python-dotenv`, `pydantic-settings` |
| Tests | `pytest` |

## 4. Repository Layout

```
AgriRAG-BD/
  data/
    raw/                # downloaded PDFs / HTML snapshots
    processed/          # cleaned text per document
    sources.csv         # url, title, publisher, language, crop, license note, retrieved_at
  index/                # persisted FAISS index + chunk metadata (committed so the app runs on clone)
  eval/
    questions.jsonl     # evaluation set
    run_eval.py
    results.md
  logs/
    queries.jsonl       # runtime logs (gitignored)
  src/
    config.py
    fetch_docs.py       # automated document discovery and download
    ingest.py           # parse, clean, chunk, tag, embed, index
    rag_chain.py        # retriever, prompt, grounded answer, abstain logic
    llm.py              # provider wrapper
    lang.py             # Bangla/English detection
    embeddings.py       # embedding model loader with per-model prefix handling
    limits.py           # per-session and daily query caps
  .streamlit/
    config.toml         # minimal, professional theme
  app.py
  tests/
  docs/architecture.md  # Mermaid diagram
  README.md
  requirements.txt
  .env.example
  .gitignore
```

## 5. Phases

### Phase 1: Project setup
- Create the repo structure, virtual environment, `requirements.txt`, `.env.example`, `.gitignore` (exclude `.env`, `logs/`, `data/raw/` large files if over size limits).
- Add `config.py` with settings for chunk size, overlap, top-k, abstain threshold, provider and model.

### Phase 2: Automated document acquisition (`fetch_docs.py`)
Codex discovers and downloads documents itself using web search and direct download.

Target corpus: 6 to 10 short documents, balanced across:
- Rice: cultivation practices, common diseases and pests (blast, sheath blight, brown planthopper), fertilizer management.
- Potato: cultivation, late blight, storage, seed management.
- Soil management: soil health, fertilizer recommendation, organic matter, salinity.

Preferred public sources (search these by name and verify each file is publicly downloadable):
- Bangladesh Rice Research Institute (BRRI) publications and Rice Knowledge Bank
- Bangladesh Agricultural Research Institute (BARI) potato and crop guides
- Department of Agricultural Extension (DAE) leaflets and Krishi information pages
- Soil Resource Development Institute (SRDI) soil and fertilizer guides
- FAO and IRRI open material on Bangladesh rice and potato, as an English fallback

Requirements:
- Aim for both Bangla and English documents. At least 2 Bangla documents.
- Prefer short guides, leaflets and FAQs over long reports. Cap each document at roughly 60 pages; if longer, ingest only relevant chapters.
- Save to `data/raw/` and log every item in `data/sources.csv` with URL, publisher, language, crop tag and retrieval date.
- If a URL fails, try the next candidate. If fewer than 4 documents are obtained, scrape publicly available HTML pages from the same institutions instead.

### Phase 3: Ingestion (`ingest.py`)
1. Parse PDFs with PyMuPDF; parse HTML with BeautifulSoup.
2. Bangla encoding check: many Bangla PDFs use legacy font encoding and extract as garbled text. Detect this (low proportion of valid Bangla Unicode characters, or mojibake patterns). If detected, rasterize pages and run Tesseract with `ben`. If OCR quality is still poor, drop that document and replace it.
3. Clean text: normalize Unicode (NFC), remove headers, footers and page numbers, fix hyphenation.
4. Chunk with `RecursiveCharacterTextSplitter`, about 600 to 800 characters, 100 overlap, with Bangla sentence separators (`।`, `?`, `!`, `.`) in the separator list.
5. Attach metadata to every chunk: `source_title`, `source_url`, `page`, `language`, `crop` (rice / potato / soil / general), `chunk_id`.
6. Embed with the configured model (`embeddings.py`), build the FAISS index, persist it to `index/` together with a metadata file. Store the model name in the index metadata and refuse to load an index built with a different model.
   - `multilingual-e5-small`: prefix documents with `passage: ` and queries with `query: `.
   - `Qwen3-Embedding-0.6B`: documents embedded without a prefix; queries use the instruction prompt `Instruct: Given an agricultural question in Bangla or English, retrieve relevant passages that answer it\nQuery: {query}`. Requires a recent `sentence-transformers` and `transformers`.
   - Normalize embeddings and use cosine similarity (inner product on normalized vectors) so the abstain threshold means the same thing across models. Calibrate the threshold separately for each model using the evaluation set.
   - Build and persist a separate index per model (`index/e5-small/`, `index/qwen3-0.6b/`).
7. Print a corpus summary: documents, chunks per crop and per language.

### Phase 4: RAG chain (`rag_chain.py`, `llm.py`, `lang.py`)
- Detect query language by Bangla Unicode range ratio; answer in the same language.
- Retrieve top-k (default 5) with optional crop filter inferred from keywords or chosen in the UI. Cross-lingual retrieval must work: a Bangla query can match English chunks and the reverse.
- Prompt template with strict **cite or abstain** behavior:
  - Answer only from the provided context.
  - Cite sources inline as `[1]`, `[2]` mapped to retrieved chunks.
  - If the context does not support an answer, reply that the documents do not cover it and do not guess.
  - Answer in the user's language.
- Confidence: computed from retrieval, not self-reported by the LLM. Use the top similarity score and the margin to the k-th score, mapped to High / Medium / Low. Below the abstain threshold, skip the LLM call and return the abstain message.
- Output object: `answer`, `citations` (title, page, URL, snippet), `confidence`, `abstained`, `latency` (retrieval ms, generation ms, total ms).
- Log each query to `logs/queries.jsonl`.
- Handle API errors, rate limits and timeouts with retries and a clear user message.

### Phase 5: Streamlit app (`app.py`)
- Chat interface with language-agnostic input.
- Sidebar: crop filter, top-k slider, provider display, corpus statistics.
- Each answer shows: text with inline citations, confidence badge, latency breakdown, and a "Sources" expander listing retrieved chunks with title, page, link and snippet.
- Sample prompts (clickable): at least 3 Bangla and 3 English, including one out-of-scope question that should trigger abstention.
- Clean, minimal, professional styling. No decorative colours.

### Phase 6: Evaluation (`eval/`)
- Build `questions.jsonl` with about 24 questions generated from the downloaded documents: balanced across rice, potato, soil; Bangla and English; plus 4 out-of-scope questions. Each has an expected source document.
- `run_eval.py` reports:
  - Retrieval hit@k (expected source appears in top-k), by language
  - Citation validity (every cited ID exists in retrieved set)
  - Abstention precision on out-of-scope questions
  - Mean and p95 latency
- Run the full evaluation for both embedding models and add a side-by-side comparison: hit@k by language, cross-lingual hit@k (Bangla query to English source and the reverse), abstention precision, mean and p95 retrieval latency, and index load time.
- Choose the default `EMBEDDING_MODEL` from the measured results and the deployment target (Phase 9), and state the reasoning in the README.
- Write results to `eval/results.md` and a summary table in the README. Report numbers honestly, including weaknesses.

### Phase 7: Tests
- `pytest` for: language detection, Bangla garble detection, chunk metadata presence, abstain path (mock LLM), citation mapping, config loading.
- Run all tests and fix failures.

### Phase 8: Documentation and publishing
- `docs/architecture.md` with a Mermaid diagram: sources, fetch, parse/OCR, chunk, embed, FAISS, retriever, grounded prompt, LLM, cited answer, log.
- Capture 2 to 3 app screenshots automatically (headless browser, e.g. Playwright) into `docs/images/`, including one Bangla query and one abstention.
- `README.md` sections: overview, features, architecture diagram, screenshots, quick start (clone, install, add key, run), corpus and sources table, evaluation results, limitations, future work.
- Initialize git, make clean logical commits, create the GitHub repository and push if authentication is available; otherwise leave the repo committed locally and state what remains.

### Phase 9: Deployment and live demo
GitHub Pages cannot run a Python app, so the demo is hosted on a free platform and linked from the GitHub repo and the GitHub Pages portfolio.

- **Target selection:**
  - Hugging Face Spaces (Streamlit SDK, free CPU tier): default if the Qwen3 model is chosen, since it needs more memory.
  - Streamlit Community Cloud: use if `multilingual-e5-small` is chosen, since its memory limit is small.
- Prepare deployment files: pinned `requirements.txt`, `packages.txt` if system packages are needed, Space `README.md` front matter if using Hugging Face, and `.streamlit/config.toml`.
- Ship the committed `index/` for the default model only, so the deployed app never re-ingests. Keep the index small enough for repo limits (use Git LFS only if required).
- Secrets: read the API key from the platform's secrets setting. Never put it in the repo. Codex documents which secret names to set and, if the platform CLI or token is available in the environment, configures them; otherwise it lists the exact secret names in the README.
- Cost protection (`limits.py`): per-session query cap, a global daily cap, input length limit, and a friendly message when a cap is hit. Log caps being hit.
- Cache the embedding model and index load with `st.cache_resource` to keep startup fast.
- Smoke test the deployed app with one Bangla and one English query, and record the result.
- Add the live demo link and a badge to the README. Add an entry for the project to the portfolio site's project list if that repository is accessible; otherwise provide the entry text in the final summary.

## 6. Acceptance Criteria

- `streamlit run app.py` works on a fresh clone after installing requirements and adding an API key; the committed index loads without re-ingestion.
- The embedding model is configurable and the README contains a measured comparison of both options.
- The app is deployed (or deployment is fully prepared with exact remaining steps stated), has query caps, and the live link is in the README.
- Bangla and English questions return grounded answers with visible citations.
- Out-of-scope questions are abstained, not answered.
- Confidence and latency are displayed and logged.
- Evaluation report and tests are present and passing.
- README is complete with diagram, screenshots and honest results.
- No secrets in the repository or its history.

## 7. Known Risks and Handling

| Risk | Handling |
|---|---|
| Bangla PDFs with legacy encoding extract as garbage | Detect, OCR with Tesseract `ben`, or replace the document |
| Documents unavailable or moved | Try alternate publisher or HTML pages; log failures |
| Weak Bangla retrieval | Switch embedding model to `bge-m3`; adjust chunk size; re-run eval |
| LLM answers outside context | Strict prompt, abstain threshold, citation validation in eval |
| Free-tier rate limits | Retry with backoff; cache responses for eval runs |
| Qwen3 model too heavy for the host | Deploy on Hugging Face Spaces, or fall back to `multilingual-e5-small`; decide from the evaluation results |
| Public demo drains API quota | Per-session and daily caps in `limits.py`; input length limit |
| Index built with a different model than the one loaded | Store model name in index metadata and fail fast on mismatch |
| Licensing of source documents | Store only public documents, keep attribution in `sources.csv` and README |

## 8. Final Deliverable Summary (Codex prints at the end)

- List of documents ingested (title, language, crop)
- Chunk and index statistics
- Evaluation results table
- Repository status and any step that could not be completed
