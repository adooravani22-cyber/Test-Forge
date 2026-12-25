const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!response.ok) {
    let detail = `Request failed with status ${response.status}`;
    try {
      const errData = await response.json();
      if (errData.detail) detail = errData.detail;
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(detail);
  }

  if (response.status === 204) return null;
  return response.json();
}

export const api = {
  getDashboardStats: () => request("/api/dashboard/stats"),
  executeApiTest: (payload) =>
    request("/api/tests/execute", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  executeLoadTest: (payload) =>
    request("/api/load-tests/execute", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  listRuns: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.test_type) qs.set("test_type", params.test_type);
    if (params.status) qs.set("status", params.status);
    if (params.search) qs.set("search", params.search);
    const query = qs.toString();
    return request(`/api/runs${query ? `?${query}` : ""}`);
  },
  getRunDetail: (runId) => request(`/api/runs/${runId}`),
  listTestCases: () => request("/api/test-cases"),
  createTestCase: (payload) =>
    request("/api/test-cases", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  deleteTestCase: (caseId) =>
    request(`/api/test-cases/${caseId}`, { method: "DELETE" }),
  exportCsvUrl: () => `${API_BASE}/api/runs/export/csv`,
  exportJsonUrl: (runId) => `${API_BASE}/api/runs/${runId}/export/json`,
};
