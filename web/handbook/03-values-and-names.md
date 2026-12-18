title: Values and names
summary: The four basic types, giving values names with let and mut, and why values are read-only by default.
---

## Four kinds of values

Every value in C-- has a **type** that says what kind of thing it is.

| Type | What it holds | Examples |
| --- | --- | --- |
| `int` | Whole numbers, positive or negative | `0`, `42`, `-7` |
| `float` | Numbers with a decimal point | `3.14`, `0.5`, `-2.0` |
| `bool` | True or false | `true`, `false` |
| `string` | Text | `"hello"`, `"C--"` |

## Giving a value a name

Use `let` to give a value a name. After that, you can use the name anywhere you would use the value.

```cmm names.cmm
module names;

fn main() {
    let name = "Ada";
    let age = 36;
    print(name);
    print(age + 1);
}
```
```output
Ada
37
```

C-- works out the type from the value, so you do not have to write it. `age` is an `int` because `36` is a whole number.

## Values that change: mut

A name made with `let` can never change. This is on purpose: most values in a program should stay the same, and a value that changes by accident is a common bug. When you do want a value to change, make it with `mut`:

```cmm counter.cmm
module counter;

fn main() {
    mut score = 0;
    score = score + 10;
    score += 5;
    print(score);
}
```
```output
15
```

`score += 5` is a short way to write `score = score + 5`. The same works for `-=`, `*=`, `/=` and `%=`.

If you try to change a `let` value, C-- stops and tells you how to fix it:

```cmm-error read-only.cmm
module oops;

fn main() {
    let count = 0;
    count = 1;
}
```

## Every name needs a value

In C-- you cannot make a name without giving it a value. This removes a whole family of bugs where a program reads a variable that was never set.

```cmm-error no-value.cmm
module oops;

fn main() {
    let total;
    print(total);
}
```

## A name keeps its type

Once a name holds an `int`, it always holds an `int`. You cannot put text into it later.

```cmm-error wrong-type.cmm
module oops;

fn main() {
    mut level = 1;
    level = "high";
}
```

## Choosing good names

Names can use letters, digits and underscores, and must not start with a digit. Pick names that say what the value means: `total_price` is better than `tp`.

> Use `let` unless you know the value must change. It makes programs easier to read, because you can trust that a `let` value is the same everywhere.
