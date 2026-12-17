# C-- Language & File Icons

Editor support for **C--** (C Minus Minus), a memory-safe, C-like teaching language. Source files use the `.cmm` extension.

- **Syntax highlighting** for keywords, types, strings, numbers, operators, `//` and `/* */` comments, and function names.
- **Editing help:** comment toggling (`Ctrl+/` or `Cmd+/`), bracket matching, auto-closing pairs and automatic indentation.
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

## Running C-- programs

This extension only adds editor support. To run programs, install the C-- compiler (Python 3.10 or newer):

```bash
git clone https://github.com/ronitmexson2924/C--.git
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
- Source code and issues: <https://github.com/ronitmexson2924/C-->

## Licence

MIT. Made by Ronit Mexson, Mit Kumar Raju Panchal and Garv Gupta.
