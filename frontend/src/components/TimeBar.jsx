import React, { useState, useEffect } from 'react';

/**
 * TimeBar Component
 * Renders inputs for relative natural language time queries or range comparison (diff mode).
 */
export default function TimeBar({
  isDiffMode,
  setIsDiffMode,
  handleTimeQuery,
  handleDiffQuery,
  resolvedTimestamp,
  resolvedFromTime,
  resolvedToTime,
  parseMethod,
  loading
}) {
  const [nlInput, setNlInput] = useState('now');
  const [fromNl, setFromNl] = useState('yesterday');
  const [toNl, setToNl] = useState('now');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (isDiffMode) {
      handleDiffQuery(fromNl, toNl);
    } else {
      handleTimeQuery(nlInput);
    }
  };

  return (
    <div className="timebar-container">
      <div className="timebar-header">
        <label className="panel-label">Temporal Context</label>
        <button
          type="button"
          className={`mode-toggle-btn ${isDiffMode ? 'active' : ''}`}
          onClick={() => setIsDiffMode(!isDiffMode)}
        >
          {isDiffMode ? '🕒 Snapshot Mode' : '⚖️ Diff Mode'}
        </button>
      </div>

      <form onSubmit={handleSubmit} className="timebar-form">
        {!isDiffMode ? (
          <div className="input-group animate-slide-in">
            <span className="input-prefix-icon">🕒</span>
            <input
              type="text"
              className="premium-input"
              value={nlInput}
              onChange={(e) => setNlInput(e.target.value)}
              placeholder="e.g. '3 weeks ago', 'yesterday', 'now'"
              disabled={loading}
              required
            />
          </div>
        ) : (
          <div className="range-inputs-container animate-slide-in">
            <div className="input-group">
              <span className="input-prefix-icon">A</span>
              <input
                type="text"
                className="premium-input"
                value={fromNl}
                onChange={(e) => setFromNl(e.target.value)}
                placeholder="From: e.g. '3 days ago'"
                disabled={loading}
                required
              />
            </div>
            <div className="input-group">
              <span className="input-prefix-icon">B</span>
              <input
                type="text"
                className="premium-input"
                value={toNl}
                onChange={(e) => setToNl(e.target.value)}
                placeholder="To: e.g. 'now'"
                disabled={loading}
                required
              />
            </div>
          </div>
        )}

        <button type="submit" className="premium-btn" disabled={loading}>
          {loading ? (
            <span className="spinner"></span>
          ) : isDiffMode ? (
            'Compare States'
          ) : (
            'Go Back in Time'
          )}
        </button>
      </form>

      {/* Resolved Datetime Info Block */}
      {!isDiffMode && resolvedTimestamp && (
        <div className="resolved-time-info animate-fade-in">
          <div className="info-row">
            <span className="info-lbl">Target Time:</span>
            <span className="info-val font-mono">{resolvedTimestamp}</span>
          </div>
          <div className="info-row">
            <span className="info-lbl">Parsed via:</span>
            <span className="info-badge font-mono" data-method={parseMethod}>
              {parseMethod}
            </span>
          </div>
        </div>
      )}

      {isDiffMode && resolvedFromTime && resolvedToTime && (
        <div className="resolved-time-info animate-fade-in">
          <div className="info-row">
            <span className="info-lbl">A (From):</span>
            <span className="info-val font-mono">{resolvedFromTime}</span>
          </div>
          <div className="info-row">
            <span className="info-lbl">B (To):</span>
            <span className="info-val font-mono">{resolvedToTime}</span>
          </div>
        </div>
      )}
    </div>
  );
}
