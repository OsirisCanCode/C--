# C-- Language & File Icons

Editor support for **C--** (C Minus Minus), a memory-safe, C-like teaching language. Source files use the `.cmm` extension.

- **Syntax highlighting** for keywords, types, strings, numbers, operators, `//` and `/* */` comments, and function names.
- **Editing help:** comment toggling (`Ctrl+/` or `Cmd+/`), bracket matching, auto-closing pairs and automatic indentation.
- **Snippets:** type a prefix such as `fn`, `for` or `switch` and press `Tab` (see the table below).
- **Run, Check and Transpile:** a ▶ button in the editor title bar, right-click menus and `Ctrl+Alt+N` run the current file with the `cmm` compiler. Errors appear in the Problems panel.
- **File icon:** `.cmm` files get the 3D C-- logo in the Explorer. An optional "C-- File Icons" icon theme is included too.

```cmm
module main;

/* Print the first ten Fibonacci numbers. */
fn main() {
    mut a = 0;
    mut b = 1;
    for (mut i = 0; i < 10; i += 1) {
        print(a);
        let next = a + b;
        a = b;
        b = next;
    }
}
```

## Snippets

| Prefix | Inserts |
| --- | --- |
| `module` | A new C-- program: module header and fn main(). |
| `main` | The entry point. Every program needs exactly one. |
| `fn` | A function that returns a value. |
| `fnv` | A function that returns nothing. |
| `let` | An immutable binding. The type comes from the value. |
| `mut` | A variable that can be reassigned. |
| `const` | A top-level constant. |
| `if` | if block. Braces are required. |
| `ife` | if with an else branch. |
| `elif` | An extra else-if branch. |
| `while` | Repeat while the condition is true. |
| `do` | Runs the body at least once. |
| `for` | Counting loop. Use += 1, C-- has no ++. |
| `forin` | Loop over an array, list, set, string or map keys. |
| `switch` | switch on an int or string. No fall-through and no break. |
| `case` | One case of a switch. Several values: case 1, 2: { } |
| `struct` | A struct type. Fields end with commas. |
| `print` | Print a value followed by a newline. |
| `readint` | Read one line of input and turn it into an int. |
| `list` | An empty growable list. |
| `array` | A fixed-size array filled with a starting value. |
| `map` | An empty map. |
| `set` | An empty set. |
| `/*` | A block comment. |

## Install

Open the Extensions view (`Cmd+Shift+X` on macOS, `Ctrl+Shift+X` elsewhere), search for **C--**, and install **C-- Language & File Icons** by Ronit Mexson. Or run:

```bash
code --install-extension ronitmexson.cmm-lang
```

Marketplace page: <https://marketplace.visualstudio.com/items?itemName=ronitmexson.cmm-lang>

## Running C-- programs

Run, Check and Transpile need the C-- compiler (Python 3.10 or newer):

```bash
git clone https://github.com/OsirisCanCode/C--.git
cd C--
python3 -m pip install -e .
cmm --version
```

The extension finds the compiler by itself: first `cmm` on your `PATH`, then `python3 -m cmm` (`py -3 -m cmm` on Windows). If it is somewhere else, set `cmm.compilerPath`. Run **C--: Show Compiler in Use** to see which one it picked.

You can also try C-- in the browser at <https://cmm.ronitmesxon.xyz>.

## Commands

| Command | Where | What it does |
| --- | --- | --- |
| **C--: Run File** | ▶ in the editor title, right-click, `Ctrl+Alt+N` | Saves the file and runs `cmm run`. Type into the terminal to answer `input()`. |
| **C--: Check File** | right-click, Command Palette | Runs `cmm check` (type-check without running). |
| **C--: Transpile to C** | right-click, Command Palette | Runs `cmm transpile` and opens the generated `.c` file beside the editor. |
| **C--: Show Compiler in Use** | Command Palette | Looks for the compiler again and shows which command it uses. |
| **C--: Apply C-- Logo to .cmm Files in Finder (macOS)** | Command Palette | Sets the Finder icon on every `.cmm` file in the open folder. |

Compiler errors (lexical, syntax, semantic and runtime) go to the **Problems** panel through the `$cmm` problem matcher, so you can click them to jump to the line. With no folder open, the commands still run, in a terminal, but nothing goes to the Problems panel. In Restricted Mode (an untrusted folder) highlighting and snippets still work, but the compiler commands are off.

### Tasks

You can also use C-- in `.vscode/tasks.json`. Use an absolute path such as `${file}` so the Problems panel can find the file:

```json
{
  "version": "2.0.0",
  "tasks": [
    {
      "label": "C--: check current file",
      "type": "cmm",
      "command": "check",
      "file": "${file}",
      "problemMatcher": "$cmm",
      "group": "build"
    }
  ]
}
```

`command` is `run`, `check` or `transpile`. A `run` task also accepts `maxSteps`, and a `transpile` task accepts `out`.

## Settings

| Setting | Default | What it does |
| --- | --- | --- |
| `cmm.compilerPath` | empty (auto-detect) | Path to `cmm`, or a command such as `python3 -m cmm`. |
| `cmm.friendlyErrors` | `true` | Show the long "what went wrong / how to fix" text. Turn off for one-line errors (`--no-help`). |
| `cmm.run.maxSteps` | empty (no limit) | Stop a program after this many steps (`--max-steps`), to catch infinite loops. |
| `cmm.transpile.openOutput` | `true` | Open the generated `.c` file after Transpile to C. |
| `cmm.macos.stampFinderIcons` | `false` | macOS only. When a `.cmm` file is created or saved, also set the C-- logo as its Finder icon. Needs `python3` with PyObjC. |

## Links

- Website and handbook: <https://cmm.ronitmesxon.xyz>
- Source code and issues: <https://github.com/OsirisCanCode/C-->

## Licence

MIT. Made by Ronit Mexson, Mit Kumar Raju Panchal and Garv Gupta.
