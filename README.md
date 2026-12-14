# Industrial Drone & Hardware Technical Manual Assistant

Project 3 · AeroVantage X9 · 50-page manual

This Python assistant retrieves manual passages from a persistent local ChromaDB collection and extracts a sentence with its PDF page. It uses no web lookup, external model, API key or hosted service.

## Local website

Use Python 3.12. Put the original PDF beside `web.py`. On macOS you can also leave the original file in Downloads and run `bash Start.command` from the project folder. The launcher creates a virtual environment, installs dependencies on first use and opens the website automatically. Keep the terminal open.

For manual setup on any platform, use the environment and dependency commands below, then run `python web.py --open`. Visit [localhost:8000](http://127.0.0.1:8000). Stop with Ctrl+C.

Type a question or select one of the five examples. Each request goes to the Python `answer()` function and the persistent local ChromaDB collection. The Copy button includes the page when available. The server listens on loopback only. No API key or .env file is needed. Run `python test_web.py` from a second terminal while the server is running to compare all five HTTP responses with the saved results.

## Command-line setup and assessment

Use Python 3.12. Place your assigned `aerovantage_x9_drone_manual_50p.pdf` beside `assistant.py`. The manual is marked confidential, so the PDF and the local index are excluded from Git.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python assess.py
python test_reload.py
python assistant.py "What is the maximum sustained wind speed?"
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. Run `python report.py` to regenerate the assessment and open `.x9/report.html` in a browser to view it. The JSON output is in [results.json](results.json).

```python
from assistant import answer

result = answer("What is the critical auto-land voltage?")
print(result["answer"], result["sources"])
```

## Architecture and workflow

### How the website answers a question

The browser gets sample questions from `GET /questions`. Selecting a sample and typing a new question both trigger the same search.

```mermaid
sequenceDiagram
    participant UI as Browser
    participant Web as Local server
    participant RAG as assistant.py
    participant DB as ChromaDB
    UI->>Web: POST /ask with question
    Web->>RAG: answer(question)
    RAG->>RAG: Normalize and embed the question
    RAG->>DB: Search by cosine distance
    DB-->>RAG: Up to 12 passages with pages and distances
    RAG->>RAG: Check evidence and select a sentence
    RAG-->>Web: Answer and source list
    Web-->>UI: JSON with answer and sources
```

### First run and index reuse

The PDF fingerprint and index version identify the local collection. On repeat launches, the server checks the PDF and reuses the saved vectors.

```mermaid
flowchart TD
    A["Check SHA-256 of the assigned PDF"] --> B{"Fingerprint matches?"}
    B -->|No| C["Stop and request the original PDF"]
    B -->|Yes| D{"Collection has records?"}
    D -->|Yes| E["Reuse saved vectors"]
    D -->|No| F["Extract 50 pages with PyMuPDF"]
    F --> G["Build 152 overlapping chunks with page numbers"]
    G --> H["Generate 4,096-dimensional vectors"]
    H --> I[("Save text, metadata and vectors in ChromaDB")]
    I --> J["Ready for questions"]
    E --> J
    classDef ready fill:#d6f5ed,stroke:#00786c,color:#103b43
    classDef warn fill:#fff1da,stroke:#b87318,color:#6a3a06
    class J,E ready
    class C warn
```

### How the assistant decides whether to answer

Each candidate must pass every check. For example, the wind limit is supported on page 44, while the manual provides no evidence about DJI leadership.

```mermaid
flowchart TD
    Q["Normalize question"] --> T{"Any searchable terms?"}
    T -->|Yes| R["Retrieve up to 12 nearest chunks"]
    R --> F["Exclude section headings and distances above 0.78"]
    F --> G["Require at least 2 shared terms and 55% query coverage"]
    G --> H["Require every number in the question to match"]
    H --> M{"Any passages left?"}
    M -->|Yes| S["Rank by coverage and cosine similarity"]
    S --> A["Return the best matching sentence and its page"]
    M -->|No| N["Return [not found] with an empty source list"]
    T -->|No| N
    classDef found fill:#d6f5ed,stroke:#00786c,color:#103b43
    classDef missing fill:#fff1da,stroke:#b87318,color:#6a3a06
    class A found
    class N missing
```

### Implementation details

1. **Ingestion.** Verify the assigned file by SHA-256. PyMuPDF reads each page, preserving one-based page numbers and removing running headers, footers and compliance boilerplate.
2. **Chunking.** Split on numbered clauses and bullet boundaries. Join wrapped lines and include the previous unit on the same page as overlap. Each of the 152 chunks stores its focal text, page and a stable ID.
3. **Embeddings.** Hash normalized tokens into 4,096-dimensional L2-normalized lexical vectors with scikit-learn. This handles number words and digits without a downloaded model.
4. **Storage.** ChromaDB PersistentClient stores vectors and text under `.x9/`. The collection name includes an index version and PDF fingerprint. Subsequent processes reuse the collection and embed only the question. The reload test blocks ingestion to verify reuse.
5. **Retrieval and answer generation.** Search the nearest 12 chunks by cosine distance. Filter weak matches using distance, token coverage and explicit numbers. Rank the remaining focal passages and extract the sentence sharing the most question terms. Return the page as a list. Without sufficient evidence return exactly `{"answer":"[not found]","sources":[]}`.
6. **Limitations.** Lexical similarity can miss paraphrases or accept related passages that do not fully answer a question. Check the cited page for context. The assessment checks required phrases and page numbers, and requires exact abstentions for unsupported questions.

## Assessment results

Expected values were read from the assigned manual. The actual text below comes from the executed assessment. Q2 and Q5 have no supporting passage.

### Q1. What does the diagnostic LED pattern of three rapid red flashes followed by two solid amber flashes indicate on the X9 flight controller?

**Expected** — Primary IMU Magnetometer Calibration Fault and Compass Interference Lockout (ERR_IMU_MAG_07), p. 12

**Generated** — 3 Rapid Red Flashes followed by 2 Solid Amber Flashes: Indicates a Primary IMU Magnetometer Calibration Fault and Compass Interference Lockout (Error Code ERR_IMU_MAG_07).

**Sources** `[12]` · **PASS**

![X9 web assistant Q1 — LED fault and error code on page 12](website-q1.png)

### Q2. Can the AeroVantage X9 be used for underwater sonar mapping at a depth of 50 metres?

**Expected** — [not found]

**Generated** — [not found]

**Sources** `[]` · **PASS**

![X9 web assistant Q2 — Underwater sonar mapping question with no supporting passage](website-q2.png)

### Q3. At what minimum per-cell voltage, in volts, does the X9 trigger a forced emergency Return-to-Home (RTH) landing?

**Expected** — 3.45 V per cell, p. 29

**Generated** — Stage 2 Forced Emergency Return-to-Home (RTH): Triggered automatically when any cell drops to a minimum threshold of 3.45 Volts per cell.

**Sources** `[29]` · **PASS**

![X9 web assistant Q3 — Emergency return voltage on page 29](website-q3.png)

### Q4. What is the maximum sustained wind speed at which the X9 is certified to operate safely?

**Expected** — 38 knots (70 km/h or 19.5 m/s), p. 44

**Generated** — The AeroVantage X9 is certified for safe industrial flight operations in maximum sustained wind speeds of 38 knots (equivalent to 70 km/h or 19.5 m/s).

**Sources** `[44]` · **PASS**

![X9 web assistant Q4 — Sustained wind limit on page 44](website-q4.png)

### Q5. Who is the current Chief Executive Officer of DJI Innovations?

**Expected** — [not found]

**Generated** — [not found]

**Sources** `[]` · **PASS**

![X9 web assistant Q5 — DJI leadership question with no supporting passage](website-q5.png)

## Execution screenshot

![Assessment output showing five passing cases](execution.png)
