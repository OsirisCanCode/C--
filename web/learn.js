/* C-- course: progress, runnable examples, the workbench editor and the grader.
   Loaded after app.js on /learn pages only, and reuses its helpers
   ($, highlight, escapeHtml, renderDiagnosticText, storageGet/Set, copyText,
   showToast, positionNavIndicator). Progress lives in localStorage only. */
"use strict";

const LEARN_KEY = "cmm-learn";

const progress = (() => {
    let data;
    try { data = JSON.parse(storageGet(LEARN_KEY) || "{}"); } catch { data = {}; }
    if (!data || typeof data !== "object") data = {};
    data.solved = data.solved || {};
    data.code = data.code || {};
    data.attempts = data.attempts || {};
    const save = () => storageSet(LEARN_KEY, JSON.stringify(data));
    return {
        isSolved: key => Boolean(data.solved[key]),
        solve(key) { data.solved[key] = Date.now(); save(); },
        attempts: key => data.attempts[key] || 0,
        attempt(key) { data.attempts[key] = (data.attempts[key] || 0) + 1; save(); },
        code: key => data.code[key],
        setCode(key, value) { data.code[key] = value; save(); },
        clearCode(key) { delete data.code[key]; save(); },
        last: () => data.last || null,
        setLast(value) { data.last = value; save(); },
        reset() { storageSet(LEARN_KEY, "{}"); data = { solved: {}, code: {}, attempts: {} }; },
        count(keys) { return keys.filter(k => data.solved[k]).length; }
    };
})();

const prefersReducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

async function learnPost(endpoint, body) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort("timeout"), 60000);
    try {
        const { data } = await window.cmmApi.post(endpoint, body, { signal: controller.signal });
        return data;
    } finally {
        clearTimeout(timer);
    }
}

// The in-browser compiler takes a few seconds to start the first time
const STARTING = "Starting the compiler in your browser (first run only)…";
const starting = () => window.cmmApi.mode === "browser" && !window.cmmApi.ready();

const UNREACHABLE = window.cmmApi && window.cmmApi.mode === "browser"
    ? "The in-browser compiler could not start or took too long. Reload the page to try again."
    : "Could not reach the C-- server. Start it with: python3 web/server.py";

function keysOf(el) {
    return (el.getAttribute("data-keys") || "").split(/\s+/).filter(Boolean);
}

function setFill(el, ratio) {
    // CSSOM writes are allowed under the page's style-src 'self' policy
    el.style.transform = `scaleX(${Math.max(0, Math.min(1, ratio))})`;
}

document.addEventListener("DOMContentLoaded", () => {
    const view = document.getElementById("view-learn");
    if (!view) {
        // Handbook and Get started pages: runnable examples and copyable commands only
        const page = document.querySelector(".tab-view.active");
        if (page) initDocPage(page);
        return;
    }
    requestAnimationFrame(() => { if (typeof positionNavIndicator === "function") positionNavIndicator(false); });
    if (view.classList.contains("lesson-view")) initLesson(view);
    else initHub(view);
});

/* ==========================================================================
   Hub
   ========================================================================== */
function initHub(view) {
    function paint() {
        view.querySelectorAll(".ps-row").forEach(row => {
            const keys = keysOf(row);
            const solved = progress.count(keys);
            const state = row.querySelector(".ps-state");
            const name = solved === keys.length ? "done" : (solved > 0 || keys.some(k => progress.code(k) !== undefined)) ? "started" : "todo";
            state.setAttribute("data-state", name);
            state.textContent = name === "done" ? "Solved" : name === "started" ? `${solved} of ${keys.length} solved` : "Not started";
            row.classList.toggle("is-done", name === "done");
        });
        view.querySelectorAll(".ux-seg").forEach(seg => {
            const keys = keysOf(seg);
            setFill(seg.querySelector(".ux-fill"), keys.length ? progress.count(keys) / keys.length : 0);
        });
        view.querySelectorAll(".ps-track").forEach(track => {
            const keys = [...track.querySelectorAll(".ps-row")].flatMap(keysOf);
            const solved = progress.count(keys);
            track.querySelector(".ps-solved").textContent = String(solved);
            const start = track.querySelector(".ps-start");
            if (solved > 0 && start) {
                const next = [...track.querySelectorAll(".ps-row")].find(r => !r.classList.contains("is-done"));
                if (next) {
                    start.setAttribute("href", next.querySelector("a").getAttribute("href"));
                    start.firstChild.textContent = "Continue track ";
                }
            }
        });
        const last = progress.last();
        const resume = document.getElementById("hub-resume");
        if (last && last.path && last.title) {
            resume.hidden = false;
            const link = document.getElementById("hub-resume-link");
            link.textContent = last.title + (last.problem ? ` · Problem ${last.problem}` : "");
            link.setAttribute("href", last.path);
            document.getElementById("hub-resume-btn").setAttribute("href", last.path);
        } else {
            resume.hidden = true;
        }
    }
    paint();

    const reset = document.getElementById("hub-reset");
    if (reset) {
        let armed = false;
        reset.addEventListener("click", () => {
            if (!armed) {
                armed = true;
                reset.textContent = "Click again to erase all progress and saved code";
                setTimeout(() => { armed = false; reset.textContent = "Reset my progress"; }, 4000);
                return;
            }
            progress.reset();
            armed = false;
            reset.textContent = "Reset my progress";
            paint();
            showToast("Progress reset");
        });
    }
}

