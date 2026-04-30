/**
 * 멘토 비교 페이지
 */
import React, { useState, useEffect, useRef } from "react";
import html2canvas from "html2canvas";
import jsPDF from "jspdf";
import Header from "../components/Header";
import Card from "../components/Card";
import MentorRadarChart, { MentorRadarData } from "../components/MentorRadarChart";
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell
} from "recharts";
import { 
  getMentors, getHistory, compareMentor, registerMentor, downloadAndAnalyze, deleteMentor
} from "../api/client";
import { usePolling } from "../hooks/usePolling";
import { Mentor, Presentation, Comparison, ComparisonItem } from "../types";

const SCORE_LABELS: Record<string, string> = {
  gaze_score: "시선 안정성",
  gesture_score: "제스처",
  posture_score: "자세",
  filler_score: "추임새",
  logic_score: "논리 흐름",
  emotion_score: "언어·감정 일치"
};

const MentorPage: React.FC = () => {
  const [mentors, setMentors] = useState<Mentor[]>([]);
  const [history, setHistory] = useState<Presentation[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // 멘토 등록 관련 상태
  const [showRegister, setShowRegister] = useState(false);
  const [youtubeUrl, setYoutubeUrl] = useState("");
  const [mentorName, setMentorName] = useState("");
  const [registerStep, setRegisterStep] = useState<"input_url" | "analyzing" | "input_name">("input_url");
  const [analyzedPresId, setAnalyzedPresId] = useState<number | null>(null);

  // 비교 섹션 상태
  const [selectedMentorId, setSelectedMentorId] = useState<number | "">("");
  const [selectedMyPresId, setSelectedMyPresId] = useState<number | "">("");
  const [comparisonResult, setComparisonResult] = useState<Comparison | null>(null);
  const [comparing, setComparing] = useState(false);

  // 캡처 및 다운로드 관련
  const reportRef = useRef<HTMLDivElement>(null);
  const [isExporting, setIsExporting] = useState(false);

  // 폴링 상태 확인 (새 멘토 분석용)
  const { status: pollingStatus } = usePolling(analyzedPresId);

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    if (registerStep === "analyzing") {
      if (pollingStatus === "done") {
        setRegisterStep("input_name");
      } else if (pollingStatus === "error") {
        setError("유튜브 영상 분석 중 오류가 발생했습니다.");
        setRegisterStep("input_url");
        setAnalyzedPresId(null);
      }
    }
  }, [pollingStatus, registerStep]);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [mentorsData, historyData] = await Promise.all([
        getMentors(),
        getHistory()
      ]);
      setMentors(mentorsData);
      
      // 분석이 완료된 내 발표만 필터링
      const doneHistory = historyData.filter(h => h.status === "done");
      setHistory(doneHistory);
    } catch (err) {
      console.error(err);
      setError("데이터를 불러오는데 실패했습니다.");
    } finally {
      setLoading(false);
    }
  };

  // 유튜브 분석 시작 -> 완료 시 이름 입력으로 넘어감
  const handleAnalyzeYoutube = async () => {
    if (!youtubeUrl) return;
    setRegisterStep("analyzing");
    setError(null);
    try {
      // presType은 일단 GENERAL로 통일
      const res = await downloadAndAnalyze(youtubeUrl, "GENERAL");
      setAnalyzedPresId(res.presentation_id);
      // 이후 usePolling이 상태를 확인하여 done일 때 input_name으로 전환함
    } catch (err: any) {
      setError(err.message || "유튜브 영상 다운로드 또는 분석 시작에 실패했습니다.");
      setRegisterStep("input_url");
      setAnalyzedPresId(null);
    }
  };

  // 멘토 최종 등록
  const handleRegisterMentor = async () => {
    if (!mentorName || !analyzedPresId) return;
    try {
      await registerMentor(mentorName, analyzedPresId);
      // 성공 후 초기화 및 목록 갱신
      setShowRegister(false);
      setYoutubeUrl("");
      setMentorName("");
      setRegisterStep("input_url");
      setAnalyzedPresId(null);
      fetchData();
    } catch (err: any) {
      setError(err.message || "멘토 등록에 실패했습니다.");
    }
  };

  // 멘토 삭제
  const handleDeleteMentor = async (id: number, name: string) => {
    if (window.confirm(`'${name}' 멘토를 정말 삭제하시겠습니까? (관련된 비교 기록도 모두 삭제됩니다)`)) {
      try {
        await deleteMentor(id);
        fetchData();
        if (selectedMentorId === id) {
          setSelectedMentorId("");
          setComparisonResult(null);
        }
      } catch (err: any) {
        alert(err.message || "멘토 삭제에 실패했습니다.");
      }
    }
  };

  // 비교 시작
  const handleCompare = async () => {
    if (!selectedMentorId || !selectedMyPresId) return;
    setComparing(true);
    setError(null);
    try {
      const result = await compareMentor(Number(selectedMentorId), Number(selectedMyPresId));
      setComparisonResult(result);
    } catch (err: any) {
      setError(err.message || "비교 분석에 실패했습니다.");
    } finally {
      setComparing(false);
    }
  };

  /** 공통: html2canvas로 캡처 → canvas 반환 */
  const captureReport = async (): Promise<HTMLCanvasElement | null> => {
    if (!reportRef.current) return null;
    setIsExporting(true);
    try {
      const canvas = await html2canvas(reportRef.current, {
        backgroundColor: "#0D1B2A",  // bg-navy 색상
        scale: 2,                     // 레티나 대응
        useCORS: true,
        logging: false,
      });
      return canvas;
    } finally {
      setIsExporting(false);
    }
  };

  /** PNG 다운로드 */
  const handleDownloadPng = async () => {
    const canvas = await captureReport();
    if (!canvas) return;
    const link = document.createElement("a");
    link.download = `mentor_comparison_${selectedMyPresId}.png`;
    link.href = canvas.toDataURL("image/png");
    link.click();
  };

  /** PDF 다운로드 */
  const handleDownloadPdf = async () => {
    const canvas = await captureReport();
    if (!canvas) return;

    const imgData = canvas.toDataURL("image/png");
    const pageW = 210;  // A4 mm
    const pageH = Math.round((canvas.height / canvas.width) * pageW);

    const pdf = new jsPDF({
      orientation: pageH > pageW ? "portrait" : "landscape",
      unit: "mm",
      format: [pageW, pageH],
    });

    pdf.addImage(imgData, "PNG", 0, 0, pageW, pageH);
    pdf.save(`mentor_comparison_${selectedMyPresId}.pdf`);
  };

  // 날짜 포맷
  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('ko-KR', {
      year: 'numeric', month: 'long', day: 'numeric'
    });
  };

  // 레이더 차트 데이터 변환
  const getRadarData = (): MentorRadarData[] => {
    if (!comparisonResult) return [];
    return Object.entries(comparisonResult.comparison_data).map(([key, value]) => {
      const v = value as ComparisonItem;
      return {
        subject: SCORE_LABELS[key] || key,
        mentor: 100, // 멘토를 기준으로 100%
        me: v.achievement_rate
      };
    });
  };

  // 바 차트 데이터 변환 및 정렬
  const getBarData = () => {
    if (!comparisonResult) return [];
    const data = Object.entries(comparisonResult.comparison_data).map(([key, value]) => {
      const v = value as ComparisonItem;
      return {
        name: SCORE_LABELS[key] || key,
        rate: v.achievement_rate,
        myScore: v.my_score,
        mentorScore: v.mentor_score
      };
    });
    // 달성률 오름차순 정렬 (낮은 게 위에 오도록)
    return data.sort((a, b) => a.rate - b.rate);
  };

  const barData = getBarData();
  const lowestRateItem = barData.length > 0 ? barData[0] : null;

  return (
    <div className="min-h-screen bg-navy pb-16">
      <Header />

      <main className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        
        {/* 헤더 섹션 */}
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-3xl font-bold text-white">멘토 비교 🎯</h1>
            <p className="text-mgray mt-2">나의 발표를 유명 연사와 비교 분석하고 부족한 점을 개선해보세요.</p>
          </div>
          <button 
            onClick={() => setShowRegister(!showRegister)}
            className="px-4 py-2 bg-slate-800 text-white rounded hover:bg-slate-700 transition-colors border border-slate-600"
          >
            {showRegister ? "취소" : "+ 새 멘토 등록"}
          </button>
        </div>

        {error && (
          <div className="p-4 bg-red-900/50 border border-red-500 rounded text-red-200">
            {error}
          </div>
        )}

        {/* 멘토 등록 섹션 */}
        {showRegister && (
          <Card className="border border-mint/30 bg-slate-800/50">
            <h3 className="text-xl font-bold text-white mb-4">새 멘토 영상 등록</h3>
            
            {registerStep === "input_url" && (
              <div className="space-y-4">
                <p className="text-sm text-mgray">분석할 유튜브 영상 URL을 입력하세요. 분석에는 1~3분 정도 소요됩니다.</p>
                <div className="flex gap-2">
                  <input 
                    type="text" 
                    value={youtubeUrl}
                    onChange={(e) => setYoutubeUrl(e.target.value)}
                    placeholder="https://www.youtube.com/watch?v=..."
                    className="flex-1 bg-white border border-slate-300 rounded px-4 py-2 text-black placeholder-gray-400 focus:outline-none focus:border-mint focus:ring-1 focus:ring-mint"
                  />
                  <button 
                    onClick={handleAnalyzeYoutube}
                    disabled={!youtubeUrl}
                    className="px-6 py-2 bg-teal text-white font-medium rounded hover:bg-mint transition-colors disabled:opacity-50"
                  >
                    분석 시작
                  </button>
                </div>
              </div>
            )}

            {registerStep === "analyzing" && (
              <div className="text-center py-8 space-y-4">
                <div className="w-12 h-12 border-4 border-mint border-t-transparent rounded-full animate-spin mx-auto"></div>
                <p className="text-white font-medium">유튜브 영상을 분석 중입니다...</p>
                <p className="text-sm text-mgray">잠시만 기다려주세요.</p>
              </div>
            )}

            {registerStep === "input_name" && (
              <div className="space-y-4">
                <p className="text-sm text-green-400">✅ 분석이 완료되었습니다. 멘토의 이름을 지정해주세요.</p>
                <div className="flex gap-2">
                  <input 
                    type="text" 
                    value={mentorName}
                    onChange={(e) => setMentorName(e.target.value)}
                    placeholder="예: 스티브 잡스 (아이폰 발표)"
                    className="flex-1 bg-white border border-slate-300 rounded px-4 py-2 text-black placeholder-gray-400 focus:outline-none focus:border-mint focus:ring-1 focus:ring-mint"
                  />
                  <button 
                    onClick={handleRegisterMentor}
                    disabled={!mentorName}
                    className="px-6 py-2 bg-teal text-white font-medium rounded hover:bg-mint transition-colors disabled:opacity-50"
                  >
                    등록 완료
                  </button>
                </div>
              </div>
            )}
          </Card>
        )}

        {/* 멘토 목록 섹션 */}
        {mentors.length > 0 && !showRegister && (
          <section>
            <h3 className="text-lg font-medium text-white mb-4">등록된 멘토 목록</h3>
            <div className="grid gap-4 grid-cols-1 sm:grid-cols-2 lg:grid-cols-3">
              {mentors.map(m => (
                <div key={m.id} className="bg-slate-800 rounded-lg p-4 border border-slate-700 relative group">
                  <button 
                    onClick={() => handleDeleteMentor(m.id, m.name)}
                    className="absolute top-2 right-2 text-mgray hover:text-red-500 opacity-0 group-hover:opacity-100 transition-all text-xl focus:outline-none"
                    title="삭제"
                  >
                    &times;
                  </button>
                  <div className="flex items-center gap-3 mb-3">
                    <div className="w-10 h-10 rounded-full bg-slate-700 flex items-center justify-center text-xl">👤</div>
                    <div>
                      <h4 className="font-bold text-white">{m.name}</h4>
                      <p className="text-xs text-mgray">{formatDate(m.created_at)} 등록</p>
                    </div>
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    <div className="bg-slate-900 px-2 py-1 rounded">
                      <span className="text-mgray">시선:</span> <span className="text-white font-medium">{m.gaze_score}점</span>
                    </div>
                    <div className="bg-slate-900 px-2 py-1 rounded">
                      <span className="text-mgray">논리:</span> <span className="text-white font-medium">{m.logic_score}점</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* 비교 설정 섹션 */}
        <Card>
          <h3 className="text-xl font-bold text-white mb-6">분석 대상 선택</h3>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-8 items-end">
            <div className="space-y-2">
              <label className="block text-sm font-medium text-mgray">멘토 선택</label>
              <select 
                value={selectedMentorId}
                onChange={(e) => setSelectedMentorId(e.target.value ? Number(e.target.value) : "")}
                className="w-full rounded px-4 py-3 focus:outline-none focus:border-mint border"
                style={{ backgroundColor: "#1E293B", color: "#FFFFFF", borderColor: "#334155" }}
              >
                <option value="" style={{ backgroundColor: "#1E293B", color: "#FFFFFF" }}>-- 멘토를 선택하세요 --</option>
                {mentors.map(m => (
                  <option key={m.id} value={m.id} style={{ backgroundColor: "#1E293B", color: "#FFFFFF" }}>{m.name}</option>
                ))}
              </select>
            </div>

            <div className="space-y-2">
              <label className="block text-sm font-medium text-mgray">내 영상 선택 (완료된 분석본)</label>
              <select 
                value={selectedMyPresId}
                onChange={(e) => setSelectedMyPresId(e.target.value ? Number(e.target.value) : "")}
                className="w-full rounded px-4 py-3 focus:outline-none focus:border-mint border"
                style={{ backgroundColor: "#1E293B", color: "#FFFFFF", borderColor: "#334155" }}
              >
                <option value="" style={{ backgroundColor: "#1E293B", color: "#FFFFFF" }}>-- 내 발표를 선택하세요 --</option>
                {history.map(h => (
                  <option key={h.id} value={h.id} style={{ backgroundColor: "#1E293B", color: "#FFFFFF" }}>{h.title || `발표 #${h.id}`}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="mt-8 text-center">
            <button 
              onClick={handleCompare}
              disabled={!selectedMentorId || !selectedMyPresId || comparing}
              className="px-8 py-3 bg-mint text-navy font-bold rounded-full hover:bg-teal hover:text-white transition-colors disabled:opacity-50 disabled:cursor-not-allowed shadow-[0_0_15px_rgba(2,195,154,0.3)]"
            >
              {comparing ? "비교 분석 중..." : "멘토와 내 발표 비교하기"}
            </button>
          </div>
        </Card>

        {/* 비교 결과 리포트 */}
        {comparisonResult && (
          <div className="space-y-6 animate-fadeIn mt-12 bg-navy p-4 rounded-xl -mx-4" ref={reportRef}>
            
            <div className="flex flex-col md:flex-row justify-between items-center mb-8 gap-4 border-b border-slate-700 pb-4">
              <h2 className="text-2xl font-bold text-white">비교 리포트</h2>
              
              <div className="flex flex-wrap gap-3">
                {/* PNG 다운로드 */}
                <button
                  onClick={handleDownloadPng}
                  disabled={isExporting}
                  className="flex items-center gap-2 bg-slate-700 hover:bg-slate-600 disabled:opacity-50 disabled:cursor-not-allowed text-white font-medium py-2 px-4 rounded-lg transition-all active:scale-95 text-sm"
                >
                  <svg xmlns="http://www.w3.org/2000/svg" className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v2a2 2 0 002 2h12a2 2 0 002-2v-2M7 10l5 5m0 0l5-5m-5 5V4" />
                  </svg>
                  {isExporting ? "캡처 중..." : "PNG 저장"}
                </button>

                {/* PDF 다운로드 */}
                <button
                  onClick={handleDownloadPdf}
                  disabled={isExporting}
                  className="flex items-center gap-2 bg-teal hover:bg-teal/80 disabled:opacity-50 disabled:cursor-not-allowed text-navy font-bold py-2 px-4 rounded-lg shadow-lg shadow-teal/20 transition-all active:scale-95 text-sm"
                >
                  <svg xmlns="http://www.w3.org/2000/svg" className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
                  </svg>
                  {isExporting ? "변환 중..." : "PDF 저장"}
                </button>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* 레이더 차트 */}
              <Card>
                <h3 className="text-lg font-bold text-white mb-4">항목별 달성률 (목표 대비)</h3>
                <p className="text-xs text-mgray mb-4 text-center">점선: 멘토 (100% 기준) / 채색: 나의 달성률</p>
                <MentorRadarChart data={getRadarData()} />
              </Card>

              {/* 개선 코멘트 & 최우선 항목 */}
              <div className="space-y-6">
                <Card>
                  <h3 className="text-lg font-bold text-white mb-4">AI 멘토 코멘트</h3>
                  <div className="bg-slate-800 rounded p-5 border-l-4 border-teal">
                    <p className="text-lg text-white leading-relaxed whitespace-pre-wrap">
                      "{comparisonResult.ai_comment}"
                    </p>
                  </div>
                </Card>

                {lowestRateItem && (
                  <Card className="border border-red-500/30">
                    <h3 className="text-lg font-bold text-red-400 mb-2">🚨 이 항목부터 개선하세요!</h3>
                    <p className="text-white">
                      현재 <span className="font-bold text-mint">{lowestRateItem.name}</span> 달성률이 
                      <span className="font-bold text-red-400 ml-1">{lowestRateItem.rate}%</span>로 가장 낮습니다.
                    </p>
                    <p className="text-sm text-mgray mt-2">
                      (나: {lowestRateItem.myScore}점 / 멘토: {lowestRateItem.mentorScore}점)
                    </p>
                  </Card>
                )}
              </div>
            </div>

            {/* 막대 차트 */}
            <Card>
              <h3 className="text-lg font-bold text-white mb-4">상세 항목별 달성률</h3>
              <ResponsiveContainer width="100%" height={350}>
                <BarChart data={barData} layout="vertical" margin={{ top: 5, right: 30, left: 40, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#374151" horizontal={true} vertical={false} />
                  <XAxis type="number" domain={[0, 100]} tick={{ fill: "#9CA3AF" }} />
                  <YAxis dataKey="name" type="category" tick={{ fill: "#e2e8f0", fontSize: 13 }} width={100} />
                  <Tooltip 
                    contentStyle={{ backgroundColor: "#1F2937", border: "1px solid #374151", borderRadius: "6px" }}
                    formatter={(value: number, name: string) => [`${value}%`, name === "rate" ? "달성률" : name]}
                  />
                  <Bar dataKey="rate" radius={[0, 4, 4, 0]} maxBarSize={40}>
                    {barData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.rate < 50 ? "#EF4444" : entry.rate < 80 ? "#F59E0B" : "#10B981"} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
              <div className="flex justify-center gap-6 mt-4 text-sm">
                <div className="flex items-center gap-2"><div className="w-3 h-3 bg-red-500 rounded-sm"></div><span className="text-mgray">~50% (부족)</span></div>
                <div className="flex items-center gap-2"><div className="w-3 h-3 bg-yellow-500 rounded-sm"></div><span className="text-mgray">~80% (보통)</span></div>
                <div className="flex items-center gap-2"><div className="w-3 h-3 bg-green-500 rounded-sm"></div><span className="text-mgray">80%~ (우수)</span></div>
              </div>
            </Card>

          </div>
        )}
      </main>
    </div>
  );
};

export default MentorPage;
