/* How the site reaches the C-- compiler.
   On the Python server (python3 web/server.py) requests go to /api/*.
   On a static host (Cloudflare) the page carries <meta name="cmm-runtime" content="browser">
   and the compiler runs in this browser: Pyodide in a Web Worker (web/py/worker.js). */
"use strict";

window.cmmApi = (() => {
    const meta = document.querySelector('meta[name="cmm-runtime"]');
    const mode = meta && meta.content === "browser" ? "browser" : "server";
    const TIMEOUT_MS = 45000;

    if (mode === "server") {
        return {
            mode,
            ready: () => true,
            async post(endpoint, body, { signal } = {}) {
                const res = await fetch(endpoint, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(body),
                    signal
                });
                return { data: await res.json(), status: res.status };
            },
            async presets() {
                const res = await fetch("/api/presets", { cache: "no-store" });
                if (!res.ok) throw new Error("Bad response");
                return res.json();
            }
        };
    }

    let worker = null;
    let booted = false;
    let nextId = 1;
    const pending = new Map();

    function start() {
        worker = new Worker(meta.getAttribute("data-worker") || "/py/worker.js", { type: "module" });
        worker.addEventListener("message", e => {
            const msg = e.data || {};
            if (msg.type === "ready") { booted = true; document.dispatchEvent(new CustomEvent("cmm-runtime-ready")); return; }
            const job = pending.get(msg.id);
            if (!job) return;
            pending.delete(msg.id);
            clearTimeout(job.timer);
            if (msg.error) job.reject(new Error(msg.error));
            else job.resolve({ data: msg.data, status: msg.status || 200 });
        });
        worker.addEventListener("error", e => {
            const err = new Error("The in-browser compiler failed to start: " + (e.message || "unknown error"));
            pending.forEach(job => { clearTimeout(job.timer); job.reject(err); });
            pending.clear();
            worker = null;
            booted = false;
        });
    }

    function restart() {
        if (worker) worker.terminate();
        worker = null;
        booted = false;
        start();
    }

    return {
        mode,
        ready: () => booted,
        post(endpoint, body, { signal } = {}) {
            if (!worker) start();
            return new Promise((resolve, reject) => {
                const id = nextId++;
                const job = { resolve, reject, timer: null };
                // A program that runs too long holds the worker; replace it so the page stays usable.
                job.timer = setTimeout(() => {
                    pending.delete(id);
                    pending.forEach(other => { clearTimeout(other.timer); other.reject(new Error("restarted")); });
                    pending.clear();
                    restart();
                    reject("timeout");
                }, TIMEOUT_MS);
                if (signal) {
                    if (signal.aborted) { clearTimeout(job.timer); reject(signal.reason || new DOMException("Aborted", "AbortError")); return; }
                    signal.addEventListener("abort", () => {
                        if (!pending.has(id)) return;
                        pending.delete(id);
                        clearTimeout(job.timer);
                        reject(signal.reason || new DOMException("Aborted", "AbortError"));
                    }, { once: true });
                }
                pending.set(id, job);
                worker.postMessage({ id, endpoint, body });
            });
        },
        async presets() {
            const res = await fetch("/api/presets.json");
            if (!res.ok) throw new Error("Bad response");
            return res.json();
        },
        warm() { if (!worker) start(); }
    };
})();
