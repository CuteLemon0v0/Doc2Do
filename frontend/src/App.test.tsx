import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { App } from "./App";

beforeEach(() => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({ ok: true, json: () => Promise.resolve({ status: "ok" }) }),
  );
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("shows the Doc2Do home page", async () => {
  render(<App />);

  expect(screen.getByRole("heading", { name: "From Docs to Done." })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Upload Markdown" })).toBeEnabled();
  expect(await screen.findByText("Local API online")).toBeInTheDocument();
});

test("opens the labelled workspace preview and returns home", async () => {
  vi.stubGlobal(
    "ResizeObserver",
    class {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  );
  render(<App />);
  await screen.findByText("Local API online");
  fireEvent.click(screen.getByRole("button", { name: "View workflow example" }));
  expect(screen.getByRole("heading", { name: "Workflow schema preview" })).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Home" }));
  expect(await screen.findByText("Local API online")).toBeInTheDocument();
});

test("shows parsed evidence from a successful Markdown upload", async () => {
  vi.stubGlobal("fetch", vi.fn().mockImplementation((path: string, options?: RequestInit) => {
    const workspace = { id: "ws", name: "Docker deployment" };
    const document = {
      document_id: "doc", filename: "guide.md", title: "Deployment guide", warnings: [],
      blocks: [{
        id: "md-l4-l4-list_item", kind: "list_item", text: "1. Pull the image.",
        location: { start_line: 4, end_line: 4, section: "Deployment guide" },
      }],
    };
    const body = path.endsWith("/health") ? { status: "ok" }
      : path.endsWith("/workspaces") ? [workspace]
      : options?.method === "POST" ? document : [];
    return Promise.resolve({ ok: true, json: () => Promise.resolve(body) });
  }));
  render(<App />);
  await screen.findByText("Local API online");
  fireEvent.click(screen.getByRole("button", { name: "Open workspace" }));
  expect(await screen.findByRole("heading", { name: "Docker deployment" })).toBeInTheDocument();
  const input = screen.getByLabelText("Upload Markdown");
  fireEvent.change(input, { target: { files: [new File(["# Deployment guide"], "guide.md")] } });
  expect(await screen.findByText("1. Pull the image.")).toBeInTheDocument();
  expect(screen.getByText("Lines 4–4")).toBeInTheDocument();
});

test("reviews the model request before sending and checks off a confirmed task", async () => {
  vi.stubGlobal("ResizeObserver", class {
    observe() {}
    unobserve() {}
    disconnect() {}
  });
  const workspace = { id: "ws", name: "Panel workspace" };
  const document = {
    document_id: "doc", filename: "panel.md", title: "Panel guide", warnings: [],
    blocks: [{
      id: "block", kind: "paragraph", text: "Inspect the panel.",
      location: { start_line: 3, end_line: 3, section: "Panel guide" },
    }],
  };
  const step = {
    id: "step-inspect", type: "check", title: "Inspect the panel", description: "",
    expected_result: null, instructions: [], evidence: [], needs_confirmation: true,
    position: { x: 0, y: 125 },
  };
  const nodes = [
    { ...step, id: "start", type: "start", title: "Start", needs_confirmation: false },
    step,
    { ...step, id: "condition", type: "condition", title: "Is the panel powered?", needs_confirmation: false },
    { ...step, id: "end", type: "end", title: "End", needs_confirmation: false },
  ];
  const edges = [
    { id: "branch", source: "condition", target: step.id, label: "Power is on", condition: "Power is on" },
  ];
  const workflow = {
    id: "saved", version: 1, name: "Panel inspection", confirmed_at: null, revision: 1,
    workflow: { name: "Panel inspection", nodes, edges, document_refs: [{ document_id: "doc" }] },
    tasks: [],
  };
  const task = { id: "task", node_id: step.id, status: "pending" };
  const confirmed = { ...workflow, confirmed_at: "2026-12-28T00:00:00Z", tasks: [task] };
  let wasConfirmed = false;
  let wasChecked = false;
  const fetchMock = vi.fn(async (path: string, options?: RequestInit) => {
    let body: unknown = [];
    if (path.endsWith("/health")) body = { status: "ok" };
    if (path.endsWith("/workspaces")) body = [workspace];
    if (path.endsWith("/documents")) body = [document];
    if (path.endsWith("/documents/doc")) body = document;
    if (path.endsWith("/model")) body = { configured: true, model: "test-model", endpoint: "https://model.test/v1/chat/completions" };
    if (path.endsWith("/workflows/preview")) {
      expect(JSON.parse(options?.body as string)).toEqual({ document_id: "doc", block_ids: ["block"] });
      body = {
        preview_id: "consent", expires_at: "2026-12-28T00:15:00Z",
        endpoint: "https://model.test/v1/chat/completions", model: "test-model",
        body: { messages: [{ role: "user", content: "Inspect the panel." }] },
      };
    }
    if (path.endsWith("/workflows/generate")) {
      expect(JSON.parse(options?.body as string)).toEqual({ preview_id: "consent" });
      const encoder = new TextEncoder();
      return new Response(new ReadableStream({
        start(controller) {
          controller.enqueue(encoder.encode('event: progress\ndata: {"stage":"extract"}\n'));
          controller.enqueue(encoder.encode('\nevent: result\ndata: {"workflow_id":"saved"}\n\n'));
          controller.close();
        },
      }));
    }
    if (path.endsWith("/workflows")) body = wasConfirmed ? [confirmed] : [];
    if (path.endsWith("/workflows/saved")) {
      body = wasConfirmed
        ? { ...confirmed, tasks: [{ ...task, status: wasChecked ? "completed" : "pending" }] }
        : workflow;
    }
    if (path.endsWith("/confirm")) {
      expect(JSON.parse(options?.body as string).acknowledged_node_ids).toEqual([step.id]);
      wasConfirmed = true;
      body = confirmed;
    }
    if (path.endsWith("/tasks/task")) {
      expect(JSON.parse(options?.body as string)).toEqual({ completed: true });
      wasChecked = true;
      body = { ...task, status: "completed" };
    }
    return { ok: true, json: async () => body };
  });
  vi.stubGlobal("fetch", fetchMock);

  const { unmount } = render(<App />);
  fireEvent.click(screen.getByRole("button", { name: "Open workspace" }));
  fireEvent.click(await screen.findByRole("button", { name: "panel.md" }));
  const previewButton = await screen.findByRole("button", { name: "Preview request" });
  await waitFor(() => expect(previewButton).toBeEnabled());
  fireEvent.click(previewButton);
  expect(await screen.findByRole("heading", { name: "Review before sending" })).toBeInTheDocument();
  expect(screen.getByText("https://model.test/v1/chat/completions")).toBeVisible();
  expect(fetchMock.mock.calls.some(([path]) => path.endsWith("/generate"))).toBe(false);
  fireEvent.click(screen.getByRole("button", { name: "Send & generate" }));
  expect(await screen.findByRole("heading", { name: "Panel inspection" })).toBeInTheDocument();
  const confirmButton = screen.getByRole("button", { name: "Confirm & create checklist" });
  expect(confirmButton).toBeDisabled();
  fireEvent.click(screen.getByRole("checkbox", { name: "I reviewed Inspect the panel" }));
  fireEvent.click(confirmButton);
  const checkbox = await screen.findByRole("checkbox", { name: "Inspect the panel" });
  fireEvent.click(checkbox);
  expect(await screen.findByText("1 marked complete")).toBeInTheDocument();
  expect(screen.getByText("Power is on → Inspect the panel")).toBeInTheDocument();
  expect(screen.getAllByText("· When Power is on")).toHaveLength(2);
  expect(checkbox).toBeChecked();
  unmount();
  render(<App />);
  fireEvent.click(screen.getByRole("button", { name: "Open workspace" }));
  fireEvent.click(await screen.findByRole("button", { name: /Panel inspection/ }));
  expect(await screen.findByRole("checkbox", { name: "Inspect the panel" })).toBeChecked();
});
