/* The C-- compiler, running in the browser.
   Loads Pyodide (hosted on this site under /pyodide/), unpacks the compiler
   bundle and answers the same requests as the Python server's /api/* routes. */
import { loadPyodide } from "/pyodide/pyodide.mjs";

const booting = (async () => {
    const pyodide = await loadPyodide({ indexURL: "/pyodide/", stdout: () => {}, stderr: () => {} });
    const res = await fetch(new URL("./cmm-bundle.zip", import.meta.url));
    if (!res.ok) throw new Error(`compiler bundle: HTTP ${res.status}`);
    pyodide.unpackArchive(await res.arrayBuffer(), "zip", { extractDir: "/home/pyodide/cmm-app" });
    pyodide.runPython("import sys; sys.path.insert(0, '/home/pyodide/cmm-app')");
    const handle = pyodide.pyimport("browser_api").handle;
    self.postMessage({ type: "ready" });
    return handle;
})();

self.addEventListener("message", async e => {
    const { id, endpoint, body } = e.data || {};
    try {
        const handle = await booting;
        const [status, json] = handle(endpoint, JSON.stringify(body || {})).toJs();
        self.postMessage({ id, status, data: JSON.parse(json) });
    } catch (err) {
        self.postMessage({ id, error: String(err && err.message || err) });
    }
});
