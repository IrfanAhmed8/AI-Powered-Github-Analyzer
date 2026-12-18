import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Activity, ArrowRight, BarChart3, CheckCircle2, Code2, GitBranch, Layers3, LoaderCircle, LockKeyhole, Sparkles } from "lucide-react";
import { FaGithub } from "react-icons/fa";
import "../styles/Home.css";

const API_URL = import.meta.env.DEV
  ? "http://127.0.0.1:8000"
  : "https://ai-powered-github-analyzer.onrender.com";

export default function Home() {
  const [repoUrl, setRepoUrl] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  async function analyzeRepo(event) {
    event.preventDefault();
    setError("");
    let parsed;
    try { parsed = new URL(repoUrl.trim()); } catch { setError("Enter a valid GitHub repository URL."); return; }
    if (parsed.hostname !== "github.com" || parsed.pathname.split("/").filter(Boolean).length < 2) {
      setError("Use a repository URL in the format https://github.com/owner/repository."); return;
    }
    setLoading(true);
    try {
      const response = await fetch(`${API_URL.replace(/\/$/, "")}/analyze`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ repo_url: parsed.href.replace(/\/$/, "") }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Repository analysis failed. Please try again.");
      localStorage.setItem("analysis", JSON.stringify(data.analysis));
      localStorage.setItem("repo_name", data.repo_name);
      navigate(`/analysis?repo_name=${encodeURIComponent(data.repo_name)}`);
    } catch (err) { setError(err.message || "Unable to reach the analysis service."); }
    finally { setLoading(false); }
  }

  function connectGithub() { window.location.href = `${API_URL.replace(/\/$/, "")}/auth/github/login`; }

  return <div className="home-page">
    <header className="site-nav">
      <a className="brand" href="/" aria-label="RepoMind home"><span className="brand-mark"><Sparkles size={19}/></span><span>RepoMind</span></a>
      <nav className="nav-links" aria-label="Main navigation"><a href="#features">Features</a><a href="#how-it-works">How it works</a></nav>
      <button className="button button-outline nav-connect" onClick={connectGithub}><FaGithub size={16}/> Connect GitHub</button>
    </header>
    <main>
      <section className="hero-section">
        <div className="hero-copy">
          <div className="eyebrow"><span className="eyebrow-dot"/> AI insights for your codebase</div>
          <h1>Understand any GitHub repository <span>with AI.</span></h1>
          <p className="hero-description">Analyze codebases, explore project architecture, understand dependencies, and get intelligent insights from any GitHub repository.</p>
          <form className="repo-form" onSubmit={analyzeRepo}>
            <label className="repo-input-wrap"><FaGithub size={19}/><input aria-label="GitHub repository URL" type="url" value={repoUrl} onChange={(event) => setRepoUrl(event.target.value)} placeholder="https://github.com/username/repository" /></label>
            <button className="button button-primary analyze-button" type="submit" disabled={loading}>{loading ? <LoaderCircle className="spin" size={17}/> : null}{loading ? "Analyzing…" : "Analyze repository"}<ArrowRight size={16}/></button>
          </form>
          {error && <p className="form-error" role="alert">{error}</p>}
          <p className="privacy-note"><LockKeyhole size={14}/> Public repositories can be analyzed by URL. Connect GitHub to browse your private repositories.</p>
          <button className="button button-github" onClick={connectGithub}><FaGithub size={17}/> Connect with GitHub</button>
        </div>
        <div className="hero-visual" aria-label="Example repository insights preview">
          <div className="preview-window"><div className="preview-top"><div className="window-dots"><i/><i/><i/></div><span>repository overview</span><span className="preview-live"><Activity size={13}/> Live insights</span></div>
            <div className="preview-repo"><div className="preview-repo-mark"><FaGithub size={20}/></div><div><strong>vercel / next.js</strong><small>Web framework · TypeScript</small></div><span className="preview-branch"><GitBranch size={14}/> main</span></div>
            <div className="preview-stats"><div><small>Total files</small><strong>2,418</strong><span className="stat-trend"><CheckCircle2 size={13}/> Indexed</span></div><div><small>Languages</small><strong>12</strong><span className="stat-trend">Across the project</span></div><div><small>Dependencies</small><strong>184</strong><span className="stat-trend">Packages found</span></div></div>
            <div className="preview-languages"><div className="preview-section-title"><span>Language distribution</span><small>By lines of code</small></div><div className="language-stack"><i/><i/><i/><i/><i/></div><div className="language-legend"><span><b className="dot-ts"/> TypeScript <small>68%</small></span><span><b className="dot-js"/> JavaScript <small>18%</small></span><span><b className="dot-css"/> CSS <small>9%</small></span></div></div>
            <div className="preview-ai"><span className="ai-mark"><Sparkles size={15}/></span><div><strong>AI project summary</strong><p>A modular React framework with a focus on performance, developer experience, and flexible rendering.</p></div><ArrowRight size={15}/></div>
          </div><div className="floating-chip"><span className="floating-icon"><Code2 size={17}/></span><span><strong>Architecture detected</strong><small>Monorepo · 8 packages</small></span><CheckCircle2 size={16}/></div>
          <div className="visual-glow"/>
        </div>
      </section>
      <section className="trust-row" id="how-it-works"><span>From repository to understanding</span><div><span><Code2 size={15}/> Codebase analysis</span><ArrowRight size={14}/><span><Layers3 size={15}/> Architecture insights</span><ArrowRight size={14}/><span><Sparkles size={15}/> AI answers</span></div></section>
      <section className="features-section" id="features"><div className="section-heading"><div><span className="section-kicker">BUILT FOR BUILDERS</span><h2>Everything you need to know about a codebase</h2></div><p>Spend less time digging through files and more time building with confidence.</p></div>
        <div className="feature-grid"><article className="feature-card"><span className="feature-icon blue-icon"><BarChart3 size={19}/></span><h3>Repository analytics</h3><p>See files, lines of code, language distribution, dependencies, and complexity at a glance.</p><span className="feature-link">Explore repository metrics <ArrowRight size={14}/></span></article><article className="feature-card"><span className="feature-icon violet-icon"><Sparkles size={19}/></span><h3>AI project summary</h3><p>Get a clear overview of what a project does, how it is organized, and what powers it.</p><span className="feature-link">Understand projects faster <ArrowRight size={14}/></span></article><article className="feature-card"><span className="feature-icon green-icon"><GitBranch size={19}/></span><h3>Architecture detection</h3><p>Surface project type, folder structure, technologies, and the important files in context.</p><span className="feature-link">See how it fits together <ArrowRight size={14}/></span></article></div>
      </section>
    </main><footer className="site-footer"><a className="brand" href="/"><span className="brand-mark"><Sparkles size={16}/></span><span>RepoMind</span></a><span>Understand the code. Move forward.</span><span>Made for developers</span></footer>
  </div>;
}
