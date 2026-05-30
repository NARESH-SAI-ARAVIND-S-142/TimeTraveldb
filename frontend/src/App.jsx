import React, { useEffect } from 'react';
import { useTimeQuery } from './hooks/useTimeQuery';
import TableSelector from './components/TableSelector';
import TimeBar from './components/TimeBar';
import TableGrid from './components/TableGrid';
import DiffView from './components/DiffView';
import StatusBar from './components/StatusBar';
import './App.css';

export default function App() {
  const {
    tables,
    currentTable,
    timestamp,
    resolvedTimestamp,
    parseMethod,
    rows,
    rowCount,
    eventCount,
    reconstructionTime,
    isDiffMode,
    setIsDiffMode,
    resolvedFromTime,
    resolvedToTime,
    diffData,
    historyData,
    selectedRowId,
    health,
    loading,
    error,
    
    handleTimeQuery,
    handleDiffQuery,
    handleRowHistory,
    closeHistory,
    handleTableChange,
  } = useTimeQuery();

  // Run initial query on mount or table change
  useEffect(() => {
    if (currentTable && !isDiffMode && !timestamp) {
      handleTimeQuery('now');
    }
  }, [currentTable, isDiffMode, handleTimeQuery, timestamp]);

  return (
    <div className="app-container">
      {/* Dynamic Background Effects */}
      <div className="bg-glow bg-glow-1"></div>
      <div className="bg-glow bg-glow-2"></div>

      {/* Main Header */}
      <header className="app-header">
        <div className="header-logo-group">
          <span className="logo-icon">⚡</span>
          <h1 className="logo-text">TimeTravel<span>.db</span></h1>
        </div>
        <div className="header-info">
          {isDiffMode ? (
            <span className="mode-badge diff">⚖️ Diff Mode</span>
          ) : (
            <span className="mode-badge snapshot">⏳ Snapshot Mode</span>
          )}
        </div>
      </header>

      {/* Error Banner */}
      {error && (
        <div className="error-banner animate-slide-in">
          <span className="error-icon">⚠️</span>
          <div className="error-content">
            <strong>Query Error:</strong> {error}
          </div>
          <button className="error-close-btn" onClick={() => handleTableChange(currentTable)}>×</button>
        </div>
      )}

      {/* Main Workspace Layout */}
      <main className="app-main-layout">
        {/* Left Control Panel */}
        <section className="control-panel glass-panel">
          <TableSelector
            tables={tables}
            currentTable={currentTable}
            onTableChange={handleTableChange}
            disabled={loading}
          />
          <TimeBar
            isDiffMode={isDiffMode}
            setIsDiffMode={setIsDiffMode}
            handleTimeQuery={handleTimeQuery}
            handleDiffQuery={handleDiffQuery}
            resolvedTimestamp={resolvedTimestamp}
            resolvedFromTime={resolvedFromTime}
            resolvedToTime={resolvedToTime}
            parseMethod={parseMethod}
            loading={loading}
          />
        </section>

        {/* Center Content Panel */}
        <section className="content-panel glass-panel">
          {loading && (
            <div className="panel-loading-overlay">
              <span className="loader"></span>
              <span className="loading-text">Reconstructing database state...</span>
            </div>
          )}

          {!isDiffMode ? (
            <TableGrid
              rows={rows}
              columns={null}
              onRowClick={handleRowHistory}
              selectedRowId={selectedRowId}
            />
          ) : (
            <DiffView
              diffData={diffData}
              onRowClick={handleRowHistory}
            />
          )}
        </section>

        {/* Right Row Audit History Timeline (Slide-out panel format) */}
        {historyData && (
          <aside className="history-sidebar glass-panel animate-slide-left">
            <div className="sidebar-header">
              <div className="title-group">
                <span className="history-icon">📜</span>
                <h3>Row History</h3>
              </div>
              <button className="close-sidebar-btn" onClick={closeHistory}>×</button>
            </div>
            
            <div className="sidebar-meta">
              <span>Table: <strong>{historyData.table}</strong></span>
              <span>Row ID: <strong className="font-mono">{historyData.row_id}</strong></span>
            </div>

            <div className="timeline-container">
              {historyData.events.length === 0 ? (
                <div className="no-history-text">No history records found for this ID.</div>
              ) : (
                historyData.events.map((event, index) => {
                  const op = event.operation.toUpperCase();
                  const changedAt = event.changed_at;
                  const changedBy = event.changed_by || 'system';

                  // Determine active data to show
                  const showData = op === 'DELETE' ? event.old_data : event.new_data;

                  return (
                    <div key={event.id || index} className="timeline-item">
                      <div className="timeline-marker">
                        <span className={`op-indicator ${op.toLowerCase()}`}>{op[0]}</span>
                      </div>
                      <div className="timeline-content">
                        <div className="item-meta">
                          <span className={`op-label ${op.toLowerCase()}`}>{op}</span>
                          <span className="time font-mono">{changedAt}</span>
                        </div>
                        <div className="actor font-mono">By: {changedBy}</div>
                        <pre className="row-state-json font-mono">
                          {JSON.stringify(showData, null, 2)}
                        </pre>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </aside>
        )}
      </main>

      {/* Global Status Bar */}
      <StatusBar
        currentTable={currentTable}
        rowCount={rowCount}
        eventCount={eventCount}
        reconstructionTime={reconstructionTime}
        health={health}
        isDiffMode={isDiffMode}
      />
    </div>
  );
}
