// Runs a PythonNative app entirely in the page: CPython (Pyodide) renders,
// and the preview's own WebAssembly renderer core lays out and mounts.
//
// `pn preview` puts Python in a process and the core in the page, joined by a
// WebSocket. Here both halves share one thread, so `InPageSocket` stands in
// for the WebSocket and Python calls the page's request handlers directly.

const RUNTIME = window.PN_PYODIDE_URL || "https://cdn.jsdelivr.net/npm/pyodide@0.29.4/";
const files = new Map([
  ["/static/plugins.json", "[]"],
  ["/assets/pn_assets.json", '{"files":[],"variants":{},"fonts":[]}'],
]);

const realFetch = window.fetch.bind(window);
window.fetch = (input, init) => {
  const url = String(input?.url ?? input);
  const path = url.split("?")[0];
  if (files.has(path)) return Promise.resolve(new Response(files.get(path), { headers: { "content-type": "application/json" } }));
  return realFetch(input, init);
};

let python = null; // the runner module's functions, once Pyodide is up
/** Resolves once the page's core has loaded and it can hear from Python. */
let opened;
const open = new Promise((resolve) => (opened = resolve));

class InPageSocket extends EventTarget {
  static OPEN = 1;
  constructor() {
    super();
    this.readyState = 0;
    ready.then(() => {
      this.readyState = 1;
      this.dispatchEvent(new Event("open"));
      opened();
    });
  }
  send(text) {
    python.receive(text);
  }
  close() {}
}
window.WebSocket = InPageSocket;

// The error screen and `autofocus` inputs focus themselves. While someone types in the
// page's editor, that would take the keyboard away from them.
const realFocus = HTMLElement.prototype.focus;
HTMLElement.prototype.focus = function (options) {
  if (document.hasFocus()) realFocus.call(this, options);
};

const post = (message) => window.parent.postMessage({ source: "pn-playground", ...message }, "*");
const failure = (error) => ({ ok: false, error: String(error?.message ?? error), ...(error?.code ? { code: error.code } : {}) });

/** `PreviewHost.call`, without awaiting: Python is waiting on this thread. */
function callModule(host, module, method, envelopeJson) {
  host.renderer.host?.drain();
  const envelope = envelopeJson ? JSON.parse(envelopeJson) || {} : {};
  const callId = Number(envelope.call_id) || 0;
  const impl = host.modules()[module];
  if (!impl) return { ok: false, error: `no browser module named ${module}`, code: "unknown_module" };
  if (typeof impl[method] !== "function") return { ok: false, error: `${module} has no method '${method}'`, code: "unknown_method" };
  let result;
  try {
    result = impl[method](envelope.args || {});
  } catch (error) {
    return failure(error);
  }
  if (typeof result?.then !== "function") return { ok: true, value: result ?? null };
  if (callId) {
    result.then(
      (value) => host.moduleMessage(module, { call_id: callId, ok: true, value: value ?? null }),
      (error) => host.moduleMessage(module, { call_id: callId, ...failure(error) }),
    );
    return { pending: true };
  }
  return { ok: true, value: null };
}

/** Python -> page. Requests return the core's reply; dev messages return null. */
window.pnRequest = (text) => {
  const message = JSON.parse(text);
  const shell = window.pnPreview;
  if (message[0] === "dev") {
    const payload = message[1] || {};
    if (payload.type === "error" && payload.text) {
      failed = true;
      post({ type: "error", text: payload.text });
    } else if (payload.type === "error" || payload.ok === false) post({ type: "error" });
    else if (payload.type === "reload") post({ type: "reloaded", mode: payload.mode });
    shell.bridge.onDev(payload);
    return null;
  }
  if (message[0] === "call") return JSON.stringify(callModule(shell.host, message[2], message[3], message[4]));
  const result = shell.bridge.handlers[message[0]](message);
  return result === undefined ? null : result;
};

/** Whether the last run raised an error, which the page shows in place of "Running". */
let failed = false;

