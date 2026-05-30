import React from 'react';

/**
 * StatusBar Component
 * Shows connection status, active table, database status, reconstruction timing, etc.
 */
export default function StatusBar({
  currentTable,
  rowCount,
  eventCount,
  reconstructionTime,
  health,
  isDiffMode
}) {
  const dbConnected = health?.db === 'connected';
  const ollamaRunning = health?.ollama === 'running';

  return (
    <footer className="status-bar animate-fade-in">
      <div className="status-left">
        <span className="status-indicator">
          Active: <strong className="font-mono">{currentTable || 'None'}</strong>
        </span>
        {!isDiffMode && rowCount !== undefined && (
          <span className="status-divider">|</span>
        )}
        {!isDiffMode && rowCount !== undefined && (
          <span>Rows: <strong className="font-mono">{rowCount}</strong></span>
        )}
        {eventCount !== undefined && eventCount > 0 && (
          <span className="status-divider">|</span>
        )}
        {eventCount !== undefined && eventCount > 0 && (
          <span>Replayed Events: <strong className="font-mono">{eventCount}</strong></span>
        )}
        {reconstructionTime !== undefined && reconstructionTime > 0 && (
          <span className="status-divider">|</span>
        )}
        {reconstructionTime !== undefined && reconstructionTime > 0 && (
          <span>Reconstructed in: <strong className="font-mono text-accent">{reconstructionTime}ms</strong></span>
        )}
      </div>

      <div className="status-right">
        <div className="health-node">
          <span className={`dot ${dbConnected ? 'ok' : 'err'}`}></span>
          <span>Postgres</span>
        </div>
        <div className="health-node">
          <span className={`dot ${ollamaRunning ? 'ok' : 'warn'}`}></span>
          <span>Ollama (LLaMA3)</span>
        </div>
      </div>
    </footer>
  );
}
