title: Numbers and maths
summary: Arithmetic, how division works, mixing whole and decimal numbers, and the checks that keep maths honest.
---

## The arithmetic operators

| Operator | Meaning | Example | Result |
| --- | --- | --- | --- |
| `+` | add | `7 + 2` | `9` |
| `-` | subtract | `7 - 2` | `5` |
| `*` | multiply | `7 * 2` | `14` |
| `/` | divide | `7 / 2` | `3` |
| `%` | remainder | `7 % 2` | `1` |

Multiplication, division and remainder happen before addition and subtraction, just like in school maths. Use parentheses to change the order.

```cmm order-of-operations.cmm
module maths;

fn main() {
    print(2 + 3 * 4);
    print((2 + 3) * 4);
}
```
```output
14
20
```

## Dividing whole numbers

When both numbers are whole (`int`), division gives a whole answer and drops the rest. `%` gives you the part that was dropped.

```cmm division.cmm
module division;

fn main() {
    print(17 / 5);
    print(17 % 5);
    print(-7 / 2);
}
```
```output
3
2
-3
```

Division always rounds toward zero, so `-7 / 2` is `-3`, not `-4`.

## Decimal numbers

If either number is a `float`, the answer is a `float`.

```cmm decimals.cmm
module decimals;

fn main() {
    print(7.0 / 2.0);
    print(10 + 2.5);
    print(1.0 / 3.0);
}
```
```output
3.5
12.5
0.3333333333333333
```

## Converting between number types

C-- never changes a number's type behind your back. Use these functions when you want to:

| Function | What it does | Example | Result |
| --- | --- | --- | --- |
| `to_float(x)` | whole number to decimal | `to_float(3)` | `3.0` |
| `to_int(x)` | decimal to whole number, dropping the fraction | `to_int(3.9)` | `3` |
| `floor(x)` | round a decimal down | `floor(3.9)` | `3` |
| `ceil(x)` | round a decimal up | `ceil(3.1)` | `4` |
| `str(x)` | any value to text | `str(42)` | `"42"` |

## Useful maths functions

```cmm math-functions.cmm
module mathfns;

fn main() {
    print(abs(-12));
    print(min(4, 9));
    print(max(4, 9));
    print(pow(2, 10));
    print(sqrt(81.0));
}
```
```output
12
4
9
1024
9.0
```

## Numbers that are too big

An `int` can hold numbers up to about nine quintillion (9,223,372,036,854,775,807). In C, going past the limit silently wraps around to a wrong, negative number. In C-- the program stops and tells you:

```cmm-error overflow.cmm
module big;

fn main() {
    let big = 9223372036854775807;
    print(big + 1);
}
```

## Dividing by zero

Dividing by zero has no answer, so C-- stops instead of guessing:

```cmm-error divide-by-zero.cmm
module zero;

fn main() {
    let people = 0;
    print(100 / people);
}
```

> A program that stops with a clear message is much easier to fix than one that keeps running with a wrong number.
