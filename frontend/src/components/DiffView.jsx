import React from 'react';

/**
 * DiffView Component
 * Renders side-by-side or listing view of differences between states.
 * Highlights:
 *  - Added rows (green)
 *  - Removed rows (red)
 *  - Modified rows (yellow, highlighting specific changed fields)
 */
export default function DiffView({ diffData, onRowClick }) {
  if (!diffData) return null;

  const { added, removed, modified, unchanged } = diffData;
  const totalChanges = added.length + removed.length + modified.length;

  if (totalChanges === 0) {
    return (
      <div className="empty-grid-state animate-fade-in">
        <p className="empty-text">No changes detected between the two select timestamps.</p>
        <span className="empty-icon">🤝</span>
        <div className="unchanged-badge">Unchanged rows: {unchanged}</div>
      </div>
    );
  }

  // Get keys to display, prioritizing the first available item from the diff
  let sampleRow = null;
  if (modified.length > 0) sampleRow = modified[0].after;
  else if (added.length > 0) sampleRow = added[0];
  else if (removed.length > 0) sampleRow = removed[0];

  const colKeys = sampleRow ? Object.keys(sampleRow) : [];
  const sortedColKeys = [...colKeys];
  const idIndex = sortedColKeys.indexOf('id');
  if (idIndex > -1) {
    sortedColKeys.splice(idIndex, 1);
    sortedColKeys.unshift('id');
  }

  return (
    <div className="diff-view-container animate-fade-in">
      <div className="diff-metrics-bar">
        <div className="metric added">Added: <span>+{added.length}</span></div>
        <div className="metric removed">Removed: <span>-{removed.length}</span></div>
        <div className="metric modified">Modified: <span>~{modified.length}</span></div>
        <div className="metric unchanged">Unchanged: <span>{unchanged}</span></div>
      </div>

      <div className="grid-table-wrapper">
        <table className="premium-table diff-table">
          <thead>
            <tr>
              <th>Status</th>
              {sortedColKeys.map((col) => (
                <th key={col}>{col}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {/* 1. Added Rows */}
            {added.map((row, idx) => (
              <tr
                key={`add-${row.id || idx}`}
                className="diff-row-added"
                onClick={() => row.id && onRowClick(row.id)}
              >
                <td className="status-cell">🟢 Added</td>
                {sortedColKeys.map((col) => (
                  <td key={col} className={col === 'id' ? 'font-mono' : ''}>
                    {row[col] !== null ? String(row[col]) : <span className="null-val">null</span>}
                  </td>
                ))}
              </tr>
            ))}

            {/* 2. Removed Rows */}
            {removed.map((row, idx) => (
              <tr
                key={`rem-${row.id || idx}`}
                className="diff-row-removed"
                onClick={() => row.id && onRowClick(row.id)}
              >
                <td className="status-cell">🔴 Removed</td>
                {sortedColKeys.map((col) => (
                  <td key={col} className={col === 'id' ? 'font-mono' : ''}>
                    {row[col] !== null ? String(row[col]) : <span className="null-val">null</span>}
                  </td>
                ))}
              </tr>
            ))}

            {/* 3. Modified Rows */}
            {modified.map((modRow, idx) => {
              const beforeRow = modRow.before;
              const afterRow = modRow.after;
              const changedFields = modRow.changed_fields;

              return (
                <React.Fragment key={`mod-${afterRow.id || idx}`}>
                  {/* Before Row */}
                  <tr
                    className="diff-row-modified-before"
                    onClick={() => afterRow.id && onRowClick(afterRow.id)}
                  >
                    <td className="status-cell">🟡 Mod (Old)</td>
                    {sortedColKeys.map((col) => {
                      const isChanged = changedFields.includes(col);
                      return (
                        <td
                          key={col}
                          className={`${col === 'id' ? 'font-mono' : ''} ${isChanged ? 'cell-diff-changed-old' : ''}`}
                        >
                          {beforeRow[col] !== null ? String(beforeRow[col]) : <span className="null-val">null</span>}
                        </td>
                      );
                    })}
                  </tr>
                  {/* After Row */}
                  <tr
                    className="diff-row-modified-after"
                    onClick={() => afterRow.id && onRowClick(afterRow.id)}
                  >
                    <td className="status-cell">🟡 Mod (New)</td>
                    {sortedColKeys.map((col) => {
                      const isChanged = changedFields.includes(col);
                      return (
                        <td
                          key={col}
                          className={`${col === 'id' ? 'font-mono' : ''} ${isChanged ? 'cell-diff-changed-new' : ''}`}
                        >
                          {afterRow[col] !== null ? String(afterRow[col]) : <span className="null-val">null</span>}
                        </td>
                      );
                    })}
                  </tr>
                </React.Fragment>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
