# Attest — Authorship Risk Assessment

Attest is a Python-based risk assessment tool designed to evaluate the authorship of documents. It uses a combination of statistical analysis, process evidence tracking, and provenance checks to provide a confidence score and risk band indicating whether a document was likely authored by a human, an AI, or a mix of both.

**Disclaimer:** This tool provides a risk assessment, not absolute proof. 

## Architecture

The project is structured around a thin orchestrator (`app.py`) built with FastAPI, which delegates the core analysis to several specialized agents:

*   **Agent A (Ingestor - `ingest.py`):** Normalizes input text and parses edit history/metadata.
*   **Agent B (Scorer - `scoring.py`):** The pure decision engine. It takes signals from other agents and computes the final risk band and confidence.
*   **Agent C (Statistical - `statistical.py`):** Analyzes the text for statistical anomalies often found in AI-generated content (e.g., perplexity, burstiness).
*   **Agent D (Process Evidence - `process_evidence.py`):** Examines the editing history (e.g., typing speed, backspaces, copy-paste events) to look for human-like writing processes.
*   **Agent E (Provenance - `provenance.py`):** Checks the origin of the document (e.g., source type, metadata, known AI watermarks).
*   **Agent F (Dashboard):** A React-based frontend (located in the `dashboard/` directory) for interacting with the API.

## API Endpoints

*   `POST /analyze`: The main endpoint. Accepts a JSON payload with `text`, `source_type`, and optional `history`. Returns a comprehensive risk assessment.
*   `POST /extract`: A utility endpoint to extract plain text from uploaded files (`.txt`, `.docx`, `.pdf`).

## Setup and Installation

1.  **Clone the repository:**
    ```bash
    git clone <your-repo-url>
    cd Attest
    ```

2.  **Install dependencies:**
    It is recommended to use a virtual environment.
    ```bash
    pip install fastapi pydantic uvicorn langdetect python-docx PyPDF2
    # Install test dependencies if running tests
    pip install pytest
    ```

3.  **Run the API server:**
    ```bash
    uvicorn app:app --reload
    ```
    The API will be available at `http://127.0.0.1:8000`. You can view the interactive documentation at `http://127.0.0.1:8000/docs`.

## Running Tests

The project includes a comprehensive suite of unit and integration tests. Run them using pytest:

```bash
pytest
```
