const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api";

export interface ApiHealth {
  status: "ok";
  service: "doc2do-api";
  version: string;
}

export async function getApiHealth(signal?: AbortSignal): Promise<ApiHealth> {
  return request("/health", { signal });
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, options);
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.error?.message || `Request failed (${response.status}).`);
  }
  return response.json() as Promise<T>;
}

export interface Workspace {
  id: string;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export interface DocumentSummary {
  document_id: string;
  filename: string;
  file_type: "markdown";
  created_at: string;
}

export interface ParsedDocument extends DocumentSummary {
  title: string | null;
  blocks: {
    id: string;
    kind: string;
    text: string;
    location: { section: string | null; start_line: number | null; end_line: number | null };
  }[];
  warnings: string[];
}

export function listWorkspaces(signal?: AbortSignal) {
  return request<Workspace[]>("/workspaces", { signal });
}

export function saveWorkspace(name: string, workspaceId?: string) {
  return request<Workspace>(workspaceId ? `/workspaces/${workspaceId}` : "/workspaces", {
    method: workspaceId ? "PATCH" : "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
}

export function listDocuments(workspaceId: string, signal?: AbortSignal) {
  return request<DocumentSummary[]>(`/workspaces/${workspaceId}/documents`, { signal });
}

export function readDocument(workspaceId: string, documentId: string, signal?: AbortSignal) {
  return request<ParsedDocument>(`/workspaces/${workspaceId}/documents/${documentId}`, { signal });
}

export function uploadDocument(workspaceId: string, file: File) {
  const body = new FormData();
  body.append("file", file);
  return request<ParsedDocument>(`/workspaces/${workspaceId}/documents`, { method: "POST", body });
}
