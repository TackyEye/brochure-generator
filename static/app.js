const form = document.getElementById("form");
const statusEl = document.getElementById("status");
const healthEl = document.getElementById("health");
const brochureEl = document.getElementById("brochure");
const pagesEl = document.getElementById("pages");
const sourceEl = document.getElementById("source");
const generateBtn = document.getElementById("generate");
const copyBtn = document.getElementById("copy");
const downloadBtn = document.getElementById("download");
const printBtn = document.getElementById("print");
const sampleBtn = document.getElementById("sample");

let markdown = "";

const SAMPLE = `# Hugging Face

Hugging Face is the open platform for machine learning: models, datasets, and apps that teams can share, evaluate, and put into production.

## What we do
We host models and datasets, provide libraries such as Transformers, and help companies build private hubs for their own AI work.

## Who we serve
Researchers, startups, and enterprises that want to collaborate on models without locking themselves into a single closed stack.

## Why it matters
Open artifacts plus a usable hub make it faster to try ideas, compare results, and ship something real.

## Culture and careers
The public site emphasizes an open, community-first culture and ongoing hiring across research, engineering, and go-to-market roles.
`;

function setBusy(busy) {
  generateBtn.disabled = busy;
  generateBtn.textContent = busy ? "Working…" : "Generate brochure";
}

function setMarkdown(text) {
  markdown = text;
  const html = window.marked.parse(text || "");
  brochureEl.innerHTML = window.DOMPurify.sanitize(html);
  const ready = Boolean(text.trim());
  copyBtn.disabled = !ready;
  downloadBtn.disabled = !ready;
  printBtn.disabled = !ready;
}

function setStage(stage) {
  document.querySelectorAll(".pipeline li").forEach((item) => {
    const current = item.dataset.stage;
    item.classList.toggle("active", current === stage);
    const order = ["fetch_home", "select_links", "fetch_pages", "write"];
    item.classList.toggle("done", order.indexOf(current) < order.indexOf(stage));
  });
}

function finishStages() {
  document.querySelectorAll(".pipeline li").forEach((item) => {
    item.classList.remove("active");
    item.classList.add("done");
  });
}

function showPages(links) {
  pagesEl.hidden = !links.length;
  pagesEl.replaceChildren(
    ...links.map((link) => {
      const item = document.createElement("li");
      item.textContent = `${link.type}: ${link.url}`;
      return item;
    }),
  );
}

function parseSseChunk(chunk) {
  const events = [];
  for (const block of chunk.split("\n\n")) {
    if (!block.trim()) continue;
    let event = "message";
    const dataLines = [];
    for (const line of block.split("\n")) {
      if (line.startsWith("event:")) event = line.slice(6).trim();
      if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
    }
    if (!dataLines.length) continue;
    events.push({ event, data: JSON.parse(dataLines.join("\n")) });
  }
  return events;
}

async function loadHealth() {
  try {
    const response = await fetch("/api/health");
    const data = await response.json();
    healthEl.textContent = data.has_api_key
      ? `Live mode · ${data.brochure_model}`
      : "No API key on the server — you can still load the sample.";
  } catch {
    healthEl.textContent = "Could not reach the API health check.";
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  setBusy(true);
  setMarkdown("");
  showPages([]);
  sourceEl.textContent = "Generating…";
  statusEl.textContent = "Starting…";
  statusEl.classList.remove("error");
  document.querySelectorAll(".pipeline li").forEach((item) => item.classList.remove("active", "done"));

  const payload = {
    company_name: document.getElementById("company").value.trim(),
    url: document.getElementById("url").value.trim(),
    tone: document.querySelector('input[name="tone"]:checked').value,
  };

  try {
    const response = await fetch("/api/brochure", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      throw new Error(body.detail || `Request failed (${response.status})`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let assembled = "";

    const handleEvent = ({ event: name, data }) => {
      if (name === "status") {
        setStage(data.stage);
        statusEl.textContent = data.message;
      } else if (name === "home") {
        sourceEl.textContent = data.title || data.url;
      } else if (name === "links") {
        showPages(data.links || []);
      } else if (name === "token") {
        assembled += data.text;
        setMarkdown(assembled);
      } else if (name === "done") {
        finishStages();
        sourceEl.textContent = `${payload.company_name} · ${data.source}`;
        statusEl.textContent = "Brochure ready.";
      } else if (name === "error") {
        throw new Error(data.message);
      }
    };

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const parts = buffer.split("\n\n");
      buffer = parts.pop() ?? "";
      for (const block of parts) {
        const parsed = parseSseChunk(block + "\n\n")[0];
        if (parsed) handleEvent(parsed);
      }
    }
  } catch (error) {
    statusEl.textContent = error.message;
    statusEl.classList.add("error");
    sourceEl.textContent = "Generation stopped";
  } finally {
    setBusy(false);
  }
});

sampleBtn.addEventListener("click", () => {
  setMarkdown(SAMPLE);
  sourceEl.textContent = "Sample · Hugging Face";
  statusEl.textContent = "Loaded a static sample so you can inspect the layout without an API call.";
  statusEl.classList.remove("error");
  finishStages();
  showPages([
    { type: "about page", url: "https://huggingface.co/huggingface" },
    { type: "careers page", url: "https://apply.workable.com/huggingface/" },
  ]);
});

copyBtn.addEventListener("click", async () => {
  await navigator.clipboard.writeText(markdown);
  statusEl.textContent = "Markdown copied.";
});

downloadBtn.addEventListener("click", () => {
  const blob = new Blob([markdown], { type: "text/markdown" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "brochure.md";
  link.click();
  URL.revokeObjectURL(link.href);
});

printBtn.addEventListener("click", () => window.print());

loadHealth();
