title: Structs
summary: Grouping related values into one record with named fields.
---

A **struct** groups a few related values into one record. Each value has a name, called a **field**. Use a struct when several values always travel together, like a point's x and y, or a student's name and score.

## Defining and making a struct

Declare the struct at the top of the file, then make values of it with the struct's name and a value for every field:

```cmm point.cmm
module points;

struct Point {
    x: int,
    y: int,
}

fn main() {
    let start = Point { x: 2, y: 3 };
    print(start);
    print(start.x + start.y);
}
```
```output
Point { x: 2, y: 3 }
5
```

Every field needs a value. Leaving one out is an error, so a struct can never hold an unset field.

## Changing fields

If the struct value was made with `mut`, you can change its fields:

```cmm move.cmm
module move;

struct Point {
    x: int,
    y: int,
}

fn main() {
    mut p = Point { x: 0, y: 0 };
    p.x += 5;
    p.y = -2;
    print(p);
}
```
```output
Point { x: 5, y: -2 }
```

## Structs in collections

Lists of structs are how you model real data, such as a class of students:

```cmm students.cmm
module class;

struct Student {
    name: string,
    score: int,
}

fn main() {
    mut class = list<Student>();
    class.push(Student { name: "Asha", score: 81 });
    class.push(Student { name: "Ben", score: 95 });
    mut best = class[0];
    for (s in class) {
        if (s.score > best.score) {
            best = s;
        }
    }
    print(best.name + " has the top score: " + str(best.score));
}
```
```output
Ben has the top score: 95
```

## Structs are copied too

Like every value in C--, a struct is copied when you give it a new name or pass it to a function. Changing the copy leaves the original alone.

```cmm struct-copy.cmm
module copy;

struct Point {
    x: int,
    y: int,
}

fn main() {
    let a = Point { x: 1, y: 1 };
    mut b = a;
    b.x = 99;
    print(a);
    print(b);
}
```
```output
Point { x: 1, y: 1 }
Point { x: 99, y: 1 }
```
