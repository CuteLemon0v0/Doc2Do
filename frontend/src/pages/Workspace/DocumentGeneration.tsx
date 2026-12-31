import { useEffect, useId, useRef, useState } from "react";
import { Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  generateWorkflow, getModelConnection, messageFor, previewGeneration, testModelConnection,
  type GenerationPreview, type GenerationStage, type ModelConnection, type ParsedDocument,
} from "@/services/api";

const sourceLimit = 64 * 1024;
const blockLimit = 500;
const stageLabels: Record<GenerationStage, string> = {
  extract: "Waiting for the model to extract steps…",
  validate: "Validating dependencies and evidence references…",
  save: "Saving the draft…",
};

function sourceSize(blocks: ParsedDocument["blocks"]) {
  return new TextEncoder().encode(JSON.stringify(blocks.map(({ id, kind, text }) => ({
    block_id: id, kind, text,
  })))).length;
}

export function DocumentGeneration({ document, workspaceId, onGenerated }: {
  document: ParsedDocument;
  workspaceId: string;
  onGenerated: (id: string) => void;
}) {
  const [selected, setSelected] = useState(() => new Set(
    document.blocks.length <= blockLimit && sourceSize(document.blocks) <= sourceLimit
      ? document.blocks.map((block) => block.id) : [],
  ));
  const [model, setModel] = useState<ModelConnection | null>(null);
  const [preview, setPreview] = useState<GenerationPreview | null>(null);
  const [busy, setBusy] = useState("");
  const [connectionResult, setConnectionResult] = useState("");
  const [error, setError] = useState("");
  const active = useRef<AbortController | null>(null);
  const headingId = useId();
  const selectedBlocks = document.blocks.filter((block) => selected.has(block.id));
  const tooLarge = selected.size > blockLimit || sourceSize(selectedBlocks) > sourceLimit;

  useEffect(() => {
    const controller = new AbortController();
    getModelConnection(controller.signal).then(setModel).catch((cause: unknown) => {
      if (!controller.signal.aborted) setError(messageFor(cause));
    });
    return () => {
      controller.abort();
      active.current?.abort();
    };
  }, []);

  async function run(label: string, operation: (signal: AbortSignal) => Promise<void>) {
    const controller = new AbortController();
    active.current = controller;
    setError("");
    setBusy(label);
    try {
      await operation(controller.signal);
    } catch (cause) {
      if (!controller.signal.aborted) setError(messageFor(cause));
    } finally {
      if (!controller.signal.aborted) setBusy("");
    }
  }

  function toggleBlock(id: string) {
    setSelected((current) => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  return (
    <section aria-labelledby={headingId} className="mt-7 space-y-4">
      <div>
        <h2 id={headingId} className="break-words text-xl font-semibold">{document.title || document.filename}</h2>
        <p className="mt-1 break-all text-sm text-slate-600">
          {document.filename} · {document.blocks.length} source blocks · Saved
        </p>
        {document.warnings.map((warning) => <p key={warning} className="mt-2 text-sm text-amber-800">{warning}</p>)}
      </div>

      <div className="space-y-3 rounded-xl border border-indigo-200 bg-indigo-50/60 p-4">
        {preview ? (
          <>
            <h3 className="font-semibold">Review before sending</h3>
            <p className="text-sm text-slate-700">
              The model provider will receive the selected Markdown text and its block IDs.
              Review it for secrets or sensitive information. The recipient may retain this content.
            </p>
            <Destination model={preview.model} endpoint={preview.endpoint} />
            <p className="text-sm text-slate-600">
              {selectedBlocks.length} blocks · Preview expires at {new Date(preview.expires_at).toLocaleTimeString()}
            </p>
            <ol aria-label="Blocks to send" className="max-h-80 space-y-2 overflow-auto">
              {selectedBlocks.map((block) => <li key={block.id}><SourceBlock block={block} /></li>)}
            </ol>
            <details className="text-sm text-slate-700">
              <summary className="cursor-pointer font-medium">Full model request body</summary>
              <pre className="mt-2 max-h-72 overflow-auto whitespace-pre-wrap break-words rounded bg-white p-3 text-xs">
                {JSON.stringify(preview.body, null, 2)}
              </pre>
            </details>
            <div className="flex flex-wrap gap-2">
              <Button disabled={Boolean(busy)} onClick={() => void run("Starting generation…", async (signal) => {
                setPreview(null);
                const id = await generateWorkflow(workspaceId, preview.preview_id, (stage) => setBusy(stageLabels[stage]), signal);
                if (!signal.aborted) onGenerated(id);
              })}>Send &amp; generate</Button>
              <Button variant="outline" onClick={() => setPreview(null)}>Back to source selection</Button>
            </div>
          </>
        ) : (
          <>
            <h3 className="font-semibold">Generate workflow</h3>
            {model?.configured
              ? <Destination model={model.model} endpoint={model.endpoint} />
              : <p className="text-sm text-slate-600">{model?.message ?? "Checking local model configuration…"}</p>}
            <p className="text-sm text-slate-700">
              Select the blocks the model needs. You can review the request before sending.
            </p>
            {tooLarge && <p className="text-sm text-amber-800">Select up to 500 blocks and 64 KiB of source input.</p>}
            <div className="flex flex-wrap items-center gap-2">
              <Button disabled={!model?.configured || Boolean(busy) || !selected.size || tooLarge}
                onClick={() => void run("Preparing preview…", async (signal) => {
                  const result = await previewGeneration(workspaceId, document.document_id, [...selected], signal);
                  if (!signal.aborted) setPreview(result);
                })}>
                <Sparkles aria-hidden="true" className="h-4 w-4" /> Preview request
              </Button>
              <Button variant="outline" disabled={!model?.configured || Boolean(busy)}
                onClick={() => void run("Testing the model with a sample message…", async (signal) => {
                  setConnectionResult("");
                  await testModelConnection(signal);
                  if (!signal.aborted) setConnectionResult("Model connection verified.");
                })}>Test model connection</Button>
              <span className="text-sm text-slate-600">{selected.size} selected</span>
            </div>
            {connectionResult && <p role="status" className="text-sm text-emerald-800">{connectionResult}</p>}
          </>
        )}
        {busy && <p role="status" className="text-sm text-indigo-800">{busy}</p>}
        {error && <p role="alert" className="text-sm text-red-800">{error}</p>}
      </div>

      {!preview && (
        <fieldset disabled={Boolean(busy)} className="min-w-0">
          <legend className="text-sm font-semibold">Source blocks</legend>
          <Button variant="ghost" size="sm" disabled={!selected.size || Boolean(busy)}
            onClick={() => setSelected(new Set())}>Clear selection</Button>
          <ol className="space-y-3">
            {document.blocks.map((block) => (
              <li key={block.id}>
                <SourceBlock block={block} selection={{
                  checked: selected.has(block.id), toggle: () => toggleBlock(block.id),
                }} />
              </li>
            ))}
          </ol>
        </fieldset>
      )}
    </section>
  );
}

function Destination({ model, endpoint }: { model: string | null; endpoint: string | null }) {
  return (
    <dl className="grid gap-y-1 break-all text-sm sm:grid-cols-[7rem_minmax(0,1fr)]">
      <dt className="font-medium">Model</dt><dd>{model}</dd>
      <dt className="font-medium">Destination</dt><dd>{endpoint}</dd>
    </dl>
  );
}

function SourceBlock({ block, selection }: {
  block: ParsedDocument["blocks"][number];
  selection?: { checked: boolean; toggle: () => void };
}) {
  const lines = block.location.start_line === null
    ? block.id : `Lines ${block.location.start_line}–${block.location.end_line}`;
  return (
    <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 px-4 py-2 text-sm text-slate-600">
        {selection && <input type="checkbox" aria-label={`Send source block · ${lines} · ${block.kind}`}
          checked={selection.checked} onChange={selection.toggle} />}
        <strong className="capitalize">{block.kind.replaceAll("_", " ")}</strong>
        <span>{lines}</span>
        {selection
          ? block.location.section && <span className="break-words">{block.location.section}</span>
          : <code className="break-all text-xs">{block.id}</code>}
      </div>
      <pre className="whitespace-pre-wrap break-words border-t border-slate-200 bg-slate-50 px-4 py-3 text-sm">{block.text}</pre>
    </div>
  );
}
