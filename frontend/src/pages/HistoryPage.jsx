import { useEffect, useState } from "react";
import { Download } from "lucide-react";
import { api } from "../services/api";

export default function HistoryPage() {
  const [runs, setRuns] = useState([]);
  const [testType, setTestType] = useState("");
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");
  const [selectedRun, setSelectedRun] = useState(null);
  const [compareIds, setCompareIds] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const fetchRuns = async () => {
    setError("");
    setLoading(true);
    try {
      const data = await api.listRuns({ test_type: testType, status, search });
      setRuns(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRuns();
  }, [testType, status]);

  const handleInspect = async (runId) => {
    try {
      const detail = await api.getRunDetail(runId);
      setSelectedRun(detail);
    } catch (err) {
      setError(err.message);
    }
  };

  const toggleCompare = (runId) => {
    setCompareIds((prev) =>
      prev.includes(runId)
        ? prev.filter((id) => id !== runId)
        : prev.length < 2
          ? [...prev, runId]
          : [prev[1], runId]
    );
  };

  const comparedRuns = runs.filter((r) => compareIds.includes(r.id));

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Test History &amp; Reports</h1>
          <p className="page-subtitle">
            Filter historical runs, inspect details, compare performance, and export reports.
          </p>
        </div>
        <a href={api.exportCsvUrl()} className="btn">
          <Download size={14} />
          Export CSV
        </a>
      </div>

      {error && <div className="alert-error">{error}</div>}

      <div className="card" style={{ marginBottom: 20 }}>
        <div className="form-row" style={{ marginBottom: 0 }}>
          <div className="form-group">
            <label className="form-label">Search URL</label>
            <input
              className="input mono"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter by endpoint..."
            />
          </div>
          <div className="form-group" style={{ maxWidth: 160 }}>
            <label className="form-label">Test Type</label>
            <select
              className="select"
              value={testType}
              onChange={(e) => setTestType(e.target.value)}
            >
              <option value="">All</option>
              <option value="api">API</option>
              <option value="load">Load</option>
            </select>
          </div>
          <div className="form-group" style={{ maxWidth: 160 }}>
            <label className="form-label">Status</label>
            <select
              className="select"
              value={status}
              onChange={(e) => setStatus(e.target.value)}
            >
              <option value="">All</option>
              <option value="passed">Passed</option>
              <option value="failed">Failed</option>
              <option value="error">Error</option>
            </select>
          </div>
          <div className="form-group" style={{ maxWidth: 120, justifyContent: "flex-end" }}>
            <button type="button" className="btn btn-primary" onClick={fetchRuns}>
              Apply
            </button>
          </div>
        </div>
      </div>

      {comparedRuns.length === 2 && (
        <div className="card" style={{ marginBottom: 20 }}>
          <h2 className="card-title">Run Comparison</h2>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Metric</th>
                  <th className="mono">{comparedRuns[0].id.slice(0, 8)}</th>
                  <th className="mono">{comparedRuns[1].id.slice(0, 8)}</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>Target</td>
                  <td className="mono">{comparedRuns[0].target_url}</td>
                  <td className="mono">{comparedRuns[1].target_url}</td>
                </tr>
                <tr>
                  <td>Avg Latency</td>
                  <td className="mono">{comparedRuns[0].avg_response_ms} ms</td>
                  <td className="mono">{comparedRuns[1].avg_response_ms} ms</td>
                </tr>
                <tr>
                  <td>P95 Latency</td>
                  <td className="mono">{comparedRuns[0].p95_response_ms} ms</td>
                  <td className="mono">{comparedRuns[1].p95_response_ms} ms</td>
                </tr>
                <tr>
                  <td>Requests / Sec</td>
                  <td className="mono">{comparedRuns[0].requests_per_second}</td>
                  <td className="mono">{comparedRuns[1].requests_per_second}</td>
                </tr>
                <tr>
                  <td>Error %</td>
                  <td className="mono">{comparedRuns[0].error_percentage}%</td>
                  <td className="mono">{comparedRuns[1].error_percentage}%</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="card" style={{ marginBottom: 20 }}>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Compare</th>
                <th>Type</th>
                <th>Method</th>
                <th>Target URL</th>
                <th>Status</th>
                <th>Avg / P95</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={7} style={{ color: "var(--text-muted)" }}>
                    Loading test history...
                  </td>
                </tr>
              ) : runs.length === 0 ? (
                <tr>
                  <td colSpan={7} style={{ color: "var(--text-muted)" }}>
                    No test runs found.
                  </td>
                </tr>
              ) : (
                runs.map((run) => (
                  <tr key={run.id}>
                    <td>
                      <input
                        type="checkbox"
                        checked={compareIds.includes(run.id)}
                        onChange={() => toggleCompare(run.id)}
                      />
                    </td>
                    <td>
                      <span className="badge badge-neutral">{run.test_type}</span>
                    </td>
                    <td className="mono">{run.http_method}</td>
                    <td className="mono">{run.target_url}</td>
                    <td>
                      <span className={`badge badge-${run.status}`}>
                        {run.status}
                      </span>
                    </td>
                    <td className="mono">
                      {run.avg_response_ms} / {run.p95_response_ms} ms
                    </td>
                    <td style={{ display: "flex", gap: 8 }}>
                      <button
                        type="button"
                        className="btn"
                        onClick={() => handleInspect(run.id)}
                      >
                        Inspect
                      </button>
                      <a href={api.exportJsonUrl(run.id)} className="btn">
                        JSON
                      </a>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {selectedRun && (
        <div className="card">
          <div className="page-header" style={{ marginBottom: 12 }}>
            <h2 className="card-title" style={{ margin: 0 }}>
              Report: {selectedRun.id}
            </h2>
            <a href={api.exportJsonUrl(selectedRun.id)} className="btn">
              <Download size={14} />
              Export JSON
            </a>
          </div>
          <pre className="code-block">
            {JSON.stringify(selectedRun, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