/** Resolves once the app has put its first views, or the error screen, on the screen. */
const mounted = new Promise((resolve) => {
  const screens = document.getElementById("pn-screens");
  const observer = new MutationObserver(() => {
    if (!screens.querySelector(".pn-root") && !document.getElementById("pn-error-overlay")) return;
    observer.disconnect();
    requestAnimationFrame(resolve);
  });
  observer.observe(document.body, { childList: true, subtree: true });
});

const progress = (text) => post({ type: "progress", text });

const ready = (async () => {
  progress("Downloading Python");
  const { loadPyodide } = await import(`${RUNTIME}pyodide.mjs`);
  const [pyodide, source, runner] = await Promise.all([
    loadPyodide({ indexURL: RUNTIME, env: { PN_PLATFORM: "web", HOME: "/home/pyodide", PN_STORAGE_DIR: "/tmp/storage" } }),
    realFetch("./pythonnative.zip").then((r) => r.arrayBuffer()),
    realFetch("./runner.py").then((r) => r.text()),
  ]);
  progress("Starting PythonNative");
  pyodide.setStdout({ batched: (text) => post({ type: "log", text }) });
  pyodide.setStderr({ batched: (text) => post({ type: "log", text, level: "error" }) });
  pyodide.unpackArchive(source, "zip", { extractDir: "/lib/pn" });
  pyodide.FS.writeFile("/lib/pn/pn_runner.py", runner);
  pyodide.runPython("import sys; sys.path.insert(0, '/lib/pn')");
  python = pyodide.pyimport("pn_runner");
})();
ready.catch((error) => post({ type: "fatal", text: String(error?.message ?? error) }));

window.addEventListener("message", async (event) => {
  const message = event.data;
  if (event.source !== window.parent || message?.target !== "pn-playground") return;
  if (message.type === "run") {
    await open;
    failed = false;
    python.run(message.code, !!message.fresh);
    await mounted;
    post({ type: "running", failed });
  } else if (message.type === "scheme" && window.pnPreview && window.pnPreview.scheme !== message.scheme) {
    window.pnPreview.toggleScheme();
  } else if (message.type === "device" && window.pnPreview) {
    const select = document.getElementById("pn-device");
    select.value = message.device;
    select.dispatchEvent(new Event("change"));
  } else if (message.type === "rotate") {
    window.pnPreview?.rotate();
  } else if (message.type === "back") {
    window.pnPreview?.host.backPressed();
  }
});

// -- the frame ----------------------------------------------------------------

// `?width=&height=` shows just the app's window at that size (the examples
// inside pages); `?device=` draws the preview's phone around it.
const params = new URLSearchParams(location.search);
const bare = params.has("width");
const prefs = { device: params.get("device") || "iphone-15", scheme: params.get("scheme") || "light" };
try {
  localStorage.setItem("pn-preview", JSON.stringify(prefs));
} catch {
  /* storage is blocked; the shell falls back to its defaults */
}

// Examples have no `app/assets/` folder, so there's no font stylesheet to load.
const { assets } = await import("./static/assets.js");
assets.installFonts = () => {};

if (bare) {
  document.body.classList.add("pn-bare");
  const { Screen } = await import("./static/host.js");
  // An app without a navigator gets an empty navigation bar on a device.
  // At this size it would only push the example down.
  const applyOptions = Screen.prototype.applyOptions;
  Screen.prototype.applyOptions = function (options) {
    if (!this.options.title && !options?.title) this.options.header_shown = false;
    applyOptions.call(this, options);
  };
}
await import("./static/shell.js");
const shell = window.pnPreview;
if (bare) {
  const metrics = () => ({
    width: Number(params.get("width")),
    height: Number(params.get("height")),
    top: 0, bottomInset: 0, leftInset: 0, rightInset: 0,
  });
  shell.device = { ...shell.device, id: "window", name: "Window", chrome: "none", bezel: [0, 0, 0, 0], radius: [0, 0], width: metrics().width, height: metrics().height, top: 0, bottom: 0 };
  // Pointer positions are divided by this; the window is never scaled down.
  shell.scale = 1;
  shell.fitFrame = () => {};
  shell.frameMetrics = metrics;
  shell.applyDevice();
  shell.frame.classList.add("pn-frame-flat");
  shell.frame.style.transform = "";
}
post({ type: "ready" });
