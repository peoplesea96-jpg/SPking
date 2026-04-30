/**
 * History 페이지
 */
import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { getHistory } from "../api/client";
import Card from "../components/Card";
import { Presentation } from "../types";

const History: React.FC = () => {
  const [presentations, setPresentations] = useState<Presentation[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    fetchHistory();
  }, []);

  const fetchHistory = async () => {
    try {
      setLoading(true);
      const data = await getHistory();
      // 최신순 정렬
      const sortedData = data.sort((a, b) =>
        new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
      );
      setPresentations(sortedData);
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
      analyzing: "분석 중...",
      done: "분석 완료",
      error: "분석 실패"
    };
    return statusMap[status as keyof typeof statusMap] || status;
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case "done":
        return "text-green-400";
      case "analyzing":
        return "text-yellow-400";
      case "error":
        return "text-red-400";
      default:
        return "text-mgray";
    }
  };

  const getGradeColor = (grade: string) => {
    switch (grade) {
      case "A+": return "bg-mint text-navy";
      case "A": return "bg-green-500 text-white";
      case "B+": return "bg-yellow-500 text-white";
      case "B": return "bg-orange-500 text-white";
      default: return "bg-red-500 text-white";
    }
  };

  const getPresentationTypeText = (type: string) => {
    const types = {
      interview: "면접",
      academic: "학술",
      sales: "세일즈",
      general: "일반"
    };
    return types[type as keyof typeof types] || "일반";
  };

  const handleCardClick = (presentation: Presentation) => {
    navigate(`/report/${presentation.id}`);
  };

  // 스켈레톤 컴포넌트
  const SkeletonCard = () => (
    <Card className="animate-pulse">
      <div className="flex justify-between items-start mb-3">
        <div className="h-5 bg-slate-700 rounded w-3/4 mb-2"></div>
        <div className="h-6 bg-slate-700 rounded w-16"></div>
      </div>
      <div className="flex justify-between items-center">
        <div className="h-4 bg-slate-700 rounded w-20"></div>
        <div className="h-4 bg-slate-700 rounded w-16"></div>
      </div>
    </Card>
  );

  return (
    <div className="min-h-screen bg-navy">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-white mb-2">발표 이력</h1>
          <p className="text-mgray">지난 발표들의 분석 결과를 확인하세요.</p>
        </div>

        {loading ? (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3].map((i) => (
              <SkeletonCard key={i} />
            ))}
          </div>
        ) : error ? (
          <Card className="text-center py-8">
            <p className="text-red-400">{error}</p>
          </Card>
        ) : presentations.length === 0 ? (
          <Card className="text-center py-12">
            <div className="space-y-4">
              <div className="text-4xl">📊</div>
              <h3 className="text-xl font-bold text-white">아직 분석한 발표가 없습니다</h3>
              <p className="text-mgray mb-6">
                첫 발표를 업로드하고 AI 분석을 받아보세요!
              </p>
              <button
                onClick={() => navigate("/")}
                className="bg-teal hover:bg-teal/80 text-navy px-6 py-3 rounded-md font-medium transition-colors"
              >
                발표 업로드하기
              </button>
            </div>
          </Card>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {presentations.map((presentation) => (
              <Card
                key={presentation.id}
                className="hover:bg-slate-700/50 transition-colors cursor-pointer"
                onClick={() => handleCardClick(presentation)}
              >
                <div className="flex justify-between items-start mb-3">
                  <h3 className="font-medium text-white truncate flex-1 mr-2">
                    {presentation.filename || `발표 ${presentation.id}`}
                  </h3>
                  <span className="bg-slate-600 text-xs px-2 py-1 rounded text-mgray whitespace-nowrap">
                    {getPresentationTypeText(presentation.pres_type)}
                  </span>
                </div>

                <div className="flex justify-between items-center mb-2">
                  <span className="text-sm text-mgray">
                    {formatDate(presentation.created_at)}
                  </span>
                  <span className={`text-sm ${getStatusColor(presentation.status)}`}>
                    {getStatusText(presentation.status)}
                  </span>
                </div>

                {presentation.status === "done" && presentation.total_score && presentation.grade && (
                  <div className="flex justify-between items-center">
                    <span className="text-lg font-bold text-white">
                      {presentation.total_score}점
                    </span>
                    <span className={`px-2 py-1 rounded text-xs font-medium ${getGradeColor(presentation.grade)}`}>
                      {presentation.grade}
                    </span>
                  </div>
                )}
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default History;
