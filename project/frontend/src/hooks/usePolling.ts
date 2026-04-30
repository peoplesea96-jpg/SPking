/**
 * usePolling 커스텀 훅
 * 주기적으로 리포트를 폴링하는 훅
 */
import { useState, useEffect, useCallback, useRef } from "react";
import { getReport } from "../api/client";
import { AnalysisResult } from "../types";

interface UsePollingResult {
  data: AnalysisResult | null;
  status: string | null;
  isLoading: boolean;
}

export const usePolling = (id: number | null): UsePollingResult => {
  const [data, setData] = useState<AnalysisResult | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const intervalRef = useRef<NodeJS.Timeout | null>(null);

  const stopPolling = () => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  };

  const fetchReport = useCallback(async () => {
    if (!id) return;

    try {
      setIsLoading(true);
      const result = await getReport(id);

      // status 필드가 있는 경우 (분석 중)
      if (result.status === "analyzing" || result.status === "uploaded") {
        setStatus("analyzing");
        return;
      }

      // status === "error"
      if (result.status === "error") {
        setStatus("error");
        stopPolling();
        return;
      }

      // status === "done" 이거나
      // status 없이 total_score가 있으면 → 분석 완료
      if (result.status === "done" || result.total_score !== undefined) {
        setStatus("done");
        setData(result);
        stopPolling();
        return;
      }

    } catch (error) {
      console.error("Failed to fetch report:", error);
      setStatus("error");
      stopPolling();
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  useEffect(() => {
    if (!id) return;

    // 초기화
    setData(null);
    setStatus("analyzing");
    setIsLoading(true);

    // 즉시 첫 fetch
    fetchReport();

    // 3초마다 폴링
    intervalRef.current = setInterval(fetchReport, 3000);

    // 언마운트 시 폴링 정리
    return () => stopPolling();
  }, [id]);

  return { data, status, isLoading };
};