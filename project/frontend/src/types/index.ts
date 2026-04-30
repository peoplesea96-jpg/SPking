/**
 * TypeScript 타입 정의
 */

export interface User {
  id: number;
  email: string;
  plan: string;
}

export interface Presentation {
  id: number;
  title: string;
  pres_type: "WEBCAM" | "STAGE" | "GENERAL" | "interview" | "academic" | "sales" | "general";
  status: "uploaded" | "analyzing" | "done" | "error";
  total_score: number | null;
  grade: string | null;
  created_at: string;
}

export interface RadarData {
  시선안정성: number;
  제스처: number;
  자세: number;
  "언어감정변화 일치도": number;
  추임새: number;
  논리흐름: number;
}

export interface WpmPoint {
  second: number;
  wpm: number;
}

export interface FillerPoint {
  word: string;
  timestamp: number;
}

export interface HeatmapPoint {
  x: number;
  y: number;
  weight: number;
}

export interface HistoryPoint {
  session: number;
  score: number;
  created_at: string;
}

export interface Correction {
  original: string;
  revised: string;
}

export interface ImprovementTip {
  item: string;
  score: number;
  tip: string;
}

export interface AnalysisResult {
  total_score: number;
  grade: string;
  gaze_score: number;
  gesture_count: number;
  gesture_score: number;
  posture_score: number;
  filler_count: number;
  filler_rate: number;
  filler_timeline: FillerPoint[];
  wpm: number;
  wpm_score: number;
  wpm_timeline: WpmPoint[];
  logic_score: number;
  transcript: string;
  ai_comment: string;
  corrections: Correction[];
  radar_data: RadarData;
  gaze_heatmap: HeatmapPoint[];
  improvement_tips: ImprovementTip[];
  history_trend: HistoryPoint[];
  video_title?: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
}

export interface ReportResponse {
  status: string;
  message?: string;
  [key: string]: any;
}

export interface YoutubeInfo {
  title: string;
  duration: number;       // 초
  duration_str: string;   // "5분 23초"
  thumbnail: string;
  channel: string;
  view_count: number;
  is_downloadable: boolean;
}

export interface Mentor {
  id: number;
  user_id: number;
  name: string;
  presentation_id: number;
  gaze_score: number;
  gesture_score: number;
  posture_score: number;
  filler_score: number;
  logic_score: number;
  emotion_score: number;
  created_at: string;
}

export interface ComparisonItem {
  my_score: number;
  mentor_score: number;
  achievement_rate: number;
}

export interface ComparisonData {
  gaze_score?: ComparisonItem;
  gesture_score?: ComparisonItem;
  posture_score?: ComparisonItem;
  filler_score?: ComparisonItem;
  logic_score?: ComparisonItem;
  emotion_score?: ComparisonItem;
  [key: string]: ComparisonItem | undefined;
}

export interface Comparison {
  id: number;
  user_id: number;
  mentor_id: number;
  my_presentation_id: number;
  comparison_data: ComparisonData;
  ai_comment: string | null;
  created_at: string;
}

export interface Project {
  id: number;
  user_id: number;
  name: string;
  description: string | null;
  mentor_id: number | null;
  created_at: string;
  presentation_count?: number;
  latest_score?: number;
}

export interface ProjectDetailResponse extends Project {
  presentations: Presentation[];
}

export interface TrendPresentation {
  id: number;
  order: number;
  title: string | null;
  date: string;
  total_score: number;
  gaze: number;
  gesture: number;
  posture: number;
  filler: number;
  logic: number;
  emotion: number;
}

export interface ProjectTrendResponse {
  presentations: TrendPresentation[];
  most_improved: string | null;
  needs_work: string | null;
}

