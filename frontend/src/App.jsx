import { Suspense, lazy } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";

const OverviewPage = lazy(() => import("./pages/OverviewPage"));
const ApiTesterPage = lazy(() => import("./pages/ApiTesterPage"));
const LoadTesterPage = lazy(() => import("./pages/LoadTesterPage"));
const HistoryPage = lazy(() => import("./pages/HistoryPage"));

export default function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Suspense fallback={<p>Loading view...</p>}>
          <Routes>
            <Route path="/" element={<OverviewPage />} />
            <Route path="/tester" element={<ApiTesterPage />} />
            <Route path="/load" element={<LoadTesterPage />} />
            <Route path="/history" element={<HistoryPage />} />
          </Routes>
        </Suspense>
      </Layout>
    </BrowserRouter>
  );
}
