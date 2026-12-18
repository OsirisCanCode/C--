title: Repeating work
summary: while, do-while, for and for-in loops, and how to leave or skip steps with break and continue.
---

A **loop** runs the same block of code again and again. C-- has four kinds.

## while: repeat while something is true

```cmm countdown.cmm
module countdown;

fn main() {
    mut n = 3;
    while (n > 0) {
        print(n);
        n -= 1;
    }
    print("Liftoff!");
}
```
```output
3
2
1
Liftoff!
```

Before each round, C-- checks the condition. When it becomes `false`, the loop ends and the program carries on below it.

## for: counting loops

A `for` loop puts the three parts of counting on one line: where to start, when to keep going, and how to step.

```cmm for-loop.cmm
module squares;

fn main() {
    for (mut i = 1; i <= 4; i += 1) {
        print(i * i);
    }
}
```
```output
1
4
9
16
```

Read it as: start with `i` at 1; while `i <= 4`, run the block; after each round, add 1 to `i`. The name `i` only exists inside the loop.

## for-in: one item at a time

To visit every item in a collection, use `for (item in collection)`. It also works on the letters of a string.

```cmm for-in.cmm
module total;

fn main() {
    let prices = [4, 8, 15];
    mut total = 0;
    for (p in prices) {
        total += p;
    }
    print(total);
    for (letter in "abc") {
        print(letter);
    }
}
```
```output
27
a
b
c
```

## do-while: run at least once

A `do`-`while` loop runs its block first and checks the condition afterwards, so the block always runs at least once.

```cmm do-while.cmm
module once;

fn main() {
    mut tries = 0;
    do {
        tries += 1;
        print("Trying...");
    } while (tries < 2);
}
```
```output
Trying...
Trying...
```

## break and continue

- `break` leaves the loop straight away.
- `continue` skips the rest of this round and starts the next one.

```cmm break-continue.cmm
module skip;

fn main() {
    for (mut i = 1; i <= 10; i += 1) {
        if (i % 2 == 0) {
            continue;
        }
        if (i > 7) {
            break;
        }
        print(i);
    }
}
```
```output
1
3
5
7
```

## Avoiding off-by-one mistakes

Positions in a collection start at 0, so a collection of 3 items has positions 0, 1 and 2. The loop condition is `i < length`, not `i <= length`. If you get it wrong, C-- stops at the bad position instead of reading garbage:

```cmm-error off-by-one.cmm
module oops;

fn main() {
    let scores = [90, 85, 70];
    for (mut i = 0; i <= scores.len(); i += 1) {
        print(scores[i]);
    }
}
```

> A loop whose condition never becomes `false` runs forever. In the playground and the course, C-- stops a program that runs too long, so you can fix it.
