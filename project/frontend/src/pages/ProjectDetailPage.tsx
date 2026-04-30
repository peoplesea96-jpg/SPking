import React, { useState, useEffect } from "react";
import { useParams, Link } from "react-router-dom";
import Header from "../components/Header";
import Card from "../components/Card";
import { 
  getProjectDetail, getProjectTrend, getHistory, 
  addPresentationToProject, removePresentationFromProject 
} from "../api/client";
import { ProjectDetailResponse, ProjectTrendResponse, Presentation } from "../types";
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend
} from "recharts";
import html2canvas from "html2canvas";
import jsPDF from "jspdf";

const SCORE_KEYS = [
  { key: "total_score", label: "총점", color: "#02C39A" },
  { key: "gaze", label: "시선안정성", color: "#3B82F6" },
  { key: "gesture", label: "제스처", color: "#F59E0B" },
  { key: "posture", label: "자세", color: "#EF4444" },
  { key: "filler", label: "추임새", color: "#8B5CF6" },
  { key: "logic", label: "논리흐름", color: "#EC4899" },
  { key: "emotion", label: "감정일치도", color: "#10B981" },
];

const ProjectDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [project, setProject] = useState<ProjectDetailResponse | null>(null);
  const [trend, setTrend] = useState<ProjectTrendResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  const [activeTab, setActiveTab] = useState("total_score");
  
  const [showAddModal, setShowAddModal] = useState(false);
  const [history, setHistory] = useState<Presentation[]>([]);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);

  const reportRef = React.useRef<HTMLDivElement>(null);
  const [isExporting, setIsExporting] = useState(false);

  useEffect(() => {
    if (id) {
      fetchData(Number(id));
    }
  }, [id]);

  const fetchData = async (projectId: number) => {
    setLoading(true);
    try {
      const [projData, trendData] = await Promise.all([
        getProjectDetail(projectId),
        getProjectTrend(projectId)
      ]);
      setProject(projData);
      setTrend(trendData);
    } catch (err: any) {
      setError(err.message || "프로젝트 데이터를 불러오는데 실패했습니다.");
    } finally {
      setLoading(false);
    }
  };

  const openAddModal = async () => {
    setShowAddModal(true);
    setHistoryLoading(true);
    try {
      const data = await getHistory();
      const currentIds = trend?.presentations.map(p => p.id) || [];
      const available = data.filter(p => p.status === "done" && !currentIds.includes(p.id));
      setHistory(available);
    } catch (err: any) {
      setError("발표 이력을 불러오지 못했습니다.");
    } finally {
      setHistoryLoading(false);
    }
  };

  const handleAddPresentations = async () => {
    if (selectedIds.length === 0 || !id) return;
    try {
      await addPresentationToProject(Number(id), selectedIds);
      setShowAddModal(false);
      setSelectedIds([]);
      fetchData(Number(id));
    } catch (err: any) {
      alert(err.message || "발표 추가 실패");
    }
  };

  const handleRemovePresentation = async (pid: number) => {
    if (!id || !window.confirm("이 발표를 프로젝트에서 제외하시겠습니까?")) return;
    try {
      await removePresentationFromProject(Number(id), pid);
      fetchData(Number(id));
    } catch (err: any) {
      alert(err.message || "제외 실패");
    }
  };

  const toggleSelection = (pid: number) => {
    setSelectedIds(prev => 
      prev.includes(pid) ? prev.filter(id => id !== pid) : [...prev, pid]
    );
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('ko-KR', {
      year: 'numeric', month: 'long', day: 'numeric'
    });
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
    link.download = `project_report_${project?.name || "result"}.png`;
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
    pdf.save(`project_report_${project?.name || "result"}.pdf`);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-navy flex items-center justify-center">
        <div className="w-12 h-12 border-4 border-mint border-t-transparent rounded-full animate-spin"></div>
      </div>
    );
  }

  if (!project || !trend) {
    return (
      <div className="min-h-screen bg-navy text-white text-center py-20">
        프로젝트를 찾을 수 없습니다.
      </div>
    );
  }

  const chartData = trend.presentations.map((p) => ({
    name: `${p.order}회차`,
    title: p.title || `발표 ${p.id}`,
    ...p
  }));

  const latestScore = trend.presentations.length > 0 
    ? trend.presentations[trend.presentations.length - 1].total_score 
    : 0;

  return (
    <div className="min-h-screen bg-navy pb-16">
      <Header />

      <main className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8 animate-fadeIn">
        
        <Link to="/project" className="inline-flex items-center text-mgray hover:text-white transition-colors text-sm">
          &larr; 목록으로 돌아가기
        </Link>

        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 border-b border-slate-700 pb-6">
          <div>
            <h1 className="text-3xl font-bold text-white">{project.name}</h1>
            <p className="text-mgray mt-2">{project.description || "설명이 없습니다."}</p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            {/* PNG 다운로드 */}
            <button
              onClick={handleDownloadPng}
              disabled={isExporting}
              className="flex items-center gap-2 bg-slate-700 hover:bg-slate-600 disabled:opacity-50 text-white font-medium py-2 px-4 rounded-lg transition-all text-sm"
            >
              <svg xmlns="http://www.w3.org/2000/svg" className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v2a2 2 0 002 2h12a2 2 0 002-2v-2M7 10l5 5m0 0l5-5m-5 5V4" />
              </svg>
              {isExporting ? "대기..." : "PNG"}
            </button>

            {/* PDF 다운로드 */}
            <button
              onClick={handleDownloadPdf}
              disabled={isExporting}
              className="flex items-center gap-2 bg-teal hover:bg-teal/80 disabled:opacity-50 text-navy font-bold py-2 px-4 rounded-lg shadow-lg shadow-teal/20 transition-all text-sm"
            >
              <svg xmlns="http://www.w3.org/2000/svg" className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
              </svg>
              {isExporting ? "대기..." : "PDF"}
            </button>

            <button 
              onClick={openAddModal}
              className="px-6 py-2 bg-teal text-white font-bold rounded shadow-lg hover:bg-mint transition-colors"
            >
              + 발표 추가
            </button>
            <div className="bg-slate-800 border border-slate-700 rounded-lg px-6 py-4 text-center">
              <p className="text-xs text-mgray mb-1">최근 종합 점수</p>
              <p className="text-3xl font-bold text-mint">{latestScore > 0 ? `${latestScore}점` : "-"}</p>
            </div>
          </div>
        </div>

        {error && (
          <div className="p-4 bg-red-900/50 border border-red-500 rounded text-red-200">
            {error}
          </div>
        )}

        {showAddModal && (
          <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-4 animate-fadeIn">
            <div className="bg-slate-800 rounded-xl border border-slate-700 w-full max-w-2xl max-h-[80vh] flex flex-col overflow-hidden shadow-2xl">
              <div className="p-6 border-b border-slate-700 flex justify-between items-center bg-slate-800/50">
                <h3 className="text-xl font-bold text-white">기존 발표 선택</h3>
                <button onClick={() => setShowAddModal(false)} className="text-mgray hover:text-white text-2xl">&times;</button>
              </div>
              
              <div className="flex-1 overflow-y-auto p-6 space-y-3">
                {historyLoading ? (
                  <div className="flex justify-center py-10"><div className="w-8 h-8 border-3 border-mint border-t-transparent rounded-full animate-spin"></div></div>
                ) : history.length > 0 ? (
                  history.map(p => (
                    <div 
                      key={p.id} 
                      onClick={() => toggleSelection(p.id)}
                      className={`flex items-center gap-4 p-4 rounded-lg border cursor-pointer transition-all ${
                        selectedIds.includes(p.id) ? "bg-teal/10 border-teal shadow-[0_0_10px_rgba(2,195,154,0.1)]" : "bg-slate-900/50 border-slate-700 hover:border-slate-500"
                      }`}
                    >
                      <div className={`w-5 h-5 rounded border flex items-center justify-center transition-colors ${
                        selectedIds.includes(p.id) ? "bg-teal border-teal" : "border-slate-500"
                      }`}>
                        {selectedIds.includes(p.id) && <span className="text-white text-xs">✓</span>}
                      </div>
                      <div className="flex-1">
                        <p className="font-bold text-white">{p.title || `발표 #${p.id}`}</p>
                        <p className="text-xs text-mgray">{formatDate(p.created_at)}</p>
                      </div>
                      <div className="text-right">
                        <span className="text-mint font-bold">{p.total_score}점</span>
                      </div>
                    </div>
                  ))
                ) : (
                  <p className="text-center py-10 text-mgray">추가할 수 있는 새로운 발표 분석 결과가 없습니다.</p>
                )}
              </div>

              <div className="p-6 border-t border-slate-700 flex justify-end gap-3 bg-slate-800/50">
                <button onClick={() => setShowAddModal(false)} className="px-4 py-2 text-mgray hover:text-white">취소</button>
                <button 
                  onClick={handleAddPresentations}
                  disabled={selectedIds.length === 0}
                  className="px-8 py-2 bg-teal text-white font-bold rounded-lg hover:bg-mint transition-colors disabled:opacity-50"
                >
                  {selectedIds.length}개 추가하기
                </button>
              </div>
            </div>
          </div>
        )}

        <div ref={reportRef} className="bg-navy space-y-8">
          {trend.presentations.length > 0 ? (
            <>
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                <Card className="lg:col-span-2">
                  <div className="flex justify-between items-center mb-6">
                    <h3 className="text-xl font-bold text-white">성장 트렌드 차트 📈</h3>
                    <div className="flex bg-slate-900 rounded-lg p-1">
                      <button 
                        onClick={() => setActiveTab("total_score")}
                        className={`px-3 py-1 rounded text-xs transition-colors ${activeTab === "total_score" ? "bg-teal text-white" : "text-mgray hover:text-white"}`}
                      >
                        종합
                      </button>
                      <button 
                        onClick={() => setActiveTab("all")}
                        className={`px-3 py-1 rounded text-xs transition-colors ${activeTab === "all" ? "bg-teal text-white" : "text-mgray hover:text-white"}`}
                      >
                        상세비교
                      </button>
                    </div>
                  </div>
                  
                  {activeTab !== "all" && (
                    <div className="flex flex-wrap gap-2 mb-6">
                      {SCORE_KEYS.map((item) => (
                        <button
                          key={item.key}
                          onClick={() => setActiveTab(item.key)}
                          className={`px-3 py-1 rounded-full text-xs font-medium transition-colors ${
                            activeTab === item.key 
                              ? "bg-slate-700 text-mint border border-mint/30 shadow-[0_0_8px_rgba(2,195,154,0.2)]" 
                              : "bg-slate-800 text-mgray border border-transparent hover:bg-slate-700"
                          }`}
                        >
                          {item.label}
                        </button>
                      ))}
                    </div>
                  )}

                  <div className="h-[350px] w-full mt-4">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#374151" vertical={false} />
                        <XAxis dataKey="name" tick={{ fill: "#9CA3AF", fontSize: 11 }} stroke="#4B5563" />
                        <YAxis domain={[0, 100]} tick={{ fill: "#9CA3AF", fontSize: 11 }} stroke="#4B5563" />
                        <Tooltip 
                          contentStyle={{ backgroundColor: "#1F2937", border: "1px solid #374151", borderRadius: "8px", fontSize: "12px" }}
                          itemStyle={{ padding: "2px 0" }}
                        />
                        {activeTab === "all" ? (
                          SCORE_KEYS.filter(k => k.key !== "total_score").map(k => (
                            <Line key={k.key} type="monotone" dataKey={k.key} name={k.label} stroke={k.color} strokeWidth={2} dot={{ r: 3 }} activeDot={{ r: 5 }} />
                          ))
                        ) : (
                          <Line 
                            type="monotone" 
                            dataKey={activeTab} 
                            name={SCORE_KEYS.find(k => k.key === activeTab)?.label} 
                            stroke={SCORE_KEYS.find(k => k.key === activeTab)?.color || "#02C39A"} 
                            strokeWidth={3} 
                            dot={{ r: 4 }} 
                            activeDot={{ r: 7 }} 
                          />
                        )}
                        {activeTab === "all" && <Legend wrapperStyle={{ paddingTop: "20px", fontSize: "11px" }} />}
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </Card>

                <div className="space-y-6">
                  <Card className="bg-teal/5 border-teal/20 h-full flex flex-col">
                    <div className="flex items-center gap-2 mb-6">
                      <span className="text-2xl">✨</span>
                      <h3 className="text-xl font-bold text-white">AI 성장 진단</h3>
                    </div>
                    
                    <div className="flex-1 space-y-8">
                      <div>
                        <p className="text-sm text-mgray mb-3">가장 많이 개선된 항목</p>
                        <div className="flex items-center gap-4">
                          <div className="w-12 h-12 bg-teal/20 rounded-full flex items-center justify-center text-2xl">📈</div>
                          <div>
                            <p className="text-xl font-bold text-mint">{trend.most_improved || "데이터 분석 중"}</p>
                            <p className="text-xs text-mgray mt-1">이전 대비 가장 큰 상승폭을 보였습니다.</p>
                          </div>
                        </div>
                      </div>

                      <div className="pt-6 border-t border-slate-700/50">
                        <p className="text-sm text-mgray mb-3">가장 보완이 필요한 항목</p>
                        <div className="flex items-center gap-4">
                          <div className="w-12 h-12 bg-amber-500/10 rounded-full flex items-center justify-center text-2xl">⚠️</div>
                          <div>
                            <p className="text-xl font-bold text-amber-400">{trend.needs_work || "데이터 분석 중"}</p>
                            <p className="text-xs text-mgray mt-1">다음 발표에서 중점적으로 관리해 보세요.</p>
                          </div>
                        </div>
                      </div>
                    </div>

                    <div className="mt-8 p-3 bg-slate-900/50 rounded-lg text-xs text-mgray leading-relaxed italic">
                      "발표 데이터가 쌓일수록 더 정교한 성향 분석과 맞춤형 팁이 제공됩니다."
                    </div>
                  </Card>
                </div>
              </div>

              <section className="animate-fadeInUp" style={{ animationDelay: "0.2s" }}>
                <div className="flex justify-between items-end mb-4">
                  <h3 className="text-lg font-bold text-white">소속 발표 목록</h3>
                  <p className="text-xs text-mgray">총 {trend.presentations.length}개의 발표가 연결됨</p>
                </div>
                <div className="bg-slate-800 rounded-xl border border-slate-700 overflow-hidden shadow-xl">
                  <table className="w-full text-left text-sm text-mgray">
                    <thead className="text-xs text-mgray uppercase bg-slate-900/80">
                      <tr>
                        <th className="px-6 py-4">회차</th>
                        <th className="px-6 py-4">제목</th>
                        <th className="px-6 py-4">분석 날짜</th>
                        <th className="px-6 py-4">총점</th>
                        <th className="px-6 py-4 text-right">작업</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-700">
                      {trend.presentations.map((p) => (
                        <tr key={p.id} className="hover:bg-slate-700/30 transition-colors group">
                          <td className="px-6 py-4 font-mono text-xs">{p.order}회차</td>
                          <td className="px-6 py-4">
                            <Link to={`/report/${p.id}`} className="font-bold text-white hover:text-mint transition-colors">
                              {p.title || `발표 #${p.id}`}
                            </Link>
                          </td>
                          <td className="px-6 py-4 text-xs">{formatDate(p.date)}</td>
                          <td className="px-6 py-4">
                            <span className="bg-slate-900 px-2 py-1 rounded text-mint font-bold border border-mint/20">
                              {p.total_score}점
                            </span>
                          </td>
                          <td className="px-6 py-4 text-right">
                            <button 
                              onClick={() => handleRemovePresentation(p.id)}
                              className="text-xs text-mgray hover:text-red-400 transition-colors"
                            >
                              제거
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </>
          ) : (
            <div className="text-center py-24 bg-slate-800/30 rounded-2xl border border-slate-700 border-dashed animate-pulse">
              <p className="text-xl text-mgray font-bold">프로젝트에 등록된 발표가 없습니다.</p>
              <p className="text-sm text-mgray mt-3">우측 상단의 "+ 발표 추가" 버튼을 눌러 기존 발표 결과를 연결해 보세요.</p>
              <button 
                onClick={openAddModal}
                className="mt-8 px-8 py-3 bg-slate-700 text-white font-bold rounded-lg hover:bg-slate-600 transition-colors"
              >
                지금 발표 추가하기
              </button>
            </div>
          )}
        </div>

      </main>
    </div>
  );
};

export default ProjectDetailPage;
