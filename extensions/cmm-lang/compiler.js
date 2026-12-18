// Run, Check and Transpile commands for C--, backed by the `cmm` CLI.
//
// Everything runs as a VS Code task, so:
//   - no shell quoting is involved (the process is started directly),
//   - the task terminal forwards keyboard input to `input()`,
//   - the `$cmm` problem matcher turns `file:line:col: <kind> error: message`
//     lines into entries in the Problems panel.
// With no folder open, a plain terminal is used instead (no Problems entries).

const vscode = require('vscode');
const { execFile, spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

const TASK_TYPE = 'cmm';
const INSTALL_URL = 'https://github.com/OsirisCanCode/C--#readme';

/** @type {Promise<{command: string, args: string[]} | undefined> | undefined} */
let compilerLookup;

function config() {
    return vscode.workspace.getConfiguration('cmm');
}

/** Run `<command> <args> --version` and resolve true if it looks like cmm. */
function probe(command, args) {
    return new Promise((resolve) => {
        execFile(command, [...args, '--version'], { timeout: 15000, windowsHide: true }, (err, stdout) => {
            resolve(!err && /^cmm\s/.test(String(stdout).trim()));
        });
    });
}

/** Where to find the compiler: the setting first, then `cmm`, then `python -m cmm`. */
async function detectCompiler() {
    const configured = (config().get('compilerPath') || '').trim();
    if (configured) {
        // Accept a path (spaces allowed) or a command line such as "python3 -m cmm".
        let chosen = { command: configured, args: [] };
        if (!fs.existsSync(configured) && /\s/.test(configured)) {
            const [command, ...args] = configured.split(/\s+/);
            chosen = { command, args };
        }
        return (await probe(chosen.command, chosen.args)) ? chosen : undefined;
    }
    const candidates = [{ command: 'cmm', args: [] }];
    if (process.platform === 'win32') {
        candidates.push({ command: 'py', args: ['-3', '-m', 'cmm'] }, { command: 'python', args: ['-m', 'cmm'] });
    } else {
        candidates.push({ command: 'python3', args: ['-m', 'cmm'] }, { command: 'python', args: ['-m', 'cmm'] });
    }
    for (const candidate of candidates) {
        if (await probe(candidate.command, candidate.args)) {
            return candidate;
        }
    }
    return undefined;
}

function findCompiler() {
    if (!compilerLookup) {
        compilerLookup = detectCompiler();
        // A failed lookup is retried next time, so installing cmm needs no reload.
        compilerLookup.then((found) => { if (!found) { compilerLookup = undefined; } });
    }
    return compilerLookup;
}

async function reportMissingCompiler() {
    const configured = (config().get('compilerPath') || '').trim();
    const message = configured
        ? `C--: could not run the compiler at "${configured}" (cmm.compilerPath).`
        : 'C--: the cmm compiler was not found. Install it with "python3 -m pip install -e ." in the C-- repository (Python 3.10 or newer), or set cmm.compilerPath.';
    const choice = await vscode.window.showErrorMessage(message, 'How to install', 'Set compiler path');
    if (choice === 'How to install') {
        vscode.env.openExternal(vscode.Uri.parse(INSTALL_URL));
    } else if (choice === 'Set compiler path') {
        vscode.commands.executeCommand('workbench.action.openSettings', 'cmm.compilerPath');
    }
}

/** The .cmm file to act on: the clicked file, or the active editor. Saved first. */
async function targetFile(uri) {
    let document;
    if (uri instanceof vscode.Uri) {
        document = vscode.workspace.textDocuments.find((d) => d.uri.toString() === uri.toString());
        if (!document) {
            return uri.scheme === 'file' ? uri.fsPath : undefined;
        }
    } else {
        document = vscode.window.activeTextEditor && vscode.window.activeTextEditor.document;
    }
    if (!document || (document.languageId !== 'cmm' && !document.fileName.endsWith('.cmm'))) {
        vscode.window.showWarningMessage('C--: open a .cmm file first.');
        return undefined;
    }
    if (document.isUntitled || document.isDirty) {
        const saved = await document.save();
        if (!saved || document.isUntitled) {
            vscode.window.showWarningMessage('C--: save the file as .cmm before running it.');
            return undefined;
        }
    }
    return document.uri.fsPath;
}

/** cmm arguments for a task definition ({ command, file, out?, maxSteps? }). */
function cliArguments(definition) {
    const args = [definition.command];
    if (definition.command === 'run') {
        const maxSteps = definition.maxSteps !== undefined ? definition.maxSteps : config().get('run.maxSteps');
        if (Number.isInteger(maxSteps) && maxSteps > 0) {
            args.push('--max-steps', String(maxSteps));
        }
    }
    if (definition.command === 'transpile') {
        args.push('-o', definition.out || defaultCOutput(definition.file));
    }
    if (!config().get('friendlyErrors', true)) {
        args.push('--no-help');
    }
    args.push(definition.file);
    return args;
}

function defaultCOutput(file) {
    return path.join(path.dirname(file), path.basename(file, path.extname(file)) + '.c');
}

const LABELS = { run: 'Run', check: 'Check', transpile: 'Transpile' };

function buildTask(definition, compiler, scope) {
    const label = `${LABELS[definition.command] || definition.command} ${path.basename(definition.file)}`;
    const execution = new vscode.ProcessExecution(
        compiler.command,
        [...compiler.args, ...cliArguments(definition)],
        { cwd: path.dirname(definition.file) }
    );
    const task = new vscode.Task(definition, scope, label, 'C--', execution, '$cmm');
    task.presentationOptions = {
        reveal: vscode.TaskRevealKind.Always,
        focus: definition.command === 'run', // so the keyboard reaches input()
        panel: vscode.TaskPanelKind.Dedicated,
        clear: true,
        showReuseMessage: false,
    };
    return task;
}

/** Wait for a task we started to finish and return its exit code. */
function whenFinished(execution) {
    return new Promise((resolve) => {
        const listener = vscode.tasks.onDidEndTaskProcess((event) => {
            if (event.execution === execution) {
                listener.dispose();
                resolve(event.exitCode);
            }
        });
    });
}

/** Start `cmm <command>` on a file. Resolves with the exit code (undefined if not started). */
async function runCompiler(command, file, extra = {}) {
    if (vscode.workspace.isTrusted === false) {
        const choice = await vscode.window.showWarningMessage(
            'C--: running the compiler is turned off in Restricted Mode. Trust this folder to use Run, Check and Transpile.',
            'Manage Workspace Trust'
        );
        if (choice) {
            vscode.commands.executeCommand('workbench.trust.manage');
        }
        return undefined;
    }
    const compiler = await findCompiler();
    if (!compiler) {
        await reportMissingCompiler();
        return undefined;
    }
    const definition = { type: TASK_TYPE, command, file, ...extra };
    const folder = vscode.workspace.getWorkspaceFolder(vscode.Uri.file(file));
    if (folder || vscode.workspace.workspaceFolders) {
        const task = buildTask(definition, compiler, folder || vscode.TaskScope.Workspace);
        const execution = await vscode.tasks.executeTask(task);
        return whenFinished(execution);
    }
    // No folder open: VS Code tasks need one, so run the process in our own terminal.
    return runInTerminal(LABELS[command], compiler.command, [...compiler.args, ...cliArguments(definition)], path.dirname(file), command === 'run');
}

/** @type {vscode.Terminal | undefined} */
let fallbackTerminal;

/**
 * Run a process in a terminal that stays open after it exits, so the output can be read.
 * Typed lines are sent to the program's stdin (for input()). Resolves with the exit code.
 */
function runInTerminal(label, command, args, cwd, takeFocus) {
    if (fallbackTerminal) {
        fallbackTerminal.dispose();
    }
    return new Promise((resolve) => {
        const write = new vscode.EventEmitter();
        const crlf = (text) => String(text).replace(/\r?\n/g, '\r\n');
        let child;
        let finished = false;
        let line = '';
        const finish = (code, note) => {
            if (finished) {
                return;
            }
            finished = true;
            write.fire(crlf(`${note ? note + '\n' : ''}\n[C-- ${label.toLowerCase()} finished with exit code ${code}]\n`));
            resolve(code);
        };
        const pty = {
            onDidWrite: write.event,
            open() {
                write.fire(crlf(`> ${[command, ...args].join(' ')}\n\n`));
                child = spawn(command, args, { cwd, env: { ...process.env, PYTHONUNBUFFERED: '1' }, windowsHide: true });
                child.stdout.on('data', (data) => write.fire(crlf(data)));
                child.stderr.on('data', (data) => write.fire(crlf(data)));
                child.on('error', (err) => finish(-1, `Could not start ${command}: ${err.message}`));
                child.on('close', (code) => finish(code === null ? -1 : code));
            },
            close() {
                if (child && !finished) {
                    child.kill();
                }
            },
            handleInput(data) {
                if (!child || finished) {
                    return;
                }
                for (const ch of data) {
                    if (ch === '\r') {
                        write.fire('\r\n');
                        child.stdin.write(line + '\n');
                        line = '';
                    } else if (ch === '\x7f' || ch === '\b') {
                        if (line.length > 0) {
                            line = line.slice(0, -1);
                            write.fire('\b \b');
                        }
                    } else if (ch === '\x03') {
                        write.fire('^C');
                        child.kill();
                    } else if (ch === '\x04') {
                        child.stdin.end();
                    } else if (ch >= ' ') {
                        line += ch;
                        write.fire(ch);
                    }
                }
            },
        };
        fallbackTerminal = vscode.window.createTerminal({ name: `C-- ${label}`, pty });
        fallbackTerminal.show(!takeFocus);
    });
}

/** Lets people write { "type": "cmm", "command": "run", "file": "${file}" } in tasks.json. */
class CmmTaskProvider {
    async provideTasks() {
        const editor = vscode.window.activeTextEditor;
        if (!editor || editor.document.languageId !== 'cmm' || editor.document.isUntitled) {
            return [];
        }
        const compiler = await findCompiler();
        if (!compiler) {
            return [];
        }
        const file = editor.document.uri.fsPath;
        const scope = vscode.workspace.getWorkspaceFolder(editor.document.uri) || vscode.TaskScope.Workspace;
        return ['run', 'check', 'transpile'].map((command) => buildTask({ type: TASK_TYPE, command, file }, compiler, scope));
    }

    async resolveTask(task) {
        const definition = task.definition;
        if (!definition || !definition.command || !definition.file) {
            return undefined;
        }
        const compiler = await findCompiler();
        if (!compiler) {
            return undefined;
        }
        const resolved = buildTask(definition, compiler, task.scope || vscode.TaskScope.Workspace);
        return resolved;
    }
}

/** @param {vscode.ExtensionContext} context */
function registerCompilerCommands(context) {
    context.subscriptions.push(
        vscode.commands.registerCommand('cmm.runFile', async (uri) => {
            const file = await targetFile(uri);
            if (file) {
                return runCompiler('run', file);
            }
        }),
        vscode.commands.registerCommand('cmm.checkFile', async (uri) => {
            const file = await targetFile(uri);
            if (!file) {
                return undefined;
            }
            const code = await runCompiler('check', file);
            if (code === 0) {
                vscode.window.setStatusBarMessage(`$(check) C--: ${path.basename(file)} has no errors`, 5000);
            }
            return code;
        }),
        vscode.commands.registerCommand('cmm.transpileFile', async (uri) => {
            const file = await targetFile(uri);
            if (!file) {
                return undefined;
            }
            const out = defaultCOutput(file);
            const code = await runCompiler('transpile', file, { out });
            if (code === 0 && config().get('transpile.openOutput', true)) {
                const document = await vscode.workspace.openTextDocument(out);
                await vscode.window.showTextDocument(document, { viewColumn: vscode.ViewColumn.Beside, preview: true });
            }
            return code;
        }),
        vscode.commands.registerCommand('cmm.showCompiler', async () => {
            compilerLookup = undefined;
            const compiler = await findCompiler();
            if (!compiler) {
                await reportMissingCompiler();
                return undefined;
            }
            const shown = [compiler.command, ...compiler.args].join(' ');
            vscode.window.showInformationMessage(`C--: using "${shown}".`);
            return compiler;
        }),
        vscode.tasks.registerTaskProvider(TASK_TYPE, new CmmTaskProvider()),
        vscode.workspace.onDidChangeConfiguration((event) => {
            if (event.affectsConfiguration('cmm.compilerPath')) {
                compilerLookup = undefined;
            }
        })
    );
}

module.exports = { registerCompilerCommands };
