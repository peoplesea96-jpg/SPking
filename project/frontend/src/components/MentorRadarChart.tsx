import React from "react";
import {
  RadarChart as RechartsRadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";

export interface MentorRadarData {
  subject: string;
  mentor: number; // 항상 100 (기준점)
  me: number;     // achievement_rate (달성률 %)
}

interface MentorRadarChartProps {
  data: MentorRadarData[];
}

const MentorRadarChart: React.FC<MentorRadarChartProps> = ({ data }) => {
  return (
    <ResponsiveContainer width="100%" height={300}>
      <RechartsRadarChart data={data} margin={{ top: 20, right: 30, bottom: 20, left: 30 }}>
        <PolarGrid stroke="#374151" />
        <PolarAngleAxis
          dataKey="subject"
          tick={{ fill: "#9CA3AF", fontSize: 12 }}
        />
        <PolarRadiusAxis
          angle={90}
          domain={[0, 100]}
          tick={{ fill: "#9CA3AF", fontSize: 10 }}
        />
        {/* 멘토 기준 레이더 */}
        <Radar
          name="멘토 목표"
          dataKey="mentor"
          stroke="#4F46E5"
          fill="#4F46E5"
          fillOpacity={0.1}
          strokeWidth={2}
          strokeDasharray="5 5"
        />
        {/* 나의 달성률 레이더 */}
        <Radar
          name="나의 달성률"
          dataKey="me"
          stroke="#02C39A"
          fill="#028090"
          fillOpacity={0.5}
          strokeWidth={2}
        />
        <Tooltip
          contentStyle={{
            backgroundColor: "#1F2937",
            border: "1px solid #374151",
            borderRadius: "6px",
          }}
          formatter={(value: number) => [`${value}%`, "달성률"]}
        />
        <Legend wrapperStyle={{ paddingTop: "20px" }} />
      </RechartsRadarChart>
    </ResponsiveContainer>
  );
};

export default MentorRadarChart;
