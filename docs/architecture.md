# Architecture

```mermaid
flowchart LR
    A[BRRI / DAE / FAO / IRRI / Plantwise] --> B[Source fetcher]
    B --> C[PDF + HTML parser]
    C --> D{Bangla extraction valid?}
    D -- No --> E[Tesseract ben + eng OCR]
    D -- Yes --> F[Unicode cleanup]
    E --> F
    F --> G[Language-aware chunking + metadata]
    G --> H[Normalized multilingual embeddings]
    H --> I[(FAISS cosine index)]
    Q[Bangla or English question] --> R[Language + crop detection]
    R --> I
    I --> S{Similarity above threshold?}
    S -- No --> T[Grounded abstention]
    S -- Yes --> U[Strict context prompt]
    U --> V[Gemini / Groq / OpenAI]
    V --> W[Cited answer + confidence + latency]
    T --> X[(JSONL query log)]
    W --> X
```

The persisted manifest binds each index to its embedding model. Both document and query vectors are L2-normalized, so FAISS inner product is cosine similarity. Runtime confidence uses retrieval scores only; the model cannot award itself confidence.

