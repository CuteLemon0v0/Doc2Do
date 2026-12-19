import { cleanup, fireEvent, render, screen } from "@testing-library/react";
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
