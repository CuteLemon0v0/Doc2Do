import { create } from "zustand";
import type { WorkflowDefinition } from "@/types/workflow";

interface WorkspaceState {
  workflow: WorkflowDefinition | null;
  selectedNodeId: string | null;
  setWorkflow: (workflow: WorkflowDefinition) => void;
  selectNode: (nodeId: string | null) => void;
}

export const useWorkspaceStore = create<WorkspaceState>((set) => ({
  workflow: null,
  selectedNodeId: null,
  setWorkflow: (workflow) => set({ workflow }),
  selectNode: (selectedNodeId) => set({ selectedNodeId }),
}));
