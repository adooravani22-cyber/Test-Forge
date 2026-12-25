import { useEffect, useState } from "react";
import { Play, Save, Trash2 } from "lucide-react";
import { api } from "../services/api";

export default function ApiTesterPage() {
  const [method, setMethod] = useState("GET");
  const [url, setUrl] = useState("http://127.0.0.1:8000/demo/items");
  const [headersText, setHeadersText] = useState("{}");
  const [queryText, setQueryText] = useState("{}");
  const [bodyText, setBodyText] = useState('{\n  "name": "probe",\n  "value": 10\n}');
  const [timeoutSeconds, setTimeoutSeconds] = useState(5);
  const [expectedStatus, setExpectedStatus] = useState(200);
  const [expectedContentType, setExpectedContentType] = useState("application/json");
  const [jsonField, setJsonField] = useState("");
  const [jsonExpected, setJsonExpected] = useState("");

  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [running, setRunning] = useState(false);
  const [savedCases, setSavedCases] = useState([]);
  const [caseName, setCaseName] = useState("");

  const loadSavedCases = async () => {
    try {
      const list = await api.listTestCases();
      setSavedCases(list);
    } catch {
      // ignore initial fetch error
    }
  };

  useEffect(() => {
    loadSavedCases();
  }, []);

  const handleSaveCase = async () => {
    if (!caseName.trim()) {
      setError("Enter a name to save this test case.");
      return;
    }
    setError("");
    try {
      const headers = headersText.trim() ? JSON.parse(headersText) : {};
      const query_params = queryText.trim() ? JSON.parse(queryText) : {};
      const body =
        ["POST", "PUT", "PATCH"].includes(method) && bodyText.trim()
          ? JSON.parse(bodyText)
          : null;
      const json_assertions =
        jsonField.trim() !== ""
          ? [{ field: jsonField.trim(), expected: jsonExpected }]
          : [];
      await api.createTestCase({
        name: caseName.trim(),
        http_method: method,
        target_url: url,
        headers,
        query_params,
        body,
        expected_status: Number(expectedStatus),
        expected_content_type: expectedContentType.trim() || null,
        json_assertions,
        timeout_seconds: Number(timeoutSeconds),
      });
      setCaseName("");
      await loadSavedCases();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleLoadCase = (c) => {
    setMethod(c.http_method);
    setUrl(c.target_url);
    setHeadersText(JSON.stringify(c.headers || {}, null, 2));
    setQueryText(JSON.stringify(c.query_params || {}, null, 2));
    if (c.body !== null && c.body !== undefined) {
      setBodyText(JSON.stringify(c.body, null, 2));
    }
    setExpectedStatus(c.expected_status ?? 200);
    setExpectedContentType(c.expected_content_type || "");
    setTimeoutSeconds(c.timeout_seconds ?? 5);
    if (c.json_assertions && c.json_assertions.length > 0) {
      setJsonField(c.json_assertions[0].field || "");
      setJsonExpected(String(c.json_assertions[0].expected ?? ""));
    } else {
      setJsonField("");
      setJsonExpected("");
    }
  };

  const handleDeleteCase = async (id) => {
    try {
      await api.deleteTestCase(id);
      await loadSavedCases();
    } catch (err) {
      setError(err.message);
    }
  };

  const loadDemoPreset = (preset) => {
    if (preset === "items") {
      setMethod("GET");
      setUrl("http://127.0.0.1:8000/demo/items");
      setExpectedStatus(200);
    } else if (preset === "validate") {
      setMethod("POST");
      setUrl("http://127.0.0.1:8000/demo/validate");
      setExpectedStatus(201);
    } else if (preset === "error") {
      setMethod("GET");
      setUrl("http://127.0.0.1:8000/demo/error");
      setExpectedStatus(200);
    }
  };

  const handleRun = async (e) => {
    e.preventDefault();
    setError("");
    setRunning(true);
    try {
      const headers = headersText.trim() ? JSON.parse(headersText) : {};
      const query_params = queryText.trim() ? JSON.parse(queryText) : {};
      const body =
        ["POST", "PUT", "PATCH"].includes(method) && bodyText.trim()
          ? JSON.parse(bodyText)
          : null;

      const json_assertions =
        jsonField.trim() !== ""
          ? [{ field: jsonField.trim(), expected: jsonExpected }]
          : [];

      const res = await api.executeApiTest({
        url,
        method,
        headers,
        query_params,
        body,
        timeout_seconds: Number(timeoutSeconds),
        expected_status: Number(expectedStatus),
        expected_content_type: expectedContentType.trim() || null,
        json_assertions,
      });
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setRunning(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">API Tester</h1>
          <p className="page-subtitle">
            Execute HTTP requests, inspect responses, and validate assertions.
          </p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button
            type="button"
            className="btn"
            onClick={() => loadDemoPreset("items")}
          >
            Demo GET
          </button>
          <button
            type="button"
            className="btn"
            onClick={() => loadDemoPreset("validate")}
          >
            Demo POST
          </button>
          <button
            type="button"
            className="btn"
            onClick={() => loadDemoPreset("error")}
          >
            Demo Error
          </button>
        </div>
      </div>

      {error && <div className="alert-error">{error}</div>}

      <form className="card" style={{ marginBottom: 20 }} onSubmit={handleRun}>
        <div className="form-row">
          <div className="form-group" style={{ maxWidth: 130 }}>
            <label className="form-label">Method</label>
            <select
              className="select"
              value={method}
              onChange={(e) => setMethod(e.target.value)}
            >
              {["GET", "POST", "PUT", "PATCH", "DELETE"].map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>
          <div className="form-group" style={{ flex: 3 }}>
            <label className="form-label">Endpoint URL</label>
            <input
              className="input mono"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              required
            />
          </div>
          <div className="form-group" style={{ maxWidth: 120 }}>
            <label className="form-label">Expected Status</label>
            <input
              type="number"
              className="input mono"
              value={expectedStatus}
              onChange={(e) => setExpectedStatus(e.target.value)}
            />
          </div>
          <div className="form-group" style={{ maxWidth: 110 }}>
            <label className="form-label">Timeout (s)</label>
            <input
              type="number"
              step="0.5"
              className="input mono"
              value={timeoutSeconds}
              onChange={(e) => setTimeoutSeconds(e.target.value)}
            />
          </div>
        </div>

        <div className="grid-2">
          <div className="form-group">
            <label className="form-label">Headers (JSON)</label>
            <textarea
              rows={3}
              className="textarea"
              value={headersText}
              onChange={(e) => setHeadersText(e.target.value)}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Query Params (JSON)</label>
            <textarea
              rows={3}
              className="textarea"
              value={queryText}
              onChange={(e) => setQueryText(e.target.value)}
            />
          </div>
        </div>

        {["POST", "PUT", "PATCH"].includes(method) && (
          <div className="form-group" style={{ marginBottom: 12 }}>
            <label className="form-label">Request Body (JSON)</label>
            <textarea
              rows={4}
              className="textarea"
              value={bodyText}
              onChange={(e) => setBodyText(e.target.value)}
            />
          </div>
        )}

        <div className="form-row">
          <div className="form-group">
            <label className="form-label">Expected Content-Type</label>
            <input
              className="input mono"
              value={expectedContentType}
              onChange={(e) => setExpectedContentType(e.target.value)}
              placeholder="application/json"
            />
          </div>
          <div className="form-group">
            <label className="form-label">JSON Assertion Path (optional)</label>
            <input
              className="input mono"
              value={jsonField}
              onChange={(e) => setJsonField(e.target.value)}
              placeholder="e.g. source"
            />
          </div>
          <div className="form-group">
            <label className="form-label">Expected Field Value</label>
            <input
              className="input mono"
              value={jsonExpected}
              onChange={(e) => setJsonExpected(e.target.value)}
              placeholder="e.g. local-demo"
            />
          </div>
        </div>

        <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
          <button type="submit" className="btn btn-primary" disabled={running}>
            <Play size={14} />
            {running ? "Executing..." : "Run Request"}
          </button>
          <input
            className="input"
            style={{ maxWidth: 220 }}
            value={caseName}
            onChange={(e) => setCaseName(e.target.value)}
            placeholder="Save case as..."
          />
          <button type="button" className="btn" onClick={handleSaveCase}>
            <Save size={14} />
            Save Case
          </button>
        </div>
      </form>

      {savedCases.length > 0 && (
        <div className="card" style={{ marginBottom: 20 }}>
          <h2 className="card-title">Saved Test Cases</h2>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            {savedCases.map((c) => (
              <div
                key={c.id}
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 6,
                  background: "var(--bg-elevated)",
                  border: "1px solid var(--border-subtle)",
                  borderRadius: 6,
                  padding: "4px 8px",
                }}
              >
                <button
                  type="button"
                  className="btn"
                  style={{ border: "none", padding: "2px 6px" }}
                  onClick={() => handleLoadCase(c)}
                >
                  <span className="mono">{c.http_method}</span> {c.name}
                </button>
                <button
                  type="button"
                  className="btn"
                  style={{ border: "none", padding: "2px 4px", color: "var(--accent-red)" }}
                  onClick={() => handleDeleteCase(c.id)}
                  title="Delete saved case"
                >
                  <Trash2 size={13} />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {result && (
        <div className="grid-2">
          <div className="card">
            <h2 className="card-title">Response</h2>
            <div className="form-row" style={{ alignItems: "center" }}>
              <span className={`badge badge-${result.status}`}>
                {result.status}
              </span>
              <span className="mono">
                HTTP {result.status_code ?? "ERR"} • {result.response_time_ms} ms
              </span>
            </div>
            {result.error_message && (
              <div className="alert-error">{result.error_message}</div>
            )}
            <div className="form-label" style={{ marginBottom: 6 }}>
              Body
            </div>
            <pre className="code-block">
              {typeof result.response_body === "string"
                ? result.response_body
                : JSON.stringify(result.response_body, null, 2)}
            </pre>
          </div>

          <div className="card">
            <h2 className="card-title">Assertions</h2>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Check</th>
                    <th>Result</th>
                    <th>Details</th>
                  </tr>
                </thead>
                <tbody>
                  {result.assertions.length === 0 ? (
                    <tr>
                      <td colSpan={3} style={{ color: "var(--text-muted)" }}>
                        No assertions evaluated.
                      </td>
                    </tr>
                  ) : (
                    result.assertions.map((a, idx) => (
                      <tr key={idx}>
                        <td>{a.name}</td>
                        <td>
                          <span
                            className={`badge ${
                              a.passed ? "badge-passed" : "badge-failed"
                            }`}
                          >
                            {a.passed ? "PASS" : "FAIL"}
                          </span>
                        </td>
                        <td className="mono">{a.message}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
