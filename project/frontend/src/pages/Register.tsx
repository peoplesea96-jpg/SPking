import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { register } from "../api/client";

/**
 * Register 페이지
 * - 이메일과 비밀번호로 회원가입을 수행합니다.
 * - 비개발자도 이해하기 쉬운 문구와 에러 메시지를 제공합니다.
 * - 회원가입 성공 시 `access_token`을 localStorage에 저장하고 홈('/')으로 이동합니다.
 */
const Register: React.FC = () => {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!email.trim()) {
      setError("이메일을 입력해주세요.");
      return;
    }
    if (password.length < 6) {
      setError("비밀번호는 최소 6자 이상이어야 합니다.");
      return;
    }
    if (password !== confirm) {
      setError("비밀번호와 확인 비밀번호가 일치하지 않습니다.");
      return;
    }

    setLoading(true);
    try {
      const res = await register(email.trim(), password);
      if (res && (res as any).access_token) {
        localStorage.setItem("access_token", (res as any).access_token);
        navigate("/");
      } else {
        setError("회원가입에 실패했습니다. 토큰이 반환되지 않았습니다.");
      }
    } catch (err: any) {
      console.error("Register error:", err);
      if (err?.response?.data?.detail) {
        setError(typeof err.response.data.detail === "string" ? err.response.data.detail : err.response.data.detail.message || "회원가입 오류");
      } else if (err?.message) {
        setError(err.message);
      } else {
        setError("네트워크 오류가 발생했습니다.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: 460, margin: "48px auto", padding: 20 }}>
      <h1 style={{ marginBottom: 12 }}>회원가입</h1>
      <form onSubmit={handleSubmit}>
        <div style={{ marginBottom: 8 }}>
          <label style={{ display: "block", marginBottom: 4 }}>이메일</label>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
            required
            style={{ width: "100%", padding: 8, boxSizing: "border-box" }}
          />
        </div>

        <div style={{ marginBottom: 8 }}>
          <label style={{ display: "block", marginBottom: 4 }}>비밀번호</label>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="비밀번호 (최소 6자)"
            required
            maxLength={72}
            style={{ width: "100%", padding: 8, boxSizing: "border-box" }}
          />
        </div>

        <div style={{ marginBottom: 12 }}>
          <label style={{ display: "block", marginBottom: 4 }}>비밀번호 확인</label>
          <input
            type="password"
            value={confirm}
            onChange={(e) => setConfirm(e.target.value)}
            placeholder="비밀번호 확인"
            required
            maxLength={72}
            style={{ width: "100%", padding: 8, boxSizing: "border-box" }}
          />
        </div>

        {error && (
          <div style={{ color: "#a00", marginBottom: 12 }}>{error}</div>
        )}

        <div>
          <button
            type="submit"
            disabled={loading}
            style={{ padding: "8px 16px", cursor: loading ? "not-allowed" : "pointer" }}
          >
            {loading ? "가입 중..." : "회원가입"}
          </button>
        </div>
      </form>

      <div style={{ marginTop: 14 }}>
        <span>이미 계정이 있으신가요? </span>
        <a href="/login">로그인</a>
      </div>
    </div>
  );
};

export default Register;
