import { Background, Controls, ReactFlow, type Edge, type Node } from "@xyflow/react";
import { ArrowLeft, FileText, History, ListChecks, MessageSquare, Workflow } from "lucide-react";
import { Logo } from "@/components/Brand/Logo";
import { Button } from "@/components/ui/button";

const exampleNodes: Node[] = [
  { id: "start", position: { x: 120, y: 20 }, data: { label: "Start" }, type: "input" },
  { id: "parse", position: { x: 100, y: 130 }, data: { label: "Parse document" } },
  { id: "generate", position: { x: 100, y: 240 }, data: { label: "Generate workflow" } },
  { id: "end", position: { x: 120, y: 350 }, data: { label: "Ready for tasks" }, type: "output" },
];
const exampleEdges: Edge[] = [
  { id: "start-parse", source: "start", target: "parse" },
  { id: "parse-generate", source: "parse", target: "generate" },
  { id: "generate-end", source: "generate", target: "end" },
];

export function WorkspacePage({ onBack }: { onBack: () => void }) {
  return (
    <main className="flex h-screen flex-col bg-[#F6F7FB] text-slate-950">
      <header className="flex h-16 shrink-0 items-center justify-between border-b border-slate-200 bg-white px-4">
        <div className="flex items-center gap-5"><Logo /><span className="hidden text-sm text-slate-400 sm:block">/ Foundation workspace</span></div>
        <Button variant="outline" size="sm" onClick={onBack}><ArrowLeft className="h-4 w-4" /> Home</Button>
      </header>
      <div className="grid min-h-0 flex-1 lg:grid-cols-[220px_1fr_320px]">
        <aside className="hidden bg-[#20283A] p-4 text-slate-300 lg:block">
          <p className="px-3 pt-3 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-500">Workspace</p>
          <nav className="mt-3 space-y-1 text-sm">
            <button className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 hover:bg-white/5"><FileText className="h-4 w-4" /> Documents</button>
            <button className="flex w-full items-center gap-3 rounded-lg bg-white/10 px-3 py-2.5 text-white"><Workflow className="h-4 w-4 text-indigo-300" /> Workflow</button>
            <button className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 hover:bg-white/5"><ListChecks className="h-4 w-4" /> Tasks</button>
            <button className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 hover:bg-white/5"><History className="h-4 w-4" /> History</button>
          </nav>
          <div className="mt-8 rounded-xl border border-white/10 bg-black/10 p-3 text-xs leading-5 text-slate-400">
            Phase 0 foundation<br /><span className="text-[#65D6B0]">● API contract ready</span>
          </div>
        </aside>
        <section className="flex min-w-0 flex-col bg-white">
          <div className="flex h-20 shrink-0 items-center justify-between border-b border-slate-200 px-5">
            <div><p className="text-xs font-semibold uppercase tracking-wider text-[#6578F1]">Example only</p><h1 className="mt-1 text-lg font-bold">Workflow schema preview</h1></div>
            <span className="rounded-full bg-orange-50 px-3 py-1.5 text-xs font-bold text-orange-700">Generation begins in Phase 1</span>
          </div>
          <div className="min-h-0 flex-1">
            <ReactFlow nodes={exampleNodes} edges={exampleEdges} fitView nodesDraggable={false} nodesConnectable={false}>
              <Background color="#DDE1EA" gap={18} size={1} />
              <Controls showInteractive={false} />
            </ReactFlow>
          </div>
        </section>
        <aside className="hidden border-l border-slate-200 bg-white lg:flex lg:flex-col">
          <div className="flex h-16 items-center gap-3 border-b border-slate-200 px-4"><span className="grid h-8 w-8 place-items-center rounded-lg bg-indigo-50 text-[#6578F1]"><MessageSquare className="h-4 w-4" /></span><div><strong className="block text-sm">AI Copilot</strong><span className="text-xs text-slate-400">Phase 3 placeholder</span></div></div>
          <div className="p-4"><div className="rounded-xl bg-slate-50 p-4 text-sm leading-6 text-slate-600">Copilot will use the selected node, linked source blocks, and task state. No simulated AI response is shown in the engineering foundation.</div></div>
        </aside>
      </div>
    </main>
  );
}
