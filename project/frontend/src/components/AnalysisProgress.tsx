/**
 * 분석 진행 상태 컴포넌트
 * - 숫자/단계 번호 표시 제거
 * - 프로그레스바는 한 방향(전진)으로만 순환하지 않음
 * - 현재 단계 텍스트만 표시
 */
import React, { useState, useEffect } from "react";
import Card from "./Card";

const STEPS = [
  "영상 로드 중...",
  "CV 분석 중 (시선 · 제스처 · 자세)",
  "음성 분석 중 (STT · 추임새 · 속도)",
  "논리흐름 평가 중",
  "통계 집계 중",
];

// 각 단계 체류 시간(ms)
const STEP_DURATION = 3000;

const AnalysisProgress: React.FC = () => {
  const [currentStep, setCurrentStep] = useState(0);

  useEffect(() => {
    // 마지막 단계에 도달하면 더 이상 진행하지 않음
    if (currentStep >= STEPS.length - 1) return;

    const timer = setTimeout(() => {
      setCurrentStep((prev) => prev + 1);
    }, STEP_DURATION);

    return () => clearTimeout(timer);
  }, [currentStep]);

  // 0%(첫 단계) ~ 100%(마지막 단계) — 절대 역방향 없음
  const progress = Math.round(((currentStep + 1) / STEPS.length) * 100);

  return (
    <div className="min-h-screen bg-navy flex items-center justify-center">
      <Card className="text-center max-w-md w-full">

        {/* 스피너 */}
        <div className="mb-6">
          <div className="inline-block animate-spin rounded-full h-16 w-16 border-4 border-teal border-t-transparent" />
        </div>

        {/* 제목 */}
        <h2 className="text-xl font-bold text-white mb-2">
          발표 분석 중
        </h2>

        {/* 현재 단계 텍스트 */}
        <p className="text-teal text-base mb-6 min-h-[1.5rem]">
          {STEPS[currentStep]}
        </p>

        {/* 진행 바 */}
        <div className="w-full bg-slate-700 rounded-full h-2 mb-2">
          <div
            className="bg-teal h-2 rounded-full transition-all duration-700 ease-out"
            style={{ width: `${progress}%` }}
          />
        </div>

        {/* 진행률 숫자 (단계 번호 X, 퍼센트 O) */}
        <p className="text-mgray text-xs mb-6 text-right">{progress}%</p>

        <p className="text-mgray text-sm">
          분석이 완료될 때까지 잠시만 기다려주세요.
        </p>
      </Card>
    </div>
  );
};

export default AnalysisProgress;