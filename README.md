# Pubmed: Biomedical Literature gathering tool with Knowledge Graph Toolkit and Candidates Extraction

Pubmed is a Python toolkit for building reproducible biomedical literature corpora from PubMed/PMC and preparing them for in-silico drug-discovery knowledge extraction. It covers PubMed search and metadata retrieval, Open Access full-text download from PMC, local SQLite persistence, and a biomedical knowledge-graph layer, together with candidate-sentence extraction for relation mining.
## Table of Contents
* [Requirements](#requirements)
* [Installation](#installation)
* [Repository Layout](#repository-layout)
* [Corpus Builder](#corpus-builder)
* [Full-Text Tools](#full-text-tools)
* [Database](#database)
* [Knowledge Graph](#knowledge-graph)
* [Outputs](#outputs)
* [License](#license)

## Requirements
To make sure that you are able to work on this repository you need to:

1. Download the required libraries:
   ```bash
   pip install requests
   ```
2. Setup the .env file:
   ```bash
    touch .env
   ```

3. Make sure to add your email to the .env file:

    Example:
    ```
    EMAIL=@example.com
    ```
NCBI services expect a contact e-mail in request headers, so if there is a valid email the `get_env.py` loads the `.env` file into the process environment.
## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/Maxifunny/Pubmed.git
   ```
   ```bash
   cd Pubmed
   ```
2. Ensure you have Python 3.10 or higher installed:
   ```bash
   python --version
   ```
   





## Repository Layout

| Module | Role |
|--------|------|
| `corpus.py` | User interactive corpus builder |
| `pubmed.py` | Pubmed search and metadata fetching |
| `pmc.py` | PMC full-text download|
| `retry_failures.py` | Retrying the failed full-text downloads |
| `rebuild_text.py` | Rebuilding `article.txt` from stored `article.xml` |
| `database.py` | SQLite schema with article/search/failure functions, creates (`pubmed.db`) |
| `sync_database.py` | Syncing local articles into the database |
| `get_env.py` | `.env` loader |
| `knowledge_graph_v41.py` | Knowledge-graph schema |
| `extract_candidates_v41.py` | Candidate-sentence extraction for relation mining |
| `populate_kg_v41.py` | Rule-based population of entities, relations, assertions, and activities |

## Corpus Builder

Execute the builder:

```bash
python corpus.py
```

User input:
* PubMed query string
* (Optional) Start or End publication year
* Maximum number of records
* PMC Open Access full text only restriction


Pipeline steps:

1. Build the final PubMed query and retrieve PMIDs via E-utilities.
2. Register the search in `searches`.
3. Fetch metadata in batches and update or insert rows into `articles`.
4. Attempt full-text download when a PMCID is available; log failures to `download_failures`.
5. Print run statistics and database-wide coverage.

## Full-Text Tools

### Single-article download

```bash
python pmc.py
```
Prompts for a PMID and downloads full text when PMC access is available.
### Retry failed downloads

```bash
python retry_failures.py
```

Revisits failed records that still lack full text.
### Local text maintenance

#### Rebuilding article

```bash
python rebuild_text.py
```

`rebuild_text.py` regenerates `article.txt` from `article.xml` under `articles/PMC*/`.

#### Syncing Database


```bash
python sync_database.py
```
`sync_database.py` writes those texts back into `articles.full_text` in SQLite.

## Database

Initialize or inspect the article database:

```bash
python database.py
```
Creates tables if missing and prints counts (total articles, PMC-linked articles, full-text articles). Foreign keys are enabled on every connection.

Main tables:
* `articles` — PMID, PMCID, DOI, title, authors, journal, year, abstract, full text, license
* `searches` — query parameters and retrieval progress
* `download_failures` — failed metadata and full-text attempts

## Knowledge Graph
### Schema

```bash
python knowledge_graph_v41.py
```

Creates the graph tables in `pubmed.db` and prints entity/relation/assertion/activity counts.

Design:

**ENTITY → RELATION → ASSERTION → ACTIVITY**

Controlled vocabularies include entity types, relation types, and activity types.

### Candidate sentences

```bash
python extract_candidates_v41.py
```

Scans a selected article's full text for drug-discovery cue phrases and activity mentions. It only ranks and prints candidate sentences for manual or downstream extraction.

### Populate graph

```bash
python populate_kg_v41.py
```

Prompts for a PMID (Enter = all articles with full text). Ensures graph tables exist, builds a protein lexicon from corpus contexts, then extracts compound–activity–target facts from quantitative candidate sentences and writes them into the knowledge graph (entities, mentions, relations, assertions, activities). Articles already covered by prior assertions are skipped.

## Outputs

* `pubmed.db` — SQLite store for articles, searches, failures, and  graph tables.
* `articles/PMC*/` — local full-text artefacts (`article.xml`, `article.txt`).

## License

MIT License © 2026 Maksymilian Mieszkowski, Paweł Weichbroth