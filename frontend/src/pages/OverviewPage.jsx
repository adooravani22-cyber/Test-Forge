import { useEffect, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../services/api";

export default function OverviewPage() {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .getDashboardStats()
      .then(setStats)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p>Loading dashboard metrics...</p>;
  if (error) return <div className="alert-error">Failed to load stats: {error}</div>;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Overview</h1>
          <p className="page-subtitle">
            Real-time summary of API test executions and load benchmarks.
          </p>
        </div>
      </div>

      <div className="grid-4">
        <div className="card">
          <div className="metric-label">Total Test Runs</div>
          <div className="metric-value">{stats.total_runs}</div>
        </div>
        <div className="card">
          <div className="metric-label">Passed</div>
          <div className="metric-value" style={{ color: "var(--accent-green)" }}>
            {stats.passed_runs}
          </div>
        </div>
        <div className="card">
          <div className="metric-label">Failed / Error</div>
          <div className="metric-value" style={{ color: "var(--accent-red)" }}>
            {stats.failed_runs}
          </div>
        </div>
        <div className="card">
          <div className="metric-label">Avg Response Time</div>
          <div className="metric-value">{stats.avg_response_ms} ms</div>
        </div>
      </div>

      <div className="card" style={{ marginBottom: 20 }}>
        <h2 className="card-title">Performance Trend (Recent Runs)</h2>
        {stats.performance_trend.length === 0 ? (
          <p style={{ color: "var(--text-muted)" }}>
            No test runs recorded yet. Run an API test or load test to see trends.
          </p>
        ) : (
          <div style={{ width: "100%", height: 240 }}>
            <ResponsiveContainer>
              <LineChart data={stats.performance_trend}>
                <CartesianGrid stroke="#2a2f38" strokeDasharray="3 3" />
                <XAxis dataKey="label" stroke="#9aa2b1" fontSize={12} />
                <YAxis stroke="#9aa2b1" fontSize={12} unit=" ms" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#181b20",
                    borderColor: "#3a414d",
                    color: "#e6e8ec",
                  }}
                />
                <Line
                  type="monotone"
                  dataKey="avg_ms"
                  name="Avg (ms)"
                  stroke="#f59e0b"
                  strokeWidth={2}
                  dot={{ r: 3 }}
                />
                <Line
                  type="monotone"
                  dataKey="p95_ms"
                  name="P95 (ms)"
                  stroke="#10b981"
                  strokeWidth={2}
                  dot={{ r: 3 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      <div className="card">
        <h2 className="card-title">Recent Test Activity</h2>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Type</th>
                <th>Method</th>
                <th>Target URL</th>
                <th>Status</th>
                <th>Requests</th>
                <th>Avg Latency</th>
              </tr>
            </thead>
            <tbody>
              {stats.recent_runs.length === 0 ? (
                <tr>
                  <td colSpan={6} style={{ color: "var(--text-muted)" }}>
                    No recent activity.
                  </td>
                </tr>
              ) : (
                stats.recent_runs.map((run) => (
                  <tr key={run.id}>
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
                    <td className="mono">{run.total_requests}</td>
                    <td className="mono">{run.avg_response_ms} ms</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
