title: Welcome to C--
summary: What C-- is, why it exists, and how to use this handbook.
---

C-- (say "C minus minus") is a programming language. You write instructions in a text file, and the computer follows them, one step at a time. This handbook teaches the whole language in plain words. You do not need to know any other language first.

## Why C-- exists

C is one of the most important programming languages ever made. It is fast and simple, and much of the software you use every day is written in it. But C lets you make mistakes that are very hard to see. A program can read memory it should not touch, use a value that was never set, or quietly turn a huge number into a wrong one. These mistakes cause crashes and security holes.

C-- keeps C's clear, step-by-step style and **removes the features that cause those mistakes**. There is nothing to remember and nothing to switch on: the dangerous features simply do not exist.

| In C you can... | In C-- |
| --- | --- |
| Use a pointer that points nowhere (`NULL`) | There are no pointers and no null |
| Read a variable before giving it a value | Every variable gets a value when it is made |
| Read past the end of an array | Every index is checked; a bad one stops the program with a clear message |
| Overflow a number without noticing | Overflow stops the program with a clear message |
| Change a value by accident | Values are read-only unless you write `mut` |

## A first look

Here is a complete C-- program. On the web version of this handbook, press **Run** under any example to try it.

```cmm hello.cmm
module hello;

fn main() {
    print("Hello, world!");
}
```
```output
Hello, world!
```

Every program starts with `module` and a name, and the work happens inside `fn main()`. The next chapter explains each part.

## When something goes wrong

C-- tries hard to be helpful when your program has a mistake. Instead of a cryptic code, it tells you where the problem is, what went wrong, and how to fix it:

```cmm-error typo.cmm
module typo;

fn main() {
    let total = 10;
    print(totl);
}
```

## How to use this handbook

- Read the chapters in order the first time. Each one builds on the last.
- Run every example. Change it, break it, run it again. That is how programming sticks.
- Use the [Quick reference](/handbook/quick-reference) chapter later, when you just need to look something up.
- Want practice with graded problems? Take the free [course](/learn) alongside this handbook.

> You can run C-- without installing anything, in the [playground](/playground). To run it on your own computer, see [Running and compiling](/handbook/tools).
