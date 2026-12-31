import { useEffect, useState, type FormEvent } from "react";
import { ArrowLeft, FileText, Upload, Workflow } from "lucide-react";
import { Logo } from "@/components/Brand/Logo";
import { Button } from "@/components/ui/button";
import {
  listDocuments, listWorkflows, listWorkspaces, messageFor, readDocument, readWorkflow,
  saveWorkspace, uploadDocument, type DocumentSummary, type ParsedDocument, type SavedWorkflow,
  type WorkflowSummary, type Workspace,
} from "@/services/api";
import { DocumentGeneration } from "./DocumentGeneration";
import { WorkflowReview } from "./WorkflowReview";

const inputStyle = "w-full rounded-lg border border-slate-300 bg-white p-2 text-sm";

export function DocumentWorkspace({ onBack }: { onBack: () => void }) {
  const [workspaces, setWorkspaces] = useState<Workspace[] | null>(null);
  const [workspaceId, setWorkspaceId] = useState("");
  const [workspaceName, setWorkspaceName] = useState("");
  const [renaming, setRenaming] = useState(false);
  const [documents, setDocuments] = useState<DocumentSummary[]>([]);
  const [document, setDocument] = useState<ParsedDocument | null>(null);
  const [workflows, setWorkflows] = useState<WorkflowSummary[]>([]);
  const [saved, setSaved] = useState<SavedWorkflow | null>(null);
  const [loadingWorkflows, setLoadingWorkflows] = useState(false);
  const [busy, setBusy] = useState(false);
  const [loadingDocuments, setLoadingDocuments] = useState(false);
  const [error, setError] = useState("");
  const workspace = workspaces?.find((item) => item.id === workspaceId);

  useEffect(() => {
    const controller = new AbortController();
    listWorkspaces(controller.signal)
      .then((items) => {
        setWorkspaces(items);
        if (items[0]) {
          setLoadingDocuments(true);
          setLoadingWorkflows(true);
          setWorkspaceId(items[0].id);
        }
      })
      .catch((cause: Error) => {
        if (!controller.signal.aborted) {
          setWorkspaces([]);
          setError(cause.message);
        }
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!workspaceId) return;
    const controller = new AbortController();
    listDocuments(workspaceId, controller.signal)
      .then((items) => { if (!controller.signal.aborted) setDocuments(items); })
      .catch((cause: Error) => {
        if (!controller.signal.aborted) setError(cause.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoadingDocuments(false);
      });
    listWorkflows(workspaceId, controller.signal)
      .then((items) => { if (!controller.signal.aborted) setWorkflows(items); })
      .catch((cause: Error) => {
        if (!controller.signal.aborted) setError(cause.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoadingWorkflows(false);
      });
    return () => controller.abort();
  }, [workspaceId]);

  function selectWorkspace(id: string) {
    setError("");
    setLoadingDocuments(Boolean(id));
    setLoadingWorkflows(Boolean(id));
    setDocuments([]);
    setDocument(null);
    setWorkflows([]);
    setSaved(null);
    setWorkspaceId(id);
    setWorkspaceName("");
    setRenaming(false);
  }

  async function submitWorkspace(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const name = workspaceName.trim();
    if (!name) return;
    setBusy(true);
    setError("");
    try {
      const saved = await saveWorkspace(name, renaming ? workspaceId : undefined);
      setWorkspaces((items) => [saved, ...(items ?? []).filter((item) => item.id !== saved.id)]);
      if (saved.id !== workspaceId) selectWorkspace(saved.id);
      setWorkspaceName("");
      setRenaming(false);
    } catch (cause) {
      setError(messageFor(cause));
    } finally {
      setBusy(false);
    }
  }

  async function openDocument(item: DocumentSummary) {
    setBusy(true);
    setError("");
    try {
      setDocument(await readDocument(workspaceId, item.document_id));
      setSaved(null);
    } catch (cause) {
      setError(messageFor(cause));
    } finally {
      setBusy(false);
    }
  }

  async function handleUpload(file: File) {
    setBusy(true);
    setError("");
    try {
      const parsed = await uploadDocument(workspaceId, file);
      setDocuments((items) => [parsed, ...items]);
      setDocument(parsed);
      setSaved(null);
    } catch (cause) {
      setError(messageFor(cause));
    } finally {
      setBusy(false);
    }
  }

  async function openWorkflow(id: string, generated = false) {
    setBusy(true);
    setError("");
    try {
      const workflow = await readWorkflow(workspaceId, id);
      if (generated) setWorkflows((items) => [workflow, ...items.filter((item) => item.id !== id)]);
      setSaved(workflow);
      setDocument(null);
    } catch (cause) {
      setError(messageFor(cause));
    } finally {
      setBusy(false);
    }
  }

  function updateWorkflow(updated: SavedWorkflow) {
    setSaved((current) => current?.id === updated.id ? updated : current);
    setWorkflows((items) => items.map((item) => item.id === updated.id ? updated : item));
  }

  return (
    <main className="min-h-screen bg-[#F6F7FB] text-slate-950">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-5">
          <Logo />
          <Button variant="outline" size="sm" onClick={onBack}>
            <ArrowLeft className="h-4 w-4" /> Home
          </Button>
        </div>
      </header>
      <div className="mx-auto grid max-w-7xl gap-5 px-5 py-8 lg:grid-cols-[290px_minmax(0,1fr)]">
        <aside className="space-y-6 rounded-2xl border border-slate-200 bg-white p-5 self-start">
          <div>
            <label htmlFor="workspace-list" className="block text-sm font-semibold">Workspaces</label>
            <select id="workspace-list" className={`${inputStyle} mt-2`} value={workspaceId}
              disabled={busy || !workspaces?.length}
              onChange={(event) => selectWorkspace(event.target.value)}>
              {!workspaces?.length && <option value="">No workspace selected</option>}
              {workspaces?.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
            </select>
            {workspace && (
              <Button variant="ghost" size="sm" className="mt-2" disabled={busy}
                onClick={() => { setRenaming(true); setWorkspaceName(workspace.name); }}>
                Rename workspace
              </Button>
            )}
          </div>
          <form className="space-y-2" onSubmit={submitWorkspace}>
            <label htmlFor="workspace-name" className="block text-sm font-semibold">
              {renaming ? "New workspace name" : "Create workspace"}
            </label>
            <input id="workspace-name" className={inputStyle} value={workspaceName} maxLength={160}
              disabled={busy} placeholder="e.g. Docker deployment"
              onChange={(event) => setWorkspaceName(event.target.value)} required />
            <Button type="submit" size="sm" disabled={busy || !workspaceName.trim() || workspaces === null}>
              {renaming ? "Save name" : "Create"}
            </Button>
            {renaming && (
              <Button type="button" variant="ghost" size="sm" disabled={busy}
                onClick={() => { setRenaming(false); setWorkspaceName(""); }}>Cancel</Button>
            )}
          </form>
          {workspace && (
            <>
            <div className="border-t border-slate-200 pt-4">
              <h2 className="text-sm font-semibold">Documents</h2>
              {loadingDocuments && <p className="mt-2 text-sm text-slate-500">Loading documents…</p>}
              {!loadingDocuments && !documents.length && <p className="mt-2 text-sm text-slate-500">No documents yet.</p>}
              <ul className="mt-2 space-y-1">
                {documents.map((item) => (
                  <li key={item.document_id}>
                    <button type="button" disabled={busy}
                      aria-current={document?.document_id === item.document_id ? "true" : undefined}
                      className="flex w-full items-center gap-2 rounded-lg p-2 text-left text-sm hover:bg-indigo-50 aria-[current=true]:bg-indigo-50"
                      onClick={() => void openDocument(item)}>
                      <FileText aria-hidden="true" className="h-4 w-4 shrink-0" />
                      <span className="break-all">{item.filename}</span>
                    </button>
                  </li>
                ))}
              </ul>
            </div>
            <div className="border-t border-slate-200 pt-4">
              <h2 className="text-sm font-semibold">Workflows</h2>
              {loadingWorkflows && <p className="mt-2 text-sm text-slate-500">Loading workflows…</p>}
              {!loadingWorkflows && !workflows.length && <p className="mt-2 text-sm text-slate-500">No saved workflows.</p>}
              <ul className="mt-2 space-y-1">
                {workflows.map((item) => (
                  <li key={item.id}>
                    <button type="button" disabled={busy}
                      aria-current={saved?.id === item.id ? "true" : undefined}
                      className="flex w-full items-center gap-2 rounded-lg p-2 text-left text-sm hover:bg-indigo-50 aria-[current=true]:bg-indigo-50"
                      onClick={() => void openWorkflow(item.id)}>
                      <Workflow aria-hidden="true" className="h-4 w-4 shrink-0" />
                      <span className="min-w-0 break-words">
                        {item.name}
                        <small className="block text-slate-500">
                          {item.confirmed_at ? "Confirmed" : "Draft"} · {item.version}
                        </small>
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            </div>
            </>
          )}
        </aside>
        <section className="min-w-0 rounded-2xl border border-slate-200 bg-white p-5 sm:p-7">
          <h1 className="break-words text-2xl font-bold">{workspace?.name ?? "Document workspace"}</h1>
          {error && <p role="alert" className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-800">{error}</p>}
          {!workspace && <p className="mt-3 text-slate-600">Create or select a workspace to upload a guide.</p>}
          {workspace && !saved && (
            <div className="mt-4 rounded-xl border border-dashed border-indigo-200 p-4">
              <label htmlFor="markdown-file" className="flex items-center gap-2 text-sm font-semibold">
                <Upload aria-hidden="true" className="h-4 w-4 text-indigo-600" /> Upload Markdown
              </label>
              <input id="markdown-file" type="file" accept=".md,.markdown" className="mt-3 block max-w-full text-sm"
                disabled={busy || loadingDocuments} onChange={(event) => {
                  const file = event.currentTarget.files?.[0];
                  event.currentTarget.value = "";
                  if (file) void handleUpload(file);
                }} />
              <p className="mt-2 text-sm text-slate-500">UTF-8 Markdown · .md or .markdown</p>
            </div>
          )}
          {busy && <p role="status" className="mt-4 text-sm text-slate-600">Processing request…</p>}
          {saved && (
            <>
              <Button className="mt-4" variant="outline" size="sm" disabled={busy}
                onClick={() => setSaved(null)}>Back to documents</Button>
              <WorkflowReview key={saved.id} saved={saved} workspaceId={workspaceId} onUpdate={updateWorkflow} />
            </>
          )}
          {document && <DocumentGeneration key={document.document_id} document={document}
            workspaceId={workspaceId} onGenerated={(id) => void openWorkflow(id, true)} />}
        </section>
      </div>
    </main>
  );
}
