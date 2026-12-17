# C-- Language & File Icons

Editor support for **C--** (C Minus Minus), a memory-safe, C-like teaching language. Source files use the `.cmm` extension.

- **Syntax highlighting** for keywords, types, strings, numbers, operators, `//` and `/* */` comments, and function names.
- **Editing help:** comment toggling (`Ctrl+/` or `Cmd+/`), bracket matching, auto-closing pairs and automatic indentation.
- **Snippets:** type a prefix such as `fn`, `for` or `switch` and press `Tab` (see the table below).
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

## Running C-- programs

This extension only adds editor support. To run programs, install the C-- compiler (Python 3.10 or newer):

```bash
git clone https://github.com/OsirisCanCode/C--.git
cd C--
python3 -m pip install -e .
cmm run examples/factorial.cmm
```

You can also try C-- in the browser at <https://cmm.ronitmesxon.xyz>.

## Settings

| Setting | Default | What it does |
| --- | --- | --- |
| `cmm.macos.stampFinderIcons` | `false` | macOS only. When a `.cmm` file is created or saved, also set the C-- logo as its Finder icon. Needs `python3` with PyObjC. |

## Commands

- **C--: Apply C-- Logo to .cmm Files in Finder (macOS)** sets the Finder icon on every `.cmm` file in the open folder.

## Links

- Website and handbook: <https://cmm.ronitmesxon.xyz>
- Source code and issues: <https://github.com/OsirisCanCode/C-->

## Licence

MIT. Made by Ronit Mexson, Mit Kumar Raju Panchal and Garv Gupta.
