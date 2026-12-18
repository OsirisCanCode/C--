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
git clone https://github.com/OsirisCanCode/C--.git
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

Install **C-- Language & File Icons** from the [Visual Studio Marketplace](https://marketplace.visualstudio.com/items?itemName=ronitmexson.cmm-lang). In VS Code, open the Extensions view (`Cmd+Shift+X` on macOS, `Ctrl+Shift+X` on Windows and Linux), search for **C--** and click **Install**. Or run this in a terminal:

```sh
code --install-extension ronitmexson.cmm-lang
```

The extension gives `.cmm` files:

- syntax highlighting and the C-- file icon;
- snippets: type `fn`, `for` or `switch` and press `Tab`;
- **Run**, **Check** and **Transpile to C** commands (with a ▶ button in the editor), which use the `cmm` command you installed above;
- errors in the Problems panel, so you can click one to jump to its line.

If you copied `extensions/cmm-lang` into your extensions folder by hand before, delete that copy so VS Code does not load the extension twice.

## Where to go next

- Read [The C-- Handbook](/handbook), the whole language in plain words.
- Browse ready-made [examples](/examples) and open any of them in the playground.
- Practise with the [course](/learn).
