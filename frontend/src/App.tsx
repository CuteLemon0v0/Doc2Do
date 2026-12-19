import { useState } from "react";
import { HomePage } from "@/pages/Home/HomePage";
import { DocumentWorkspace } from "@/pages/Workspace/DocumentWorkspace";
import { WorkspacePage } from "@/pages/Workspace/WorkspacePage";

export function App() {
  const [screen, setScreen] = useState<"home" | "workspace" | "example">("home");

  if (screen === "workspace") return <DocumentWorkspace onBack={() => setScreen("home")} />;
  if (screen === "example") return <WorkspacePage onBack={() => setScreen("home")} />;
  return (
    <HomePage
      onOpenWorkspace={() => setScreen("workspace")}
      onOpenExample={() => setScreen("example")}
    />
  );
}
