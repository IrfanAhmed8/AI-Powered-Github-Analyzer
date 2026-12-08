
import React, { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import "../styles/Chat.css";
import { useSearchParams } from "react-router-dom";
const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

function Chat() {
  const location = useLocation();
  const navigate = useNavigate();
  const messagesEndRef = useRef(null);
   const [searchParams] = useSearchParams();

  // Get repository name from URL
  const repoName = searchParams.get("repo_name");

  console.log("Repository Name:", repoName);

  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content: `Hello! I'm your AI Repository Assistant.

I've connected to ${repoName}. Ask me anything about its architecture, code, functions, components, or implementation.

How can I help you today?`,
    },
  ]);

  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages, loading]);

  const suggestions = [
    "Explain the project architecture",
    "How does socket communication work?",
    "Explain the authentication flow",
    "Where is the database connection handled?",
  ];

  const sendMessage = async (question = input) => {
    const userQuery = question.trim();

    if (!userQuery || loading) return;

    setMessages((prev) => [
      ...prev,
      { role: "user", content: userQuery },
    ]);

    setInput("");
    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          repo_name: repoName,
          user_query: userQuery,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Failed to get a response from the server."
        );
      }

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: data.answer || "The AI returned an empty response.",
        },
      ]);
    } catch (error) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: `Sorry, something went wrong.

${error.message}

Please check that your FastAPI backend is running at ${API_URL}.`,
          error: true,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const clearChat = () => {
    setMessages([
      {
        role: "assistant",
        content: `Chat cleared! I'm ready to answer questions about ${repoName}.`,
      },
    ]);
  };

  return (
    <div className="chat-layout">

      {/* Sidebar */}
      <aside className="chat-sidebar">

        <div className="sidebar-brand">
          <div className="brand-icon">✦</div>
          <span>Repo<span className="gradient-text">Mind</span></span>
        </div>

        <button
          className="new-chat-btn"
          onClick={clearChat}
        >
          <span>＋</span> New conversation
        </button>

        <div className="sidebar-section">
          <p className="sidebar-label">CONNECTED REPOSITORY</p>

          <div className="repo-card">
            <div className="repo-icon">⌘</div>
            <div className="repo-details">
              <strong>{repoName}</strong>
              <span><i className="online-dot"></i> Repository indexed</span>
            </div>
          </div>
        </div>

        <div className="sidebar-section">
          <p className="sidebar-label">SUGGESTED QUESTIONS</p>

          <div className="suggestion-list">
            {suggestions.map((item, index) => (
              <button
                key={index}
                className="suggestion-btn"
                onClick={() => sendMessage(item)}
                disabled={loading}
              >
                <span>✧</span>
                {item}
              </button>
            ))}
          </div>
        </div>

        <div className="sidebar-bottom">
          <div className="backend-status">
            <span className="online-dot"></span>
            Backend connected
          </div>

          <button
            className="back-home"
            onClick={() => navigate("/")}
          >
            ← Back to Home
          </button>
        </div>
      </aside>

      {/* Main Chat */}
      <main className="chat-main">

        <header className="chat-header">
          <div>
            <div className="header-title">
              AI Repository Assistant
              <span className="ai-badge">AI POWERED</span>
            </div>

            <p>Ask questions and understand your codebase</p>
          </div>

          <div className="header-repo">
            <span className="online-dot"></span>
            {repoName}
          </div>
        </header>

        <section className="chat-content">

          <div className="chat-intro">
            <div className="intro-icon">✦</div>
            <h1>Let's understand your code.</h1>
            <p>
              Your repository, explained by AI.
              Ask anything about your codebase.
            </p>
          </div>

          <div className="messages-container">

            {messages.map((message, index) => (
              <div
                key={index}
                className={`message-row ${message.role}`}
              >
                <div className="message-avatar">
                  {message.role === "assistant" ? "✦" : "U"}
                </div>

                <div className="message-body">
                  <div className="message-name">
                    {message.role === "assistant"
                      ? "RepoMind AI"
                      : "You"}
                  </div>

                  <div
                    className={`message-bubble ${
                      message.error ? "error-message" : ""
                    }`}
                  >
                    {message.content}
                  </div>
                </div>
              </div>
            ))}

            {loading && (
              <div className="message-row assistant">
                <div className="message-avatar">✦</div>

                <div className="message-body">
                  <div className="message-name">RepoMind AI</div>

                  <div className="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                    <small>Analyzing your repository...</small>
                  </div>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />

          </div>
        </section>

        {/* Input */}
        <footer className="chat-footer">
          <div className="chat-input-wrapper">

            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask anything about your repository..."
              rows={1}
              disabled={loading}
            />

            <button
              className="send-btn"
              onClick={() => sendMessage()}
              disabled={!input.trim() || loading}
              title="Send message"
            >
              ➤
            </button>

          </div>

          <p className="input-disclaimer">
            AI can make mistakes. Verify important code suggestions.
            <span> Enter to send · Shift + Enter for new line</span>
          </p>
        </footer>

      </main>
    </div>
  );
}

export default Chat;
