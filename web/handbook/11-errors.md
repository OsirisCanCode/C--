title: Reading error messages
summary: How to read a C-- error message, the four kinds of errors, and the mistakes everyone makes.
---

Every programmer makes mistakes all day long. What matters is finding them quickly. C-- is designed to make that easy.

## The parts of an error message

```cmm-error anatomy.cmm
module anatomy;

fn main() {
    let price = 20;
    print(prise * 2);
}
```

Read it from the top:

1. **Where:** the file name, then the line and the column, like `anatomy.cmm:5:11`.
2. **What kind:** a syntax, semantic or runtime error (see below), and a short description.
3. **The line itself**, with `^` marks under the exact spot.
4. **What went wrong**, in plain words.
5. **How to fix**, often with the corrected code. When you mistype a name, C-- suggests the name you probably meant.

## The four kinds of errors

| Kind | When it happens | Example |
| --- | --- | --- |
| Lexical | A character or word C-- cannot read at all | `let p = &x;` |
| Syntax | The words are fine but in the wrong shape | a missing `;` or `}` |
| Semantic | The shape is fine but the meaning is not | using a name that does not exist |
| Runtime | The program starts, then hits something impossible | dividing by zero |

Lexical, syntax and semantic errors are found **before** the program runs, so none of it runs. Runtime errors stop the program at the line that failed, after printing whatever came before.

## Mistakes C-- catches for you

### Using a pointer

C-- has no pointers, so C's `&` and `*` tricks are not part of the language:

```cmm-error pointer.cmm
module oops;

fn main() {
    let x = 5;
    let p = &x;
}
```

### Treating a number as true or false

```cmm-error condition.cmm
module oops;

fn main() {
    let n = 1;
    if (n) {
        print("yes");
    }
}
```

### Mixing types

```cmm-error mixing.cmm
module oops;

fn main() {
    let count = 3;
    print("items: " + count);
}
```

Use `str(count)` to turn the number into text first.

### Using ++

C-- has no `++` or `--` operators; write `i += 1` instead. One clear way to do each thing keeps programs easy to read.

```cmm-error plus-plus.cmm
module oops;

fn main() {
    mut i = 0;
    i++;
}
```

## A habit that helps

When you see an error, fix only the **first** one, then run again. Later errors are often caused by the first one and disappear once it is fixed.

> Each message has a code, like `E001` or `R002`. You can look up any code in the [error reference](https://github.com/ronitmexson2924/C--/blob/main/docs/errors.md) on GitHub.
