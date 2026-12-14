import React, { useRef } from "react";
import { Sparkles, BarChart3, GitBranch } from "lucide-react";
import { FaGithub } from "react-icons/fa";
import { useNavigate } from "react-router-dom";
import "../styles/Home.css";

function Home() {
  const inputRef = useRef();
  const navigate = useNavigate();
  const API_URL = import.meta.env.VITE_API_URL;
  
async function analyzeRepo(repoLink) {
  if (!repoLink) return;

  try {
    const response = await fetch(`${API_URL}/analyze`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        repo_url: repoLink,
      }),
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Repository analysis failed");
    }

    localStorage.setItem(
      "analysis",
      JSON.stringify(data.analysis)
    );

    // Store repository name returned by backend
    localStorage.setItem("repo_name", data.repo_name);

    // Forward repository name through URL
    navigate(
      `/analysis?repo_name=${encodeURIComponent(data.repo_name)}`
    );

  } catch (error) {
    console.error("Analysis error:", error);
    alert(error.message);
  }
}

  return (
    <div className="home">

      <div className="hero">

        <div className="badge">
          <Sparkles size={18} />
          AI Powered Repository Insights
        </div>

        <h1>
          Analyze any GitHub Repository
          <br />
          using Artificial Intelligence
        </h1>

        <p>
          Get architecture insights, repository statistics, AI summaries,
          language analysis and intelligent recommendations within seconds.
        </p>

      </div>

      <div className="action-section">

        <div className="action-card">

          <FaGithub className="icon"/>

          <h2>Connect GitHub</h2>

          <p>
            Securely connect your GitHub account and analyze
            private & public repositories.
          </p>

          <button
            className="github-btn"
            onClick={() => {
              window.location.href =
                `${API_URL}auth/github/login`;
            }}
          >
            <FaGithub />
            Connect GitHub
          </button>

        </div>

        <div className="action-card">

          <GitBranch className="icon"/>

          <h2>Analyze Repository</h2>

          <p>
            Paste any GitHub repository URL and let AI
            generate insights instantly.
          </p>

          <input
            ref={inputRef}
            placeholder="https://github.com/user/repository"
          />

          <button
            className="analyze-btn"
            onClick={() => analyzeRepo(inputRef.current.value)}
          >
            Analyze Repository
          </button>

        </div>

      </div>

      <div className="features">

        <div className="feature-card">
          <BarChart3 size={40}/>
          <h3>Repository Analytics</h3>
          <p>Commits, contributors, branches and metrics.</p>
        </div>

        <div className="feature-card">
          <Sparkles size={40}/>
          <h3>AI Summary</h3>
          <p>Understand any project within seconds.</p>
        </div>

        <div className="feature-card">
          <GitBranch size={40}/>
          <h3>Architecture Detection</h3>
          <p>Automatically identify project structure.</p>
        </div>

      </div>

    </div>
  );
}

export default Home;