/**
 * App 컴포넌트 (메인 라우터)
 * 사이드바 + 메인 콘텐츠 레이아웃
 */
import React from "react";
import { BrowserRouter as Router, Routes, Route, Navigate } from "react-router-dom";
import Layout from "./components/Layout";
import Home from "./pages/Home";
import Report from "./pages/Report";
import History from "./pages/History";
import Pricing from "./pages/Pricing";
import MentorPage from "./pages/MentorPage";
import ProjectPage from "./pages/ProjectPage";
import ProjectDetailPage from "./pages/ProjectDetailPage";

const App: React.FC = () => {
  return (
    <Router>
      <Routes>
        {/* 사이드바 레이아웃이 적용되는 라우트 */}
        <Route element={<Layout />}>
          <Route path="/analyze" element={<Home />} />
          <Route path="/mentor" element={<MentorPage />} />
          <Route path="/project" element={<ProjectPage />} />
          <Route path="/project/:id" element={<ProjectDetailPage />} />
          <Route path="/report/:id" element={<Report />} />
          <Route path="/history" element={<History />} />
          <Route path="/pricing" element={<Pricing />} />
        </Route>

        {/* 루트 경로는 /analyze로 리다이렉트 */}
        <Route path="/" element={<Navigate to="/analyze" replace />} />

        {/* 매칭되지 않는 경로도 /analyze로 리다이렉트 */}
        <Route path="*" element={<Navigate to="/analyze" replace />} />
      </Routes>
    </Router>
  );
};

export default App;
