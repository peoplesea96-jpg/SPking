import React, { useState, useRef, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { uploadVideo, startAnalysis } from "../api/client";

const WebcamRecorder: React.FC = () => {
  const [stream, setStream] = useState<MediaStream | null>(null);
  const [mediaRecorder, setMediaRecorder] = useState<MediaRecorder | null>(null);
  const [recordedChunks, setRecordedChunks] = useState<Blob[]>([]);
  const [isRecording, setIsRecording] = useState<boolean>(false);
  const [recordedBlob, setRecordedBlob] = useState<Blob | null>(null);
  const [recordingTime, setRecordingTime] = useState<number>(0);
  
  const [isUploading, setIsUploading] = useState<boolean>(false);
  const [uploadProgress, setUploadProgress] = useState<number>(0);
  const [error, setError] = useState<string | null>(null);
  
  const videoRef = useRef<HTMLVideoElement>(null);
  const navigate = useNavigate();

  useEffect(() => {
    return () => {
      stopCamera();
    };
  }, []);

  useEffect(() => {
    let interval: NodeJS.Timeout;
    if (isRecording) {
      interval = setInterval(() => {
        setRecordingTime((prev) => prev + 1);
      }, 1000);
    } else {
      setRecordingTime(0);
    }
    return () => clearInterval(interval);
  }, [isRecording]);

  const startCamera = async () => {
    try {
      setError(null);
      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: true,
        audio: true
      });
      setStream(mediaStream);
      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream;
      }
    } catch (err: any) {
      setError("카메라 및 마이크 권한을 허용해주세요. (모바일 브라우저 등에서 지원하지 않을 수 있습니다.)");
      console.error(err);
    }
  };

  const stopCamera = () => {
    if (stream) {
      stream.getTracks().forEach((track) => track.stop());
      setStream(null);
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  };

  const startRecording = () => {
    if (!stream) return;
    
    setRecordedChunks([]);
    const recorder = new MediaRecorder(stream, { mimeType: 'video/webm' });
    
    recorder.ondataavailable = (e) => {
      if (e.data.size > 0) {
        setRecordedChunks((prev) => [...prev, e.data]);
      }
    };
    
    recorder.start(1000);
    setMediaRecorder(recorder);
    setIsRecording(true);
  };

  const stopRecording = () => {
    if (mediaRecorder && isRecording) {
      mediaRecorder.stop();
      setIsRecording(false);
      stopCamera();
    }
  };

  useEffect(() => {
    if (!isRecording && recordedChunks.length > 0) {
      const blob = new Blob(recordedChunks, { type: 'video/webm' });
      setRecordedBlob(blob);
      if (videoRef.current) {
        videoRef.current.src = URL.createObjectURL(blob);
      }
    }
  }, [isRecording, recordedChunks]);

  const handleReset = () => {
    setRecordedBlob(null);
    setRecordedChunks([]);
    setRecordingTime(0);
    setError(null);
    startCamera();
  };

  const formatTime = (seconds: number) => {
    const m = Math.floor(seconds / 60).toString().padStart(2, '0');
    const s = (seconds % 60).toString().padStart(2, '0');
    return `${m}:${s}`;
  };

  const handleAnalyze = async () => {
    if (!recordedBlob) return;
    
    setIsUploading(true);
    setUploadProgress(0);
    setError(null);

    try {
      const file = new File([recordedBlob], "webcam_record.webm", { type: "video/webm" });
      
      const onProgress = (progress: number) => {
        setUploadProgress(progress);
      };
      
      const response = await uploadVideo(file, "WEBCAM", onProgress);
      const presentationId = response.presentation_id;
      
      await startAnalysis(presentationId);
      navigate(`/report/${presentationId}`);
    } catch (err: any) {
      setError(err.message || "업로드 중 오류가 발생했습니다.");
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div className="space-y-4">
      {error && (
        <div className="p-3 border rounded-lg bg-red-900/20 border-red-500 text-red-400 text-sm">
          {error}
        </div>
      )}
      
      <div className="relative mx-auto bg-black rounded-lg overflow-hidden flex items-center justify-center border border-slate-600" style={{ maxWidth: '640px', aspectRatio: '16/9' }}>
        <video 
          ref={videoRef} 
          autoPlay 
          playsInline 
          muted={!recordedBlob}
          controls={!!recordedBlob}
          className="w-full h-full object-cover"
        />
        
        {!stream && !recordedBlob && !error && (
          <div className="absolute inset-0 flex flex-col items-center justify-center bg-slate-800 bg-opacity-75">
            <span className="text-4xl mb-4">📷</span>
            <button 
              onClick={startCamera}
              className="px-6 py-2 bg-teal text-white rounded hover:bg-teal-600"
            >
              카메라 켜기
            </button>
          </div>
        )}

        {isRecording && (
          <div className="absolute top-4 right-4 bg-red-600 text-white px-3 py-1 rounded-full flex items-center gap-2 text-sm font-medium">
            <span className="w-2 h-2 bg-white rounded-full animate-pulse"></span>
            {formatTime(recordingTime)}
          </div>
        )}
      </div>

      <div className="flex justify-center gap-4 mt-4">
        {stream && !isRecording && !recordedBlob && (
          <button 
            onClick={startRecording}
            className="px-6 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 font-medium"
          >
            녹화 시작
          </button>
        )}
        
        {isRecording && (
          <button 
            onClick={stopRecording}
            className="px-6 py-2 bg-slate text-white rounded-lg hover:bg-slate-600 font-medium border border-slate-500"
          >
            녹화 종료
          </button>
        )}

        {recordedBlob && !isUploading && (
          <>
            <button 
              onClick={handleReset}
              className="px-6 py-2 bg-slate text-white rounded-lg hover:bg-slate-600 font-medium border border-slate-500"
            >
              다시 녹화
            </button>
            <button 
              onClick={handleAnalyze}
              className="px-6 py-2 bg-teal text-white rounded-lg hover:bg-teal-600 font-medium"
            >
              분석 시작
            </button>
          </>
        )}
      </div>

      {isUploading && uploadProgress > 0 && (
        <div className="mt-4 max-w-md mx-auto">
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
    </div>
  );
};

export default WebcamRecorder;
