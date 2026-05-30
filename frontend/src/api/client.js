/**
 * TimeTravel.db — API Client
 * 
 * All fetch calls to the backend API.
 * Each function corresponds to one endpoint.
 * Base URL defaults to localhost:8000 for development.
 */

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

/**
 * Generic fetch wrapper with error handling.
 * @param {string} endpoint - API path (e.g., '/tables')
 * @param {object} options - fetch options
 * @returns {Promise<object>} - parsed JSON response
 */
async function apiFetch(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint}`;
  
  try {
    const response = await fetch(url, {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || `API error: ${response.status}`);
    }

    return await response.json();
  } catch (error) {
    if (error.name === 'TypeError' && error.message.includes('fetch')) {
      throw new Error('Cannot connect to backend. Is the server running?');
    }
    throw error;
  }
}

/**
 * GET /tables — List all tracked table names
 * @returns {Promise<string[]>}
 */
export async function fetchTables() {
  return apiFetch('/tables');
}

/**
 * POST /parse-time — Convert NL time to ISO timestamp
 * @param {string} nlInput - Natural language time expression
 * @returns {Promise<{timestamp: string, input: string, method: string}>}
 */
export async function parseTime(nlInput) {
  return apiFetch('/parse-time', {
    method: 'POST',
    body: JSON.stringify({ nl_input: nlInput }),
  });
}

/**
 * POST /query-past — Reconstruct table state at timestamp
 * @param {string} table - Table name
 * @param {string} timestamp - ISO 8601 timestamp
 * @returns {Promise<{rows: object[], count: number, at: string, event_count: number, reconstruction_time_ms: number}>}
 */
export async function queryPast(table, timestamp) {
  return apiFetch('/query-past', {
    method: 'POST',
    body: JSON.stringify({ table, timestamp }),
  });
}

/**
 * POST /diff — Compare table state between two timestamps
 * @param {string} table - Table name
 * @param {string} fromTime - ISO 8601 start timestamp
 * @param {string} toTime - ISO 8601 end timestamp
 * @returns {Promise<{added: object[], removed: object[], modified: object[], unchanged: number}>}
 */
export async function fetchDiff(table, fromTime, toTime) {
  return apiFetch('/diff', {
    method: 'POST',
    body: JSON.stringify({ table, from_time: fromTime, to_time: toTime }),
  });
}

/**
 * GET /history/{table}/{rowId} — Full event history for a row
 * @param {string} table - Table name
 * @param {string} rowId - Row primary key
 * @returns {Promise<{table: string, row_id: string, events: object[], count: number}>}
 */
export async function fetchHistory(table, rowId) {
  return apiFetch(`/history/${table}/${rowId}`);
}

/**
 * GET /health — Health check
 * @returns {Promise<{status: string, db: string, ollama: string}>}
 */
export async function fetchHealth() {
  return apiFetch('/health');
}
