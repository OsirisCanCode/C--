title: Functions
summary: Packaging code under a name, passing values in, getting a result back, and functions that call themselves.
---

A **function** is a named block of code. You write it once and use it as often as you like. `main` is a function too.

## Writing and calling a function

```cmm greet.cmm
module greet;

fn greet(name: string) {
    print("Hello, " + name + "!");
}

fn main() {
    greet("Ada");
    greet("Grace");
}
```
```output
Hello, Ada!
Hello, Grace!
```

- `fn greet(name: string)` declares a function called `greet` that takes one value, `name`, which must be a `string`.
- Inside the function, `name` holds whatever value was passed in.
- `greet("Ada")` **calls** the function: it runs the function's block with `name` set to `"Ada"`.

Unlike other names, function inputs (called **parameters**) always say their type.

## Giving back a result

To return a value, write its type after `->` and use `return`:

```cmm area.cmm
module area;

fn area(width: int, height: int) -> int {
    return width * height;
}

fn main() {
    let room = area(4, 5);
    print(room);
    print(area(2, 3) + area(1, 1));
}
```
```output
20
7
```

`return` ends the function immediately and hands the value back to whoever called it. A function that promises a result must return one on every path, and C-- checks this for you.

## Functions get their own copy

When you pass a value into a function, the function gets its own copy. Changing the copy never changes the caller's value. This holds for lists and other collections too, so a function can never surprise you by editing your data.

```cmm copies.cmm
module copies;

fn add_bonus(scores: list<int>) -> list<int> {
    mut updated = scores;
    updated.push(100);
    return updated;
}

fn main() {
    mut mine = list<int>();
    mine.push(70);
    let with_bonus = add_bonus(mine);
    print(mine);
    print(with_bonus);
}
```
```output
[70]
[70, 100]
```

## Functions that call themselves

A function may call itself. This is called **recursion**, and it suits problems that contain smaller copies of themselves.

```cmm factorial.cmm
module factorial;

fn factorial(n: int) -> int {
    if (n <= 1) {
        return 1;
    }
    return n * factorial(n - 1);
}

fn main() {
    print(factorial(5));
}
```
```output
120
```

Every recursive function needs a stopping case (here, `n <= 1`). Without one, it would call itself forever; C-- stops it with a clear message when the calls go too deep.

> Small functions with clear names make programs easy to read. If you find yourself copying the same lines twice, turn them into a function.
