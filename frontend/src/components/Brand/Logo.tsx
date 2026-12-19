import { Check } from "lucide-react";

export function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <span className="inline-flex items-center gap-2 font-bold tracking-tight text-slate-950">
      <span className="relative grid h-8 w-8 place-items-center rounded-[10px] bg-[#20283A] text-white">
        <span className="text-sm font-black">D</span>
        <Check className="absolute -bottom-0.5 -right-0.5 h-4 w-4 rounded-full bg-[#65D6B0] p-0.5 text-[#20283A]" />
      </span>
      {!compact && <span>Doc2Do</span>}
    </span>
  );
}
