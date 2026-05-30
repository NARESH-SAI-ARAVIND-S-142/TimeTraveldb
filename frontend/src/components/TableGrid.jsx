import React from 'react';

/**
 * TableGrid Component
 * Renders reconstructed database states as a grid of rows.
 * Highlight support and clicking on a row fetches its history.
 */
export default function TableGrid({ rows, columns, onRowClick, selectedRowId }) {
  if (rows.length === 0) {
    return (
      <div className="empty-grid-state animate-fade-in">
        <p className="empty-text">No rows present in this table at the selected timestamp.</p>
        <span className="empty-icon">📭</span>
      </div>
    );
  }

  // Get dynamic column list from first row keys if not explicitly provided
  const colKeys = columns && columns.length > 0 ? columns : Object.keys(rows[0]);

  // Ensure "id" is first for readability
  const sortedColKeys = [...colKeys];
  const idIndex = sortedColKeys.indexOf('id');
  if (idIndex > -1) {
    sortedColKeys.splice(idIndex, 1);
    sortedColKeys.unshift('id');
  }

  return (
    <div className="grid-card animate-fade-in">
      <div className="grid-table-wrapper">
        <table className="premium-table">
          <thead>
            <tr>
              {sortedColKeys.map((col) => (
                <th key={col}>{col}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, idx) => {
              const rowId = row.id;
              const isSelected = selectedRowId !== null && String(selectedRowId) === String(rowId);

              return (
                <tr
                  key={rowId || idx}
                  className={`grid-row ${isSelected ? 'selected' : ''}`}
                  onClick={() => rowId && onRowClick(rowId)}
                >
                  {sortedColKeys.map((col) => {
                    const value = row[col];
                    let renderValue = '';

                    if (value === null || value === undefined) {
                      renderValue = <span className="null-val">null</span>;
                    } else if (typeof value === 'object') {
                      renderValue = JSON.stringify(value);
                    } else {
                      renderValue = String(value);
                    }

                    return (
                      <td key={col} className={col === 'id' ? 'font-mono col-id' : ''}>
                        {renderValue}
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="grid-footer">
        <span>Showing {rows.length} rows. Click on any row to view its complete audit history.</span>
      </div>
    </div>
  );
}
