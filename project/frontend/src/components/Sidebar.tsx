/**
 * 사이드바 컴포넌트
 * 좌측 네비게이션 메뉴
 */
import React from "react";
import { NavLink, useNavigate } from "react-router-dom";

interface NavItem {
  to: string;
  icon: string;
  label: string;
}

const navItems: NavItem[] = [
  { to: "/analyze", icon: "🎬", label: "발표 분석" },
  { to: "/mentor", icon: "👨‍🏫", label: "멘토 비교" },
  { to: "/project", icon: "📁", label: "프로젝트" },
];

const Sidebar: React.FC = () => {
  const navigate = useNavigate();

  const handleLogout = () => {
    localStorage.clear();
    navigate("/login");
  };

  return (
    <aside className="sidebar">
      {/* 로고 */}
      <div className="sidebar-logo">
        <span className="sidebar-logo-icon">🎤</span>
        <span className="sidebar-logo-text">발표코치</span>
      </div>

      {/* 구분선 */}
      <div className="sidebar-divider" />

      {/* 네비게이션 */}
      <nav className="sidebar-nav">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) =>
              `sidebar-nav-item ${isActive ? "sidebar-nav-item--active" : ""}`
            }
          >
            <span className="sidebar-nav-icon">{item.icon}</span>
            <span className="sidebar-nav-label">{item.label}</span>
          </NavLink>
        ))}
      </nav>

      {/* 하단 영역 */}
      <div className="sidebar-footer">
        <div className="sidebar-divider" />

        {/* 로그아웃 버튼 */}
        <button
          onClick={handleLogout}
          style={{
            width: "100%",
            padding: "10px 16px",
            background: "transparent",
            color: "#ef4444",
            border: "1px solid #ef4444",
            borderRadius: "8px",
            cursor: "pointer",
            fontSize: "14px",
            marginBottom: "8px",
          }}
        >
          🚪 로그아웃
        </button>

        <div className="sidebar-footer-info">
          <span className="sidebar-footer-version">v1.0</span>
        </div>
      </div>
    </aside>
  );
};

export default Sidebar;
