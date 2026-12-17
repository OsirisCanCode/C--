title: Get started
summary: Run C-- in your browser in seconds, or install it on your computer.
---

## Try it in your browser

You do not need to install anything to start. The whole C-- compiler runs inside your browser.

- Open the [playground](/playground), write a program and press **Run**.
- Or start the free [course](/learn): short lessons with problems that are checked for you.

## Install it on your computer

C-- needs [Python](https://www.python.org/downloads/) 3.10 or newer and has no other dependencies. Download C-- and install the `cmm` command:

```sh
git clone https://github.com/ronitmexson2924/C--.git
cd C--
python3 -m pip install -e .
```

Check that it worked:

```sh
cmm --version
```

You should see `cmm 0.2.0`. If your computer cannot find `cmm`, run `python3 -m cmm --version` from inside the `C--` folder instead; it does the same thing.

## Write your first program

Save this as `hello.cmm`:

```cmm hello.cmm
module hello;

fn main() {
    let name = "world";
    print("Hello, " + name + "!");
}
```
```output
Hello, world!
```

Then run it:

```sh
cmm run hello.cmm
```

## Build a native program

C-- can turn your program into standard C, so you can build a fast program that runs without Python. The C code keeps every safety check.

```sh
cmm transpile hello.cmm -o hello.c
cc -std=c99 -O2 hello.c -o hello -lm
./hello
```

## Editor support

The repository includes a Visual Studio Code extension with syntax highlighting and file icons for `.cmm` files, in `extensions/cmm-lang`. Copy that folder into your VS Code extensions folder (`~/.vscode/extensions` on macOS and Linux, `%USERPROFILE%\.vscode\extensions` on Windows) and restart VS Code.

## Where to go next

- Read [The C-- Handbook](/handbook), the whole language in plain words.
- Browse ready-made [examples](/examples) and open any of them in the playground.
- Practise with the [course](/learn).
