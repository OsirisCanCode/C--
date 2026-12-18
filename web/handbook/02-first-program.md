title: Your first program
summary: The parts every C-- program has, how to print, and how to leave notes in your code.
---

## The shape of a program

```cmm first.cmm
module first;

fn main() {
    print("I am learning C--.");
    print(2 + 3);
}
```
```output
I am learning C--.
5
```

Let us read it line by line.

- `module first;` names the program. Every file starts with exactly one `module` line.
- `fn main() { ... }` is the **main function**. The program starts at its opening brace `{` and ends at its closing brace `}`.
- `print(...)` shows a value on the screen, then moves to a new line.
- Each instruction ends with a semicolon `;`, like a full stop at the end of a sentence.

## Instructions run in order

The computer runs your instructions from top to bottom, one at a time.

```cmm order.cmm
module order;

fn main() {
    print("one");
    print("two");
    print("three");
}
```
```output
one
two
three
```

## Printing values

`print` can show text, whole numbers, decimal numbers and true/false values.

```cmm printing.cmm
module printing;

fn main() {
    print("text goes in double quotes");
    print(42);
    print(3.5);
    print(true);
}
```
```output
text goes in double quotes
42
3.5
true
```

## Notes for humans: comments

Anything after `//` on a line is a **comment**. The computer ignores it. Comments are notes for people reading your code, including you next month. For longer notes, put text between `/*` and `*/`.

```cmm comments.cmm
module comments;

/* This program shows
   how comments work. */
fn main() {
    // This line is ignored.
    print("Comments are ignored");  // so is this part
}
```
```output
Comments are ignored
```

## Braces are required

Blocks of code always sit inside `{` and `}`, even when they hold a single line. This makes it impossible to misread which lines belong together.

## Common first mistakes

Forgetting a semicolon is the most common one. C-- points straight at it:

```cmm-error missing-semicolon.cmm
module oops;

fn main() {
    print("almost")
}
```

> C-- has no code outside functions. Variables, loops and prints all go inside `fn main()` or another function.
