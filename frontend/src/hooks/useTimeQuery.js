/**
 * TimeTravel.db — useTimeQuery Hook
 * 
 * Central state management hook for all time-travel queries.
 * Manages: tables list, current table, timestamps, rows, diff data,
 * loading states, and error handling.
 */

import { useState, useEffect, useCallback } from 'react';
import {
  fetchTables,
  parseTime,
  queryPast,
  fetchDiff,
  fetchHistory,
  fetchHealth,
} from '../api/client';

export function useTimeQuery() {
  // ── State ──
  const [tables, setTables] = useState([]);
  const [currentTable, setCurrentTable] = useState('');
  const [timestamp, setTimestamp] = useState('');
  const [resolvedTimestamp, setResolvedTimestamp] = useState('');
  const [parseMethod, setParseMethod] = useState('');
  const [rows, setRows] = useState([]);
  const [rowCount, setRowCount] = useState(0);
  const [eventCount, setEventCount] = useState(0);
  const [reconstructionTime, setReconstructionTime] = useState(0);
  
  // Diff state
  const [isDiffMode, setIsDiffMode] = useState(false);
  const [fromTime, setFromTime] = useState('');
  const [toTime, setToTime] = useState('');
  const [resolvedFromTime, setResolvedFromTime] = useState('');
  const [resolvedToTime, setResolvedToTime] = useState('');
  const [diffData, setDiffData] = useState(null);
  
  // Row history
  const [historyData, setHistoryData] = useState(null);
  const [selectedRowId, setSelectedRowId] = useState(null);
  
  // Health
  const [health, setHealth] = useState(null);
  
  // UI state
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // ── Load tables on mount ──
  useEffect(() => {
    loadTables();
    checkHealth();
  }, []);

  const loadTables = useCallback(async () => {
    try {
      const data = await fetchTables();
      setTables(data);
      if (data.length > 0 && !currentTable) {
        setCurrentTable(data[0]);
      }
    } catch (err) {
      setError(err.message);
    }
  }, [currentTable]);

  const checkHealth = useCallback(async () => {
    try {
      const data = await fetchHealth();
      setHealth(data);
    } catch {
      setHealth({ status: 'error', db: 'disconnected', ollama: 'unavailable' });
    }
  }, []);

  // ── Parse time and query ──
  const handleTimeQuery = useCallback(async (nlInput) => {
    if (!currentTable || !nlInput) return;
    setLoading(true);
    setError(null);
    setDiffData(null);
    setHistoryData(null);
    setSelectedRowId(null);

    try {
      // Step 1: Parse NL time → ISO timestamp
      const parsed = await parseTime(nlInput);
      setResolvedTimestamp(parsed.timestamp);
      setParseMethod(parsed.method);

      // Step 2: Query past state
      const result = await queryPast(currentTable, parsed.timestamp);
      setRows(result.rows);
      setRowCount(result.count);
      setEventCount(result.event_count);
      setReconstructionTime(result.reconstruction_time_ms);
      setTimestamp(parsed.timestamp);
    } catch (err) {
      setError(err.message);
      setRows([]);
    } finally {
      setLoading(false);
    }
  }, [currentTable]);

  // ── Direct timestamp query (no NL parsing) ──
  const handleDirectQuery = useCallback(async (isoTimestamp) => {
    if (!currentTable || !isoTimestamp) return;
    setLoading(true);
    setError(null);
    setDiffData(null);
    setHistoryData(null);
    setSelectedRowId(null);

    try {
      const result = await queryPast(currentTable, isoTimestamp);
      setRows(result.rows);
      setRowCount(result.count);
      setEventCount(result.event_count);
      setReconstructionTime(result.reconstruction_time_ms);
      setTimestamp(isoTimestamp);
      setResolvedTimestamp(isoTimestamp);
      setParseMethod('direct');
    } catch (err) {
      setError(err.message);
      setRows([]);
    } finally {
      setLoading(false);
    }
  }, [currentTable]);

  // ── Diff mode query ──
  const handleDiffQuery = useCallback(async (fromNl, toNl) => {
    if (!currentTable || !fromNl || !toNl) return;
    setLoading(true);
    setError(null);
    setRows([]);
    setHistoryData(null);
    setSelectedRowId(null);

    try {
      // Parse both timestamps
      const parsedFrom = await parseTime(fromNl);
      const parsedTo = await parseTime(toNl);
      setResolvedFromTime(parsedFrom.timestamp);
      setResolvedToTime(parsedTo.timestamp);

      // Compute diff
      const result = await fetchDiff(currentTable, parsedFrom.timestamp, parsedTo.timestamp);
      setDiffData(result);
    } catch (err) {
      setError(err.message);
      setDiffData(null);
    } finally {
      setLoading(false);
    }
  }, [currentTable]);

  // ── Row history ──
  const handleRowHistory = useCallback(async (rowId) => {
    if (!currentTable || !rowId) return;
    setSelectedRowId(rowId);
    setLoading(true);
    setError(null);

    try {
      const result = await fetchHistory(currentTable, String(rowId));
      setHistoryData(result);
    } catch (err) {
      setError(err.message);
      setHistoryData(null);
    } finally {
      setLoading(false);
    }
  }, [currentTable]);

  const closeHistory = useCallback(() => {
    setHistoryData(null);
    setSelectedRowId(null);
  }, []);

  // ── Table change ──
  const handleTableChange = useCallback((table) => {
    setCurrentTable(table);
    setRows([]);
    setDiffData(null);
    setHistoryData(null);
    setSelectedRowId(null);
    setTimestamp('');
    setResolvedTimestamp('');
    setError(null);
  }, []);

  return {
    // Data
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
    fromTime,
    toTime,
    resolvedFromTime,
    resolvedToTime,
    diffData,
    historyData,
    selectedRowId,
    health,
    loading,
    error,
    
    // Actions
    handleTimeQuery,
    handleDirectQuery,
    handleDiffQuery,
    handleRowHistory,
    closeHistory,
    handleTableChange,
    setIsDiffMode,
    setFromTime,
    setToTime,
    setError,
  };
}
