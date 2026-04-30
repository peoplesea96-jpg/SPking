/**
 * 레이아웃 컴포넌트
 * 좌측 사이드바 + 우측 메인 콘텐츠 구조
 */
import React from "react";
import { Outlet } from "react-router-dom";
import Sidebar from "./Sidebar";

const Layout: React.FC = () => {
  return (
    <div className="app-layout">
      <Sidebar />
      <main className="app-main">
        <Outlet />
      </main>
    </div>
  );
};

export default Layout;
