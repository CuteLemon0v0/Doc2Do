import { useEffect, useState } from "react";
import { FileText, Sparkles, Upload, Workflow } from "lucide-react";
import { Logo } from "@/components/Brand/Logo";
import { Button } from "@/components/ui/button";
import { getApiHealth } from "@/services/api";

interface HomePageProps {
  onOpenWorkspace: () => void;
  onOpenExample: () => void;
}

export function HomePage({ onOpenWorkspace, onOpenExample }: HomePageProps) {
  const [apiState, setApiState] = useState<"checking" | "online" | "offline">("checking");

  useEffect(() => {
    const controller = new AbortController();
    getApiHealth(controller.signal)
      .then(() => setApiState("online"))
      .catch(() => {
        if (!controller.signal.aborted) setApiState("offline");
      });
    return () => controller.abort();
  }, []);

  return (
    <main className="min-h-screen bg-[#F6F7FB] text-slate-950">
      <nav className="mx-auto flex h-20 max-w-7xl items-center justify-between px-6">
        <Logo />
        <div className="hidden items-center gap-8 text-sm font-medium text-slate-500 md:flex">
          <a href="#how-it-works">How it works</a>
          <a href="#examples">Examples</a>
        </div>
        <Button variant="outline" onClick={onOpenWorkspace}>Open workspace</Button>
      </nav>

      <section className="mx-auto grid max-w-7xl items-center gap-16 px-6 pb-24 pt-16 lg:grid-cols-[1fr_0.9fr]">
        <div>
          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-indigo-100 bg-indigo-50 px-3 py-1.5 text-xs font-bold uppercase tracking-[0.12em] text-[#6578F1]">
            <Sparkles className="h-3.5 w-3.5" /> Open-source AI workspace
          </div>
          <h1 className="max-w-3xl text-5xl font-bold leading-[1.02] tracking-[-0.055em] sm:text-7xl">
            From Docs
            <br />
            to <span className="text-[#6578F1]">Done.</span>
          </h1>
          <p className="mt-7 max-w-xl text-lg leading-8 text-slate-600">
            Turn technical documents into evidence-linked workflows, focused tasks, and a workspace that helps you finish the job.
          </p>

          <div className="mt-9 rounded-2xl border border-dashed border-indigo-200 bg-white p-5 shadow-sm">
            <div className="flex flex-col items-center gap-4 sm:flex-row">
              <span className="grid h-12 w-12 shrink-0 place-items-center rounded-xl bg-indigo-50 text-[#6578F1]"><Upload className="h-5 w-5" /></span>
              <div className="flex-1 text-center sm:text-left">
                <strong className="block text-sm">Open a Markdown document</strong>
                <span className="mt-1 block text-xs text-slate-500">Upload a guide and review its source blocks.</span>
              </div>
              <Button onClick={onOpenWorkspace}>Upload Markdown</Button>
            </div>
          </div>

          <div className="mt-5 flex flex-wrap items-center gap-3 text-xs text-slate-500">
            <span className={`h-2 w-2 rounded-full ${apiState === "online" ? "bg-[#65D6B0]" : apiState === "offline" ? "bg-[#FFB86B]" : "bg-slate-300"}`} />
            <span>{apiState === "online" ? "Local API online" : apiState === "offline" ? "Start the backend to connect" : "Checking local API"}</span>
            <span>·</span><span>Local first</span><span>·</span><span>Human controlled</span>
          </div>
        </div>

        <div id="examples" className="relative rounded-3xl bg-[#20283A] p-5 shadow-2xl shadow-slate-300/70">
          <div className="mb-4 flex items-center justify-between text-white">
            <Logo compact />
            <span className="rounded-md bg-white/10 px-2 py-1 text-[10px] font-semibold uppercase tracking-widest text-white/60">Example contract</span>
          </div>
          <div className="rounded-2xl bg-[#F6F7FB] p-5">
            <div className="mb-6 flex items-center justify-between"><div><p className="text-xs font-semibold uppercase tracking-wider text-[#6578F1]">Docker deployment</p><h2 className="mt-1 font-bold">Example workflow</h2></div></div>
            <div className="space-y-3">
              {([
                ["Parse document", "Identify citable source blocks", FileText, "bg-indigo-50 text-indigo-600"],
                ["Build Docker image", "Section 4.2 · needs confirmation", Workflow, "bg-orange-50 text-orange-600"],
                ["Verify health check", "Section 5.1 · supported", Sparkles, "bg-emerald-50 text-emerald-600"],
              ] as const).map(([title, detail, Icon, color]) => (
                <div key={String(title)} className="flex items-center gap-3 rounded-xl border border-slate-200 bg-white p-4">
                  <span className={`grid h-9 w-9 place-items-center rounded-lg ${String(color)}`}><Icon className="h-4 w-4" /></span>
                  <div><strong className="block text-sm">{String(title)}</strong><span className="text-xs text-slate-500">{String(detail)}</span></div>
                </div>
              ))}
            </div>
            <Button className="mt-5 w-full" onClick={onOpenExample}>View workflow example</Button>
          </div>
        </div>
      </section>

      <section id="how-it-works" className="border-t border-slate-200 bg-white py-20">
        <div className="mx-auto max-w-7xl px-6">
          <p className="text-xs font-bold uppercase tracking-[0.14em] text-[#6578F1]">The product contract</p>
          <h2 className="mt-3 text-3xl font-bold tracking-tight">Document → Workflow → Tasks → Done</h2>
          <p className="mt-3 max-w-2xl text-slate-600">Upload a Markdown guide, preview the evidence you want to share with your model, and review the workflow before creating a manual checklist.</p>
        </div>
      </section>
    </main>
  );
}