/* ==========================================================================
   Lesson
   ========================================================================== */
function initLesson(view) {
    const track = view.getAttribute("data-track");
    const lessonSlug = view.getAttribute("data-lesson");
    const lessonTitle = view.getAttribute("data-lesson-title");

    // --- Track progress bar -------------------------------------------------
    const progressEl = view.querySelector(".lx-progress");
    const trackKeys = keysOf(progressEl);
    function paintProgress() {
        const solved = progress.count(trackKeys);
        view.querySelector(".lx-progress-solved").textContent = String(solved);
        setFill(view.querySelector(".lx-progress-fill"), trackKeys.length ? solved / trackKeys.length : 0);
        view.querySelectorAll(".wb-tab").forEach(tab => {
            tab.classList.toggle("is-done", progress.isSolved(tab.getAttribute("data-key")));
        });
    }

    initExamples(view);
    initCallouts(view);
    // A lesson page will run code, so start loading the in-browser compiler once the page is idle
    if (window.cmmApi.warm) {
        const warm = () => window.cmmApi.warm();
        if ("requestIdleCallback" in window) requestIdleCallback(warm, { timeout: 3000 });
        else setTimeout(warm, 1500);
    }
    const bench = initWorkbench(view, { track, lessonSlug, lessonTitle, onSolved: paintProgress });
    paintProgress();

    ["lx-goto-problem", "lx-jump"].forEach(id => {
        const btn = document.getElementById(id);
        if (btn) btn.addEventListener("click", () => bench.focusEditor());
    });
}

/* --- Runnable examples ----------------------------------------------------- */
function initDocPage(view) {
    if (view.querySelector(".lx-code[data-example]")) {
        initExamples(view);
        // Start the in-browser compiler early so the first Run is quick
        const idle = window.requestIdleCallback || ((fn) => setTimeout(fn, 1200));
        idle(() => { if (window.cmmApi && window.cmmApi.warm) window.cmmApi.warm(); });
    }
    view.querySelectorAll('[data-action="copy-shell"]').forEach(btn => {
        const code = btn.closest(".lx-code").querySelector("pre code").textContent;
        btn.addEventListener("click", () => copyText(code.trim(), "Commands copied"));
    });
}

function initExamples(view) {
    view.querySelectorAll(".lx-code[data-example]").forEach(fig => {
        const source = fig.querySelector(".lx-source").value;
        const stdin = fig.querySelector(".lx-stdin").value;
        const out = fig.querySelector(".lx-out");
        const runBtn = fig.querySelector('[data-action="run"]');
        fig.querySelector('[data-action="copy"]').addEventListener("click", () => copyText(source, "Code copied"));
        runBtn.addEventListener("click", async () => {
            runBtn.classList.add("is-loading");
            runBtn.disabled = true;
            fig.classList.remove("ran-ok", "ran-err");
            if (starting()) out.textContent = STARTING;
            try {
                const data = await learnPost("/api/run", { code: source, stdin, help_enabled: true });
                if (data.success) {
                    out.textContent = (data.output || "").replace(/\n$/, "");
                    fig.classList.add("ran-ok");
                } else {
                    out.innerHTML = renderDiagnosticText(data.error || "");
                    fig.classList.add("ran-err");
                }
            } catch {
                out.textContent = UNREACHABLE;
                fig.classList.add("ran-err");
            } finally {
                runBtn.classList.remove("is-loading");
                runBtn.disabled = false;
            }
        });
    });
}

