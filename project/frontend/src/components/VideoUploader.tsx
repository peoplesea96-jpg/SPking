/**
 * 비디오 업로더 컴포넌트
 */
import React, { useState, useRef, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { uploadVideo, startAnalysis, getYoutubeInfo, downloadAndAnalyze } from "../api/client";
import { YoutubeInfo } from "../types";
import WebcamRecorder from "./WebcamRecorder";

const VideoUploader: React.FC = () => {
  const [activeTab, setActiveTab] = useState<"file" | "youtube" | "webcam">("file");
  const [file, setFile] = useState<File | null>(null);
  const [youtubeUrl, setYoutubeUrl] = useState<string>("");
  const [youtubeInfo, setYoutubeInfo] = useState<YoutubeInfo | null>(null);
  const [presType, setPresType] = useState<string>("GENERAL");
  const [uploadProgress, setUploadProgress] = useState<number>(0);
  const [isUploading, setIsUploading] = useState<boolean>(false);
  const [isLoadingInfo, setIsLoadingInfo] = useState<boolean>(false);
  const [isDownloading, setIsDownloading] = useState<boolean>(false);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [errorCode, setErrorCode] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();

  const handleTabChange = (tab: "file" | "youtube" | "webcam") => {
    setActiveTab(tab);
    setFile(null);
    setYoutubeUrl("");
    setYoutubeInfo(null);
    setPreviewUrl(null);
    setError(null);
    setErrorCode(null);
    setUploadProgress(0);
    setIsUploading(false);
    setIsLoadingInfo(false);
    setIsDownloading(false);
  };

  const handleDrop = useCallback((e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    if (activeTab === "file") {
      const droppedFile = e.dataTransfer.files[0];
      if (droppedFile && isVideoFile(droppedFile)) {
        handleFileSelect(droppedFile);
      } else {
        setError("지원하지 않는 파일 형식입니다. mp4, mov, avi 파일만 업로드 가능합니다.");
        setErrorCode("INVALID_EXTENSION");
      }
    }
  }, [activeTab]);

  const handleDragOver = useCallback((e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
  }, []);

  const handleFileInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0];
    if (selectedFile && isVideoFile(selectedFile)) {
      handleFileSelect(selectedFile);
    } else {
      setError("지원하지 않는 파일 형식입니다. mp4, mov, avi 파일만 업로드 가능합니다.");
      setErrorCode("INVALID_EXTENSION");
    }
  };

  const handleFileSelect = (selectedFile: File) => {
    setFile(selectedFile);
    setError(null);
    setErrorCode(null);
    const url = URL.createObjectURL(selectedFile);
    setPreviewUrl(url);
  };

  const handleYoutubeUrlChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setYoutubeUrl(e.target.value);
    setYoutubeInfo(null);
    setError(null);
    setErrorCode(null);
  };

  const handleYoutubeUrlSubmit = async () => {
    if (!youtubeUrl.trim()) {
      setError("유튜브 URL을 입력해주세요.");
      setErrorCode("EMPTY_URL");
      return;
    }
    if (!isValidYoutubeUrl(youtubeUrl)) {
      setError("올바른 유튜브 URL 형식이 아닙니다.");
      setErrorCode("INVALID_URL");
      return;
    }
    setIsLoadingInfo(true);
    setError(null);
    setErrorCode(null);
    try {
      const data = await getYoutubeInfo(youtubeUrl);
      setYoutubeInfo(data);
      setPreviewUrl(data.thumbnail);
    } catch (err: any) {
      setError(err.message || "영상 정보를 가져올 수 없습니다.");
      setErrorCode(err.code || null);
    } finally {
      setIsLoadingInfo(false);
    }
  };

  const handleYoutubeUrlKeyPress = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") {
      handleYoutubeUrlSubmit();
    }
  };

  const isValidYoutubeUrl = (url: string): boolean => {
    const patterns = [
      /(?:https?:\/\/)?(?:www\.)?youtube\.com\/watch\?v=[\w-]+/,
      /(?:https?:\/\/)?(?:www\.)?youtu\.be\/[\w-]+/,
      /(?:https?:\/\/)?(?:www\.)?youtube\.com\/shorts\/[\w-]+/,
    ];
    return patterns.some((pattern) => pattern.test(url));
  };

  const isVideoFile = (file: File): boolean => {
    const allowedTypes = ["video/mp4", "video/quicktime", "video/avi"];
    return (
      allowedTypes.includes(file.type) ||
      file.name.match(/\.(mp4|mov|avi)$/i) !== null
    );
  };

  const handleUpload = async () => {
    if (activeTab === "file" && !file) return;
    if (activeTab === "youtube" && !youtubeInfo) return;

    setIsUploading(true);
    setUploadProgress(0);
    setError(null);
    setErrorCode(null);

    try {
      let presentationId: number;

      if (activeTab === "file") {
        const onProgress = (progress: number) => {
          setUploadProgress(progress);
        };
        const response = await uploadVideo(file!, presType, onProgress);
        presentationId = response.presentation_id;
        await startAnalysis(presentationId);
      } else {
        setIsDownloading(true);
        const response = await downloadAndAnalyze(youtubeUrl, presType);
        presentationId = response.presentation_id;
      }

      navigate(`/report/${presentationId}`);
    } catch (err: any) {
      setError(
        err.message || "업로드 중 오류가 발생했습니다."
      );
      setErrorCode(err.code || null);
    } finally {
      setIsUploading(false);
      setIsDownloading(false);
      setUploadProgress(0);
    }
  };

  const getPresentationTypeText = (type: string) => {
    const types: Record<string, string> = {
      GENERAL: "일반",
      WEBCAM: "웹캠",
      STAGE: "무대",
      interview: "면접",
      academic: "학술",
      sales: "세일즈",
      general: "일반",
    };
    return types[type] || "일반";
  };

  const canUpload =
    (activeTab === "file" && file !== null && !error) ||
    (activeTab === "youtube" &&
      youtubeInfo !== null &&
      youtubeInfo.is_downloadable &&
      youtubeInfo.duration <= 3600 && !error);

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      {/* 탭 선택 */}
      <div className="flex border-b border-slate-600">
        <button
          onClick={() => handleTabChange("file")}
          className={`px-6 py-3 font-medium transition-colors rounded-t-lg ${
            activeTab === "file"
              ? "bg-teal text-white border-b-2 border-teal"
              : "bg-slate text-mgray hover:text-white hover:bg-slate-600"
          }`}
        >
          📁 파일 업로드
        </button>
        <button
          onClick={() => handleTabChange("youtube")}
          className={`px-6 py-3 font-medium transition-colors rounded-t-lg ${
            activeTab === "youtube"
              ? "bg-teal text-white border-b-2 border-teal"
              : "bg-slate text-mgray hover:text-white hover:bg-slate-600"
          }`}
        >
          ▶ 유튜브 URL
        </button>
        <button
          onClick={() => handleTabChange("webcam")}
          className={`px-6 py-3 font-medium transition-colors rounded-t-lg ${
            activeTab === "webcam"
              ? "bg-teal text-white border-b-2 border-teal"
              : "bg-slate text-mgray hover:text-white hover:bg-slate-600"
          }`}
        >
          🎥 웹캠 녹화
        </button>
      </div>

      {/* 탭 내용 */}
      <div className="bg-navy rounded-lg p-6 border border-slate-600">
        {activeTab === "webcam" ? (
          <WebcamRecorder />
        ) : activeTab === "file" ? (
          /* 파일 업로드 탭 */
          <div
            className="border-2 border-dashed border-slate-500 rounded-lg p-8 text-center transition-colors hover:border-teal cursor-pointer"
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onClick={() => fileInputRef.current?.click()}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept="video/*"
              onChange={handleFileInputChange}
              className="hidden"
            />
            {file ? (
              <div className="space-y-4">
                <div className="text-teal text-lg font-medium">
                  ✓ 파일이 선택되었습니다
                </div>
                <div className="text-white">{file.name}</div>
                <div className="text-mgray text-sm">
                  {(file.size / (1024 * 1024)).toFixed(1)} MB
                </div>
                {previewUrl && (
                  <div className="mt-4">
                    <video
                      src={previewUrl}
                      className="max-w-full h-32 object-cover rounded mx-auto"
                      controls
                    />
                  </div>
                )}
              </div>
            ) : (
              <div className="space-y-4">
                <div className="text-4xl">📁</div>
                <div className="text-white text-lg">
                  비디오 파일을 드래그하거나 클릭하여 선택하세요
                </div>
                <div className="text-mgray text-sm">
                  지원 형식: MP4, MOV, AVI (최대 500MB)
                </div>
              </div>
            )}
          </div>
        ) : (
          /* 유튜브 탭 */
          <div className="space-y-6">
            {!youtubeInfo ? (
              /* 상태 1: URL 입력 */
              <div className="space-y-4">
                <div className="text-white text-lg font-medium">
                  🔗 유튜브 URL을 붙여넣으세요
                </div>
                <div className="flex gap-2">
                  <input
                    type="url"
                    value={youtubeUrl}
                    onChange={handleYoutubeUrlChange}
                    onKeyPress={handleYoutubeUrlKeyPress}
                    placeholder="https://youtube.com/watch?v=... 또는 https://youtu.be/..."
                    className="flex-1 px-4 py-2 bg-white rounded-lg border border-slate-300 text-black placeholder-gray-400 focus:border-teal focus:outline-none focus:ring-1 focus:ring-teal disabled:opacity-50"
                    disabled={isLoadingInfo}
                  />
                  <button
                    onClick={handleYoutubeUrlSubmit}
                    disabled={isLoadingInfo || !youtubeUrl.trim()}
                    className="px-6 py-2 bg-teal text-white rounded-lg hover:bg-teal-600 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                  >
                    {isLoadingInfo ? (
                      <div className="flex items-center gap-2">
                        <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                        확인 중
                      </div>
                    ) : (
                      "확인"
                    )}
                  </button>
                </div>
                <div className="text-mgray text-sm">
                  지원 형식: youtube.com/watch?v= / youtu.be/ / youtube.com/shorts/
                </div>
              </div>
            ) : (
              /* 상태 2: 영상 정보 미리보기 */
              <div className="space-y-4">
                <div className="flex gap-4 p-4 bg-slate rounded-lg">
                  <img
                    src={youtubeInfo.thumbnail}
                    alt={youtubeInfo.title}
                    className="w-24 h-18 object-cover rounded"
                  />
                  <div className="flex-1 space-y-2">
                    <div className="text-white font-medium line-clamp-2">
                      {youtubeInfo.title}
                    </div>
                    <div className="text-mgray text-sm">
                      채널: {youtubeInfo.channel}
                    </div>
                    <div className="text-mgray text-sm">
                      길이: {youtubeInfo.duration_str}
                    </div>
                    <div className="text-mgray text-sm">
                      조회수: {youtubeInfo.view_count.toLocaleString()}회
                    </div>
                  </div>
                </div>
                <div className="flex items-center justify-between">
                  <div
                    className={`text-sm ${
                      youtubeInfo.is_downloadable && youtubeInfo.duration <= 3600
                        ? youtubeInfo.is_long_video ? "text-yellow-400" : "text-green-400"
                        : "text-red-400"
                    }`}
                  >
                    {youtubeInfo.is_downloadable && youtubeInfo.duration <= 3600
                      ? youtubeInfo.is_long_video
                        ? "⚠ 분석에 3~5분 소요될 수 있습니다"
                        : "✓ 분석 가능한 영상입니다"
                      : youtubeInfo.duration > 3600
                      ? "⚠ 60분 이하 영상만 분석 가능합니다."
                      : "⚠ 분석할 수 없는 영상입니다."}
                  </div>
                  <button
                    onClick={() => {
                      setYoutubeInfo(null);
                      setYoutubeUrl("");
                      setError(null);
                      setErrorCode(null);
                    }}
                    className="text-teal hover:text-teal-400 text-sm underline"
                  >
                    다시 입력
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {/* 공통: 발표 유형 선택 */}
        {activeTab !== "webcam" && (
          <div className="mt-6 space-y-4">
          <div className="text-white font-medium">발표 유형</div>
          <select
            value={presType}
            onChange={(e) => setPresType(e.target.value)}
            className="w-full px-4 py-2 bg-slate rounded-lg border border-slate-500 text-white focus:border-teal focus:outline-none"
          >
            <option value="GENERAL" title="상세 모드를 모를 경우 자동 판단합니다. (기본값)">일반 발표 (자동 판별)</option>
            <option value="WEBCAM" title="카메라를 보며 하는 발표 (줌, 녹화 등)">웹캠 발표</option>
            <option value="STAGE" title="청중 앞에서 하는 발표 (강연, 데모데이 등)">무대 발표</option>
          </select>
        </div>
        )}

        {/* 공통: 분석 시작 버튼 */}
        {activeTab !== "webcam" && (
        <div className="mt-6">
          <button
            onClick={handleUpload}
            disabled={!canUpload || isUploading || isDownloading}
            className="w-full py-3 bg-teal text-white rounded-lg hover:bg-teal-600 disabled:opacity-50 disabled:cursor-not-allowed transition-colors font-medium"
          >
            {isUploading || isDownloading ? (
              <div className="flex items-center justify-center gap-2">
                <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                {activeTab === "file" ? "업로드 중..." : "다운로드 중..."}
              </div>
            ) : (
              `분석 시작 (${getPresentationTypeText(presType)})`
            )}
          </button>

          {/* 진행률 표시 */}
          {(isUploading || isDownloading) && uploadProgress > 0 && (
            <div className="mt-4">
              <div className="w-full bg-slate rounded-full h-2">
                <div
                  className="bg-teal h-2 rounded-full transition-all duration-300"
                  style={{ width: `${uploadProgress}%` }}
                ></div>
              </div>
              <div className="text-center text-mgray text-sm mt-2">
                {uploadProgress}% 완료
              </div>
            </div>
          )}

          {/* 에러 메시지 */}
          {error && (
            <div className={`mt-4 p-3 border rounded-lg flex items-start gap-2 ${
              errorCode && ['INTERNAL_ERROR', 'DOWNLOAD_FAILED'].includes(errorCode)
                ? 'bg-orange-3600/20 border-orange-500 text-orange-400'
                : 'bg-red-3600/20 border-red-500 text-red-400'
            }`}>
              <div className="mt-0.5">
                {errorCode && ['INTERNAL_ERROR', 'DOWNLOAD_FAILED'].includes(errorCode) ? '⚠' : '❌'}
              </div>
              <div className="flex-1">
                <div className="text-sm font-medium">
                  {errorCode && ['INTERNAL_ERROR', 'DOWNLOAD_FAILED'].includes(errorCode)
                    ? '잠시 후 다시 시도해주세요'
                    : '확인 후 다시 시도해주세요'}
                </div>
                <div className="text-sm mt-1">{error}</div>
              </div>
            </div>
          )}
        </div>
        )}
      </div>
    </div>
  );
};

export default VideoUploader;