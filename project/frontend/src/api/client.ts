/**
 * Axios API 클라이언트
 */
import axios, { AxiosInstance, AxiosProgressEvent } from "axios";
import { AuthResponse, Presentation, AnalysisResult, ReportResponse, YoutubeInfo, Mentor, Comparison, Project, ProjectDetailResponse, ProjectTrendResponse } from "../types";

const apiClient: AxiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000",
  headers: {
    "Content-Type": "application/json",
  },
});

// 요청 인터셉터: Authorization 헤더에 Bearer 토큰 자동 주입
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("access_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// 응답 인터셉터: 서버 상세 에러 추출
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    // 서버가 detail 필드에 dict 형태로 내려줄 때 처리
    if (error.response?.data?.detail) {
      const detail = error.response.data.detail;
      if (typeof detail === "object" && detail !== null && detail.message) {
        error.message = detail.message;
        error.code = detail.code; // 커스텀 에러 코드 보존
      } else if (typeof detail === "string") {
        error.message = detail;
      }
    } else if (error.response?.data?.message) {
      error.message = error.response.data.message;
    }
    return Promise.reject(error);
  }
);

/**
 * 로그인
 */
export const login = async (
  email: string,
  password: string
): Promise<AuthResponse> => {
  const response = await apiClient.post("/auth/login", {
    email,
    password,
  });
  return response.data;
};

/**
 * 회원가입
 */
export const register = async (
  email: string,
  password: string
): Promise<AuthResponse> => {
  const response = await apiClient.post("/auth/register", {
    email,
    password,
  });
  return response.data;
};

/**
 * 비디오 업로드
 */
export const uploadVideo = async (
  file: File,
  presType: string,
  onProgress?: (progress: number) => void
): Promise<{ presentation_id: number; status: string }> => {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("presentation_type", presType);

  const response = await apiClient.post("/upload/", formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
    onUploadProgress: (progressEvent: AxiosProgressEvent) => {
      if (progressEvent.total) {
        const progress = Math.round(
          (progressEvent.loaded * 100) / progressEvent.total
        );
        onProgress?.(progress);
      }
    },
  });
  return response.data;
};

/**
 * 분석 시작
 */
export const startAnalysis = async (id: number): Promise<any> => {
  const response = await apiClient.post(`/analyze/${id}`);
  return response.data;
};

/**
 * 리포트 조회
 */
export const getReport = async (id: number): Promise<ReportResponse> => {
  const response = await apiClient.get(`/report/${id}`);
  return response.data;
};

/**
 * 발표 이력 조회
 */
export const getHistory = async (): Promise<Presentation[]> => {
  const response = await apiClient.get("/report/");
  return response.data;
};

/**
 * Mock 리포트 (개발용)
 */
export const getMockReport = async (): Promise<AnalysisResult> => {
  const response = await apiClient.get("/report/mock/data");
  return response.data;
};

/**
 * 유튜브 영상 정보 조회
 */
export const getYoutubeInfo = async (url: string): Promise<YoutubeInfo> => {
  const response = await apiClient.get(`/youtube/info?url=${encodeURIComponent(url)}`);
  return response.data;
};

/**
 * 유튜브 영상 다운로드
 */
export const downloadYoutube = async (
  url: string,
  presType: string
): Promise<{ presentation_id: number; status: string; title: string; duration: number }> => {
  const response = await apiClient.post("/youtube/download", {
    url,
    presentation_type: presType,
  });
  return response.data;
};

/**
 * 유튜브 영상 다운로드 및 분석
 */
export const downloadAndAnalyze = async (
  url: string,
  presType: string
): Promise<{ presentation_id: number; status: string; title: string; message: string }> => {
  const response = await apiClient.post("/youtube/download-and-analyze", {
    url,
    presentation_type: presType,
  });
  return response.data;
};

/**
 * 멘토 등록
 */
export const registerMentor = async (
  name: string,
  presentation_id: number
): Promise<Mentor> => {
  const response = await apiClient.post("/mentor/register", {
    name,
    presentation_id,
  });
  return response.data;
};

/**
 * 멘토 목록 조회
 */
export const getMentors = async (): Promise<Mentor[]> => {
  const response = await apiClient.get("/mentor/list");
  return response.data;
};

/**
 * 멘토와 나의 발표 비교
 */
export const compareMentor = async (
  mentor_id: number,
  my_presentation_id: number
): Promise<Comparison> => {
  const response = await apiClient.post("/mentor/compare", {
    mentor_id,
    my_presentation_id,
  });
  return response.data;
};

/**
 * 비교 결과 조회
 */
export const getComparison = async (id: number): Promise<Comparison> => {
  const response = await apiClient.get(`/mentor/compare/${id}`);
  return response.data;
};

/**
 * 멘토 삭제
 */
export const deleteMentor = async (id: number): Promise<{ message: string }> => {
  const response = await apiClient.delete(`/mentor/${id}`);
  return response.data;
};

/**
 * 새 프로젝트 생성
 */
export const createProject = async (
  name: string,
  description?: string,
  mentor_id?: number
): Promise<Project> => {
  const response = await apiClient.post("/project/create", {
    name,
    description,
    mentor_id,
  });
  return response.data;
};

/**
 * 프로젝트 목록 조회
 */
export const getProjects = async (): Promise<Project[]> => {
  const response = await apiClient.get("/project/list");
  return response.data;
};

/**
 * 프로젝트 상세 조회
 */
export const getProjectDetail = async (id: number): Promise<ProjectDetailResponse> => {
  const response = await apiClient.get(`/project/${id}`);
  return response.data;
};

/**
 * 프로젝트 삭제
 */
export const deleteProject = async (id: number): Promise<{ message: string }> => {
  const response = await apiClient.delete(`/project/${id}`);
  return response.data;
};

/**
 * 프로젝트에 발표 추가 (기존 완료된 발표들)
 */
export const addPresentationToProject = async (
  projectId: number,
  presentationIds: number[]
): Promise<{ message: string }> => {
  const response = await apiClient.post(`/project/${projectId}/add-presentation`, {
    presentation_ids: presentationIds,
  });
  return response.data;
};

/**
 * 프로젝트에서 발표 제거
 */
export const removePresentationFromProject = async (
  projectId: number,
  presentationId: number
): Promise<{ message: string }> => {
  const response = await apiClient.delete(`/project/${projectId}/presentation/${presentationId}`);
  return response.data;
};

/**
 * 프로젝트 트렌드 분석 조회
 */
export const getProjectTrend = async (id: number): Promise<ProjectTrendResponse> => {
  const response = await apiClient.get(`/project/${id}/trend`);
  return response.data;
};

export default apiClient;
