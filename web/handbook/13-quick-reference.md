title: Quick reference
summary: Everything in one place: keywords, types, operators, built-in functions and collection tools.
---

## Program shape

```cmm skeleton.cmm
module my_program;

const LIMIT = 10;

struct Pair {
    left: int,
    right: int,
}

fn add(a: int, b: int) -> int {
    return a + b;
}

fn main() {
    let p = Pair { left: 2, right: 3 };
    print(add(p.left, p.right) * LIMIT);
}
```
```output
50
```

## Keywords

| Keyword | Used for |
| --- | --- |
| `module` | naming the program (first line) |
| `fn`, `return` | defining functions and returning a result |
| `let`, `mut` | making a read-only or a changeable name |
| `const` | a fixed value for the whole program |
| `struct` | defining a record type |
| `if`, `else`, `switch`, `case`, `default` | making decisions |
| `while`, `do`, `for`, `in`, `break`, `continue` | loops |
| `true`, `false` | the two `bool` values |

## Types

| Type | Holds |
| --- | --- |
| `int` | whole numbers (64-bit) |
| `float` | decimal numbers (64-bit) |
| `bool` | `true` or `false` |
| `string` | text |
| `array<T>`, `list<T>`, `stack<T>`, `queue<T>`, `set<T>` | collections of `T` |
| `map<K, V>` | values of type `V` looked up by keys of type `K` |

## Operators, highest priority first

| Operators | Meaning |
| --- | --- |
| `( )` | grouping |
| `!` `-` | not, negative |
| `*` `/` `%` | multiply, divide, remainder |
| `+` `-` | add (or join text), subtract |
| `<` `<=` `>` `>=` | compare |
| `==` `!=` | equal, not equal |
| `&&` | and |
| `\|\|` | or |

Assignments: `=`, `+=`, `-=`, `*=`, `/=`, `%=`. They are statements, so they cannot be used inside an expression.

## Built-in functions

| Function | What it gives back |
| --- | --- |
| `print(x)` | shows `x` and starts a new line |
| `input()` | the next line typed by the user |
| `parse_int(s)`, `parse_float(s)` | the number written in text `s` |
| `str(x)` | `x` as text |
| `to_int(x)`, `to_float(x)` | a number converted to the other number type |
| `floor(x)`, `ceil(x)` | a decimal rounded down or up, as a whole number |
| `abs(x)`, `min(a, b)`, `max(a, b)` | distance from zero, the smaller, the larger |
| `pow(a, b)`, `sqrt(x)` | `a` to the power `b`, square root |
| `ord(c)`, `chr(n)` | a character's number, the character for a number |
| `join(parts, sep)` | a list of strings joined with `sep` between |

## Collection and string tools

| On | Tools |
| --- | --- |
| `string` | `len`, `contains`, `find`, `starts_with`, `ends_with`, `substring`, `upper`, `lower`, `trim`, `split`, `words`, `replace` |
| `array` | `len`, `contains`, `index_of`, `sort`, `reverse` |
| `list` | `len`, `is_empty`, `push`, `pop`, `insert`, `remove`, `contains`, `index_of`, `sort`, `reverse`, `clear` |
| `stack` | `push`, `pop`, `peek`, `len`, `is_empty`, `clear` |
| `queue` | `enqueue`, `dequeue`, `peek`, `len`, `is_empty`, `clear` |
| `map` | `put`, `get`, `get_or`, `contains`, `remove`, `keys`, `values`, `len`, `is_empty`, `clear` |
| `set` | `add`, `remove`, `contains`, `to_list`, `len`, `is_empty`, `clear` |

## Words to know

| Word | Meaning |
| --- | --- |
| program | a file of instructions the computer follows |
| value | a piece of data, like `42` or `"hi"` |
| type | the kind of a value: `int`, `string`, and so on |
| variable | a name for a value (made with `let` or `mut`) |
| expression | anything that produces a value, like `2 + 3` |
| statement | one instruction, ending with `;` |
| function | a named block of code you can call |
| parameter | a value a function receives |
| loop | code that repeats |
| index | a position in a collection, starting at 0 |
| compile | check and translate a program before running it |
| transpile | translate a program into another language (here, C) |
