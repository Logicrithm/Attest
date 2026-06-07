import { useState, useRef, useCallback } from 'react'
import { analyzeText, extractText } from './api'
import { BAND_LABELS, BAND_ICONS, needsReview, scoreToBand } from './utils'
import './App.css'

/**
 * useEditTracker — records keystroke and paste events as the user works,
 * building an EditHistory object matching contracts.py's schema:
 *   { events: [{ type: "keystroke"|"paste", chars: int, t: int }], edit_time_sec: int }
 *
 * This is the moat: it lets the process-evidence engine distinguish
 * typed-from-scratch vs pasted content.
 */
function useEditTracker() {
  const events = useRef([])
  const startTime = useRef(null)
  const prevLength = useRef(0)

  const reset = useCallback(() => {
    events.current = []
    startTime.current = null
    prevLength.current = 0
  }, [])

  const recordEvent = useCallback((newText, isPaste) => {
    const now = Date.now()
    if (startTime.current === null) {
      startTime.current = now
    }
    const charDelta = newText.length - prevLength.current
    prevLength.current = newText.length

    if (charDelta > 0) {
      const tSec = Math.round((now - startTime.current) / 1000)
      events.current.push({
        type: isPaste ? 'paste' : 'keystroke',
        chars: charDelta,
        t: tSec,
      })
    }
  }, [])

  const buildHistory = useCallback(() => {
    if (events.current.length === 0) return null
    const editTimeSec = startTime.current
      ? Math.round((Date.now() - startTime.current) / 1000)
      : 0
    return {
      events: [...events.current],
      edit_time_sec: editTimeSec,
    }
  }, [])

  return { recordEvent, buildHistory, reset }
}


