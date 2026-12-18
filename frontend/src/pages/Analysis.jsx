import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Activity, ArrowLeft, ArrowUpRight, Boxes, Braces, Check, ChevronRight, Code2, FileCode2, FolderTree, Gauge, Layers3, LoaderCircle, MessageSquareText, Package, RefreshCw, Sparkles, WandSparkles } from "lucide-react";
import { FaGithub } from "react-icons/fa";
import "../assets/analysis.css";

const API_URL = import.meta.env.DEV
  ? "http://127.0.0.1:8000"
  : "https://ai-powered-github-analyzer.onrender.com";
const languageColors = { Python: "#3572a5", JavaScript: "#e9c421", TypeScript: "#3178c6", Java: "#b07219", Go: "#00add8", Ruby: "#701516", "C++": "#f34b7d", C: "#64748b", HTML: "#e34c26", CSS: "#7c3aed", Markdown: "#2563eb", Other: "#94a3b8" };

export default function Analysis() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const repoName = searchParams.get("repo_name") || localStorage.getItem("repo_name");
  const [summary, setSummary] = useState("");
  const [summaryLoading, setSummaryLoading] = useState(false);
  const [summaryError, setSummaryError] = useState("");
  const storedData = localStorage.getItem("analysis");
  const data = (() => { try { return storedData ? JSON.parse(storedData) : null; } catch { return null; } })();

  async function getSummary() {
    if (!repoName || summaryLoading) return;
    setSummaryLoading(true); setSummaryError("");
    try {
      const response = await fetch(`${API_URL.replace(/\/$/, "")}/ai-insights?repo_name=${encodeURIComponent(repoName)}`);
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Could not generate the summary.");
      setSummary(typeof result.ai_insights === "string" ? result.ai_insights : JSON.stringify(result.ai_insights, null, 2));
    } catch (error) { setSummaryError(error.message); }
    finally { setSummaryLoading(false); }
  }

  const languages = Object.entries(data?.language_percentages || {}).sort((a,b) => b[1] - a[1]).slice(0, 6);
  const extensions = Object.entries(data?.extensions || {}).filter(([, count]) => count > 0).sort((a,b) => b[1] - a[1]).slice(0, 8);
  const complexity = data?.complexity || {};
  const totalComplexity = (complexity.small_files || 0) + (complexity.Medium_files || 0) + (complexity.large_files || 0);
  const owner = repoName?.includes("/") ? repoName.split("/")[0] : "GitHub repository";
  const repo = repoName?.includes("/") ? repoName.split("/").slice(1).join("/") : repoName;

  return <div className="analysis-page">
    <header className="dashboard-nav"><a className="brand" href="/"><span className="brand-mark"><Sparkles size={17}/></span>RepoMind</a><div className="dashboard-nav-right"><span className="nav-status"><i/> Analysis ready</span><button className="button button-outline button-small" onClick={() => navigate("/")}><ArrowLeft size={15}/> Dashboard</button></div></header>
    <main className="analysis-container">
      <div className="repo-heading-row"><div><div className="breadcrumb"><span>Repositories</span><ChevronRight size={13}/><span>Analysis</span></div><div className="repo-title-line"><span className="repo-title-icon"><FaGithub size={24}/></span><div><h1>{repo || "Repository analysis"}</h1><a className="repo-owner" href={repoName ? `https://github.com/${repoName}` : "https://github.com"} target="_blank" rel="noreferrer">{owner} <ArrowUpRight size={13}/></a></div></div></div><div className="repo-actions"><button className="button button-outline" onClick={() => navigate("/")}><RefreshCw size={15}/> Analyze again</button><button className="button button-primary" onClick={() => repoName && navigate(`/chat?repo_name=${encodeURIComponent(repoName)}`)}><MessageSquareText size={15}/> Chat with AI</button></div></div>
      {!data && <div className="dashboard-notice"><Activity size={17}/> No analysis is stored for this repository yet. Analyze a repository from the dashboard to see its metrics.</div>}
      <section className="stats-grid"><Stat icon={<FileCode2 size={19}/>} tone="blue" label="Total files" value={formatNumber(data?.total_files)} detail="Files indexed"/><Stat icon={<Code2 size={19}/>} tone="green" label="Lines of code" value={formatNumber(data?.total_lines)} detail="Across supported files"/><Stat icon={<Braces size={19}/>} tone="violet" label="Main language" value={data?.main_language || "Unavailable"} detail="By lines of code"/><Stat icon={<Boxes size={19}/>} tone="amber" label="Project type" value={data?.project_type || "Unavailable"} detail="Detected from project files"/></section>
      <section className="dashboard-grid">
        <article className="panel language-panel"><PanelTitle icon={<Activity size={17}/>} title="Language distribution" detail="Share by lines of code"/>{languages.length ? <div className="language-list">{languages.map(([name, percent]) => <div className="language-item" key={name}><div className="language-label"><span><i className="language-dot" style={{background:languageColors[name] || "#94a3b8"}}/>{name}</span><b>{Number(percent).toFixed(1)}%</b></div><div className="progress-bar"><div className="progress-fill" style={{width:`${Math.max(0,Math.min(100,Number(percent)))}%`,background:languageColors[name] || "#94a3b8"}}/></div></div>)}</div> : <Empty text="Language information is not available."/>}</article>
        <article className="panel complexity-panel"><PanelTitle icon={<Gauge size={17}/>} title="Code complexity" detail="File size distribution"/><div className="complexity-summary"><span className={`complexity-gauge ${data?.code_complexity?.toLowerCase() || "unknown"}`}><Gauge size={22}/></span><div><strong>{data?.code_complexity || "Unavailable"}</strong><small>Overall codebase complexity</small></div></div>{totalComplexity ? <div className="complexity-bars">{[["Small files",complexity.small_files || 0,"#16a34a"],["Medium files",complexity.Medium_files || 0,"#f59e0b"],["Large files",complexity.large_files || 0,"#ef4444"]].map(([label,value,color])=><div className="complexity-row" key={label}><span>{label}</span><b>{value}</b><div className="progress-bar"><div className="progress-fill" style={{width:`${value / totalComplexity * 100}%`,background:color}}/></div></div>)}</div>:<Empty text="File complexity data is not available."/>}</article>
        <article className="panel dependencies-panel"><PanelTitle icon={<Package size={17}/>} title="Dependencies" detail="Detected packages" badge={`${data?.project_dependencies?.length || 0}`}/>{data?.project_dependencies?.length ? <div className="dependency-list">{data.project_dependencies.slice(0, 16).map((dependency,index)=><span className="dependency-tag" key={`${dependency}-${index}`}><Package size={13}/>{dependency}</span>)}{data.project_dependencies.length > 16 && <span className="dependency-more">+{data.project_dependencies.length - 16} more</span>}</div> : <Empty text="No dependencies were detected."/>}</article>
        <article className="panel file-types-panel"><PanelTitle icon={<FileCode2 size={17}/>} title="File types" detail="Most common extensions"/>{extensions.length ? <div className="file-type-list">{extensions.map(([ext,count])=><div className="file-type-row" key={ext}><span className="file-type-icon">{ext === ".js" || ext === ".jsx" || ext === ".ts" ? "JS" : ext.replace(".","").slice(0,2).toUpperCase() || ".."}</span><code>{ext}</code><div className="file-type-track"><i style={{width:`${Math.min(100,count / (extensions[0]?.[1] || 1) * 100)}%`}}/></div><b>{count}</b></div>)}</div> : <Empty text="File type information is not available."/>}</article>
        <article className="panel architecture-panel"><PanelTitle icon={<FolderTree size={17}/>} title="Architecture & technologies" detail="Project structure signals"/><div className="architecture-chips">{data?.project_type && data.project_type !== "Unknown" && <span><Layers3 size={14}/>{data.project_type}</span>}{data?.main_language && data.main_language !== "Unknown" && <span><Code2 size={14}/>{data.main_language}</span>}{Array.isArray(data?.project_dependencies) &&
  data.project_dependencies.slice(0, 4).map((dep, index) => (
    <span key={`${dep}-${index}`}>
      <Package size={14}/>
      {typeof dep === "string" ? dep : dep.name ?? JSON.stringify(dep)}
    </span>
  ))
}   </div>{data?.files?.length ? <div className="structure-preview"><strong>Repository files</strong>{data.files.slice(0,6).map((file,index)=><div className="structure-file" key={`${file}-${index}`}><FileCode2 size={14}/><code>{file}</code></div>)}{data.files.length > 6 && <small>and {data.files.length - 6} more files</small>}</div> : <Empty text="No structure data is available."/>}</article>
        <article className="panel summary-panel"><div className="summary-heading"><PanelTitle icon={<WandSparkles size={17}/>} title="AI-generated summary" detail="A quick read on this codebase"/><button className="button button-outline button-small" onClick={getSummary} disabled={summaryLoading || !repoName}>{summaryLoading ? <LoaderCircle className="spin" size={14}/> : <Sparkles size={14}/>} {summaryLoading ? "Generating…" : summary ? "Regenerate" : "Generate summary"}</button></div>{summaryError && <p className="summary-error" role="alert">{summaryError}</p>}{summary ? <div className="summary-content">{summary}</div> : <div className="summary-empty"><span><Sparkles size={20}/></span><div><strong>Get to know this project</strong><p>Generate a concise AI summary based on the repository’s important files.</p></div></div>}</article>
      </section>
      {data?.files?.length > 0 && <section className="panel repository-structure"><PanelTitle icon={<FolderTree size={17}/>} title="Repository structure" detail={`${data.files.length} files indexed`}/><div className="structure-grid">{data.files.slice(0,24).map((file,index)=><div className="structure-file" key={`${file}-${index}`}><FileCode2 size={14}/><code>{file}</code></div>)}</div>{data.files.length > 24 && <p className="structure-overflow">Showing 24 of {data.files.length} files</p>}</section>}
    </main>
  </div>;
}

function formatNumber(value) { return Number.isFinite(value) ? value.toLocaleString() : "—"; }
function Stat({icon,tone,label,value,detail}) { return <article className="stat-card"><span className={`stat-icon ${tone}`}>{icon}</span><div className="stat-info"><span>{label}</span><strong title={String(value)}>{value}</strong><small>{detail}</small></div></article>; }
function PanelTitle({icon,title,detail,badge}) { return <div className="panel-title"><span className="panel-icon">{icon}</span><div><h2>{title}</h2><p>{detail}</p></div>{badge !== undefined && <span className="panel-badge">{badge}</span>}</div>; }
function Empty({text}) { return <div className="panel-empty"><span><Check size={17}/></span>{text}</div>; }
