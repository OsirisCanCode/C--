title: Making decisions
summary: Comparing values, combining conditions, and choosing what to do with if, else and switch.
---

## Comparing values

A comparison asks a yes-or-no question and gives back a `bool`: `true` or `false`.

| Operator | Question |
| --- | --- |
| `==` | equal to? |
| `!=` | not equal to? |
| `<` | less than? |
| `<=` | less than or equal to? |
| `>` | greater than? |
| `>=` | greater than or equal to? |

```cmm compare.cmm
module compare;

fn main() {
    print(3 < 5);
    print(3 == 5);
    print("apple" == "apple");
}
```
```output
true
false
true
```

## if and else

`if` runs a block only when its condition is `true`. Add `else` for what to do otherwise, and `else if` to check more cases in order.

```cmm grades.cmm
module grades;

fn main() {
    let score = 82;
    if (score >= 90) {
        print("Grade A");
    } else if (score >= 80) {
        print("Grade B");
    } else {
        print("Keep practising");
    }
}
```
```output
Grade B
```

C-- checks the conditions from top to bottom and runs the first one that is `true`. The rest are skipped.

## Combining conditions

| Operator | Meaning | `true` when |
| --- | --- | --- |
| `&&` | and | both sides are true |
| `\|\|` | or | at least one side is true |
| `!` | not | the value is false |

```cmm combine.cmm
module combine;

fn main() {
    let age = 20;
    let has_ticket = true;
    if (age >= 18 && has_ticket) {
        print("Welcome in");
    }
    if (!has_ticket || age < 18) {
        print("Sorry");
    } else {
        print("Enjoy the show");
    }
}
```
```output
Welcome in
Enjoy the show
```

C-- stops checking as soon as it knows the answer: in `a && b`, if `a` is `false`, `b` is never looked at.

## Conditions must be true or false

In C, the number `1` counts as true and `0` counts as false, which hides bugs. In C-- a condition must be a real `bool`:

```cmm-error number-as-condition.cmm
module oops;

fn main() {
    let items = 3;
    if (items) {
        print("not empty");
    }
}
```

Write the question you mean instead: `if (items > 0)`.

## switch: choosing between many values

When you compare one value against a list of options, `switch` reads more clearly than a long chain of `else if`.

```cmm switch.cmm
module days;

fn main() {
    let day = 3;
    switch (day) {
        case 1: { print("Monday"); }
        case 2: { print("Tuesday"); }
        case 3: { print("Wednesday"); }
        default: { print("Another day"); }
    }
}
```
```output
Wednesday
```

Only the matching case runs. `default` runs when no case matches.

## Constants

For a fixed value that the whole program uses, like a limit or a rate, declare a `const` at the top of the file, outside any function:

```cmm constants.cmm
module shop;

const FREE_SHIPPING_FROM = 50;

fn main() {
    let basket = 64;
    if (basket >= FREE_SHIPPING_FROM) {
        print("Free shipping");
    }
}
```
```output
Free shipping
```
