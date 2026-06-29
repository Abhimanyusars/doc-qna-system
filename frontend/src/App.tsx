import { useCallback, useEffect, useRef, useState } from "react";
import {
  askQuestion,
  checkHealth,
  uploadPdf,
  type QueryResponse,
  type Source,
} from "./api";
import { FileIcon, SearchIcon, SendIcon, SparkleIcon, UploadIcon } from "./components/Icons";
import { ThemeToggle } from "./components/ThemeToggle";
import { useTheme } from "./hooks/useTheme";

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
  queriesUsed?: string[];
}

const SUGGESTIONS = [
  "What is this document about?",
  "Summarize the key findings.",
  "List the main topics covered.",
  "What are the most important conclusions?",
];

const PIPELINE_STEPS = [
  { label: "Parse", detail: "PyMuPDF + pdfplumber" },
  { label: "Embed", detail: "all-MiniLM-L6-v2" },
  { label: "Index", detail: "FAISS" },
  { label: "Retrieve", detail: "Multi-query" },
  { label: "Re-rank", detail: "ms-marco-MiniLM" },
];

export default function App() {
  const { theme, toggleTheme } = useTheme();
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [docCount, setDocCount] = useState(0);
  const [llmProvider, setLlmProvider] = useState("");
  const [llmConfigured, setLlmConfigured] = useState(false);
  const [backendOk, setBackendOk] = useState(false);
  const [uploadedFiles, setUploadedFiles] = useState<string[]>([]);
  const [error, setError] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const chatEndRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const refreshHealth = useCallback(async () => {
    try {
      const health = await checkHealth();
      setBackendOk(true);
      setDocCount(health.document_count);
      setLlmProvider(health.llm_provider);
      setLlmConfigured(health.llm_configured === true);
      setError("");
    } catch {
      setBackendOk(false);
      setError("Cannot reach backend. Start the API server on port 8000.");
    }
  }, []);

  useEffect(() => {
    refreshHealth();
    const interval = setInterval(refreshHealth, 10000);
    return () => clearInterval(interval);
  }, [refreshHealth]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const processUpload = async (file: File) => {
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Only PDF files are supported.");
      return;
    }
    setUploading(true);
    setError("");
    try {
      const result = await uploadPdf(file);
      setUploadedFiles((prev) => [...prev, result.filename]);
      setDocCount(result.total_chunks);
      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: `Indexed "${result.filename}" — ${result.chunks_indexed} chunks added (${result.total_chunks} total in store). You're ready to ask questions!`,
        },
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) processUpload(file);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files?.[0];
    if (file) processUpload(file);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const question = input.trim();
    if (!question || loading) return;

    setInput("");
    setLoading(true);
    setError("");
    setMessages((prev) => [
      ...prev,
      { id: crypto.randomUUID(), role: "user", content: question },
    ]);

    try {
      const result: QueryResponse = await askQuestion(question);
      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: result.answer,
          sources: result.sources,
          queriesUsed: result.queries_used,
        },
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Query failed");
    } finally {
      setLoading(false);
    }
  };

  const sidebar = (
    <>
      <div className="brand">
        <div className="brand-icon">
          <SparkleIcon />
        </div>
        <div>
          <h1>Doc Q&A</h1>
          <p>AI Document Intelligence</p>
        </div>
      </div>

      <div
        className={`drop-zone ${dragOver ? "drag-over" : ""} ${uploading ? "uploading" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf"
          onChange={handleUpload}
          disabled={uploading || !backendOk}
          id="file-upload"
          hidden
        />
        <div className="drop-zone-icon">
          <UploadIcon />
        </div>
        <p className="drop-zone-title">
          {uploading ? "Indexing document…" : "Drop PDF here"}
        </p>
        <p className="drop-zone-sub">or</p>
        <label
          htmlFor="file-upload"
          className={`upload-btn ${uploading || !backendOk ? "disabled" : ""}`}
        >
          {uploading ? "Processing…" : "Browse files"}
        </label>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <span className="stat-number">{docCount}</span>
          <span className="stat-label">Chunks</span>
        </div>
        <div className="stat-card">
          <span className="stat-number">{uploadedFiles.length}</span>
          <span className="stat-label">Documents</span>
        </div>
        <div className="stat-card wide">
          <span className="stat-label">LLM</span>
          <span className={`status-pill ${llmConfigured ? "online" : "offline"}`}>
            <span className="status-dot" />
            {llmConfigured ? llmProvider : "Not configured"}
          </span>
        </div>
        <div className="stat-card wide">
          <span className="stat-label">API</span>
          <span className={`status-pill ${backendOk ? "online" : "offline"}`}>
            <span className="status-dot" />
            {backendOk ? "Connected" : "Offline"}
          </span>
        </div>
      </div>

      {uploadedFiles.length > 0 && (
        <div className="panel">
          <h3 className="panel-title">Your documents</h3>
          <ul className="doc-list">
            {uploadedFiles.map((f) => (
              <li key={f}>
                <FileIcon />
                <span>{f}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="panel">
        <h3 className="panel-title">RAG pipeline</h3>
        <div className="pipeline-flow">
          {PIPELINE_STEPS.map((step, i) => (
            <div key={step.label} className="pipeline-step">
              <div className="pipeline-node">{step.label}</div>
              {i < PIPELINE_STEPS.length - 1 && <div className="pipeline-connector" />}
              <span className="pipeline-detail">{step.detail}</span>
            </div>
          ))}
        </div>
      </div>
    </>
  );

  return (
    <div className="app">
      <div className="bg-mesh" aria-hidden="true" />

      <aside className={`sidebar ${sidebarOpen ? "open" : ""}`}>
        {sidebar}
      </aside>

      {sidebarOpen && (
        <button
          type="button"
          className="sidebar-backdrop"
          onClick={() => setSidebarOpen(false)}
          aria-label="Close sidebar"
        />
      )}

      <main className="chat">
        <header className="chat-header">
          <div className="header-left">
            <button
              type="button"
              className="menu-btn"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open menu"
            >
              <span />
              <span />
              <span />
            </button>
            <div>
              <h2>Ask your documents</h2>
              <p>Grounded answers from your uploaded PDFs</p>
            </div>
          </div>
          <ThemeToggle theme={theme} onToggle={toggleTheme} />
        </header>

        {error && (
          <div className="error-banner" role="alert">
            {error}
          </div>
        )}

        <div className="messages">
          {messages.length === 0 && (
            <div className="hero">
              <div className="hero-icon">
                <SparkleIcon />
              </div>
              <h3>Turn PDFs into conversations</h3>
              <p>
                Upload a document, then ask anything. Answers are retrieved
                semantically and re-ranked for accuracy.
              </p>
              <div className="hero-steps">
                <div className="hero-step">
                  <span className="step-num">1</span>
                  <span>Upload a PDF</span>
                </div>
                <div className="hero-step">
                  <span className="step-num">2</span>
                  <span>Wait for indexing</span>
                </div>
                <div className="hero-step">
                  <span className="step-num">3</span>
                  <span>Ask your question</span>
                </div>
              </div>
              <div className="suggestions">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    type="button"
                    className="suggestion"
                    onClick={() => setInput(s)}
                    disabled={!backendOk}
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg) => (
            <div key={msg.id} className={`message ${msg.role} animate-in`}>
              <div className="message-avatar">
                {msg.role === "user" ? "You" : <SparkleIcon />}
              </div>
              <div className="message-body">
                <div className="message-content">{msg.content}</div>
                {msg.sources && msg.sources.length > 0 && (
                  <details className="sources">
                    <summary>
                      <SearchIcon />
                      {msg.sources.length} source{msg.sources.length > 1 ? "s" : ""} cited
                    </summary>
                    {msg.queriesUsed && msg.queriesUsed.length > 1 && (
                      <div className="queries-used">
                        <strong>Search queries used</strong>
                        <div className="query-chips">
                          {msg.queriesUsed.map((q) => (
                            <span key={q} className="query-chip">
                              {q}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                    <div className="source-list">
                      {msg.sources.map((s, i) => (
                        <div key={i} className="source-card">
                          <div className="source-header">
                            <FileIcon />
                            <span className="source-name">{s.source}</span>
                          </div>
                          <p>{s.excerpt}</p>
                        </div>
                      ))}
                    </div>
                  </details>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="message assistant animate-in">
              <div className="message-avatar">
                <SparkleIcon />
              </div>
              <div className="message-body">
                <div className="thinking">
                  <div className="typing">
                    <span />
                    <span />
                    <span />
                  </div>
                  <span className="thinking-label">Searching & reasoning…</span>
                </div>
              </div>
            </div>
          )}
          <div ref={chatEndRef} />
        </div>

        <form className="input-bar" onSubmit={handleSubmit}>
          <div className="input-wrapper">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a question about your documents…"
              disabled={loading || !backendOk}
            />
            <span className="input-hint">Press Enter to send</span>
          </div>
          <button
            type="submit"
            className="send-btn"
            disabled={loading || !input.trim() || !backendOk}
            aria-label="Send message"
          >
            <SendIcon />
          </button>
        </form>
      </main>
    </div>
  );
}
