import React from 'react';

/**
 * TableSelector Component
 * Renders a dropdown to select which table to view/query.
 */
export default function TableSelector({ tables, currentTable, onTableChange, disabled }) {
  return (
    <div className="table-selector-container">
      <label htmlFor="table-select" className="panel-label">Tracked Tables</label>
      <select
        id="table-select"
        className="premium-select"
        value={currentTable}
        onChange={(e) => onTableChange(e.target.value)}
        disabled={disabled}
      >
        {tables.length === 0 ? (
          <option value="" disabled>No tracked tables found</option>
        ) : (
          tables.map((table) => (
            <option key={table} value={table}>
              {table.toUpperCase()}
            </option>
          ))
        )}
      </select>
    </div>
  );
}
