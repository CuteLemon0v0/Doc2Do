import type { WorkflowDefinition } from "@/types/workflow";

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
  const response = await fetchResponse(path, options);
  return response.json() as Promise<T>;
}

async function fetchResponse(path: string, options?: RequestInit) {
  const response = await fetch(`${API_BASE_URL}${path}`, options);
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.error?.message || `Request failed (${response.status}).`);
  }
  return response;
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

type JsonMethod = "POST" | "PATCH";

function jsonRequest(method: JsonMethod, data: object): RequestInit {
  return {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  };
}

function workflowsPath(workspaceId: string) {
  return `/workspaces/${workspaceId}/workflows`;
}

export interface ModelConnection {
  configured: boolean;
  endpoint: string | null;
  model: string | null;
  message: string | null;
}

export interface GenerationPreview {
  preview_id: string;
  expires_at: string;
  endpoint: string;
  model: string;
  body: Record<string, unknown>;
}

export interface WorkflowSummary {
  id: string;
  name: string;
  version: number;
  confirmed_at: string | null;
}

export interface ChecklistTask {
  id: string;
  node_id: string;
  status: "pending" | "completed";
}

export interface SavedWorkflow extends WorkflowSummary {
  revision: number;
  workflow: WorkflowDefinition;
  tasks: ChecklistTask[];
  source_status?: Record<string, "current" | "changed" | "unavailable">;
}

export interface NodeEdit {
  title: string;
  description: string;
  instructions: string[];
  expected_result: string | null;
}

export function getModelConnection(signal?: AbortSignal) {
  return request<ModelConnection>("/model", { signal });
}

export function testModelConnection(signal?: AbortSignal) {
  return request<{ status: "ok" }>("/model/test", { method: "POST", signal });
}

export function previewGeneration(
  workspaceId: string, documentId: string, blockIds: string[], signal?: AbortSignal,
) {
  return request<GenerationPreview>(`${workflowsPath(workspaceId)}/preview`, {
    ...jsonRequest("POST", { document_id: documentId, block_ids: blockIds }), signal,
  });
}

export type GenerationStage = "extract" | "validate" | "save";

export async function generateWorkflow(
  workspaceId: string, previewId: string, onProgress: (stage: GenerationStage) => void,
  signal?: AbortSignal,
): Promise<string> {
  const response = await fetchResponse(`${workflowsPath(workspaceId)}/generate`, {
    ...jsonRequest("POST", { preview_id: previewId }), signal,
  });
  const reader = response.body?.pipeThrough(new TextDecoderStream()).getReader();
  if (!reader) throw new Error("Generation progress is unavailable.");

  let buffered = "";
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffered += value;
      const events = buffered.split("\n\n");
      buffered = events.pop() ?? "";
      for (const event of events) {
        const [header, data] = event.split("\n", 2);
        if (!data?.startsWith("data: ")) continue;
        const payload = JSON.parse(data.slice(6));
        switch (header) {
          case "event: progress":
            onProgress(payload.stage);
            break;
          case "event: result":
            return payload.workflow_id;
          case "event: error":
            throw new Error(payload.error.message);
        }
      }
    }
  } finally {
    await reader.cancel().catch(() => undefined);
    reader.releaseLock();
  }
  throw new Error("The generation connection ended before a draft was returned. Check saved workflows.");
}

export function listWorkflows(workspaceId: string, signal?: AbortSignal) {
  return request<WorkflowSummary[]>(workflowsPath(workspaceId), { signal });
}

export function readWorkflow(workspaceId: string, id: string, signal?: AbortSignal) {
  return request<SavedWorkflow>(`${workflowsPath(workspaceId)}/${id}`, { signal });
}

export function editWorkflowNode(
  workspaceId: string, id: string, nodeId: string, revision: number, edit: NodeEdit,
) {
  return request<SavedWorkflow>(
    `${workflowsPath(workspaceId)}/${id}/nodes/${encodeURIComponent(nodeId)}`,
    jsonRequest("PATCH", { revision, ...edit }),
  );
}

export function confirmWorkflow(workspaceId: string, id: string, revision: number, ids: string[]) {
  return request<SavedWorkflow>(
    `${workflowsPath(workspaceId)}/${id}/confirm`,
    jsonRequest("POST", { revision, acknowledged_node_ids: ids }),
  );
}

export function setTaskCompletion(workspaceId: string, id: string, taskId: string, completed: boolean) {
  return request<ChecklistTask>(
    `${workflowsPath(workspaceId)}/${id}/tasks/${taskId}`, jsonRequest("PATCH", { completed }),
  );
}

export function messageFor(cause: unknown): string {
  return cause instanceof Error ? cause.message : "The request could not be completed.";
}
