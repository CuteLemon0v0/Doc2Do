export type NodeType = "start" | "task" | "condition" | "check" | "end";
export type TaskStatus = "pending" | "running" | "completed" | "failed" | "blocked" | "paused";

export interface EvidenceReference {
  document_id: string;
  block_ids: string[];
  section?: string | null;
  page?: number | null;
  quote?: string | null;
  status: "supported" | "needs_confirmation";
}

export interface WorkflowNode {
  id: string;
  type: NodeType;
  title: string;
  description: string;
  position: { x: number; y: number };
  status: TaskStatus;
  instructions: string[];
  expected_result?: string | null;
  evidence: EvidenceReference[];
  needs_confirmation: boolean;
  metadata: Record<string, string | number | boolean | null>;
}

export interface WorkflowEdge {
  id: string;
  source: string;
  target: string;
  label?: string | null;
  condition?: string | null;
}

export interface WorkflowDefinition {
  schema_version: "1.0";
  name: string;
  description: string;
  version: number;
  nodes: WorkflowNode[];
  edges: WorkflowEdge[];
  document_refs: Array<{ document_id: string; filename: string; content_sha256: string }>;
}
