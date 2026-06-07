/**
 * API client for the Attest /analyze endpoint.
 * Calls POST http://localhost:8000/analyze with CORS.
 *
 * Request shape:  { text: string, source_type: string, history?: EditHistory }
 * Response shape: ScoreResult (from contracts.py)
 */

const API_BASE = 'http://localhost:8000';

/**
 * Analyze text for authorship risk.
 * @param {string} text - The text to analyze
 * @param {string} sourceType - "paste" | "upload" | "editor_integration"
 * @param {object|null} history - Optional EditHistory object
 * @returns {Promise<ScoreResult>}
 */
export async function analyzeText(text, sourceType = 'paste', history = null) {
  const body = {
    text,
    source_type: sourceType,
  };

  if (history) {
    body.history = history;
  }

  const response = await fetch(`${API_BASE}/analyze`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(body),
  });

  if (!response.ok) {
    const errorText = await response.text().catch(() => 'Unknown error');
    throw new Error(
      `Analysis failed (HTTP ${response.status}): ${errorText}`
    );
  }

  return response.json();
}

/**
 * Extract text from a file upload (Word, PDF, TXT).
 * @param {File} file 
 * @returns {Promise<string>}
 */
export async function extractText(file) {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch(`${API_BASE}/extract`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const errorText = await response.text().catch(() => 'Unknown error');
    throw new Error(`Extraction failed (HTTP ${response.status}): ${errorText}`);
  }

  const data = await response.json();
  return data.text;
}
