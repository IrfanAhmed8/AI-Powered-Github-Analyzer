import { useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { ArrowLeft, ArrowUp, CircleHelp, FileCode2, LoaderCircle, MessageSquarePlus, Sparkles, Wifi } from "lucide-react";
import { FaGithub } from "react-icons/fa";
import "../styles/Chat.css";

const API_URL = import.meta.env.DEV
  ? "http://127.0.0.1:8000"
  : "https://ai-powered-github-analyzer.onrender.com";
const suggestions = ["Explain the project architecture", "How does authentication work?", "Where is the database connection handled?", "Explain the main application flow"];

export default function Chat() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const repoName = searchParams.get("repo_name") || localStorage.getItem("repo_name");
  const [messages, setMessages] = useState([{ role: "assistant", content: `Hi! I’m RepoMind AI. I’m ready to help you explore ${repoName || "your repository"}. Ask about its architecture, code, or implementation.` }]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);
  useEffect(() => { messagesEndRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, loading]);

  async function sendMessage(question = input) {
    const userQuery = question.trim();
    if (!userQuery || loading || !repoName) return;
    setMessages(prev => [...prev, { role: "user", content: userQuery }]); setInput(""); setLoading(true);
    try {
      const response = await fetch(`${API_URL.replace(/\/$/, "")}/chat`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ repo_name: repoName, user_query: userQuery }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Failed to get a response from the server.");
      setMessages(prev => [...prev, { role: "assistant", content: data.answer || "The AI returned an empty response." }]);
    } catch (error) { setMessages(prev => [...prev, { role: "assistant", content: `${error.message}\n\nCheck that the analysis service is running at ${API_URL}.`, error: true }]); }
    finally { setLoading(false); }
  }
  function handleKeyDown(event) { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); sendMessage(); } }
  function clearChat() { setMessages([{ role: "assistant", content: `New conversation started. What would you like to know about ${repoName || "this repository"}?` }]); }

  return <div className="chat-layout">
    <aside className="chat-sidebar"><a className="brand" href="/"><span className="brand-mark"><Sparkles size={17}/></span>RepoMind</a><button className="new-chat-btn" onClick={clearChat}><MessageSquarePlus size={16}/> New conversation</button>
      <div className="sidebar-section"><p className="sidebar-label">CONNECTED REPOSITORY</p><div className="connected-repo"><span><FaGithub size={18}/></span><div><strong>{repoName || "No repository selected"}</strong><small><i className="online-dot"/> Indexed and ready</small></div></div></div>
      <div className="sidebar-section"><p className="sidebar-label">SUGGESTED QUESTIONS</p><div className="suggestion-list">{suggestions.map((item,index)=><button key={item} className="suggestion-btn" onClick={() => sendMessage(item)} disabled={loading || !repoName}><span className="suggestion-icon">{index===0?<FileCode2 size={15}/>:<CircleHelp size={15}/>}</span>{item}</button>)}</div></div>
      <div className="sidebar-bottom"><div className="backend-status"><Wifi size={15}/><span className="online-dot"/> Analysis service</div><button className="back-home" onClick={() => navigate("/")}><ArrowLeft size={15}/> Back to home</button></div>
    </aside>
    <main className="chat-main"><header className="chat-header"><div><div className="chat-title">AI Repository Assistant <span className="ai-badge"><Sparkles size={12}/> AI powered</span></div><p>Ask questions and understand your codebase</p></div><div className="header-repo"><span className="online-dot"/>{repoName || "Repository not selected"}</div></header>
      <section className="chat-content"><div className="chat-intro"><span className="intro-icon"><Sparkles size={21}/></span><h1>Your codebase, understood.</h1><p>Ask RepoMind about the files, architecture, and decisions behind this project.</p></div>
        {!repoName && <div className="chat-warning">Choose or analyze a repository before starting a conversation.</div>}
        <div className="messages-container">{messages.map((message,index)=><div key={index} className={`message-row ${message.role}`}><div className={`message-avatar ${message.role}`}>{message.role === "assistant"?<Sparkles size={16}/>:"You"}</div><div className="message-body"><div className="message-name">{message.role === "assistant"?"RepoMind AI":"You"}</div><div className={`message-bubble ${message.error?"error-message":""}`}>{message.content.split(/(```[\s\S]*?```)/g).map((part,partIndex)=>part.startsWith("```")?<pre className="chat-code" key={partIndex}><code>{part.replace(/^```[\w-]*\n?/,"").replace(/```$/,"")}</code></pre>:<span key={partIndex}>{part}</span>)}</div></div></div>)}
          {loading && <div className="message-row assistant"><div className="message-avatar assistant"><Sparkles size={16}/></div><div className="message-body"><div className="message-name">RepoMind AI</div><div className="typing-indicator"><LoaderCircle size={15} className="spin"/><span>Searching your repository…</span></div></div></div>}<div ref={messagesEndRef}/></div>
      </section>
      <footer className="chat-footer"><div className="chat-input-wrapper"><textarea value={input} onChange={event=>setInput(event.target.value)} onKeyDown={handleKeyDown} placeholder="Ask anything about your repository..." rows={1} disabled={loading || !repoName}/><button className="send-btn" onClick={()=>sendMessage()} disabled={!input.trim()||loading||!repoName} title="Send message"><ArrowUp size={18}/></button></div><p className="input-disclaimer">AI can make mistakes. Verify important code suggestions. <span>Enter to send · Shift + Enter for a new line</span></p></footer>
    </main>
  </div>;
}
