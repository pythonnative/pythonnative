// Live examples and the playground.
//
// Pages ship each example as plain code beside a screenshot. This script adds
// an editor over the code and swaps the screenshot for a frame that runs it:
// `/playground/runtime/` is PythonNative's browser preview with Python
// compiled to WebAssembly, so nothing here talks to a server.

const RUNTIME = new URL("../../playground/runtime/", import.meta.url);
const PLAYGROUND = new URL("../../playground/", import.meta.url);
const ICONS = {
  run: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4.5v15a1 1 0 0 0 1.5.86l12-7.5a1 1 0 0 0 0-1.72l-12-7.5A1 1 0 0 0 7 4.5z"/></svg>',
  reset: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5V1L7 6l5 5V7a5 5 0 1 1-5 5H5a7 7 0 1 0 7-7z"/></svg>',
  open: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 3v2h3.6l-9.8 9.8 1.4 1.4L19 6.4V10h2V3h-7zM5 5h5V3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-5h-2v5H5V5z"/></svg>',
};

const scheme = () => (document.body.dataset.mdColorScheme === "slate" ? "dark" : "light");

function element(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key in node && key !== "list") node[key] = value;
    else node.setAttribute(key, value);
  }
  node.append(...children);
  return node;
}

function button(label, icon, onClick, className = "") {
  const node = element("button", { type: "button", className: `pn-button ${className}`.trim(), innerHTML: `${ICONS[icon] || ""}<span>${label}</span>` });
  node.addEventListener("click", onClick);
  return node;
}

// -- sharing ------------------------------------------------------------------

async function pipe(bytes, stream) {
  return new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(stream)).arrayBuffer());
}

