# Changelog

## 0.3.0

- **C--: Run File**, **C--: Check File** and **C--: Transpile to C**, from a ▶ button in the editor title, right-click menus, the Command Palette and `Ctrl+Alt+N` (Run).
- The compiler is found automatically (`cmm`, then `python3 -m cmm` / `py -3 -m cmm`) or set with `cmm.compilerPath`. If it is missing, a message links to the install steps.
- Lexical, syntax, semantic and runtime errors appear in the Problems panel through the new `$cmm` problem matcher.
- New `cmm` task type for `tasks.json`.
- `input()` works: what you type in the terminal goes to the program, with or without a folder open.
- New settings: `cmm.compilerPath`, `cmm.friendlyErrors`, `cmm.run.maxSteps`, `cmm.transpile.openOutput`.
- Restricted Mode: highlighting and snippets keep working, and the compiler commands are turned off until the folder is trusted.

## 0.2.0

- 24 snippets: program skeleton, `main`, functions, `let`/`mut`/`const`, `if`/`else`, `while`, `do`-`while`, `for`, `for`-`in`, `switch`/`case`, `struct`, `print`, reading an int from input, `list`/`array`/`map`/`set`, and block comments. Each one expands to code that passes `cmm check`.

## 0.1.0

First packaged release.

- Syntax highlighting for `.cmm` files, including `/* */` block comments, reserved words, `->` and correct colouring of `==`.
- Language configuration: comments, brackets, auto-closing pairs and indentation.
- 3D C-- file icon for `.cmm` files, plus an optional "C-- File Icons" icon theme that only changes `.cmm` files.
- macOS Finder icon stamping is now opt-in through `cmm.macos.stampFinderIcons`, and the command shows in the Command Palette.
