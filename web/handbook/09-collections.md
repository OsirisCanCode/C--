title: Collections
summary: Keeping many values together with arrays, lists, stacks, queues, maps and sets.
---

A **collection** holds many values under one name. Every item in a collection has the same type.

| Collection | Use it when | Make one |
| --- | --- | --- |
| `array` | the number of items is fixed | `[1, 2, 3]` or `array<int>(5, 0)` |
| `list` | items come and go | `list<int>()` |
| `stack` | the last item added is the first one out | `stack<int>()` |
| `queue` | the first item added is the first one out | `queue<string>()` |
| `map` | you look values up by a key, like a dictionary | `map<string, int>()` |
| `set` | you only care whether something is present | `set<string>()` |

## Arrays and lists

Both keep items in order and use positions starting at 0. An array has a fixed size; a list can grow and shrink.

```cmm arrays-lists.cmm
module lists;

fn main() {
    mut days = array<int>(3, 0);
    days[0] = 12;
    days[2] = 7;
    print(days);

    mut todo = list<string>();
    todo.push("write");
    todo.push("test");
    todo.push("ship");
    print(todo.len());
    print(todo[1]);
    let last = todo.pop();
    print(last);
    print(todo);
}
```
```output
[12, 0, 7]
3
test
ship
["write", "test"]
```

Useful list tools: `push(x)` adds to the end, `pop()` removes from the end, `insert(i, x)` and `remove(i)` work at a position, `contains(x)`, `index_of(x)`, `sort()`, `reverse()`, `len()`, `is_empty()` and `clear()`.

## Every position is checked

Asking for a position that does not exist stops the program with a clear message. In C, the same mistake quietly reads whatever memory comes next.

```cmm-error out-of-range.cmm
module oops;

fn main() {
    let scores = [90, 85, 70];
    print(scores[3]);
}
```

## Stacks and queues

A stack is like a pile of plates: you add and take from the top. A queue is like a line at a shop: people join at the back and leave from the front.

```cmm stack-queue.cmm
module lines;

fn main() {
    mut plates = stack<string>();
    plates.push("red");
    plates.push("blue");
    print(plates.pop());

    mut line = queue<string>();
    line.enqueue("Ana");
    line.enqueue("Ben");
    print(line.dequeue());
    print(line.peek());
}
```
```output
blue
Ana
Ben
```

## Maps: look things up by key

A map stores pairs: a **key** and its **value**. Use the key in square brackets to set or read the value.

```cmm map.cmm
module stock;

fn main() {
    mut stock = map<string, int>();
    stock["apples"] = 3;
    stock["pears"] = 5;
    stock["apples"] += 2;
    print(stock["apples"]);
    print(stock.contains("plums"));
    print(stock.get_or("plums", 0));
    for (fruit in stock) {
        print(fruit + ": " + str(stock[fruit]));
    }
}
```
```output
5
false
0
apples: 5
pears: 5
```

Reading a key that is not there stops the program, so check with `contains` or use `get_or(key, fallback)`. Other tools: `put`, `remove`, `keys()`, `values()`, `len()`.

## Sets: is it there?

A set keeps each value at most once, and answers "is this in here?" quickly.

```cmm set.cmm
module visitors;

fn main() {
    mut seen = set<string>();
    seen.add("ana");
    seen.add("ben");
    seen.add("ana");
    print(seen.len());
    print(seen.contains("ben"));
}
```
```output
2
true
```

## Collections inside collections

Collections can hold other collections, like a grid made of rows:

```cmm grid.cmm
module grid;

fn main() {
    mut grid = array<array<int>>(2, array<int>(3, 0));
    grid[1][2] = 7;
    print(grid);
}
```
```output
[[0, 0, 0], [0, 0, 7]]
```

## Copies, not shared data

When you assign a collection to a new name, you get a copy. Changing one never changes the other. In many languages two names can secretly point at the same data; in C-- they cannot.

```cmm copy.cmm
module copy;

fn main() {
    mut a = list<int>();
    a.push(1);
    mut b = a;
    b.push(2);
    print(a);
    print(b);
}
```
```output
[1]
[1, 2]
```