/* --- Numbered callouts: point at one, its partners light up ---------------- */
function initCallouts(view) {
    const all = view.querySelectorAll(".callout");
    const scopeOf = el => el.closest(".lx-body") || view;
    all.forEach(el => {
        const n = el.getAttribute("data-callout");
        const toggle = on => {
            const block = el.closest(".lx-code, p");
            // Pair a callout with the ones in the nearest example and its explanation
            const group = block && block.classList.contains("lx-code") ? [block, block.nextElementSibling] : [block, block && block.previousElementSibling];
            group.filter(Boolean).forEach(g => g.querySelectorAll(`.callout[data-callout="${n}"]`).forEach(c => c.classList.toggle("is-lit", on)));
            scopeOf(el);
        };
        el.addEventListener("mouseenter", () => toggle(true));
        el.addEventListener("mouseleave", () => toggle(false));
    });
}

/* --- Workbench ------------------------------------------------------------- */
function initWorkbench(view, ctx) {
    const input = document.getElementById("wb-input");
    const hl = document.getElementById("wb-highlight");
    const gutter = document.getElementById("wb-gutter");
    const savedEl = document.getElementById("wb-saved");
    const runOut = document.getElementById("wb-runout");
    const runOutText = document.getElementById("wb-runout-text");
    const runOutIn = document.getElementById("wb-runout-in");
    const hintBtn = document.getElementById("wb-hint");
    const solutionBtn = document.getElementById("wb-solution");
    const submitBtn = document.getElementById("wb-submit");
    const runBtn = document.getElementById("wb-run");
    const tabs = [...view.querySelectorAll(".wb-tab")];
    const problems = [...view.querySelectorAll(".wb-problem")];
    const verdicts = [...view.querySelectorAll(".wb-verdict")];
    let current = null;
    let saveTimer = null;
    let solutionArmed = false;
    const INDENT = "    ";

    function problem() { return problems.find(p => p.getAttribute("data-exercise") === current); }
    function verdict() { return verdicts.find(v => v.getAttribute("data-exercise") === current); }
    function key() { return problem().getAttribute("data-key"); }
    function starter() { return problem().querySelector(".wb-starter").value; }

    function render() {
        const value = input.value;
        hl.innerHTML = highlight(value, "cmm") + "\n";
        const lines = value.split("\n").length;
        let html = "";
        for (let i = 1; i <= lines; i++) html += `<div>${i}</div>`;
        gutter.innerHTML = html;
        syncScroll();
    }
    function syncScroll() {
        hl.style.transform = `translate(${-input.scrollLeft}px, ${-input.scrollTop}px)`;
        gutter.style.transform = `translateY(${-input.scrollTop}px)`;
    }
    function save() {
        clearTimeout(saveTimer);
        if (input.value === starter()) progress.clearCode(key());
        else progress.setCode(key(), input.value);
        savedEl.textContent = "Saved";
        savedEl.classList.remove("dirty");
    }
    function remember() {
        const idx = problems.indexOf(problem()) + 1;
        progress.setLast({ path: location.pathname, title: ctx.lessonTitle, problem: problems.length > 1 ? idx : 0, at: Date.now() });
    }

    function select(id, focus = false) {
        if (current && input.value !== undefined && problem()) save();
        current = id;
        tabs.forEach(t => {
            const on = t.getAttribute("data-exercise") === id;
            t.setAttribute("aria-selected", String(on));
            t.tabIndex = on ? 0 : -1;
        });
        problems.forEach(p => { p.hidden = p.getAttribute("data-exercise") !== id; });
        verdicts.forEach(v => { v.hidden = v.getAttribute("data-exercise") !== id; });
        const savedCode = progress.code(key());
        input.value = savedCode !== undefined ? savedCode : starter();
        input.scrollTop = 0;
        runOut.hidden = true;
        solutionArmed = false;
        updateHelpButtons();
        render();
        if (focus) input.focus();
    }

    function updateHelpButtons() {
        const hints = [...problem().querySelectorAll(".wb-hints li")];
        const shown = hints.filter(li => !li.hidden).length;
        hintBtn.hidden = hints.length === 0 || shown === hints.length;
        hintBtn.querySelector("span").textContent = hints.length ? `Hint ${shown + 1} of ${hints.length}` : "Hint";
        const earned = shown === hints.length || progress.attempts(key()) > 0 || progress.isSolved(key());
        solutionBtn.hidden = !earned;
        solutionBtn.querySelector("span").textContent = "Solution";
        solutionBtn.classList.remove("is-armed");
    }

    // Tabs, with arrow-key movement
    tabs.forEach((tab, i) => {
        tab.addEventListener("click", () => select(tab.getAttribute("data-exercise"), true));
        tab.addEventListener("keydown", e => {
            if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
            e.preventDefault();
            const next = tabs[(i + (e.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
            next.focus();
            select(next.getAttribute("data-exercise"));
        });
    });

    // Editing
    input.addEventListener("input", () => {
        render();
        savedEl.textContent = "Editing";
        savedEl.classList.add("dirty");
        clearTimeout(saveTimer);
        saveTimer = setTimeout(save, 400);
    });
    input.addEventListener("scroll", syncScroll, { passive: true });
    input.addEventListener("keydown", e => {
        if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
            e.preventDefault();
            submit();
            return;
        }
        if (e.key === "Tab" && !e.ctrlKey && !e.metaKey && !e.altKey) {
            // Escape leaves the editor first; Tab then indents (keyboard users can still exit with Esc, Tab)
            if (input.dataset.escaped === "1") { input.dataset.escaped = ""; return; }
            e.preventDefault();
            const { selectionStart: s, selectionEnd: end, value } = input;
            if (e.shiftKey) {
                const ls = value.lastIndexOf("\n", s - 1) + 1;
                if (value.startsWith(INDENT, ls)) {
                    input.setRangeText("", ls, ls + INDENT.length, "preserve");
                    input.setSelectionRange(Math.max(ls, s - INDENT.length), Math.max(ls, end - INDENT.length));
                }
            } else {
                input.setRangeText(INDENT, s, end, "end");
            }
            input.dispatchEvent(new Event("input"));
            return;
        }
        if (e.key === "Escape") { input.dataset.escaped = "1"; return; }
        input.dataset.escaped = "";
        if (e.key === "Enter" && !e.shiftKey) {
            const { selectionStart: s, value } = input;
            const ls = value.lastIndexOf("\n", s - 1) + 1;
            const indent = (value.slice(ls, s).match(/^[ \t]*/) || [""])[0];
            const extra = value[s - 1] === "{" ? INDENT : "";
            e.preventDefault();
            let text = "\n" + indent + extra;
            let caret = s + text.length;
            if (extra && value[s] === "}") text += "\n" + indent;
            input.setRangeText(text, s, input.selectionEnd, "end");
            input.setSelectionRange(caret, caret);
            input.dispatchEvent(new Event("input"));
        }
    });

    // Reset
    document.getElementById("wb-reset").addEventListener("click", () => {
        if (input.value === starter()) return;
        const previous = input.value;
        input.value = starter();
        progress.clearCode(key());
        render();
        showToast("Starter code restored");
        // One-step undo through the native stack is lost on a programmatic reset; keep the old code
        input.dataset.previous = previous;
    });

    // Hints and solution
    hintBtn.addEventListener("click", () => {
        const next = [...problem().querySelectorAll(".wb-hints li")].find(li => li.hidden);
        if (next) next.hidden = false;
        updateHelpButtons();
    });
    solutionBtn.addEventListener("click", () => {
        if (!solutionArmed) {
            solutionArmed = true;
            solutionBtn.classList.add("is-armed");
            solutionBtn.querySelector("span").textContent = "Replace my code?";
            setTimeout(() => {
                if (!solutionArmed) return;
                solutionArmed = false;
                solutionBtn.classList.remove("is-armed");
                solutionBtn.querySelector("span").textContent = "Solution";
            }, 4000);
            return;
        }
        solutionArmed = false;
        input.value = problem().querySelector(".wb-solution").value;
        input.dispatchEvent(new Event("input"));
        updateHelpButtons();
        showToast("Solution loaded. Read it, then submit it to see it pass.");
    });

    // Run with the first test's input
    runBtn.addEventListener("click", async () => {
        const stdin = problem().querySelector(".wb-stdin").value;
        runBtn.classList.add("is-loading");
        runBtn.disabled = true;
        runOut.hidden = false;
        runOut.classList.remove("is-err");
        runOutIn.textContent = stdin ? "with the first test's input" : "no input";
        runOutText.textContent = starting() ? STARTING : "Running…";
        try {
            const data = await learnPost("/api/run", { code: input.value, stdin, help_enabled: true });
            if (data.success) {
                runOutText.textContent = data.output ? data.output.replace(/\n$/, "") : "(no output)";
            } else {
                runOut.classList.add("is-err");
                runOutText.innerHTML = renderDiagnosticText(data.error || "");
            }
        } catch {
            runOut.classList.add("is-err");
            runOutText.textContent = UNREACHABLE;
        } finally {
            runBtn.classList.remove("is-loading");
            runBtn.disabled = false;
        }
    });
    document.getElementById("wb-runout-close").addEventListener("click", () => { runOut.hidden = true; input.focus(); });

    // Submit
    const WORDS = {
        accepted: "Accepted",
        wrong_answer: "Wrong answer",
        runtime_error: "Runtime error",
        step_limit: "Too many steps",
        compile_error: "Doesn't compile"
    };
    async function submit() {
        save();
        remember();
        const v = verdict();
        const word = v.querySelector(".wb-vword");
        const sum = v.querySelector(".wb-vsum");
        const diag = v.querySelector(".wb-vdiag");
        submitBtn.classList.add("is-loading");
        submitBtn.disabled = true;
        word.setAttribute("data-verdict", "running");
        word.textContent = "Judging…";
        if (starting()) sum.textContent = STARTING;
        let data;
        try {
            data = await learnPost("/api/grade", { track: ctx.track, lesson: ctx.lessonSlug, exercise: current, code: input.value });
        } catch {
            data = null;
        } finally {
            submitBtn.classList.remove("is-loading");
            submitBtn.disabled = false;
        }
        if (!data || !data.success) {
            word.setAttribute("data-verdict", "error");
            word.textContent = "Not judged";
            sum.textContent = UNREACHABLE;
            return;
        }
        progress.attempt(key());
        word.setAttribute("data-verdict", data.verdict);
        word.textContent = WORDS[data.verdict] || data.verdict;
        v.classList.remove("flash");
        if (!prefersReducedMotion) { void v.offsetWidth; v.classList.add("flash"); }
        diag.hidden = true;
        const rows = [...v.querySelectorAll("tbody tr")];

        if (data.verdict === "compile_error") {
            sum.textContent = "Fix this before the tests can run. The message below is exactly what the compiler says.";
            diag.innerHTML = renderDiagnosticText(data.diagnostic);
            diag.hidden = false;
            rows.forEach(r => {
                r.querySelector(".vt-yours pre").textContent = "";
                setResult(r, "pending", "Not run");
            });
        } else {
            const ms = data.tests.reduce((a, t) => a + (t.ms || 0), 0);
            sum.textContent = `${data.passed} of ${data.total} tests passed · ${ms < 1000 ? Math.round(ms) + " ms" : (ms / 1000).toFixed(2) + " s"}`;
            let firstDiag = null;
            data.tests.forEach((t, i) => {
                const r = rows[i];
                if (!r) return;
                r.querySelector(".vt-yours pre").textContent = t.output === "" ? "" : t.output.replace(/\n$/, "");
                if (t.output === "") r.querySelector(".vt-yours pre").innerHTML = '<span class="vt-none">(no output)</span>';
                const labels = { pass: "Pass", fail: "Wrong", runtime_error: t.code || "Error", step_limit: "Too slow" };
                setResult(r, t.status, labels[t.status] || t.status);
                if (!firstDiag && t.diagnostic) firstDiag = t.diagnostic;
            });
            if (firstDiag) {
                diag.innerHTML = renderDiagnosticText(firstDiag);
                diag.hidden = false;
            }
        }
        if (data.verdict === "accepted") {
            const first = !progress.isSolved(key());
            progress.solve(key());
            ctx.onSolved();
            if (first) {
                const next = problems[problems.indexOf(problem()) + 1];
                showToast(next ? "Accepted. On to the next problem." : "Accepted. Lesson complete.");
            }
        }
        updateHelpButtons();
    }
    function setResult(row, state, label) {
        const el = row.querySelector(".vt-state");
        el.setAttribute("data-state", state);
        el.textContent = label;
        row.setAttribute("data-state", state);
    }
    submitBtn.addEventListener("click", submit);

    // Remember where the learner is, and save before leaving
    window.addEventListener("pagehide", () => { if (current) save(); });
    input.addEventListener("focus", remember, { once: true });

    const firstOpen = problems.find(p => !progress.isSolved(p.getAttribute("data-key"))) || problems[0];
    select(firstOpen.getAttribute("data-exercise"));

    return {
        focusEditor() {
            const wb = document.getElementById("workbench");
            wb.scrollIntoView({ behavior: prefersReducedMotion ? "auto" : "smooth", block: "start" });
            input.focus({ preventScroll: true });
        }
    };
}
