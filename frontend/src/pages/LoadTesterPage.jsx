import { useState } from "react";
import { Gauge } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../services/api";

export default function LoadTesterPage() {
  const [url, setUrl] = useState("http://127.0.0.1:8000/demo/health");
  const [totalRequests, setTotalRequests] = useState(50);
  const [concurrency, setConcurrency] = useState(5);
  const [timeoutSeconds, setTimeoutSeconds] = useState(5);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [running, setRunning] = useState(false);

  const handleRun = async (e) => {
    e.preventDefault();
    setError("");
    setRunning(true);
    try {
      const res = await api.executeLoadTest({
        url,
        total_requests: Number(totalRequests),
        concurrency: Number(concurrency),
        timeout_seconds: Number(timeoutSeconds),
        headers: {},
      });
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setRunning(false);
    }
  };

  const chartData = result
    ? result.latencies_ms.map((ms, idx) => ({
        req: `#${idx + 1}`,
        latency_ms: ms,
      }))
    : [];

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Load Testing</h1>
          <p className="page-subtitle">
            Controlled asynchronous GET benchmarking against allow-listed hosts.
          </p>
        </div>
      </div>

      <div className="alert-warning">
        <strong>Safety Policy:</strong> Load tests are restricted to{" "}
        <code>localhost</code>, <code>127.0.0.1</code>, <code>::1</code>, or
        explicitly allow-listed hosts. Server-side limits enforce{" "}
        <strong>GET only</strong>, max <strong>20</strong> concurrent requests,
        max <strong>500</strong> total requests, and max <strong>10s</strong>{" "}
        timeout.
      </div>

      {error && <div className="alert-error">{error}</div>}

      <form className="card" style={{ marginBottom: 20 }} onSubmit={handleRun}>
        <div className="form-row">
          <div className="form-group" style={{ flex: 3 }}>
            <label className="form-label">Target GET Endpoint</label>
            <input
              className="input mono"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Total Requests (1–500)</label>
            <input
              type="number"
              min={1}
              max={500}
              className="input mono"
              value={totalRequests}
              onChange={(e) => setTotalRequests(e.target.value)}
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Concurrency (1–20)</label>
            <input
              type="number"
              min={1}
              max={20}
              className="input mono"
              value={concurrency}
              onChange={(e) => setConcurrency(e.target.value)}
              required
            />
          </div>
          <div className="form-group">
            <label className="form-label">Timeout (s, max 10)</label>
            <input
              type="number"
              step="0.5"
              min={0.5}
              max={10}
              className="input mono"
              value={timeoutSeconds}
              onChange={(e) => setTimeoutSeconds(e.target.value)}
              required
            />
          </div>
        </div>

        <button type="submit" className="btn btn-primary" disabled={running}>
          <Gauge size={14} />
          {running ? "Running Benchmark..." : "Start Load Test"}
        </button>
      </form>

      {result && (
        <>
          <div className="grid-4">
            <div className="card">
              <div className="metric-label">Requests / Sec</div>
              <div className="metric-value" style={{ color: "var(--accent-amber)" }}>
                {result.metrics.requests_per_second}
              </div>
            </div>
            <div className="card">
              <div className="metric-label">Avg / Median</div>
              <div className="metric-value">
                {result.metrics.avg_response_ms} / {result.metrics.median_response_ms} ms
              </div>
            </div>
            <div className="card">
              <div className="metric-label">P95 Latency</div>
              <div className="metric-value" style={{ color: "var(--accent-green)" }}>
                {result.metrics.p95_response_ms} ms
              </div>
            </div>
            <div className="card">
              <div className="metric-label">Error Rate</div>
              <div
                className="metric-value"
                style={{
                  color:
                    result.metrics.error_percentage > 0
                      ? "var(--accent-red)"
                      : "var(--accent-green)",
                }}
              >
                {result.metrics.error_percentage}%
              </div>
            </div>
          </div>

          <div className="card">
            <h2 className="card-title">
              Latency Distribution ({result.metrics.min_response_ms} ms min –{" "}
              {result.metrics.max_response_ms} ms max)
            </h2>
            <div style={{ width: "100%", height: 260 }}>
              <ResponsiveContainer>
                <BarChart data={chartData}>
                  <CartesianGrid stroke="#2a2f38" strokeDasharray="3 3" />
                  <XAxis dataKey="req" stroke="#9aa2b1" fontSize={11} />
                  <YAxis stroke="#9aa2b1" fontSize={11} unit=" ms" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#181b20",
                      borderColor: "#3a414d",
                      color: "#e6e8ec",
                    }}
                  />
                  <Bar dataKey="latency_ms" name="Latency (ms)" fill="#f59e0b" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
