<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:070D0F,50:174A48,100:D4B475&height=230&section=header&text=MEDICAL%20RAG&fontSize=64&fontColor=FFFFFF&fontAlignY=38&animation=fadeIn&desc=CLINICAL%20AI%20%2F%20RETRIEVAL%20ENGINEERING&descSize=16&descAlignY=63" width="100%" alt="Medical RAG — Clinical AI / Retrieval Engineering" />

# Medical RAG — Pharma Control AI

### Evidence first. Intelligence second.

**A four-way retrieval-augmented generation research platform for exploring pharmaceutical labeling, knowledge graphs, and evidence-grounded language model responses.**

[![Python](https://img.shields.io/badge/Python-070D0F?style=for-the-badge&logo=python&logoColor=94D2BD)](https://www.python.org/)
[![Gemini](https://img.shields.io/badge/Gemini-070D0F?style=for-the-badge&logo=googlegemini&logoColor=A78BFA)](https://ai.google.dev/)
[![Qdrant](https://img.shields.io/badge/Qdrant-070D0F?style=for-the-badge&logoColor=D4B475)](https://qdrant.tech/)
[![Hugging Face](https://img.shields.io/badge/Sentence%20Transformers-070D0F?style=for-the-badge&logo=huggingface&logoColor=FFD21E)](https://www.sbert.net/)
[![NetworkX](https://img.shields.io/badge/NetworkX-070D0F?style=for-the-badge&logoColor=A78BFA)](https://networkx.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-070D0F?style=for-the-badge&logo=streamlit&logoColor=FF4B4B)](https://streamlit.io/)
[![Docker](https://img.shields.io/badge/Docker-070D0F?style=for-the-badge&logo=docker&logoColor=2496ED)](https://www.docker.com/)

[![Stars](https://img.shields.io/github/stars/gothicdream/-Medical-RAG?style=flat-square&color=D4B475&labelColor=070D0F)](https://github.com/gothicdream/-Medical-RAG/stargazers)
[![Forks](https://img.shields.io/github/forks/gothicdream/-Medical-RAG?style=flat-square&color=94D2BD&labelColor=070D0F)](https://github.com/gothicdream/-Medical-RAG/forks)
[![Last commit](https://img.shields.io/github/last-commit/gothicdream/-Medical-RAG?style=flat-square&color=D4B475&labelColor=070D0F)](https://github.com/gothicdream/-Medical-RAG/commits/main/)
![Status](https://img.shields.io/badge/status-research%20prototype-A78BFA?style=flat-square&labelColor=070D0F)

[Overview](#01--overview) · [Architecture](#03--architecture) · [Benchmark](#06--evaluation) · [Setup](#08--getting-started) · [Dashboard](#09--dashboard) · [Roadmap](#11--roadmap)

</div>

---

## 01 / Overview

What happens when one question is answered by four different retrieval strategies?

**Medical RAG** is a comparative AI engineering project that investigates how semantic search, keyword retrieval and structured relationships contribute to pharmaceutical question answering. Rather than relying on a language model's internal knowledge alone, the system retrieves evidence from a curated document collection and compares responses generated from different evidence sets.

The application, branded **Pharma Control AI**, combines a custom Streamlit interface with a modular Python backend. It is intended for research, learning and demonstration, not clinical use.

<div align="center">

| `04` | `384` | `03` | `60` |
| :---: | :---: | :---: | :---: |
| Compared strategies | Embedding dimensions | Guardrail layers in design | RRF constant |

<sub>Architecture and configuration values, not measured model performance.</sub>

</div>

## 02 / Core capabilities

| Capability | Engineering approach |
| :--- | :--- |
| 🧬 **Dense retrieval** | Local sentence embeddings searched against an embedded Qdrant collection. |
| 🔎 **Hybrid retrieval** | Semantic and BM25 candidate rankings combined with Reciprocal Rank Fusion. |
| 🕸️ **Graph RAG** | Relationship retrieval using a NetworkX clinical knowledge graph. |
| ✦ **Combined Tri-Fusion** | Hybrid document evidence and graph facts brought together for generation. |
| 🛡️ **Guardrails** | Input screening, a structured evidence container for the combined path, and response checks. |
| 📊 **Four-way comparison** | Inspect evidence, retrieval timing, heuristic quality metrics and comparative scores. |
| ⚡ **Generation modes** | One structured Gemini request or four separate generation calls. |
| 🖥️ **Interactive dashboard** | A dark clinical research cockpit built in Streamlit. |
| 📦 **Containerization** | Docker configuration for indexing and serving the application. |

## 03 / Architecture

### From pharmaceutical documents to comparable AI answers

```mermaid
flowchart TD
    subgraph OFFLINE[Offline knowledge preparation]
        A[Pharmaceutical label PDFs] --> B[Page extraction and cleaning]
        B --> C[Section-aware chunking]
        C --> D[Processed chunks JSON]
        D --> E[MiniLM embeddings]
        E --> F[(Local Qdrant)]
        D --> G[BM25 index]
        D --> H[Structured graph extraction]
        H --> I[(NetworkX graph data)]
    end
    subgraph ONLINE[Online four-way comparison]
        Q[Research question] --> S[Input screening and risk triage]
        S -->|Blocked| X[Warning]
        S -->|Accepted| V[Vanilla vector RAG]
        S -->|Accepted| Y[Hybrid RAG]
        S -->|Accepted| Z[Graph RAG]
        F --> V
        F --> Y
        G --> Y
        I --> Z
        Y --> T[Combined Tri-Fusion]
        Z --> T
        T --> R[Structured evidence boundary]
        V --> L[Gemini generation]
        Y --> L
        Z --> L
        R --> L
        L --> O[Output checks and scoring]
        O --> U[Streamlit comparison dashboard]
    end
    classDef source fill:#173E40,stroke:#94D2BD,color:#FFFFFF
    classDef fusion fill:#514329,stroke:#D4B475,color:#FFFFFF
    classDef graph fill:#30264D,stroke:#A78BFA,color:#FFFFFF
    class A,C,D,E,F,G,V,Y source
    class H,I,Z graph
    class T,R,L,U fusion
```

<sub>Overview based on the architecture guide and current <code>ClinicalComparisonEngine</code>. The benchmark app evaluates all four paths rather than selecting a single route.</sub>

### Existing detailed architecture diagram

[Open the repository's architecture SVG](./mermaid-diagram.svg) · [Read the engineering guide](./pharma_clinical_rag_architecture_guide.md)

## 04 / Knowledge base & ingestion

The project's engineering guide describes a corpus of four pharmaceutical labels: **Warfarin, Metformin, Aspirin and Ibuprofen**. It reports 121 pages, 446 processed chunks and a graph with 19 nodes and 19 edges. These are documented corpus figures; they have not been independently recounted here.

| Stage | Responsibility |
| :--- | :--- |
| Extraction | Obtain page-level text using PyPDF. |
| Cleaning | Normalize document formatting while preserving significant clinical terms and units. |
| Chunking | Carry section and page context into individual evidence chunks. |
| Embedding | Encode text into 384-dimensional vectors with `all-MiniLM-L6-v2`. |
| Indexing | Store vectors with metadata in the local `pharma_chunks` Qdrant collection. |
| Graph construction | Represent entities and their relationships as structured graph data. |

### Evidence record

Each document chunk includes its text and provenance metadata. The vector store preserves the following fields:

```text
text       → Retrieved label passage
drug       → Medication identifier
section    → Label section
page       → Source page reference
source     → Source document
```

This makes it possible to inspect where retrieved passages originated. A page reference alone does not establish that an answer is correct.

[Source documents](./Documents) · [Processed data](./data/processed) · [DailyMed](https://dailymed.nlm.nih.gov/)

## 05 / Retrieval engineering

### Four strategies. One research question.

| Strategy | Evidence | Purpose |
| :--- | :--- | :--- |
| **01 — Vanilla Vector RAG** | Dense semantic search | Baseline for conceptual similarity. |
| **02 — Hybrid RAG** | Dense + BM25 | Compare semantic retrieval with lexical matching. |
| **03 — Graph RAG** | Entity relationships | Investigate structured relationships. |
| **04 — Combined Tri-Fusion** | Hybrid chunks + graph triples | Evaluate complementary evidence sources. |

### Reciprocal Rank Fusion (RRF)

Dense and lexical search produce different scoring scales. RRF avoids directly averaging those scores by combining rank positions instead.

```math
\operatorname{RRF}(d) = \sum_{m \in \{\mathrm{dense},\mathrm{BM25}\}} \frac{1}{60 + \operatorname{rank}_m(d)}
```

The hybrid retriever defaults to **15 candidates from each search method** and returns the highest-ranked fused results (five by default). The four-way engine uses those five text results for its hybrid comparison. Graph evidence is retrieved separately.

### Generation modes

| Mode | How it works | Trade-off |
| :--- | :--- | :--- |
| Batched | One Gemini request with separate evidence blocks and a Pydantic output schema. | Fewer calls, but possible cross-strategy information leakage. |
| Isolated | Four Gemini requests, one per evidence set. | More calls and potentially higher latency or API cost; improved experimental separation. |

The configured generator is `gemini-2.5-flash`. Provider availability and API quotas may change.

## 06 / Evaluation

The comparison engine exposes several per-query diagnostic metrics. These are useful for exploring behavior, not for proving clinical accuracy.

| Metric | Interpretation in this implementation |
| :--- | :--- |
| Term coverage | Fraction of selected query terms found in the evidence text. |
| Hit@5 (named Recall@5 in code) | Binary indicator of whether at least one top-five item passes the lexical relevance rule. |
| Precision@5 | Fraction of five positions considered relevant by that rule. |
| MRR@5 | Reciprocal rank of the first item considered relevant. |
| Citation count | Detected citation-shaped strings, not verified factual entailment. |
| Retrieval latency | Measured retrieval-stage time in milliseconds. |
| Composite score | Weighted diagnostic score for side-by-side comparison. |

<div align="center">

| `40%` | `25%` | `20%` | `15%` |
| :---: | :---: | :---: | :---: |
| Term coverage | Structural bonus | Citation score | Guardrail score |

</div>

**Benchmark caveats:** Relevance is estimated from query-term overlap, rather than independently annotated ground truth. The structural bonus is strategy-dependent and favors the combined path by design. The combined top-five calculation takes hybrid results first, so graph evidence may be excluded from that metric. The dashboard also contains initial illustrative values. Neither those values nor the composite-score lift establish superiority on a validated test set.

A reproducible evaluation should use a labeled question set, equal evidence budgets, citation entailment checks, repeated latency runs and separate generation calls where practical.

## 07 / Technology stack & repository structure

| Layer | Technology |
| :--- | :--- |
| Language / runtime | Python 3.11 (Docker base image) |
| Document processing | PyPDF, LangChain Text Splitters |
| Embeddings | Sentence Transformers, all-MiniLM-L6-v2 |
| Dense storage | Qdrant local persistence |
| Sparse retrieval | rank-bm25 |
| Graph | NetworkX |
| Generation | Google Gen AI SDK, Gemini |
| Structured data | Pydantic |
| Interface | Streamlit, custom HTML/CSS/JS |
| Deployment | Docker, python-dotenv |

### Repository map

```text
-Medical-RAG/
├── Documents/                          # Source documents
├── SS/                                 # Dashboard screenshots
├── ingestion/                          # Document preparation
├── retrieval/
│   ├── embeddings.py                    # Text vectors
│   ├── vector_store.py                  # Qdrant indexing and search
│   ├── bm25.py                          # Lexical search
│   └── fusion.py                        # Reciprocal Rank Fusion
├── graph/                              # Knowledge graph modules
├── guardrails/
│   ├── input_guard.py                   # Input screening
│   ├── retrieval_guard.py               # Evidence boundary
│   └── output_guard.py                  # Response checks
├── agents/
│   └── comparison_engine.py            # Four-way benchmark orchestrator
├── data/processed/                      # Prepared knowledge artifacts
├── app.py                              # Streamlit entry point
├── Dockerfile                          # Container build
├── requirements.txt                    # Python dependencies
├── mermaid-diagram.svg                  # Existing architecture diagram
├── pharma_clinical_rag_architecture_guide.md
└── README.md                           # This document
```

<sub>Selected repository paths and modules, not an exhaustive inventory. Some internal paths are identified by the architecture guide or source imports.</sub>

## 08 / Getting started

### Prerequisites

- Python 3.11 recommended, Git and internet access for dependency/model downloads.
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).
- Prepared `data/processed/chunks.json` and the graph artifact described in the engineering guide (`clinical_graph.json`).

### Option A — Local Python environment

**1. Clone the repository.**

```bash
git clone https://github.com/gothicdream/-Medical-RAG.git
cd ./-Medical-RAG
python -m venv .venv
```

Activate the environment on Windows (PowerShell):

```powershell
.\.venv\Scripts\Activate.ps1
```

Or on Linux/macOS:

```bash
source .venv/bin/activate
```

**2. Correct the dependency manifest before installation.**

> [!IMPORTANT]
> The current `requirements.txt` has a malformed combined entry (`qdrant-client rank-bm25`) and duplicate dependency declarations. Remove the malformed entry and keep the separate, valid declarations for both packages. Review and consolidate duplicate requirements before installing.

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

**3. Configure credentials.**

Create a `.env` file in the project root:

```dotenv
GEMINI_API_KEY=your_key_here
```

The application also accepts `GOOGLE_API_KEY` or a key entered through its startup screen. Keep credentials out of Git and Docker build contexts. Add `.env`, `.venv/`, `qdrant_db/` and `__pycache__/` to your local ignore rules as appropriate.

**4. Build the local index.**

Confirm the prepared data files exist. If missing, consult the [ingestion pipeline documentation](./pharma_clinical_rag_architecture_guide.md) before proceeding.

```bash
python -m retrieval.vector_store
```

The indexing command recreates the configured collection by default. Back up any local index data you intend to retain.

**5. Start the dashboard.**

```bash
python -m streamlit run app.py
```

Open **http://localhost:8501** in your browser.

### Option B — Docker

After correcting the dependency manifest, verify that the prepared knowledge files exist. Exclude `.env`, `.git`, virtual environments and local caches in `.dockerignore` before building; the Dockerfile copies the project directory into the image.

```bash
docker build -t medical-rag .
docker run --rm -p 127.0.0.1:8501:8501 --env-file .env medical-rag
```

The existing Dockerfile builds the local vector collection during image creation and launches Streamlit on container port `8501`. Use only a local, trusted environment for experimentation. These commands are source-derived and have not been runtime-tested for this README.

## 09 / Dashboard

<div align="center">

### PHARMA CONTROL AI

**Obsidian · Teal · Champagne Gold · Lavender**

[![Dashboard screenshots](https://img.shields.io/badge/VIEW-DASHBOARD%20SCREENSHOTS-D4B475?style=for-the-badge&labelColor=070D0F&logo=github)](./SS)

</div>

The Streamlit application includes a visual comparison of retrieval approaches, a relationship topology, evidence inspection and metrics. Its dark interface is implemented with custom styling and interactive components.

**Suggested demonstration questions (document research only):**

- Which source sections discuss contraindications for Metformin?
- What evidence passages mention Warfarin and drug interactions?
- Which graph relationships are returned for Aspirin?

Compare the evidence across strategies, inspect the original label pages, and switch between batched and isolated generation modes. Do not use the output to make medication decisions.

## 10 / Safety, privacy & limitations

| Layer | Current approach | Limitation |
| :--- | :--- | :--- |
| Input | Pattern-based screening and risk triage | May miss novel attacks or block benign questions. |
| Retrieval | Structured evidence boundary for the combined pipeline | Delimiters are not a cryptographic or guaranteed security boundary. |
| Output | Pattern checks and citation requirements for high-risk queries | Citation detection is not source-level factual verification. |

The four-way engine reports output-check outcomes but returns raw generated answers in its result object. Do not assume every rejected answer is removed from every display or integration; enforce sanitization before any production presentation.

> [!WARNING]
> This is an educational research prototype, not a medically validated system or an FDA-approved clinical decision tool. It is not suitable for diagnosis, prescribing, treatment, emergency guidance or patient-specific recommendations. Consult qualified medical professionals and current official prescribing information. Do not enter protected health information or identifiable patient data; prompts and retrieved context are sent to the configured Gemini service. No regulatory compliance, zero-hallucination guarantee or production security certification is claimed.

## 11 / Roadmap

- [x] Local dense vector indexing
- [x] BM25 and reciprocal rank fusion
- [x] Graph and combined retrieval paths
- [x] Four-way generation and heuristic evaluation
- [x] Streamlit comparison application and Docker specification
- [ ] Clean and lock dependency versions; add reproducible build tests
- [ ] Create expert-reviewed relevance and answer evaluation datasets
- [ ] Verify citations against source text and enforce safe output rendering
- [ ] Evaluate retrieval quality with equal candidate and token budgets
- [ ] Add systematic prompt-injection and privacy tests
- [ ] Track dataset versions and source-label publication dates
- [ ] Add CI, observability and reproducible benchmark reports

## 12 / Documentation & contributions

| Resource | Link |
| :--- | :--- |
| Architecture and design decisions | [Engineering guide](./pharma_clinical_rag_architecture_guide.md) |
| Original architecture diagram | [Mermaid SVG](./mermaid-diagram.svg) |
| Interview preparation | [Interview questions PDF](./Pharma_Clinical_RAG_50_Interview_Questions.pdf) |
| Application screenshots | [Screenshot directory](./SS) |
| Report issues | [GitHub Issues](https://github.com/gothicdream/-Medical-RAG/issues) |

Contributions focused on retrieval quality, reproducibility, documentation and safety are welcome. Open an issue to discuss changes, then submit a focused pull request with relevant tests. Do not include API credentials or patient information.

No license file was visible at the repository root during this review. Check with the maintainers before redistributing code or bundled documents.

---

<div align="center">

### Built around evidence. Designed for exploration.

**Medical RAG / Pharma Control AI**

[![GitHub](https://img.shields.io/badge/GitHub-gothicdream-070D0F?style=for-the-badge&logo=github&logoColor=D4B475)](https://github.com/gothicdream)
[![Repository](https://img.shields.io/badge/Explore%20the-Repository-174A48?style=for-the-badge&logo=github)](https://github.com/gothicdream/-Medical-RAG)

<sub>Retrieval engineering · Graph intelligence · Responsible AI experimentation</sub>

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:D4B475,50:174A48,100:070D0F&height=120&section=footer" width="100%" alt="Medical RAG footer" />

</div>
