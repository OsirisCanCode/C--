title: Working with text
summary: Strings, joining text, the most useful string tools, and reading what the user types.
---

## Strings

Text in C-- is a `string`, written between double quotes. Use `+` to join strings, and `str(...)` to turn any value into text first.

```cmm join.cmm
module join;

fn main() {
    let first = "Ada";
    let last = "Lovelace";
    let born = 1815;
    print(first + " " + last);
    print(first + " was born in " + str(born));
}
```
```output
Ada Lovelace
Ada was born in 1815
```

Inside quotes, `\n` starts a new line, `\t` adds a tab, `\"` writes a quote mark and `\\` writes a backslash.

## Letters and length

`.len()` gives the number of characters, and `text[i]` gives the character at position `i`. Positions start at 0.

```cmm letters.cmm
module letters;

fn main() {
    let word = "kite";
    print(word.len());
    print(word[0]);
    print(word[3]);
}
```
```output
4
k
e
```

Strings never change. Tools like `upper()` give you a **new** string and leave the original as it was.

## Handy string tools

```cmm string-tools.cmm
module tools;

fn main() {
    let line = "  Hello, C-- world  ";
    let clean = line.trim();
    print(clean);
    print(clean.upper());
    print(clean.lower());
    print(clean.contains("C--"));
    print(clean.find("world"));
    print(clean.replace("world", "friends"));
    print(clean.substring(0, 5));
    print(clean.starts_with("Hello"));
}
```
```output
Hello, C-- world
HELLO, C-- WORLD
hello, c-- world
true
11
Hello, C-- friends
Hello
true
```

## Splitting text into pieces

`split(sep)` cuts a string wherever `sep` appears. `words()` splits on any run of spaces, which is perfect for reading numbers typed on one line. `join(parts, sep)` puts pieces back together.

```cmm split.cmm
module split;

fn main() {
    let csv = "red,green,blue";
    let colours = csv.split(",");
    print(colours);
    print(colours.len());
    print(join(colours, " | "));
    mut sum = 0;
    for (w in "10 20 30".words()) {
        sum += parse_int(w);
    }
    print(sum);
}
```
```output
["red", "green", "blue"]
3
red | green | blue
60
```

## Reading input

`input()` waits for the user to type a line and gives it back as a string. Turn it into a number with `parse_int` or `parse_float`.

```cmm ask.cmm
module ask;

fn main() {
    let name = input();
    let age = parse_int(input());
    print("Hi " + name + ", next year you will be " + str(age + 1));
}
```
```input
Sam
29
```
```output
Hi Sam, next year you will be 30
```

In the playground, type your input in the input box before you press Run. On your computer, type it when the program waits, or feed it from a file.

## Characters and their codes

Every character has a number. `ord` gives a character's number and `chr` turns a number back into a character. This is handy for simple ciphers and counting letters.

```cmm codes.cmm
module codes;

fn main() {
    print(ord("A"));
    print(chr(66));
    print(chr(ord("a") + 2));
}
```
```output
65
B
c
```

> If text you expected to be a number is not one, `parse_int` stops the program and shows you exactly which text could not be read.