function App() {
  const [text, setText] = useState('')
  const [sourceType, setSourceType] = useState('paste')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [hoveredSection, setHoveredSection] = useState(null)
  const [uploadedFile, setUploadedFile] = useState(null)

  // Edit history tracker — this activates the moat
  const { recordEvent, buildHistory, reset: resetTracker } = useEditTracker()
  // Track whether a paste event is happening right now
  const isPasting = useRef(false)

  const handlePaste = useCallback(() => {
    isPasting.current = true
  }, [])

  const handleTextChange = useCallback((e) => {
    const newText = e.target.value
    const pasteHappened = isPasting.current
    isPasting.current = false

    recordEvent(newText, pasteHappened)
    setText(newText)
  }, [recordEvent])

  const handleAnalyze = async () => {
    if (!text.trim()) return
    setLoading(true)
    setError(null)
    setResult(null)
    try {
      // Build history from tracked events (activates the moat)
      const history = buildHistory()
      // If we have edit history, this is editor_integration
      const effectiveSourceType = history ? 'editor_integration' : sourceType
      const data = await analyzeText(text, effectiveSourceType, history)
      setResult(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploadedFile(file)
    setSourceType('upload')
    resetTracker()
    setText('Extracting text...')
    try {
      const extractedText = await extractText(file)
      setText(extractedText)
    } catch (err) {
      setText('')
      setError(`Failed to read file: ${err.message}`)
    }
  }

  const handleDrop = async (e) => {
    e.preventDefault()
    const file = e.dataTransfer.files?.[0]
    if (!file) return
    setUploadedFile(file)
    setSourceType('upload')
    resetTracker()
    setText('Extracting text...')
    try {
      const extractedText = await extractText(file)
      setText(extractedText)
    } catch (err) {
      setText('')
      setError(`Failed to read file: ${err.message}`)
    }
  }

  const resetAnalysis = () => {
    setResult(null)
    setError(null)
    setText('')
    setUploadedFile(null)
    setSourceType('paste')
    resetTracker()
  }

  return (
    <div className="app-container">
      {/* Header */}
      <header className="app-header">
        <div className="app-logo">
          <div className="app-logo-icon">🛡</div>
          <h1 className="app-title">Attest</h1>
        </div>
        <p className="app-subtitle">Authorship Risk Assessment</p>
      </header>

      <main className="app-main">
        {/* Disclaimer — always visible */}
        <div className="disclaimer-bar" id="disclaimer">
          <span className="disclaimer-icon">⚠️</span>
          <span>This is a risk assessment, not proof. Results indicate likelihood, not certainty.</span>
        </div>

        {/* Input Section */}
        {!result && !loading && (
          <section className="input-section glass-card" id="input-section">
            <div className="section-header">
              <div className="section-icon">📝</div>
              <div>
                <div className="section-title">Analyze Text</div>
                <div className="section-subtitle">Type directly to build edit history (the moat), or paste/upload</div>
              </div>
            </div>

            {/* Source Type Selector */}
            <div className="source-selector" id="source-selector">
              {[
                { key: 'paste', icon: '📋', label: 'Paste' },
                { key: 'upload', icon: '📁', label: 'Upload' },
              ].map(({ key, icon, label }) => (
                <button
                  key={key}
                  className={`source-btn ${sourceType === key ? 'active' : ''}`}
                  onClick={() => { setSourceType(key); resetTracker(); setText(''); setUploadedFile(null); }}
                  id={`source-${key}`}
                >
                  {icon} {label}
                </button>
              ))}
            </div>

            {/* Text Input or File Upload */}
            {sourceType === 'upload' ? (
              <div>
                <div
                  className={`file-upload-zone`}
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={handleDrop}
                  onClick={() => document.getElementById('file-input').click()}
                  id="upload-zone"
                >
                  <span className="upload-icon">📄</span>
                  <span className="upload-text">Drop a file here or click to browse</span>
                  <span className="upload-hint">Supports .txt, .docx, .pdf</span>
                  <input
                    type="file"
                    id="file-input"
                    accept=".txt,.docx,.pdf"
                    onChange={handleFileUpload}
                    style={{ display: 'none' }}
                  />
                </div>
                {uploadedFile && (
                  <div className="file-info">
                    <span>📎</span>
                    <span className="file-name">{uploadedFile.name}</span>
                    <button className="clear-file" onClick={() => { setUploadedFile(null); setText('') }}>✕</button>
                  </div>
                )}
                {text && (
                  <textarea
                    className="text-input"
                    value={text}
                    readOnly
                    style={{ marginTop: 'var(--space-md)', minHeight: '100px', opacity: 0.7 }}
                  />
                )}
              </div>
            ) : (
              <textarea
                className="text-input"
                id="text-input"
                placeholder="Type here to build edit history (moat), or paste text…"
                value={text}
                onChange={handleTextChange}
                onPaste={handlePaste}
              />
            )}

            {/* Footer with char count + analyze button */}
            <div className="input-footer">
              <span className="char-count">{text.length.toLocaleString()} characters</span>
              <button
                className="btn btn-primary"
                onClick={handleAnalyze}
                disabled={!text.trim()}
                id="analyze-btn"
              >
                🔍 Analyze
              </button>
            </div>
          </section>
        )}

        {/* Loading State */}
        {loading && (
          <div className="loading-overlay glass-card">
            <div className="loading-spinner"></div>
            <div className="loading-text">Analyzing document…</div>
            <div className="loading-subtext">Running signal providers and scoring</div>
          </div>
        )}

        {/* Error State */}
        {error && (
          <div className="error-banner">
            <span className="error-icon">⚠️</span>
            <div className="error-message">
              <strong>Analysis failed.</strong> {error}
            </div>
          </div>
        )}

        {/* Results */}
        {result && (
          <div className="results-container" id="results">
            {/* Risk Band Card */}
            <div className="glass-card risk-band-card" data-band={result.risk_band} id="risk-band-card">
              <div className="risk-band-label" data-band={result.risk_band}>
                {BAND_ICONS[result.risk_band]} {BAND_LABELS[result.risk_band]}
              </div>
              <h2 className="risk-band-title">{BAND_LABELS[result.risk_band]}</h2>
              <p className="risk-band-guess">{result.label_guess}</p>

              {/* Confidence Bar */}
              <div className="confidence-bar-container">
                <span className="confidence-bar-label">Evidence Strength</span>
                <div className="confidence-bar-track">
                  <div
                    className="confidence-bar-fill"
                    style={{ width: `${Math.round(result.confidence * 100)}%` }}
                  />
                </div>
              </div>

              {/* Review Manually CTA for high / very_high */}
              {needsReview(result.risk_band) && (
                <div className="review-cta" id="review-cta">
                  <button className="btn btn-danger" id="review-btn">
                    🔎 Review Manually
                  </button>
                </div>
              )}
            </div>

            {/* Reasons Panel */}
            <div className="glass-card" id="reasons-panel">
              <div className="section-header">
                <div className="section-icon">💡</div>
                <div>
                  <div className="section-title">Assessment Reasons</div>
                  <div className="section-subtitle">Why this risk band was assigned</div>
                </div>
              </div>
              <ul className="reasons-list">
                {result.reasons.map((reason, i) => (
                  <li key={i} className="reason-item">
                    <span className="reason-icon">→</span>
                    {reason}
                  </li>
                ))}
              </ul>
            </div>

            {/* Signal Panels: Provenance + Process Evidence */}
            <div className="signal-panels">
              {/* Provenance Panel */}
              <div className="glass-card signal-panel" id="provenance-panel">
                <div className="section-header">
                  <div className="section-icon">🔏</div>
                  <div>
                    <div className="section-title">Provenance</div>
                    <div className="section-subtitle">Watermarks & credentials</div>
                  </div>
                </div>
                <div className="signal-detail">
                  <span className="detail-label">Status</span>
                  <span className={`signal-status ${result.provenance?.found ? 'found' : 'not-found'}`}>
                    {result.provenance?.found
                      ? `● ${result.provenance.type === 'ai_watermark' ? 'AI watermark detected' : 'Human credential found'}`
                      : '○ No watermark detected'}
                  </span>
                </div>
                <div className="signal-detail">
                  <span className="detail-label">Note</span>
                  <span className="detail-value" style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                    Absence does not imply human authorship
                  </span>
                </div>
              </div>

              {/* Process Evidence Panel */}
              <div className="glass-card signal-panel" id="process-evidence-panel">
                <div className="section-header">
                  <div className="section-icon">📊</div>
                  <div>
                    <div className="section-title">Process Evidence</div>
                    <div className="section-subtitle">How the document was built</div>
                  </div>
                </div>
                <div className="signal-detail">
                  <span className="detail-label">Edit History</span>
                  <span className="detail-value">
                    {result.process_evidence?.has_history ? '✓ Available' : '✗ Not available'}
                  </span>
                </div>
                {result.process_evidence?.has_history && (
                  <>
                    <div className="signal-detail">
                      <span className="detail-label">Paste Ratio</span>
                      <span className="detail-value">
                        {(result.process_evidence.paste_ratio * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="signal-detail">
                      <span className="detail-label">Edit Time</span>
                      <span className="detail-value">
                        {Math.round(result.process_evidence.total_edit_time_sec / 60)} min
                      </span>
                    </div>
                    <div className="signal-detail">
                      <span className="detail-label">Largest Paste</span>
                      <span className="detail-value">
                        {result.process_evidence.largest_paste_chars.toLocaleString()} chars
                      </span>
                    </div>
                  </>
                )}
                <div className="signal-detail">
                  <span className="detail-label">Doc Length</span>
                  <span className="detail-value">
                    {(result.process_evidence?.doc_length_chars || text.length).toLocaleString()} chars
                  </span>
                </div>
              </div>
            </div>

            {/* Section Heatmap */}
            {result.section_scores && result.section_scores.length > 0 && (
              <div className="glass-card" id="heatmap-panel">
                <div className="section-header">
                  <div className="section-icon">🗺️</div>
                  <div>
                    <div className="section-title">Section Heatmap</div>
                    <div className="section-subtitle">Per-section model-likeness signal (soft, not a verdict)</div>
                  </div>
                </div>
                <div className="heatmap-container">
                  {result.section_scores.map((sec, i) => {
                    const band = scoreToBand(sec.score)
                    return (
                      <div
                        key={sec.id}
                        className="heatmap-section"
                        data-risk={band}
                        onMouseEnter={() => setHoveredSection(sec.id)}
                        onMouseLeave={() => setHoveredSection(null)}
                        id={`heatmap-${sec.id}`}
                      >
                        <div className="section-label">{sec.id}</div>
                        <div className="section-band">{BAND_LABELS[band]}</div>
                        {hoveredSection === sec.id && (
                          <div className="heatmap-tooltip">
                            {sec.id} — Signal: {BAND_LABELS[band]} (soft indicator only)
                          </div>
                        )}
                      </div>
                    )
                  })}
                </div>
              </div>
            )}

            {/* Statement — always visible on results */}
            <div className="disclaimer-bar" id="results-disclaimer">
              <span className="disclaimer-icon">⚠️</span>
              <span>{result.statement}</span>
            </div>

            {/* New Analysis */}
            <div className="new-analysis-bar">
              <button className="btn btn-outline" onClick={resetAnalysis} id="new-analysis-btn">
                ↩ New Analysis
              </button>
            </div>
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="app-footer">
        <p>Attest v0.2.1 — Authorship Risk Assessment. Not proof. Not certainty.</p>
      </footer>
    </div>
  )
}

export default App
