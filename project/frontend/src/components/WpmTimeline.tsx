import React from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
  Dot,
} from "recharts";
import { WpmPoint } from "../types";

interface WpmTimelineProps {
  data: WpmPoint[];
  minWpm?: number;
  maxWpm?: number;
}

const WpmTimeline: React.FC<WpmTimelineProps> = ({
  data,
  minWpm = 160,
  maxWpm = 230,
}) => {
  return (
    <ResponsiveContainer width="100%" height={300}>
      <LineChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
        <XAxis
          dataKey="second"
          tick={{ fill: "#9CA3AF" }}
          label={{
            value: "시간(초)",
            position: "insideBottom",
            offset: -5,
            fill: "#9CA3AF",
          }}
        />
        <YAxis
          tick={{ fill: "#9CA3AF" }}
          label={{
            value: "WPM",
            angle: -90,
            position: "insideLeft",
            fill: "#9CA3AF",
          }}
        />
        <Tooltip
          contentStyle={{
            backgroundColor: "#1F2937",
            border: "1px solid #374151",
            borderRadius: "6px",
          }}
        />
        <ReferenceLine y={minWpm} stroke="#EF4444" strokeDasharray="5 5" />
        <ReferenceLine y={maxWpm} stroke="#EF4444" strokeDasharray="5 5" />
        <Line
          type="monotone"
          dataKey="wpm"
          stroke="#02C39A"
          strokeWidth={2}
          dot={(props: any) => {
            const out = props.payload.wpm < minWpm || props.payload.wpm > maxWpm;
            return (
              <Dot
                {...props}
                fill={out ? "#EF4444" : "#02C39A"}
                stroke={out ? "#EF4444" : "#02C39A"}
              />
            );
          }}
        />
      </LineChart>
    </ResponsiveContainer>
  );
};

export default WpmTimeline;