async function encode(code) {
  const bytes = await pipe(new TextEncoder().encode(code), new CompressionStream("deflate-raw"));
  return btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

async function decode(text) {
  const bytes = Uint8Array.from(atob(text.replace(/-/g, "+").replace(/_/g, "/")), (char) => char.charCodeAt(0));
  return new TextDecoder().decode(await pipe(bytes, new DecompressionStream("deflate-raw")));
}

// -- editor -------------------------------------------------------------------

const KEYWORDS = "and as assert async await break class continue def del elif else except finally for from global if import in is lambda match nonlocal not or pass raise return try while with yield";
const CONSTANTS = "False None True";
const BUILTINS = "abs all any bool dict enumerate filter float format getattr int isinstance len list map max min next object open print range repr reversed round set sorted str sum super tuple type zip";
const TOKEN = new RegExp(
  [
    String.raw`(?<comment>#[^\n]*)`,
    String.raw`(?<string>[rRbBfFuU]{0,2}(?:"""[\s\S]*?(?:"""|$)|'''[\s\S]*?(?:'''|$)|"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?))`,
    String.raw`(?<decorator>@[\w.]+)`,
    String.raw`(?<number>\b(?:0[xX][\da-fA-F_]+|\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?))`,
    String.raw`(?<word>[A-Za-z_]\w*)`,
    String.raw`(?<operator>[-+*/%=<>!&|^~]+)`,
    String.raw`(?<other>[\s\S])`,
  ].join("|"),
  "g",
);
const CLASSES = { comment: "c1", string: "s2", decorator: "nd", number: "mi", operator: "o" };
const WORDS = new Map([
  ...KEYWORDS.split(" ").map((word) => [word, "k"]),
  ...CONSTANTS.split(" ").map((word) => [word, "kc"]),
  ...BUILTINS.split(" ").map((word) => [word, "nb"]),
]);

const escape = (text) => text.replace(/&/g, "&amp;").replace(/</g, "&lt;");

/** Highlight Python with the class names Pygments uses, so both share one palette. */
function highlight(code) {
  let previous = "";
  let out = "";
  for (const { groups } of code.matchAll(TOKEN)) {
    const [kind, text] = Object.entries(groups).find(([, value]) => value !== undefined);
    let name = CLASSES[kind];
    if (kind === "word") {
      name = previous === "def" ? "nf" : previous === "class" ? "nc" : WORDS.get(text);
      previous = text;
    } else if (text.trim()) {
      previous = "";
    }
    out += name ? `<span class="${name}">${escape(text)}</span>` : escape(text);
  }
  return out;
}

/** A textarea laid exactly over highlighted code. Tab indents; Escape then Tab leaves it. */
class Editor {
  constructor(pre, code, label, onChange) {
    this.code = code;
    this.initial = code.textContent.replace(/\n$/, "");
    this.leaving = false;
    pre.classList.add("pn-editor");
    this.input = element("textarea", {
      className: "pn-editor__input", spellcheck: false, autocapitalize: "off", autocomplete: "off", value: this.initial, "aria-label": label, wrap: "off",
    });
    pre.append(this.input);
    this.input.addEventListener("input", () => {
      this.paint();
      onChange();
    });
    this.input.addEventListener("blur", () => (this.leaving = false));
    this.input.addEventListener("keydown", (event) => this.key(event));
    this.paint();
  }

  get value() {
    return this.input.value;
  }

  set value(text) {
    this.input.value = text;
    this.paint();
  }

  paint() {
    this.code.innerHTML = `${highlight(this.input.value)}\n`;
    this.input.style.width = "0";
    this.input.style.width = `${this.code.scrollWidth}px`;
  }

  insert(text, start = this.input.selectionStart, end = this.input.selectionEnd) {
    this.input.setSelectionRange(start, end);
    // execCommand keeps the browser's undo history, which setRangeText discards.
    if (!document.execCommand("insertText", false, text)) {
      this.input.setRangeText(text, start, end, "end");
      this.input.dispatchEvent(new Event("input"));
    }
  }

  key(event) {
    const { value, selectionStart: start, selectionEnd: end } = this.input;
    const lineStart = value.lastIndexOf("\n", start - 1) + 1;
    if (event.key === "Escape") {
      this.leaving = true;
      return;
    }
    if (event.key === "Tab" && !this.leaving) {
      event.preventDefault();
      if (event.shiftKey || value.slice(start, end).includes("\n")) {
        const stop = end > start && value[end - 1] === "\n" ? end - 1 : end;
        const block = value.slice(lineStart, stop);
        const next = event.shiftKey ? block.replace(/^ {1,4}/gm, "") : block.replace(/^(?=.)/gm, "    ");
        if (next === block) return;
        this.insert(next, lineStart, stop);
        this.input.setSelectionRange(end > start ? lineStart : Math.max(lineStart, start + next.length - block.length), lineStart + next.length);
        if (end === start) this.input.selectionEnd = this.input.selectionStart;
      } else {
        this.insert(" ".repeat(4 - ((start - lineStart) % 4)));
      }
    } else if (event.key === "Enter" && !event.metaKey && !event.ctrlKey) {
      event.preventDefault();
      const line = value.slice(lineStart, start);
      const indent = /^ */.exec(line)[0] + (/[:([{]\s*$/.test(line) ? "    " : "");
      this.insert(`\n${indent}`);
    }
    if (event.key !== "Tab") this.leaving = false;
  }
}

// -- running --------------------------------------------------------------------

/** One running app at a time: each holds a whole Python interpreter. */
let active = null;

class Runner {
  /** @param {{screen: HTMLElement, query: string, onStatus: Function, onLog: Function, onStop?: Function}} options */
  constructor(options) {
    Object.assign(this, options);
    this.frame = null;
    this.queued = null;
    this.receive = this.receive.bind(this);
  }

  get running() {
    return this.frame !== null;
  }

  start(code) {
    if (active && active !== this) active.stop();
    active = this;
    this.queued = code;
    this.frame = element("iframe", { className: "pn-frame-host", title: "The running example", src: `${RUNTIME.href}?${this.query()}&scheme=${scheme()}`, allow: "clipboard-write" });
    addEventListener("message", this.receive);
    this.screen.append(this.frame);
    this.onStatus("Loading the runtime…", "busy");
  }

  run(code, fresh = false) {
    if (!this.running) this.start(code);
    else if (this.queued !== null) this.queued = code;
    else this.send({ type: "run", code, fresh });
  }

  stop() {
    removeEventListener("message", this.receive);
    this.frame?.remove();
    this.frame = null;
    this.queued = null;
    this.screen.classList.remove("pn-is-live");
    if (active === this) active = null;
    this.onStop?.();
  }

  send(message) {
    this.frame?.contentWindow.postMessage({ target: "pn-playground", ...message }, location.origin);
  }

  receive(event) {
    if (event.source !== this.frame?.contentWindow || event.data?.source !== "pn-playground") return;
    const { type, text, level, failed } = event.data;
    if (type === "progress") this.onStatus(text, "busy");
    else if (type === "ready") this.send({ type: "run", code: this.queued });
    else if (type === "running") {
      this.queued = null;
      this.screen.classList.add("pn-is-live");
      if (!failed) this.onStatus("Running. Edit the code to update it.", "live");
    } else if (type === "log") {
      // PythonNative's own trace lines aren't the example's output.
      if (!/^\[(PN|pn)\](?! WARN)|^\[pn preview\]/.test(text)) this.onLog(text, level);
    } else if (type === "error") {
      this.onStatus("The code raised an error. Edit it to try again.", "error");
      if (text) this.onLog(text, "error");
    } else if (type === "reloaded") this.onStatus("Updated. Component state was kept where it could be.", "live");
    else if (type === "fatal") {
      this.onLog(text, "error");
      this.onStatus("The runtime couldn't load. Check your connection and try again.", "error");
    }
  }
}

function makeConsole() {
  const lines = element("div", { className: "pn-output__lines", role: "log" });
  const node = element("div", { className: "pn-output", hidden: true }, lines);
  return {
    node,
    write(text, level) {
      node.hidden = false;
      lines.append(element("div", { className: level === "error" ? "pn-output__error" : "", textContent: text }));
      while (lines.childElementCount > 200) lines.firstChild.remove();
      lines.scrollTop = lines.scrollHeight;
    },
    clear() {
      lines.textContent = "";
      node.hidden = true;
    },
  };
}

const debounce = (fn, wait) => {
  let timer;
  return () => {
    clearTimeout(timer);
    timer = setTimeout(fn, wait);
  };
};

function mountExample(root) {
  const code = root.querySelector("pre > code");
  const device = root.querySelector(".pn-live__device");
  if (!code || !device) return;
  const height = Number(root.dataset.height) || 320;
  const screen = element("div", { className: "pn-screen" });
  screen.style.setProperty("--pn-screen-height", `${height}px`);
  screen.append(...device.childNodes);
  const status = element("p", { className: "pn-live__status", role: "status" });
  const output = makeConsole();

  const runner = new Runner({
    screen,
    query: () => `width=320&height=${height}`,
    onStatus: (text, kind) => {
      status.textContent = text;
      root.dataset.state = kind;
    },
    onLog: output.write,
    onStop: () => {
      status.textContent = "";
      delete root.dataset.state;
      output.clear();
    },
  });

  const update = debounce(() => {
    output.clear();
    runner.run(editor.value);
  }, 500);
  const editor = new Editor(code.parentElement, code, "Example code", () => {
    root.classList.add("pn-is-edited");
    update();
  });
  const start = button("Run it live", "run", () => runner.run(editor.value), "pn-button--run");
  const reset = button("Reset", "reset", () => {
    editor.value = editor.initial;
    root.classList.remove("pn-is-edited");
    output.clear();
    if (runner.running) runner.run(editor.value, true);
  }, "pn-button--reset");
  const open = button("Playground", "open", async () => {
    location.assign(`${PLAYGROUND.href}#code=${await encode(editor.value)}`);
  });
  device.append(screen, element("div", { className: "pn-live__bar" }, start, reset, open), status, output.node);
  root.runner = runner;
}

// -- the home page's phone --------------------------------------------------------

function mountShowcase(root) {
  const source = root.querySelector("script");
  const status = element("p", { className: "pn-showcase__status", role: "status" });
  const runner = new Runner({
    screen: root,
    query: () => "device=iphone-15",
    onStatus: (text, kind) => {
      status.textContent = kind === "live" ? "" : text;
      root.dataset.state = kind;
    },
    onLog: (text, level) => level === "error" && console.error(text),
    onStop: () => {
      status.textContent = "";
      delete root.dataset.state;
    },
  });
  root.append(button("Run it live", "run", () => runner.run(source.textContent.trim()), "pn-button--run"), status);
  root.runner = runner;
}

// -- the playground page ------------------------------------------------------------

const DEVICES = [["iphone-15", "iPhone 15"], ["iphone-se", "iPhone SE"], ["pixel-8", "Pixel 8"], ["ipad-mini", "iPad mini"], ["pixel-fold", "Pixel Fold"]];

async function mountPlayground(root) {
  const examples = [...root.querySelectorAll("[data-example]")].map((node) => ({
    name: node.dataset.example, title: node.dataset.title, code: node.querySelector("code").textContent.replace(/\n$/, ""),
  }));
  root.textContent = "";
  const params = new URLSearchParams(location.hash.slice(1));
  let shared = null;
  if (params.has("code")) shared = await decode(params.get("code")).catch(() => null);
  const first = examples.find((example) => example.name === params.get("example")) || examples[0];

  const code = element("code", { textContent: shared ?? first.code });
  const pre = element("pre", {}, code);
  const screen = element("div", { className: "pn-screen pn-playground__screen" });
  const status = element("p", { className: "pn-live__status", role: "status" });
  const output = makeConsole();
  const picker = element("select", { "aria-label": "Example" });
  if (shared !== null) picker.append(new Option("Shared code", "", true, true));
  for (const example of examples) picker.append(new Option(example.title, example.name, false, shared === null && example === first));
  const devices = element("select", { "aria-label": "Device" });
  for (const [value, title] of DEVICES) devices.append(new Option(title, value));

  const runner = new Runner({
    screen,
    query: () => `device=${devices.value}`,
    onStatus: (text, kind) => {
      status.textContent = text;
      root.dataset.state = kind;
    },
    onLog: output.write,
    onStop: () => delete root.dataset.state,
  });
  const editor = new Editor(pre, code, "Playground code", debounce(() => {
    output.clear();
    runner.run(editor.value);
  }, 600));
  picker.addEventListener("change", () => {
    const example = examples.find((entry) => entry.name === picker.value);
    if (!example) return;
    editor.value = example.code;
    history.replaceState(null, "", `#example=${example.name}`);
    output.clear();
    runner.run(example.code, true);
  });
  devices.addEventListener("change", () => runner.send({ type: "device", device: devices.value }));

  const share = button("Copy link", "open", async () => {
    history.replaceState(null, "", `#code=${await encode(editor.value)}`);
    await navigator.clipboard?.writeText(location.href).catch(() => {});
    share.lastChild.textContent = "Copied";
    setTimeout(() => (share.lastChild.textContent = "Copy link"), 1500);
  });
  const restart = button("Restart", "reset", () => {
    output.clear();
    runner.run(editor.value, true);
  });
  const back = button("Back", "", () => runner.send({ type: "back" }));
  const rotate = button("Rotate", "", () => runner.send({ type: "rotate" }));

  root.append(
    element("div", { className: "pn-playground__code" },
      element("div", { className: "pn-playground__bar" }, picker, restart, share),
      element("div", { className: "highlight pn-playground__editor" }, pre),
      output.node),
    element("div", { className: "pn-playground__device" },
      element("div", { className: "pn-playground__bar" }, devices, rotate, back),
      screen, status),
  );
  editor.paint();
  root.runner = runner;
  runner.run(editor.value);
}

// The theme leaves these without a name for screen readers.
document.querySelector(".md-search")?.setAttribute("aria-label", "Search");
document.querySelector(".md-progress")?.setAttribute("aria-label", "Loading the page");

// A wide table scrolls in its own box, so the keyboard has to be able to reach the box.
const reachable = new ResizeObserver((entries) => {
  for (const { target } of entries) {
    if (target.scrollWidth > target.clientWidth) target.tabIndex = 0;
    else target.removeAttribute("tabindex");
  }
});

function describe() {
  reachable.disconnect();
  for (const box of document.querySelectorAll(".md-typeset__scrollwrap")) reachable.observe(box);
}

// Paper is white, so a page in dark mode prints in light mode.
let printed = null;
addEventListener("beforeprint", () => {
  printed ??= document.body.dataset.mdColorScheme;
  document.body.dataset.mdColorScheme = "default";
});
addEventListener("afterprint", () => {
  if (printed) document.body.dataset.mdColorScheme = printed;
  printed = null;
});

// -- page lifecycle -------------------------------------------------------------------

function mount() {
  setTimeout(describe, 300);
  if (active && !active.screen.isConnected) active.stop();
  for (const [selector, setup] of [[".pn-live", mountExample], [".pn-showcase", mountShowcase], [".pn-playground", mountPlayground]]) {
    for (const node of document.querySelectorAll(selector)) {
      if (node.dataset.mounted) continue;
      node.dataset.mounted = "true";
      setup(node);
    }
  }
}

new MutationObserver(() => active?.send({ type: "scheme", scheme: scheme() })).observe(document.body, { attributeFilter: ["data-md-color-scheme"] });

// `navigation.instant` swaps pages without reloading; `document$` emits for each one.
if (window.document$) window.document$.subscribe(mount);
else mount();
