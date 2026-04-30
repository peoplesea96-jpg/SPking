import React, { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import Header from "../components/Header";
import Card from "../components/Card";
import { getProjects, createProject, deleteProject } from "../api/client";
import { Project } from "../types";

const ProjectPage: React.FC = () => {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newProjectName, setNewProjectName] = useState("");
  const [newProjectDesc, setNewProjectDesc] = useState("");

  useEffect(() => {
    fetchProjects();
  }, []);

  const fetchProjects = async () => {
    setLoading(true);
    try {
      const data = await getProjects();
      setProjects(data);
    } catch (err: any) {
      setError(err.message || "프로젝트 목록을 불러오는데 실패했습니다.");
    } finally {
      setLoading(false);
    }
  };

  const handleCreateProject = async () => {
    if (!newProjectName.trim()) return;
    try {
      await createProject(newProjectName, newProjectDesc);
      setShowCreateModal(false);
      setNewProjectName("");
      setNewProjectDesc("");
      fetchProjects();
    } catch (err: any) {
      setError(err.message || "프로젝트 생성에 실패했습니다.");
    }
  };

  const handleDeleteProject = async (e: React.MouseEvent, id: number, name: string) => {
    e.preventDefault();
    e.stopPropagation();
    if (window.confirm(`'${name}' 프로젝트를 삭제하시겠습니까?\n소속된 발표 데이터는 삭제되지 않습니다.`)) {
      try {
        await deleteProject(id);
        fetchProjects();
      } catch (err: any) {
        alert(err.message || "삭제 실패");
      }
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('ko-KR', {
      year: 'numeric', month: 'long', day: 'numeric'
    });
  };

  return (
    <div className="min-h-screen bg-navy pb-16">
      <Header />

      <main className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8 animate-fadeIn">
        
        <div className="flex flex-col md:flex-row justify-between items-center gap-4">
          <div>
            <h1 className="text-3xl font-bold text-white">내 프로젝트 📁</h1>
            <p className="text-mgray mt-2">발표 프로젝트를 생성하고 점수 성장 추이를 트래킹하세요.</p>
          </div>
          <button 
            onClick={() => setShowCreateModal(true)}
            className="px-6 py-2 bg-teal text-white font-bold rounded shadow-lg hover:bg-mint transition-colors"
          >
            + 새 프로젝트
          </button>
        </div>

        {error && (
          <div className="p-4 bg-red-900/50 border border-red-500 rounded text-red-200">
            {error}
          </div>
        )}

        {showCreateModal && (
          <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 animate-fadeIn p-4">
            <div className="bg-slate-800 rounded-lg border border-slate-700 w-full max-w-md p-6">
              <h3 className="text-xl font-bold text-white mb-4">새 프로젝트 만들기</h3>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-mgray mb-1">프로젝트 이름</label>
                  <input 
                    type="text" 
                    value={newProjectName}
                    onChange={(e) => setNewProjectName(e.target.value)}
                    placeholder="예: 2026 하반기 면접 대비"
                    className="w-full bg-white border border-slate-300 rounded px-4 py-2 text-black placeholder-gray-400 focus:outline-none focus:border-mint focus:ring-1 focus:ring-mint"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-mgray mb-1">설명 (선택)</label>
                  <textarea 
                    value={newProjectDesc}
                    onChange={(e) => setNewProjectDesc(e.target.value)}
                    placeholder="프로젝트의 목적이나 설명"
                    rows={3}
                    className="w-full bg-white border border-slate-300 rounded px-4 py-2 text-black placeholder-gray-400 focus:outline-none focus:border-mint focus:ring-1 focus:ring-mint resize-none"
                  />
                </div>
                <div className="flex gap-3 justify-end mt-6">
                  <button 
                    onClick={() => setShowCreateModal(false)}
                    className="px-4 py-2 bg-slate-700 text-white rounded hover:bg-slate-600 transition-colors"
                  >
                    취소
                  </button>
                  <button 
                    onClick={handleCreateProject}
                    disabled={!newProjectName.trim()}
                    className="px-4 py-2 bg-teal text-white font-medium rounded hover:bg-mint transition-colors disabled:opacity-50"
                  >
                    생성하기
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

        <section>
          {loading ? (
            <div className="flex justify-center py-20">
              <div className="w-10 h-10 border-4 border-mint border-t-transparent rounded-full animate-spin"></div>
            </div>
          ) : projects.length > 0 ? (
            <div className="grid gap-6 grid-cols-1 md:grid-cols-2 lg:grid-cols-3">
              {projects.map(p => (
                <Link to={`/project/${p.id}`} key={p.id} className="block group relative">
                  <button 
                    onClick={(e) => handleDeleteProject(e, p.id, p.name)}
                    className="absolute top-2 right-2 z-10 w-8 h-8 flex items-center justify-center rounded-full bg-slate-800/80 text-mgray hover:bg-red-600 hover:text-white transition-all opacity-0 group-hover:opacity-100"
                    title="프로젝트 삭제"
                  >
                    &times;
                  </button>
                  <Card className="h-full border border-slate-700 bg-slate-800/80 hover:bg-slate-700 hover:border-mint/50 transition-all group-hover:-translate-y-1 group-hover:shadow-lg">
                    <h3 className="text-xl font-bold text-white mb-2 group-hover:text-mint transition-colors pr-6">
                      {p.name}
                    </h3>
                    <p className="text-sm text-mgray mb-4 line-clamp-2 min-h-[2.5rem]">
                      {p.description || "설명이 없습니다."}
                    </p>
                    
                    <div className="flex gap-4 mb-4">
                      <div className="flex-1 bg-slate-900/50 rounded p-2 text-center">
                        <p className="text-[10px] text-mgray uppercase">발표 수</p>
                        <p className="text-lg font-bold text-white">{p.presentation_count || 0}</p>
                      </div>
                      <div className="flex-1 bg-slate-900/50 rounded p-2 text-center">
                        <p className="text-[10px] text-mgray uppercase">최근 점수</p>
                        <p className="text-lg font-bold text-mint">{p.latest_score || "-"}</p>
                      </div>
                    </div>

                    <div className="flex justify-between items-center text-xs text-mgray border-t border-slate-700 pt-3">
                      <span>{formatDate(p.created_at)} 생성</span>
                      <span className="text-teal font-medium">상세 보기 &rarr;</span>
                    </div>
                  </Card>
                </Link>
              ))}
            </div>
          ) : (
            <div className="text-center py-20 bg-slate-800/30 rounded-lg border border-slate-700 border-dashed">
              <p className="text-lg text-mgray">아직 생성된 프로젝트가 없습니다.</p>
              <p className="text-sm text-mgray mt-2">새 프로젝트를 만들고 발표 점수를 트래킹해보세요!</p>
            </div>
          )}
        </section>

      </main>
    </div>
  );
};

export default ProjectPage;
