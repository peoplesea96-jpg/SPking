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
import Login from "./pages/Login";
import Register from "./pages/Register";

const RequireAuth: React.FC<{ children: React.ReactElement }> = ({ children }) => {
  const token = typeof window !== "undefined" ? localStorage.getItem("token") : null;
  if (!token || token === "undefined") {
    return <Navigate to="/login" replace />;
  }
  return children;
};

const App: React.FC = () => {
  const token = localStorage.getItem("token");
  const isLoggedIn = token && token !== "undefined";

  return (
    <Router>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />

        <Route
          element={
            <RequireAuth>
              <Layout />
            </RequireAuth>
          }
        >
          <Route path="/analyze" element={<Home />} />
          <Route path="/mentor" element={<MentorPage />} />
          <Route path="/project" element={<ProjectPage />} />
          <Route path="/project/:id" element={<ProjectDetailPage />} />
          <Route path="/report/:id" element={<Report />} />
          <Route path="/history" element={<History />} />
          <Route path="/pricing" element={<Pricing />} />
        </Route>

        <Route path="/" element={isLoggedIn ? <Navigate to="/analyze" replace /> : <Navigate to="/login" replace />} />
        <Route path="*" element={isLoggedIn ? <Navigate to="/analyze" replace /> : <Navigate to="/login" replace />} />
      </Routes>
    </Router>
  );
};

export default App;
