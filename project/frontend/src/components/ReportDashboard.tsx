/**
 * 분석 결과 대시보드 컴포넌트
 */
import React from "react";
import {
  BarChart, Bar, ComposedChart,
  ReferenceArea, ReferenceLine, Area,
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Dot
} from "recharts";
import Card from "./Card";
import RadarChart from "./RadarChart";
import WpmTimeline from "./WpmTimeline";
import { AnalysisResult } from "../types";

interface ReportDashboardProps {
  data: AnalysisResult;
}

const ReportDashboard: React.FC<ReportDashboardProps> = ({ data }) => {

  const getGradeColor = (grade: string) => {
    switch (grade) {
      case "A+": return "bg-emerald-400";
      case "A": return "bg-green-500";
      case "B+": return "bg-yellow-500";
      case "B": return "bg-orange-500";
      default: return "bg-red-500";
    }
  };

  const wpmMin = 160;
  const wpmMax = 230;

  // radar_data가 없으면 빈 배열
  const radarChartData = data.radar_data
    ? Object.entries(data.radar_data).map(([key, value]) => ({ subject: key, value }))
    : [];

  const getScoreColor = (score: number) => {
    if (score >= 80) return "#10B981";
    if (score >= 60) return "#F59E0B";
    return "#EF4444";
  };

  // wpm_timeline: second 또는 time 둘 다 대응
  const wpmTimelineData = (data.wpm_timeline ?? []).map(p => ({
    second: p.second ?? (p as any).time ?? 0,
    wpm: p.wpm ?? (p as any).spm ?? 0,
  }));

  // gaze_heatmap: weight 또는 confidence 둘 다 대응
  const gazeDeviationAreas = (data.gaze_heatmap ?? [])
    .filter(point => {
      const w = point.weight ?? (point as any).confidence ?? 1;
      return w < 0.3;
    })
    .map(point => ({ x: point.x, y: point.y }));

  // corrections: original/revised 또는 text/suggestion 둘 다 대응
  const corrections = (data.corrections ?? []).map((c: any) => ({
    original: c.original ?? c.text ?? "",
    revised: c.revised ?? c.suggestion ?? "",
  }));

  // 안전한 배열 접근
  const fillerTimeline = data.filler_timeline ?? [];
  const historyTrend = data.history_trend ?? [];
  const improvementTips = data.improvement_tips ?? [];

  return (
    <div className="space-y-8">

      {/* ① 종합 점수 */}
      <Card className="text-center py-8">
        <div className="flex flex-col items-center space-y-4">
          {data.video_title && (
            <p className="text-slate-400 text-sm">{data.video_title}</p>
          )}
          <div className="text-6xl font-bold text-white">{data.total_score}</div>
          <div className={`px-4 py-2 rounded-full text-white font-medium ${getGradeColor(data.grade)}`}>
            {data.grade} 등급
          </div>
          <p className="text-mgray">종합 점수</p>
        </div>
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

        {/* ② 레이더 차트 */}
        <Card>
          <h3 className="text-lg font-bold text-white mb-4">항목별 분석</h3>
          <RadarChart data={radarChartData} />
        </Card>

        {/* ③ 발화 추이 */}
        <Card>
          <h3 className="text-lg font-bold text-white mb-4">발화 속도 추이 (WPM)</h3>
          <WpmTimeline data={wpmTimelineData} minWpm={wpmMin} maxWpm={wpmMax} />
        </Card>

        {/* ④ 항목별 점수 막대 */}
        <Card>
          <h3 className="text-lg font-bold text-white mb-4">상세 점수</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={radarChartData} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis type="number" domain={[0, 100]} tick={{ fill: "#9CA3AF" }} />
              <YAxis dataKey="subject" type="category" tick={{ fill: "#9CA3AF", fontSize: 12 }} width={80} />
              <Tooltip contentStyle={{ backgroundColor: "#1F2937", border: "1px solid #374151", borderRadius: "6px" }} />
              <Bar dataKey="value" radius={[0, 4, 4, 0]}
                fill="#028090"
                label={{
                  position: "right", fill: "#9CA3AF", fontSize: 11,
                  formatter: (v: number) => `${v}점`
                }}
              />
            </BarChart>
          </ResponsiveContainer>
        </Card>

        {/* ⑤ CV × NLP 교차 타임라인 */}
        <Card>
          <h3 className="text-lg font-bold text-white mb-4">시선 × 추임새 분석</h3>
          {wpmTimelineData.length === 0 ? (
            <p className="text-mgray text-center py-8">데이터가 없습니다.</p>
          ) : (
            <ResponsiveContainer width="100%" height={300}>
              <ComposedChart data={wpmTimelineData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis dataKey="second" tick={{ fill: "#9CA3AF" }}
                  label={{ value: "시간(초)", position: "insideBottom", offset: -5, fill: "#9CA3AF" }} />
                <YAxis tick={{ fill: "#9CA3AF" }} />
                <Tooltip contentStyle={{ backgroundColor: "#1F2937", border: "1px solid #374151", borderRadius: "6px" }} />
                {gazeDeviationAreas.map((area, i) => (
                  <ReferenceArea key={i} x1={area.x} x2={area.x + 1} fill="#3B82F6" fillOpacity={0.3} />
                ))}
                {fillerTimeline.map((filler, i) => (
                  <ReferenceLine key={i} x={filler.timestamp} stroke="#EF4444" strokeWidth={2} label="추" />
                ))}
                <Area type="monotone" dataKey="wpm" fill="#F59E0B" fillOpacity={0.1} stroke="#02C39A" strokeWidth={2} />
              </ComposedChart>
            </ResponsiveContainer>
          )}
        </Card>

        {/* ⑥ AI 피드백 */}
        <Card className="lg:col-span-2">
          <h3 className="text-lg font-bold text-white mb-4">AI 피드백</h3>
          <div className="space-y-4">
            <blockquote className="text-mgray italic border-l-4 border-teal pl-4">
              "{data.ai_comment}"
            </blockquote>
            {corrections.length > 0 && (
              <div className="space-y-2">
                <h4 className="text-white font-medium">문장 개선 제안</h4>
                {corrections.map((c, i) => (
                  <div key={i} className="bg-slate-800 rounded p-3">
                    <p className="text-red-300 line-through mb-1">{c.original}</p>
                    <p className="text-green-300">{c.revised}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </Card>

        {/* ⑦ 개선 팁 */}
        <div className="lg:col-span-2 grid grid-cols-1 md:grid-cols-3 gap-4">
          {improvementTips.map((tip: any, i: number) => (
            <Card key={i}>
              <div className="flex items-start space-x-3">
                <div className="bg-teal text-navy rounded-full w-6 h-6 flex items-center justify-center text-sm font-bold shrink-0">
                  {i + 1}
                </div>
                <div>
                  <h4 className="text-white font-medium mb-1">{tip.item}</h4>
                  <p className="text-mgray text-sm">{tip.tip}</p>
                </div>
              </div>
            </Card>
          ))}
        </div>

        {/* ⑧ 성장 추이 */}
        <Card className="lg:col-span-2">
          <h3 className="text-lg font-bold text-white mb-4">성장 추이</h3>
          {historyTrend.length <= 1 ? (
            <div className="text-center py-8">
              <p className="text-mgray">첫 번째 발표입니다! 🎉</p>
            </div>
          ) : (
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={historyTrend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis dataKey="session" tick={{ fill: "#9CA3AF" }}
                  label={{ value: "회차", position: "insideBottom", offset: -5, fill: "#9CA3AF" }} />
                <YAxis tick={{ fill: "#9CA3AF" }}
                  label={{ value: "총점", angle: -90, position: "insideLeft", fill: "#9CA3AF" }} />
                <Tooltip contentStyle={{ backgroundColor: "#1F2937", border: "1px solid #374151", borderRadius: "6px" }} />
                <Line type="monotone" dataKey="score" stroke="#02C39A" strokeWidth={2}
                  dot={(props: any) => {
                    const isCurrent = props.index === historyTrend.length - 1;
                    return <Dot {...props}
                      fill={isCurrent ? "#02C39A" : "#6B7280"}
                      stroke={isCurrent ? "#02C39A" : "#6B7280"}
                      r={isCurrent ? 6 : 4} />;
                  }}
                />
              </LineChart>
            </ResponsiveContainer>
          )}
        </Card>

      </div>
    </div>
  );
};

export default ReportDashboard;