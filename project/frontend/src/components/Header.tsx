/**
 * 헤더 컴포넌트
 */
import React from "react";
import { Link } from "react-router-dom";

const Header: React.FC = () => {
  return (
    <header className="bg-slate-900 border-b border-slate-700">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          {/* 로고 */}
          <Link to="/" className="text-xl font-bold text-mint">
            AI 발표 코칭
          </Link>

          {/* 네비게이션 */}
          <nav className="flex space-x-6">
            <Link
              to="/history"
              className="text-mgray hover:text-mint transition-colors"
            >
              발표 이력
            </Link>
            <Link
              to="/pricing"
              className="text-mgray hover:text-mint transition-colors"
            >
              요금제
            </Link>
          </nav>
        </div>
      </div>
    </header>
  );
};

export default Header;
