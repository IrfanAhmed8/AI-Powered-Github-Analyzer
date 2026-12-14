import React from "react";
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Search, GitBranch, Code, FileCode, BarChart3, Layers, Activity } from "lucide-react";
import { FaGithub as Github } from "react-icons/fa";
import repoImage from '../assets/repoImage.png'
import '../styles/AllRepo.css'
export default function AllRepo() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token");

  const [repos, setRepos] = useState([]);
  const [selectedRepo, setSelectedRepo] = useState(null);
  const [loading, setLoading] = useState(true);
  const API_URL = import.meta.env.VITE_API_URL;
  useEffect(() => {
    if (token) {
      setLoading(true);
      fetch(`${API_URL}/repos?token=${token}`)
        .then((res) => res.json())
        .then((data) => {
          setRepos(data);
          setLoading(false);
          console.log(repos)
        })
        .catch(() => setLoading(false));
    }
  }, [token]);

  // Mock analysis data - replace with actual API call
  const getRepoAnalysis = (repo) => {
    return {
      languages: {
        "JavaScript": 45,
        "Python": 30,
        "TypeScript": 15,
        "HTML": 10
      },
      stats: {
        totalFiles: 127,
        totalLines: 8450,
        commits: 342,
        branches: 5,
        contributors: 12,
        lastUpdated: "2 days ago"
      },
      structure: {
        directories: 23,
        files: 104,
        configFiles: 8
      }
    };
  };

  const handleRepoClick = (repo) => {
    setSelectedRepo(repo);
    // In production, fetch analysis data here
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-[#0d1117] to-[#161b22] text-white flex items-center justify-center">
        <div className="animate-pulse text-gray-400 text-lg">
          Loading repositories...
        </div>
      </div>
    );
  }

  return (
    
    <div
  className="container" 
>
  <div className="left-col">
  <h2 className="repo-heading">
    <Github size={22} />
    Your Repositories
  </h2>
    
  <div className="repo-list">
    {repos.map((repo) => (
      <div
        key={repo}
        className="repo-card"
        onClick={() => handleRepoClick(repo)}
      >
        <div className="repo-top">
          <Github size={18} />
          <span>{repo}</span>
        </div>

        <div className="repo-bottom">
          <GitBranch size={14} />
          <span>Repository</span>
        </div>
      </div>
    ))}
  </div>

</div>

  <div className="right-col">
    <img src={repoImage} alt="Repository Illustration"></img>
  </div>
</div>
  );
}