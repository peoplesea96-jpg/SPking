/**
 * Pricing 페이지
 */
import React, { useState } from "react";
import Card from "../components/Card";

const Pricing: React.FC = () => {
  const [isYearly, setIsYearly] = useState(false);

  const plans = [
    {
      name: "Free",
      price: { monthly: 0, yearly: 0 },
      target: "학생·취준생",
      features: [
        { text: "월 3회 분석", included: true },
        { text: "기본 리포트", included: true },
        { text: "레이더 차트", included: true },
        { text: "상세 타임라인", included: false },
        { text: "AI 교정 코멘트", included: false }
      ],
      buttonText: "무료로 시작하기",
      buttonStyle: "bg-slate-600 hover:bg-slate-500 text-white"
    },
    {
      name: "Premium",
      price: { monthly: 9900, yearly: 7920 },
      target: "직장인·유튜버",
      features: [
        { text: "무제한 분석", included: true },
        { text: "상세 타임라인 리포트", included: true },
        { text: "AI 개선 코멘트", included: true },
        { text: "90일 이력 보관", included: true },
        { text: "발표 유형별 기준값", included: false }
      ],
      buttonText: "Premium 시작하기",
      buttonStyle: "bg-teal hover:bg-teal/80 text-navy"
    },
    {
      name: "Premium Pro",
      price: { monthly: 29900, yearly: 23920 },
      target: "스타트업 대표·고급 사용자",
      features: [
        { text: "무제한 분석", included: true },
        { text: "발표 유형별 맞춤 기준", included: true },
        { text: "CV×NLP 교차 분석", included: true },
        { text: "GPT 스크립트 교정", included: true },
        { text: "무제한 이력 + 내보내기", included: true }
      ],
      buttonText: "Pro 시작하기",
      buttonStyle: "bg-teal hover:bg-teal/80 text-navy",
      isPopular: true
    },
    {
      name: "B2B",
      price: { monthly: 99000, yearly: 79200 },
      target: "교수·기업·교육기관",
      features: [
        { text: "다수 계정 통합 관리", included: true },
        { text: "그룹별 비교 리포트", included: true },
        { text: "LMS·사내 시스템 연동", included: true },
        { text: "전담 고객 지원", included: true },
        { text: "맞춤 개발 지원", included: true }
      ],
      buttonText: "도입 문의하기",
      buttonStyle: "bg-slate-600 hover:bg-slate-500 text-white"
    }
  ];

  const formatPrice = (price: number) => {
    return price.toLocaleString();
  };

  return (
    <div className="min-h-screen bg-navy">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="text-center mb-12">
          <h1 className="text-4xl font-bold text-white mb-4">요금제</h1>
          <p className="text-mgray text-lg mb-8">
            발표 실력을 향상시킬 최적의 플랜을 선택하세요
          </p>

          {/* 연간 구독 토글 */}
          <div className="flex items-center justify-center space-x-4 mb-8">
            <span className={`text-sm ${!isYearly ? 'text-white' : 'text-mgray'}`}>
              월간
            </span>
            <button
              onClick={() => setIsYearly(!isYearly)}
              className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                isYearly ? 'bg-teal' : 'bg-slate-600'
              }`}
            >
              <span
                className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                  isYearly ? 'translate-x-6' : 'translate-x-1'
                }`}
              />
            </button>
            <span className={`text-sm ${isYearly ? 'text-white' : 'text-mgray'}`}>
              연간
              <span className="ml-2 bg-teal text-navy px-2 py-1 rounded text-xs font-medium">
                20% 할인
              </span>
            </span>
          </div>
        </div>

        {/* 요금제 카드들 */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {plans.map((plan, index) => (
            <Card
              key={index}
              className={`relative ${
                plan.isPopular
                  ? 'border-teal border-2'
                  : 'border-slate-700'
              }`}
            >
              {plan.isPopular && (
                <div className="absolute -top-3 left-1/2 transform -translate-x-1/2">
                  <div className="bg-teal text-navy px-3 py-1 rounded-full text-sm font-medium flex items-center space-x-1">
                    <span>👑</span>
                    <span>인기</span>
                  </div>
                </div>
              )}

              <div className="text-center mb-6">
                <h3 className="text-xl font-bold text-white mb-2">{plan.name}</h3>
                <p className="text-mgray text-sm mb-4">{plan.target}</p>

                <div className="mb-4">
                  <span className="text-3xl font-bold text-white">
                    {plan.price.monthly === 0 ? '무료' : `₩${formatPrice(isYearly ? plan.price.yearly : plan.price.monthly)}`}
                  </span>
                  {plan.price.monthly > 0 && (
                    <span className="text-mgray text-sm">
                      /{isYearly ? '년' : '월'}
                    </span>
                  )}
                </div>
              </div>

              <ul className="space-y-3 mb-6">
                {plan.features.map((feature, featureIndex) => (
                  <li key={featureIndex} className="flex items-center space-x-3">
                    <span className={`text-lg ${feature.included ? 'text-green-400' : 'text-red-400'}`}>
                      {feature.included ? '✓' : '✗'}
                    </span>
                    <span className={`text-sm ${feature.included ? 'text-white' : 'text-mgray'}`}>
                      {feature.text}
                    </span>
                  </li>
                ))}
              </ul>

              <button
                className={`w-full py-3 px-4 rounded-md font-medium transition-colors ${plan.buttonStyle}`}
              >
                {plan.buttonText}
              </button>
            </Card>
          ))}
        </div>

        {/* 추가 정보 */}
        <div className="text-center mt-12">
          <p className="text-mgray text-sm">
            모든 요금제는 7일 무료 체험이 가능합니다. • 결제는 안전한 Stripe를 통해 진행됩니다.
          </p>
        </div>
      </div>
    </div>
  );
};

export default Pricing;
