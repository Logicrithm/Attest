/**
 * Utility helpers for risk band display.
 */

/** Map risk_band string to human-readable display label */
export const BAND_LABELS = {
  low: 'Low Risk',
  mixed: 'Mixed Signals',
  high: 'High Risk',
  very_high: 'Very High Risk',
};

/** Map risk_band to an emoji/icon indicator */
export const BAND_ICONS = {
  low: '🟢',
  mixed: '🟡',
  high: '🟠',
  very_high: '🔴',
};

/** Check if band warrants the "Review manually" CTA */
export function needsReview(band) {
  return band === 'high' || band === 'very_high';
}

/** Format confidence as a readable percentage (never displayed raw) */
export function formatConfidence(confidence) {
  return `${Math.round(confidence * 100)}%`;
}

/** Given a score 0-1, map to a risk band string for heatmap display */
export function scoreToBand(score) {
  if (score <= 0.3) return 'low';
  if (score <= 0.5) return 'mixed';
  if (score <= 0.7) return 'high';
  return 'very_high';
}
