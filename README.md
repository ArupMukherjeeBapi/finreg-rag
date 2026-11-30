# finreg-rag

Question answering over public financial-regulation documents, where every answer
cites the page it came from, and the system refuses to answer when the sources do
not cover the question.

Built in public as a learning project. The core logic is hand written so that every
part can be debugged, measured and explained.

## Status

M3.1 to M3.5 done: hybrid retrieval and cited answers with refusal. Versioned index
snapshots (M3.6) and evaluation (M4) are next.
Full roadmap: [docs/architecture.md](docs/architecture.md#roadmap)

| Working today | Not built yet |
|---|---|
| PDF ingestion, 47 pages into 140 chunks with page numbers | Evaluation set and accuracy numbers |
| Keyword search (SQLite FTS5, BM25) | HTTP API, Docker, CI |
| Vector search (Mistral embeddings, Qdrant, 1024 dims) | Versioned index snapshots |
| Hybrid retrieval (reciprocal rank fusion) | Multi-step retrieval agent |
| Cited answers in JSON, with refusal on out-of-scope questions | |

## Example

Question: *How are big banks supervised?*
The phrase "big banks" appears in none of the 140 chunks; the document says
"significant institutions". In this run the keyword search ranked an unrelated
chunk (page 38) first, while the vector search ranked page 15 first, the page that
answers the question.

```json
{
  "answer": "Big banks in the euro area are supervised directly by the European Central Bank (ECB) as part of the Single Supervisory Mechanism (SSM). Specifically, the ECB is responsible for the direct supervision of around 120 groups, which together account for almost 85% of total banking assets in the euro area. This supervision is conducted by Joint Supervisory Teams (JSTs) comprising staff from both National Competent Authorities (NCAs) and the ECB, ensuring consistent application of high supervisory standards across these institutions [page 15].",
  "pages": [
    15
  ],
  "reason": null,
  "retrieved_pages": [
    43,
    38,
    15,
    44,
    13
  ]
}
```

Question: *What are the capital requirements for insurance companies?*
The document covers banking supervision only, so the system refuses rather than
inventing an answer.

```json
{
  "answer": null,
  "pages": [],
  "reason": "The provided sources do not mention capital requirements for insurance companies. The text focuses exclusively on banking supervision, credit institutions, and the Single Supervisory Mechanism (SSM) under the Capital Requirements Regulation (CRR) and Capital Requirements Directive (CRD IV).",
  "retrieved_pages": [
    26,
    35,
    24,
    11,
    47
  ]
}
```

Note the first answer: the JST sentence comes from page 13 but is cited as page 15.
See *Citation drift* under Known limitations.

## How it works

    PDF -> text per page -> chunks (1000 chars, 150 overlap, page kept)
        -> SQLite (text + FTS5 keyword index) and Qdrant (vectors)

    question -> keyword search + vector search -> reciprocal rank fusion
             -> prompt with page-labelled sources -> answer + page citations

Architecture, module boundaries and failure behaviour:
[docs/architecture.md](docs/architecture.md)

## Design decisions

Recorded as ADRs, each with its context, the decision and what it costs:

- [0001 All model calls go through one module](docs/adr/0001-provider-abstraction.md) — used to switch from Gemini to Mistral after capacity errors
- [0002 Modular monolith, not microservices](docs/adr/0002-modular-monolith.md)
- [0003 Versioned snapshots, deterministic chunk ids](docs/adr/0003-versioned-ingestion.md)
- [0004 SQLite as source of truth, Qdrant for vectors](docs/adr/0004-hybrid-sqlite-qdrant.md) — states plainly that SQLite with in-memory vectors would suffice at this corpus size

## Quickstart (Windows, PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env    # then fill in your own keys

python ingest.py          # PDF -> 140 chunks
python index_store.py     # build the SQLite keyword index
python qdrant_store.py    # embed chunks and upload vectors
python generate.py        # ask a question, get a cited answer
```

The source PDF is not committed. Download it with the URL in
[data/sources.md](data/sources.md), which also records its SHA256 and download date
so results can be tied to an exact version of the document.

## Source and attribution

Source document: *Guide to Banking Supervision*, European Central Bank,
September 2014. Used under the ECB's reuse terms, which require that the ECB be
cited as the source; author-named ECB Working Papers and Occasional Papers are
excluded because they need written permission. The quoted terms, URL and check
date are in [data/sources.md](data/sources.md).

## Known limitations

- Citation drift: an answer can merge claims from several retrieved chunks and cite
  only one page. Observed on "How are big banks supervised?", where the JST claim
  comes from page 13 while the answer cites only page 15. M4 adds a check that each
  cited page supports the claim attributed to it.
- Cosine similarity scores sit in a narrow band (0.819 for the best hit, 0.818 for
  a title page), so no absolute relevance threshold is used.
- PDF extraction produces occasional broken words ("JS Ts", "conducte d"). This
  affects every retrieval method equally and will be measured in M4 before being
  repaired.
- Chunk `start` offsets are recorded before whitespace stripping, so they are
  approximate: enough for page-level citation, not for exact passage highlighting.
- PDF page numbers differ from the printed page numbers; citations refer to PDF pages.
- Repeated page headers are not stripped yet; impact on retrieval will be measured first.
- The keyword index and the Qdrant collection are rebuilt in place on each run.
  Versioned snapshots land in M3.6.

## Provider note

Embeddings and generation run on Mistral (EU-based). All model calls go through
`llm.py`, so changing provider is a one-file change.

## Licence

MIT. See [LICENSE](LICENSE).
