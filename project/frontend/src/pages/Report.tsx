/**
 * Report 페이지
 * - 분석 결과 대시보드 표시
 * - PDF / PNG 다운로드 기능 포함
 */
import React, { useRef, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import html2canvas from "html2canvas";
import jsPDF from "jspdf";
import { usePolling } from "../hooks/usePolling";
import AnalysisProgress from "../components/AnalysisProgress";
import ReportDashboard from "../components/ReportDashboard";
import Card from "../components/Card";

const Report: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const presentationId = id ? parseInt(id) : null;
  const { data, status, isLoading } = usePolling(presentationId);

  const reportRef = useRef<HTMLDivElement>(null);
  const [isExporting, setIsExporting] = useState(false);

  const handleRetry = () => navigate("/");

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
    link.download = `spking_report_${id ?? "result"}.png`;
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
    pdf.save(`spking_report_${id ?? "result"}.pdf`);
  };

  if (!presentationId) {
    return (
      <div className="min-h-screen bg-navy flex items-center justify-center">
        <Card className="text-center">
          <p className="text-red-400">잘못된 접근입니다.</p>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-navy">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">

        {/* 분석 중 */}
        {(status === "analyzing" || status === "uploaded" || isLoading) && (
          <AnalysisProgress />
        )}

        {/* 분석 완료 */}
        {status === "done" && data && (
          <>
            {/* 상단 헤더 */}
            <div className="flex flex-col md:flex-row justify-between items-start md:items-center mb-8 pb-6 border-b border-white/10 gap-4">
              <div>
                <h1 className="text-3xl font-bold text-white mb-2">분석 결과 리포트</h1>
                <p className="text-mgray">AI가 분석한 발표 피드백을 확인하세요.</p>
              </div>

              {/* 버튼 그룹 */}
              <div className="flex flex-wrap gap-3 md:justify-end">
                {/* PNG 다운로드 */}
                <button
                  id="btn-download-png"
                  onClick={handleDownloadPng}
                  disabled={isExporting}
                  className="flex items-center gap-2 bg-slate-700 hover:bg-slate-600 disabled:opacity-50 disabled:cursor-not-allowed text-white font-medium py-2.5 px-5 rounded-xl transition-all active:scale-95 text-sm"
                >
                  <svg xmlns="http://www.w3.org/2000/svg" className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v2a2 2 0 002 2h12a2 2 0 002-2v-2M7 10l5 5m0 0l5-5m-5 5V4" />
                  </svg>
                  {isExporting ? "내보내는 중..." : "PNG 저장"}
                </button>

                {/* PDF 다운로드 */}
                <button
                  id="btn-download-pdf"
                  onClick={handleDownloadPdf}
                  disabled={isExporting}
                  className="flex items-center gap-2 bg-teal hover:bg-teal/80 disabled:opacity-50 disabled:cursor-not-allowed text-navy font-bold py-2.5 px-5 rounded-xl shadow-lg shadow-teal/20 transition-all active:scale-95 text-sm"
                >
                  <svg xmlns="http://www.w3.org/2000/svg" className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
                  </svg>
                  {isExporting ? "내보내는 중..." : "PDF 저장"}
                </button>

                {/* 새 영상 분석 */}
                <button
                  id="btn-new-analysis"
                  onClick={() => navigate("/")}
                  className="flex items-center gap-2 bg-slate-700 hover:bg-slate-600 text-white font-medium py-2.5 px-5 rounded-xl transition-all active:scale-95 text-sm"
                >
                  <svg xmlns="http://www.w3.org/2000/svg" className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M15 10l4.553-2.069A1 1 0 0121 8.882V15.12a1 1 0 01-1.447.894L15 14m0 0V10m0 4H3a2 2 0 01-2-2V8a2 2 0 012-2h12v8z" />
                  </svg>
                  새 영상 분석
                </button>
              </div>
            </div>

            {/* 캡처 대상 영역 */}
            <div ref={reportRef} className="bg-navy">
              <ReportDashboard data={data} />
            </div>
          </>
        )}

        {/* 분석 실패 */}
        {status === "error" && (
          <div className="flex items-center justify-center min-h-[60vh]">
            <Card className="text-center max-w-md">
              <h2 className="text-xl font-bold text-white mb-4">분석 실패</h2>
              <p className="text-mgray mb-6">
                분석 중 오류가 발생했습니다. 다시 시도해주세요.
              </p>
              <button
                onClick={handleRetry}
                className="bg-teal hover:bg-teal/80 text-navy px-6 py-2 rounded-md font-medium transition-colors"
              >
                다시 시도
              </button>
            </Card>
          </div>
        )}

      </div>
    </div>
  );
};

export default Report;