title: Running and compiling
summary: Running C-- in the browser or on your computer, checking programs, and turning them into C.
---

## In the browser

The quickest way to run C-- is the [playground](/playground). Type a program, press **Run**, and see the output. Nothing to install: the whole compiler runs inside your browser. The playground can also show you how C-- reads your program (**Tokens** and **AST**) and the C code it would produce (**Transpile C99**).

## On your computer

You need Python 3.10 or newer. Download C-- and install the `cmm` command:

```sh
git clone https://github.com/ronitmexson2924/C--.git
cd C--
python3 -m pip install -e .
```

Save a program in a file ending in `.cmm`, then run it:

```sh
cmm run hello.cmm
```

If you would rather not install anything, `python3 -m cmm` works the same way from inside the downloaded folder: `python3 -m cmm run hello.cmm`.

## The commands

| Command | What it does |
| --- | --- |
| `cmm run file.cmm` | Runs the program |
| `cmm check file.cmm` | Finds errors without running anything |
| `cmm transpile file.cmm -o file.c` | Writes the program as C code |
| `cmm tokens file.cmm` | Shows the words (tokens) C-- reads |
| `cmm ast file.cmm` | Shows the program's structure as a tree |

Add `--max-steps 10000` to `cmm run` to stop a program after that many steps; it is a safety net for loops that might never end.

## Feeding input from a file

A program that reads input with `input()` can take it from a file instead of the keyboard:

```sh
cmm run ask.cmm < answers.txt
```

## Turning C-- into C

C-- can rewrite your program as standard C99 code. You can then build it with any C compiler into a fast program that runs on its own, without Python.

```sh
cmm transpile hello.cmm -o hello.c
cc -std=c99 -O2 hello.c -o hello -lm
./hello
```

The C code keeps every C-- safety check: positions are still checked, overflow still stops the program, and the error messages are the same. A program behaves the same way whether you run it with `cmm run` or build it as C.

> The C code is generated for computers to build, not for people to edit. Make your changes in the `.cmm` file and transpile again.
