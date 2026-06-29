const API_BASE = import.meta.env.VITE_API_URL || "/api";

export interface Source {
  source: string;
  excerpt: string;
}

export interface QueryResponse {
  answer: string;
  sources: Source[];
  queries_used: string[];
}

export interface UploadResponse {
  filename: string;
  chunks_indexed: number;
  total_chunks: number;
}

export interface HealthResponse {
  status: string;
  document_count: number;
  llm_provider: string;
  llm_configured: boolean;
}

export async function checkHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error("Backend unavailable");
  return res.json();
}

export async function uploadPdf(file: File): Promise<UploadResponse> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_BASE}/upload`, { method: "POST", body: form });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Upload failed");
  return data;
}

export async function askQuestion(question: string): Promise<QueryResponse> {
  const res = await fetch(`${API_BASE}/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Query failed");
  return data;
}
