import { useEffect, useState, type FormEvent } from "react";
import { Background, Controls, ReactFlow, type Edge, type Node } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { Button } from "@/components/ui/button";
import {
  confirmWorkflow, editWorkflowNode, messageFor, readDocument, setTaskCompletion,
  type NodeEdit, type ParsedDocument, type SavedWorkflow,
} from "@/services/api";
import type { WorkflowNode } from "@/types/workflow";

const inputStyle = "block w-full rounded-lg border border-slate-300 bg-white p-2 text-sm";
const textLabel = "mb-1 block text-sm font-medium";

export function WorkflowReview({ saved, workspaceId, onUpdate }: {
  saved: SavedWorkflow;
  workspaceId: string;
  onUpdate: (workflow: SavedWorkflow) => void;
}) {
  const { workflow } = saved;
  const [activeId, setActiveId] = useState(workflow.nodes.find(
    (node) => node.type !== "start" && node.type !== "end",
  )?.id ?? workflow.nodes[0].id);
  const [acknowledged, setAcknowledged] = useState<string[]>([]);
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [source, setSource] = useState<ParsedDocument | null>(null);
  const [sourceError, setSourceError] = useState("");
  const selected = workflow.nodes.find((node) => node.id === activeId);
  const flagged = workflow.nodes.filter((node) => node.needs_confirmation);
  const sourceId = workflow.document_refs[0]?.document_id;
  const nodes: Node[] = workflow.nodes.map((node) => ({
    id: node.id,
    type: node.type === "start" ? "input" : node.type === "end" ? "output" : "default",
    position: node.position,
    data: { label: (
      <div>
        <div className="text-xs font-medium capitalize text-slate-500">{node.type}</div>
        <div title={node.title} className="mt-1 line-clamp-2 break-words font-semibold">{node.title}</div>
        {node.needs_confirmation && <div className="mt-1 text-xs text-amber-800">Needs confirmation</div>}
      </div>
    ) },
    selected: node.id === activeId,
    ariaLabel: node.title,
    style: {
      width: 200, borderRadius: 12, borderColor: node.id === activeId ? "#5869db" : "#cbd5e1",
      backgroundColor: node.needs_confirmation ? "#fffbeb" : "#fff",
    },
  }));
  const edges: Edge[] = workflow.edges.map(({ id, source, target, label }) => ({
    id, source, target, label,
  }));
  const taskByNode = new Map(saved.tasks.map((task) => [task.node_id, task]));
  const done = saved.tasks.filter((task) => task.status === "completed").length;

  useEffect(() => {
    if (!sourceId) return;
    const controller = new AbortController();
    readDocument(workspaceId, sourceId, controller.signal).then(setSource).catch((cause: unknown) => {
      if (!controller.signal.aborted) setSourceError(messageFor(cause));
    });
    return () => controller.abort();
  }, [sourceId, workspaceId]);

  async function run(operation: () => Promise<SavedWorkflow>, afterSave?: () => void) {
    setError("");
    setBusy(true);
    try {
      onUpdate(await operation());
      afterSave?.();
    } catch (cause) {
      setError(messageFor(cause));
    } finally {
      setBusy(false);
    }
  }

  function selectNode(id: string) {
    if (!editing && !busy) setActiveId(id);
  }

  return (
    <section className="mt-6 space-y-5" aria-label="Workflow review">
      <div>
        <p className="text-sm font-medium text-indigo-700">Workflow {saved.version} · {saved.confirmed_at ? "Confirmed" : "Draft"}</p>
        <h2 className="mt-1 break-words text-xl font-semibold">{workflow.name}</h2>
        {workflow.description && <p className="mt-2 whitespace-pre-wrap break-words text-sm text-slate-700">{workflow.description}</p>}
      </div>
      {error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-800">{error}</p>}
      <div className="h-[450px] overflow-hidden rounded-xl border border-slate-200 bg-slate-50">
        <ReactFlow nodes={nodes} edges={edges} fitView fitViewOptions={{ padding: 0.2 }}
          onNodeClick={(_, node) => selectNode(node.id)} nodesDraggable={false} nodesConnectable={false}
          edgesFocusable={false} minZoom={0.15} aria-label="Workflow canvas">
          <Background color="#d5dbe9" gap={18} size={1} />
          <Controls showInteractive={false} />
        </ReactFlow>
      </div>
      <div className="space-y-4 rounded-xl border border-slate-200 p-4">
        <label className="block">
          <span className={textLabel}>Inspect a step</span>
          <select className={inputStyle} disabled={editing || busy} value={activeId}
            onChange={(event) => selectNode(event.target.value)}>
            {workflow.nodes.map((node) => <option key={node.id} value={node.id}>{node.title}</option>)}
          </select>
        </label>
        {selected && (
          <>
            {selected.needs_confirmation && (
              <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-900">
                {saved.confirmed_at ? "Reviewed by you. Some details require human judgment." :
                  "Review this step against its source before confirming the workflow."}
              </p>
            )}
            {editing ? <StepEditor node={selected} busy={busy} onCancel={() => setEditing(false)}
              onSave={(edit) => void run(
                () => editWorkflowNode(workspaceId, saved.id, selected.id, saved.revision, edit),
                () => {
                  setEditing(false);
                  setAcknowledged((ids) => ids.filter((id) => id !== selected.id));
                },
              )} /> : (
              <div className="space-y-3 text-sm">
                {selected.description && <p className="whitespace-pre-wrap break-words">{selected.description}</p>}
                {selected.instructions.length > 0 && (
                  <ol className="list-decimal space-y-1 pl-5">
                    {selected.instructions.map((instruction, index) => (
                      <li key={index} className="whitespace-pre-wrap break-words">{instruction}</li>
                    ))}
                  </ol>
                )}
                {selected.expected_result && (
                  <p className="whitespace-pre-wrap break-words"><strong>Expected result</strong> {selected.expected_result}</p>
                )}
                {!saved.confirmed_at && selected.type !== "start" && selected.type !== "end" && (
                  <Button variant="outline" size="sm" disabled={busy} onClick={() => setEditing(true)}>Edit step</Button>
                )}
              </div>
            )}
            <NodeEvidence node={selected} source={source} error={sourceError} />
          </>
        )}
      </div>
      {saved.confirmed_at ? (
        <section className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-4">
          <h3 className="font-semibold">Task checklist</h3>
          <p className="mt-1 text-sm text-slate-600">{done} of {saved.tasks.length} complete</p>
          {saved.tasks.length === 0 && <p className="mt-3 text-sm text-slate-600">This workflow has no task or check steps.</p>}
          <ul className="mt-3 space-y-2">
            {workflow.nodes.map((node) => {
              const task = taskByNode.get(node.id);
              return task && (
                <li key={task.id}>
                  <label className="flex cursor-pointer items-start gap-2 rounded-lg bg-white px-3 py-2.5 text-sm">
                    <input type="checkbox" className="mt-0.5" checked={task.status === "completed"} disabled={busy}
                      onChange={(event) => {
                        const completed = event.target.checked;
                        void run(async () => {
                          const updated = await setTaskCompletion(workspaceId, saved.id, task.id, completed);
                          return { ...saved, tasks: saved.tasks.map((item) => item.id === updated.id ? updated : item) };
                        });
                      }} />
                    <span className="break-all">{node.title}</span>
                  </label>
                </li>
              );
            })}
          </ul>
        </section>
      ) : (
        <section className="space-y-3 rounded-xl border border-indigo-200 bg-indigo-50/60 p-4">
          <h3 className="font-semibold">Confirm this workflow</h3>
          <p className="text-sm text-slate-700">Review the steps and their citations. Confirmation creates your manual checklist.</p>
          {flagged.length > 0 && (
            <fieldset disabled={editing || busy} className="space-y-2">
              <legend className="mb-2 text-sm font-medium">Steps requiring explicit review</legend>
              {flagged.map((node) => (
                <div key={node.id} className="flex flex-wrap items-center gap-2 text-sm">
                  <label className="flex items-center gap-2">
                    <input type="checkbox" checked={acknowledged.includes(node.id)}
                      onChange={(event) => {
                        const checked = event.target.checked;
                        setAcknowledged((ids) => checked ? [...ids, node.id] : ids.filter((id) => id !== node.id));
                      }} />
                    <span className="break-words">I reviewed {node.title}</span>
                  </label>
                  <Button variant="ghost" size="sm" disabled={editing || busy} onClick={() => selectNode(node.id)}>
                    Inspect
                  </Button>
                </div>
              ))}
            </fieldset>
          )}
          <Button disabled={busy || editing || acknowledged.length !== flagged.length}
            onClick={() => void run(() => confirmWorkflow(workspaceId, saved.id, saved.revision, acknowledged))}>
            Confirm &amp; create checklist
          </Button>
        </section>
      )}
    </section>
  );
}

function NodeEvidence({ node, source, error }: {
  node: WorkflowNode; source: ParsedDocument | null; error: string;
}) {
  if (node.type === "start" || node.type === "end") return null;
  return (
    <div className="border-t border-slate-200 pt-3 text-sm">
      <h3 className="font-semibold">Evidence</h3>
      {node.evidence.length === 0 && <p className="mt-2 text-slate-600">No verified source citation.</p>}
      {error && <p role="alert" className="mt-2 text-red-800">{error}</p>}
      {node.evidence.map((reference, index) => reference.block_ids.map((id) => {
        const block = source?.document_id === reference.document_id
          ? source.blocks.find((item) => item.id === id) : undefined;
        return (
          <div key={`${index}-${id}`} className="mt-2 rounded-lg bg-slate-50 p-3">
            <p className="break-words text-slate-600">
              {[block && source?.filename, block && `Lines ${block.location.start_line}–${block.location.end_line}`,
                reference.section, !block && id].filter(Boolean).join(" · ")}
            </p>
            {reference.quote && <blockquote className="mt-2 whitespace-pre-wrap break-words">{reference.quote}</blockquote>}
            {block && (
              <details className="mt-2">
                <summary className="cursor-pointer font-medium">Show source block</summary>
                <pre className="mt-2 whitespace-pre-wrap break-words">{block.text}</pre>
              </details>
            )}
          </div>
        );
      }))}
    </div>
  );
}

function StepEditor({ node, busy, onCancel, onSave }: {
  node: WorkflowNode; busy: boolean; onCancel: () => void; onSave: (edit: NodeEdit) => void;
}) {
  const [title, setTitle] = useState(node.title);
  const [description, setDescription] = useState(node.description);
  const [instructions, setInstructions] = useState(node.instructions.join("\n"));
  const [expected, setExpected] = useState(node.expected_result ?? "");
  const lines = instructions === node.instructions.join("\n")
    ? node.instructions : instructions.split("\n").filter((line) => line.trim());
  const invalidInstructions = lines.length > 100 || lines.some((line) => line.length > 2000);

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!title.trim() || invalidInstructions) return;
    onSave({ title: title.trim(), description, instructions: lines, expected_result: expected || null });
  }

  return (
    <form className="space-y-3" onSubmit={submit}>
      <fieldset disabled={busy} className="space-y-3">
        <label className="block"><span className={textLabel}>Step title</span>
          <input className={inputStyle} required maxLength={180} value={title} onChange={(e) => setTitle(e.target.value)} />
        </label>
        <label className="block"><span className={textLabel}>Description</span>
          <textarea className={inputStyle} rows={3} maxLength={5000} value={description} onChange={(e) => setDescription(e.target.value)} />
        </label>
        <label className="block"><span className={textLabel}>Instructions (one per line)</span>
          <textarea className={inputStyle} rows={4} value={instructions} onChange={(e) => setInstructions(e.target.value)} />
        </label>
        {invalidInstructions && <p className="text-sm text-red-800">Use up to 100 instructions with up to 2,000 characters each.</p>}
        <label className="block"><span className={textLabel}>Expected result</span>
          <textarea className={inputStyle} rows={2} maxLength={2000} value={expected} onChange={(e) => setExpected(e.target.value)} />
        </label>
        <div className="flex gap-2">
          <Button type="submit" disabled={busy || !title.trim() || invalidInstructions}>Save step</Button>
          <Button type="button" variant="outline" onClick={onCancel}>Cancel edit</Button>
        </div>
      </fieldset>
    </form>
  );
}
