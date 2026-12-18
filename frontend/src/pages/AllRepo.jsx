import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { ArrowLeft, ArrowRight, FolderGit2, LoaderCircle, Search, Sparkles } from "lucide-react";
import { FaGithub } from "react-icons/fa";
import "../styles/AllRepo.css";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/";
export default function AllRepo() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const token = searchParams.get("token");
  const [repos, setRepos] = useState([]);
  const [filter, setFilter] = useState("");
  const [loading, setLoading] = useState(Boolean(token));
  const [error, setError] = useState("");
  useEffect(() => {
    if (!token) return;
    localStorage.setItem("github_connected", "true");
    fetch(`${API_URL.replace(/\/$/, "")}/repos?token=${encodeURIComponent(token)}`)
      .then(async response => { const result = await response.json(); if (!response.ok) throw new Error(result.detail || "Unable to load repositories."); return result; })
      .then(result => setRepos(Array.isArray(result) ? result : []))
      .catch(err => setError(err.message || "Unable to load repositories."))
      .finally(() => setLoading(false));
  }, [token]);
  const filteredRepos = repos.filter(repo => repo.toLowerCase().includes(filter.toLowerCase()));
  function openRepository(repoName) { localStorage.setItem("repo_name", repoName); navigate(`/analysis?repo_name=${encodeURIComponent(repoName)}`); }
  return <div className="allrepo-page"><header className="dashboard-nav"><a className="brand" href="/"><span className="brand-mark"><Sparkles size={17}/></span>RepoMind</a><button className="button button-outline button-small" onClick={()=>navigate("/")}><ArrowLeft size={15}/> Dashboard</button></header><main className="allrepo-main"><div className="allrepo-intro"><span className="eyebrow"><FaGithub size={15}/> GITHUB CONNECTED</span><h1>Your repositories</h1><p>Choose a repository to open its analysis workspace.</p></div>{!token&&!error&&<div className="repo-state repo-error">GitHub did not return an access token. Please connect again.<button className="button button-outline" onClick={()=>window.location.href=`${API_URL.replace(/\/$/,"")}/auth/github/login`}><FaGithub size={15}/> Reconnect GitHub</button></div>}{!loading&&!error&&repos.length>0&&<label className="repo-search"><Search size={17}/><input value={filter} onChange={event=>setFilter(event.target.value)} placeholder="Search repositories…"/></label>}
    {loading?<div className="repo-state"><LoaderCircle size={22} className="spin"/><span>Loading your repositories…</span></div>:error?<div className="repo-state repo-error">{error}<button className="button button-outline" onClick={()=>window.location.href=`${API_URL.replace(/\/$/,"")}/auth/github/login`}><FaGithub size={15}/> Reconnect GitHub</button></div>:!token?null:repos.length===0?<div className="repo-state"><FolderGit2 size={24}/><strong>No repositories found</strong><span>There are no repositories available for this GitHub account.</span></div>:filteredRepos.length===0?<div className="repo-state">No repositories match “{filter}”.</div>:<div className="repo-grid">{filteredRepos.map((repo,index)=><button className="repo-card" key={`${repo}-${index}`} onClick={()=>openRepository(repo)}><span className="repo-card-icon"><FolderGit2 size={19}/></span><span className="repo-card-text"><strong>{repo}</strong><small><FaGithub size={12}/> GitHub repository</small></span><ArrowRight className="repo-card-arrow" size={16}/></button>)}</div>}
    <div className="repo-help"><Sparkles size={15}/> Select a repository to continue to its workspace.</div>
  </main></div>;
}
