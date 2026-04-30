/**
 * Home 페이지
 */
import React, { useEffect, useState } from "react";
import Header from "../components/Header";
import VideoUploader from "../components/VideoUploader";
import Card from "../components/Card";
import { getHistory } from "../api/client";
import { Presentation } from "../types";

const Home: React.FC = () => {
  const [history, setHistory] = useState<Presentation[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    fetchHistory();
  }, []);

  const fetchHistory = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getHistory();
      // 최근 3개만 표시
      setHistory(data.slice(0, 3));
    } catch (err: any) {
      setError(err.response?.data?.detail || "이력을 불러오는데 실패했습니다.");
    } finally {
      setLoading(false);
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('ko-KR', {
      year: 'numeric',
      month: 'long',
      day: 'numeric'
    });
  };

  const getStatusText = (status: string) => {
    const statusMap = {
      uploaded: "업로드 완료",
      analyzing: "분석 중",
      completed: "분석 완료",
      failed: "분석 실패"
    };
    return statusMap[status as keyof typeof statusMap] || status;
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case "completed":
        return "text-green-400";
      case "analyzing":
        return "text-yellow-400";
      case "failed":
        return "text-red-400";
      default:
        return "text-mgray";
    }
  };

  return (
    <div className="min-h-screen bg-navy">
      {/* 헤더 */}
      <Header />

      {/* 메인 컨텐츠 */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="space-y-12">
          {/* 비디오 업로더 섹션 */}
          <section className="text-center">
            <h1 className="text-3xl font-bold text-white mb-2">
              AI 발표 코칭 플랫폼
            </h1>
            <p className="text-mgray mb-8">
              발표 영상을 업로드하고 AI가 자세, 시선, 말하기 습관을 분석해드립니다.
            </p>
            <VideoUploader />
          </section>

          {/* 발표 이력 섹션 */}
          <section>
            <h2 className="text-2xl font-bold text-white mb-6">
              최근 발표 이력
            </h2>

            {loading ? (
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {[1, 2, 3].map((i) => (
                  <Card key={i} className="animate-pulse">
                    <div className="h-4 bg-slate-700 rounded mb-2"></div>
                    <div className="h-3 bg-slate-700 rounded mb-1"></div>
                    <div className="h-3 bg-slate-700 rounded w-2/3"></div>
                  </Card>
                ))}
              </div>
            ) : error ? (
              <Card className="text-center py-8">
                <p className="text-red-400">{error}</p>
              </Card>
            ) : history.length === 0 ? (
              <Card className="text-center py-8">
                <p className="text-mgray">아직 발표 이력이 없습니다.</p>
              </Card>
            ) : (
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {history.map((presentation) => (
                  <Card key={presentation.id} className="hover:bg-slate-700/50 transition-colors cursor-pointer">
                    <div className="flex justify-between items-start mb-3">
                      <h3 className="font-medium text-white truncate">
                        {presentation.filename}
                      </h3>
                      <span className={`text-sm ${getStatusColor(presentation.status)}`}>
                        {getStatusText(presentation.status)}
                      </span>
                    </div>
                    <p className="text-sm text-mgray mb-2">
                      {formatDate(presentation.created_at)}
                    </p>
                    <p className="text-xs text-mgray">
                      유형: {presentation.pres_type}
                    </p>
                  </Card>
                ))}
              </div>
            )}
          </section>
        </div>
      </main>
    </div>
  );
};

export default Home;
