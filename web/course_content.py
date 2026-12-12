"""The C-- course: two tracks of lessons with runnable examples and graded exercises.

Every lesson is plain data so the server can render it as a real HTML page
(readable without JavaScript, indexable) and the grader can check exercises.
tests/test_course.py runs every example and every exercise solution through
the real interpreter, so the course can never drift from the language.

Inline markup inside text: `code` and **bold**. Nothing else.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass(frozen=True)
class Block:
    kind: str                 # "p" | "h" | "code" | "note" | "diag" | "list"
    text: str = ""            # paragraph / heading / note text; code source
    items: tuple = ()         # list items
    output: str = ""          # expected output shown under a runnable example
    file: str = ""            # file name shown on code blocks
    run: bool = True          # code blocks: runnable in place
    stdin: str = ""           # code blocks: input fed when run


@dataclass(frozen=True)
class Test:
    stdin: str
    expected: str
    label: str = ""


@dataclass(frozen=True)
class Exercise:
    id: str
    title: str
    prompt: str
    starter: str
    solution: str
    tests: tuple
    hints: tuple = ()


@dataclass(frozen=True)
class Lesson:
    slug: str
    title: str
    minutes: int
    summary: str
    goals: tuple
    parts: tuple              # new keywords / built-ins this lesson introduces
    blocks: tuple
    exercises: tuple


@dataclass(frozen=True)
class Unit:
    title: str
    lessons: tuple


@dataclass(frozen=True)
class Track:
    slug: str
    title: str
    kicker: str
    summary: str
    audience: str
    units: tuple

    def lessons(self) -> List[Lesson]:
        return [lesson for unit in self.units for lesson in unit.lessons]


def P(text: str) -> Block:
    return Block("p", text)


def H(text: str) -> Block:
    return Block("h", text)


def Note(text: str) -> Block:
    return Block("note", text)


def L(*items: str) -> Block:
    return Block("list", items=tuple(items))


def Code(source: str, output: str = "", file: str = "example.cmm", stdin: str = "", run: bool = True) -> Block:
    return Block("code", text=_src(source), output=output, file=file, stdin=stdin, run=run)


def Diag(source: str, file: str = "mistake.cmm") -> Block:
    """A program that is meant to fail: the page shows the real diagnostic."""
    return Block("diag", text=_src(source), file=file)


def _src(text: str) -> str:
    lines = text.strip("\n").splitlines()
    return "\n".join(lines) + "\n"


def Ex(id: str, title: str, prompt: str, starter: str, solution: str, tests, hints=()) -> Exercise:
    return Exercise(id, title, prompt, _src(starter), _src(solution),
                    tuple(Test(*t) if isinstance(t, tuple) else t for t in tests), tuple(hints))


# ===========================================================================
# Track 1: Foundations
# ===========================================================================

F1 = Lesson(
    slug="first-program",
    title="Your first program",
    minutes=8,
    summary="Write, run and read a complete C-- program.",
    goals=("Know the parts every program has", "Print text and numbers", "Read your first compiler message"),
    parts=("module", "fn main", "print"),
    blocks=(
        P("Every C-- program lives in one file ending in `.cmm`. It starts by naming itself with `module`, and it "
          "runs from a function called `main`. Here is a whole program:"),
        Code("""
module hello; // [[1]]

fn main() { // [[2]]
    print("Hello, world!"); // [[3]]
}
""", "Hello, world!\n", file="hello.cmm"),
        P("Press **Run** to execute it. [[1]] The program names itself on the first line. [[2]] Everything it "
          "does sits between the braces of `fn main()`. [[3]] Every statement ends with a semicolon."),
        H("Printing more than text"),
        P("`print` writes one value and then moves to a new line. It accepts text in double quotes, numbers, "
          "and `true` or `false`."),
        Code("""
module numbers;

fn main() {
    print("Two plus two is:");
    print(2 + 2);
    print(3.5);
    print(true);
}
""", "Two plus two is:\n4\n3.5\ntrue\n"),
        H("When something is wrong"),
        P("C-- checks your program before it runs. If something is wrong, it stops and explains exactly where and "
          "why. Run this one, which forgot a semicolon:"),
        Diag("""
module oops;

fn main() {
    print("missing semicolon")
}
"""),
        Note("Read the whole message, not just the first line. **what went wrong** and **how to fix** are written "
             "for you, and the caret `^` points at the exact spot."),
    ),
    exercises=(
        Ex("greeting", "Say hello",
           "Write a program that prints `Hello, C--!` on the first line and `I am learning.` on the second.",
           """
module greeting;

fn main() {
    // print two lines here
}
""", """
module greeting;

fn main() {
    print("Hello, C--!");
    print("I am learning.");
}
""", [("", "Hello, C--!\nI am learning.\n", "prints both lines")],
           ("You need two `print` statements.", "Each `print` ends with a semicolon.")),
    ),
)

F2 = Lesson(
    slug="values-and-types",
    title="Values, names and types",
    minutes=12,
    summary="Give values names with `let`, and meet the four basic types.",
    goals=("Name values with `let`", "Know int, float, bool and string", "Understand why types never mix silently"),
    parts=("let", "int", "float", "bool", "string"),
    blocks=(
        P("A program works with values. To reuse a value, give it a name with `let`:"),
        Code("""
module values;

fn main() {
    let year = 2025;
    let price = 4.75;
    let ready = true;
    let city = "Vellore";
    print(city);
    print(year);
}
""", "Vellore\n2025\n"),
        P("Every value has a **type**. C-- has four basic ones:"),
        L("`int`: whole numbers like `42` or `-7`, from about minus nine quintillion to plus nine quintillion.",
          "`float`: numbers with a decimal point like `3.14` or `0.5`. A float always has a digit on both sides of the dot.",
          "`bool`: exactly `true` or `false`.",
          "`string`: text in double quotes, like `\"hello\"`."),
        P("You never write the type yourself when you use `let`: C-- works it out from the value. But the type is "
          "fixed from then on, and C-- never quietly converts one type into another."),
        H("Every name needs a value"),
        P("In C there are variables that hold garbage until you set them. In C-- that cannot happen: a name is "
          "always created together with its value. `let x;` is simply not a valid program."),
        H("Types do not mix"),
        Diag("""
module mix;

fn main() {
    let count = 3;
    let label = "items";
    print(label + count);
}
"""),
        P("Joining text with `+` works only when both sides are strings. To turn a number into text, use `str`:"),
        Code("""
module joined;

fn main() {
    let count = 3;
    print("items: " + str(count));
}
""", "items: 3\n"),
    ),
    exercises=(
        Ex("profile", "A tiny profile",
           "Create names `name` (the string `Ada`) and `age` (the int `36`). Print `Ada is 36 years old.` using both names.",
           """
module profile;

fn main() {
    let name = "Ada";
    // create age, then print the sentence
}
""", """
module profile;

fn main() {
    let name = "Ada";
    let age = 36;
    print(name + " is " + str(age) + " years old.");
}
""", [("", "Ada is 36 years old.\n", "prints the sentence")],
           ("Use `str(age)` to turn the number into text.", "Mind the spaces around `is` and before `years`.")),
    ),
)

F3 = Lesson(
    slug="changing-values",
    title="Values that change",
    minutes=10,
    summary="Use `mut` for values that change, and update them with `=`, `+=` and friends.",
    goals=("Know when to use `mut` instead of `let`", "Update a value in place", "Read the immutability message"),
    parts=("mut", "=", "+=", "-=", "*="),
    blocks=(
        P("Names made with `let` can never change. That is on purpose: most values in a program should not change, "
          "and when they cannot, a whole family of bugs disappears."),
        Diag("""
module fixed;

fn main() {
    let score = 10;
    score = 20;
}
"""),
        P("When a value really does need to change, such as a counter or a running total, say so with `mut`:"),
        Code("""
module counter;

fn main() {
    mut score = 10;
    score = 20;
    score += 5;
    score *= 2;
    print(score);
}
""", "50\n"),
        P("`score += 5` is a short way to write `score = score + 5`. The same works for `-=`, `*=`, `/=` and `%=`."),
        Note("A good habit: start with `let`. Change it to `mut` only when the compiler tells you that you need to."),
    ),
    exercises=(
        Ex("wallet", "Track a wallet",
           "Start a wallet at `100`. Spend `30`, then earn `45`, then double it. Print the final amount.",
           """
module wallet;

fn main() {
    // start at 100, spend 30, earn 45, double it
}
""", """
module wallet;

fn main() {
    mut wallet = 100;
    wallet -= 30;
    wallet += 45;
    wallet *= 2;
    print(wallet);
}
""", [("", "230\n", "final amount")],
           ("The wallet changes, so declare it with `mut`.", "(100 - 30 + 45) * 2 = 230.")),
    ),
)

F4 = Lesson(
    slug="arithmetic",
    title="Arithmetic you can trust",
    minutes=12,
    summary="Integer and float math, and the checks that keep it honest.",
    goals=("Know how `/` and `%` work on ints", "Mix ints and floats safely", "See overflow and division by zero caught"),
    parts=("+ - * / %", "to_float", "to_int"),
    blocks=(
        P("Integer division keeps only the whole part, rounding toward zero. `%` gives the remainder."),
        Code("""
module ints;

fn main() {
    print(17 / 5);
    print(17 % 5);
    print(-17 / 5);
    print(17.0 / 5.0);
}
""", "3\n2\n-3\n3.4\n"),
        P("When an int meets a float in one calculation, the int is widened to a float, so `2 * 1.5` is `3.0`. "
          "Going the other way is never automatic: `to_int` drops the fraction on purpose."),
        Code("""
module convert;

fn main() {
    let half = to_float(7) / 2.0;
    print(half);
    print(to_int(half));
}
""", "3.5\n3\n"),
        H("Mistakes that stop the program"),
        P("In C, a number that grows too large silently wraps around, and dividing by zero is undefined. In C-- "
          "both stop the program with a clear runtime error, so a wrong answer can never sneak through."),
        Diag("""
module crash;

fn main() {
    let people = 0;
    let share = 120 / people;
    print(share);
}
"""),
    ),
    exercises=(
        Ex("minutes", "Minutes to hours",
           "A film is `135` minutes long. Print it as hours and minutes on two lines: `2` and then `15`.",
           """
module minutes;

fn main() {
    let total = 135;
    // print hours, then the remaining minutes
}
""", """
module minutes;

fn main() {
    let total = 135;
    print(total / 60);
    print(total % 60);
}
""", [("", "2\n15\n", "hours and minutes")],
           ("Integer division by 60 gives the hours.", "The remainder `%` 60 gives the minutes left over.")),
        Ex("average", "An honest average",
           "Print the average of `7`, `8` and `10` as a float: `8.333333333333334`.",
           """
module average;

fn main() {
    let sum = 7 + 8 + 10;
    // print the average as a float
}
""", """
module average;

fn main() {
    let sum = 7 + 8 + 10;
    print(to_float(sum) / 3.0);
}
""", [("", "8.333333333333334\n", "float average")],
           ("`sum / 3` would be integer division.", "Convert with `to_float(sum)` first.")),
    ),
)

F5 = Lesson(
    slug="decisions",
    title="Making decisions",
    minutes=12,
    summary="Choose what runs with `if`, `else if` and `else`.",
    goals=("Write conditions with comparison operators", "Combine them with `&&`, `||` and `!`", "Know why conditions must be bool"),
    parts=("if", "else", "== != < <= > >=", "&& || !"),
    blocks=(
        P("`if` runs a block only when its condition is `true`. Add `else if` and `else` to handle the other cases:"),
        Code("""
module weather;

fn main() {
    let temperature = 31;
    if (temperature > 30) {
        print("Hot");
    } else if (temperature > 18) {
        print("Pleasant");
    } else {
        print("Cold");
    }
}
""", "Hot\n"),
        P("Change `31` to `20`, then to `5`, and run it again each time."),
        H("Combining conditions"),
        P("`&&` means and, `||` means or, and `!` means not. Both `&&` and `||` stop early: if the left side "
          "already decides the answer, the right side is never evaluated."),
        Code("""
module ticket;

fn main() {
    let age = 15;
    let with_parent = true;
    if (age >= 18 || with_parent) {
        print("Allowed in");
    }
    if (!(age >= 18)) {
        print("Under 18");
    }
}
""", "Allowed in\nUnder 18\n"),
        H("Conditions are always bool"),
        P("Some languages treat `0` as false and any other number as true. C-- does not guess: a condition must "
          "be a real `bool`."),
        Diag("""
module truthy;

fn main() {
    let items = 3;
    if (items) {
        print("not empty");
    }
}
"""),
    ),
    exercises=(
        Ex("grade", "Letter grade",
           "Read a score (an int) from input. Print `A` for 90 and above, `B` for 75 to 89, `C` for 50 to 74, and `F` below 50.",
           """
module grade;

fn main() {
    let score = parse_int(input());
    // print the letter grade
}
""", """
module grade;

fn main() {
    let score = parse_int(input());
    if (score >= 90) {
        print("A");
    } else if (score >= 75) {
        print("B");
    } else if (score >= 50) {
        print("C");
    } else {
        print("F");
    }
}
""", [("95\n", "A\n", "score 95"), ("75\n", "B\n", "boundary 75"), ("50\n", "C\n", "boundary 50"), ("12\n", "F\n", "score 12")],
           ("Check the highest grade first.", "`input()` reads a line of text; `parse_int` turns it into an int.")),
    ),
)

F6 = Lesson(
    slug="loops",
    title="Loops",
    minutes=15,
    summary="Repeat work with `while` and `for`, and steer loops with `break` and `continue`.",
    goals=("Write `while` and `for` loops", "Use `break` and `continue`", "Avoid off-by-one mistakes"),
    parts=("while", "for", "do ... while", "break", "continue"),
    blocks=(
        P("A `while` loop repeats its block as long as the condition is true:"),
        Code("""
module countdown;

fn main() {
    mut n = 3;
    while (n > 0) {
        print(n);
        n -= 1;
    }
    print("Liftoff");
}
""", "3\n2\n1\nLiftoff\n"),
        P("A `for` loop puts the three parts of counting on one line: where to start, when to keep going, and how "
          "to step. The counter must be `mut` because it changes."),
        Code("""
module squares;

fn main() {
    for (mut i = 1; i <= 4; i += 1) { // [[1]]
        print(i * i);
    }
}
""", "1\n4\n9\n16\n"),
        P("[[1]] Read the header as: start `i` at 1; keep going while `i <= 4`; after each pass, add 1."),
        H("Leaving early and skipping"),
        P("`break` leaves the loop at once. `continue` skips the rest of this pass and moves to the next one."),
        Code("""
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
""", "1\n3\n5\n7\n"),
        Note("A `do { ... } while (condition);` loop is the same as `while`, except its body always runs at least once."),
    ),
    exercises=(
        Ex("sum-to-n", "Sum from 1 to n",
           "Read `n` from input and print the sum `1 + 2 + ... + n`.",
           """
module sum_to_n;

fn main() {
    let n = parse_int(input());
    mut total = 0;
    // add 1..n to total, then print it
}
""", """
module sum_to_n;

fn main() {
    let n = parse_int(input());
    mut total = 0;
    for (mut i = 1; i <= n; i += 1) {
        total += i;
    }
    print(total);
}
""", [("5\n", "15\n", "n = 5"), ("1\n", "1\n", "n = 1"), ("100\n", "5050\n", "n = 100")],
           ("Loop `i` from 1 up to and including `n`: use `<=`.",)),
        Ex("fizzbuzz", "FizzBuzz",
           "For every number from 1 to 15, print `FizzBuzz` if it divides by 3 and 5, `Fizz` if only by 3, `Buzz` if only by 5, otherwise the number.",
           """
module fizzbuzz;

fn main() {
    for (mut i = 1; i <= 15; i += 1) {
        // decide what to print
    }
}
""", """
module fizzbuzz;

fn main() {
    for (mut i = 1; i <= 15; i += 1) {
        if (i % 15 == 0) {
            print("FizzBuzz");
        } else if (i % 3 == 0) {
            print("Fizz");
        } else if (i % 5 == 0) {
            print("Buzz");
        } else {
            print(i);
        }
    }
}
""", [("", "1\n2\nFizz\n4\nBuzz\nFizz\n7\n8\nFizz\nBuzz\n11\nFizz\n13\n14\nFizzBuzz\n", "1 to 15")],
           ("Check the 'both' case first, or it will never be reached.", "Divisible by 3 and 5 means divisible by 15.")),
    ),
)

F7 = Lesson(
    slug="functions",
    title="Functions",
    minutes=15,
    summary="Package work into named, typed functions, including ones that call themselves.",
    goals=("Declare parameters and a return type", "Return values", "Write a recursive function"),
    parts=("fn", "->", "return"),
    blocks=(
        P("A function gives a name to a piece of work. Each parameter has a type, and `->` names the type of the "
          "value it gives back:"),
        Code("""
module area;

fn rectangle_area(width: int, height: int) -> int {
    return width * height;
}

fn main() {
    print(rectangle_area(3, 4));
    print(rectangle_area(10, 2));
}
""", "12\n20\n"),
        P("A function that only does something, without giving a value back, leaves out the `->` part."),
        Code("""
module banner;

fn shout(word: string) {
    print(word.upper() + "!");
}

fn main() {
    shout("hello");
    shout("again");
}
""", "HELLO!\nAGAIN!\n"),
        H("Functions that call themselves"),
        P("A recursive function solves a problem by solving a smaller copy of it. It always needs a base case "
          "that stops the chain:"),
        Code("""
module factorial;

fn factorial(n: int) -> int {
    if (n <= 1) {
        return 1;
    }
    return n * factorial(n - 1);
}

fn main() {
    print(factorial(5));
    print(factorial(20));
}
""", "120\n2432902008176640000\n"),
        Note("Try `factorial(21)`. The answer does not fit in an int, and C-- stops with an overflow error instead "
             "of printing a wrong number."),
    ),
    exercises=(
        Ex("max3", "Largest of three",
           "Write `fn largest(a: int, b: int, c: int) -> int` that returns the biggest of the three. The program reads three lines and prints the result.",
           """
module largest;

fn largest(a: int, b: int, c: int) -> int {
    // return the biggest value
    return a;
}

fn main() {
    let a = parse_int(input());
    let b = parse_int(input());
    let c = parse_int(input());
    print(largest(a, b, c));
}
""", """
module largest;

fn largest(a: int, b: int, c: int) -> int {
    mut best = a;
    if (b > best) {
        best = b;
    }
    if (c > best) {
        best = c;
    }
    return best;
}

fn main() {
    let a = parse_int(input());
    let b = parse_int(input());
    let c = parse_int(input());
    print(largest(a, b, c));
}
""", [("1\n9\n4\n", "9\n", "middle is largest"), ("-5\n-2\n-9\n", "-2\n", "all negative"), ("7\n7\n7\n", "7\n", "all equal")],
           ("Keep a `mut best` and compare each value with it.", "`max(a, max(b, c))` also works.")),
        Ex("fib", "Fibonacci",
           "Write a recursive `fn fib(n: int) -> int` where `fib(0)` is 0 and `fib(1)` is 1. Read n and print `fib(n)`.",
           """
module fib;

fn fib(n: int) -> int {
    return 0;
}

fn main() {
    print(fib(parse_int(input())));
}
""", """
module fib;

fn fib(n: int) -> int {
    if (n < 2) {
        return n;
    }
    return fib(n - 1) + fib(n - 2);
}

fn main() {
    print(fib(parse_int(input())));
}
""", [("0\n", "0\n", "fib(0)"), ("1\n", "1\n", "fib(1)"), ("10\n", "55\n", "fib(10)"), ("15\n", "610\n", "fib(15)")],
           ("Base case: when `n < 2`, the answer is `n` itself.",)),
    ),
)

F8 = Lesson(
    slug="strings",
    title="Working with text",
    minutes=15,
    summary="Join, measure, search, slice and walk through strings.",
    goals=("Use the main string methods", "Loop over characters", "Index safely"),
    parts=("len", "upper / lower", "contains / find", "substring", "split / words", "for (c in s)"),
    blocks=(
        P("Strings come with methods you call with a dot. They never change the original string: each one gives "
          "you a new value."),
        Code("""
module text;

fn main() {
    let s = "Safety by Removal";
    print(s.len());
    print(s.upper());
    print(s.contains("Removal"));
    print(s.find("by"));
    print(s.substring(0, 6));
    print(s.replace(" ", "_"));
}
""", "17\nSAFETY BY REMOVAL\ntrue\n7\nSafety\nSafety_by_Removal\n"),
        H("Characters"),
        P("`s[i]` gives the character at position `i`, counting from 0. A `for (c in s)` loop visits each "
          "character in turn. Positions count characters, not bytes, so accented letters behave."),
        Code("""
module letters;

fn main() {
    let word = "café";
    print(word[3]);
    mut vowels = 0;
    for (c in word) {
        if ("aeioué".contains(c)) {
            vowels += 1;
        }
    }
    print(vowels);
}
""", "é\n2\n"),
        P("Reading past the end is caught instead of reading random memory:"),
        Diag("""
module past;

fn main() {
    let word = "abc";
    print(word[3]);
}
"""),
        H("Splitting"),
        P("`split(sep)` cuts a string at every separator. `words()` splits on any run of spaces, which is what you "
          "usually want for input."),
        Code("""
module parts;

fn main() {
    print("a,b,c".split(","));
    print("  many   spaces here ".words());
    print(join("one two".words(), "+"));
}
""", "[\"a\", \"b\", \"c\"]\n[\"many\", \"spaces\", \"here\"]\none+two\n"),
    ),
    exercises=(
        Ex("palindrome", "Palindrome check",
           "Read one word. Print `true` if it reads the same backwards (ignoring upper and lower case), otherwise `false`.",
           """
module palindrome;

fn main() {
    let word = input().lower();
    // compare characters from both ends
}
""", """
module palindrome;

fn main() {
    let word = input().lower();
    mut ok = true;
    mut i = 0;
    mut j = word.len() - 1;
    while (i < j) {
        if (word[i] != word[j]) {
            ok = false;
        }
        i += 1;
        j -= 1;
    }
    print(ok);
}
""", [("Level\n", "true\n", "Level"), ("code\n", "false\n", "code"), ("a\n", "true\n", "single letter"), ("abBA\n", "true\n", "mixed case")],
           ("Walk two indexes towards each other: one from the start, one from the end.", "Lower-case the word first.")),
        Ex("initials", "Initials",
           "Read a full name on one line and print its initials in upper case, for example `ada lovelace` gives `AL`.",
           """
module initials;

fn main() {
    let names = input().words();
    mut result = "";
    // add the first letter of each name
    print(result);
}
""", """
module initials;

fn main() {
    let names = input().words();
    mut result = "";
    for (name in names) {
        result += name[0].upper();
    }
    print(result);
}
""", [("ada lovelace\n", "AL\n", "two names"), ("grace brewster murray hopper\n", "GBMH\n", "four names"), ("  alan   turing \n", "AT\n", "extra spaces")],
           ("`words()` already ignores extra spaces.", "`name[0]` is the first character.")),
    ),
)

F9 = Lesson(
    slug="input",
    title="Reading input",
    minutes=10,
    summary="Read lines, numbers and lists of numbers from standard input.",
    goals=("Read a line with `input`", "Convert text with `parse_int` and `parse_float`", "Read many numbers from one line"),
    parts=("input", "parse_int", "parse_float"),
    blocks=(
        P("Programs that solve problems read their data from standard input. `input()` reads one line and gives "
          "it back as a string, without the line break."),
        Code("""
module ask;

fn main() {
    let name = input();
    let year = parse_int(input());
    print(name + " was born in " + str(year));
}
""", "Grace was born in 1906\n", stdin="Grace\n1906\n"),
        Note("Code blocks on this page run with the input shown under them. In exercises, each test supplies its own input."),
        H("Many numbers on one line"),
        P("Judges often put several numbers on one line. Split the line with `words()` and convert each piece:"),
        Code("""
module total;

fn main() {
    mut total = 0;
    for (w in input().words()) {
        total += parse_int(w);
    }
    print(total);
}
""", "60\n", stdin="10 20 30\n"),
        P("If the text is not a number, `parse_int` stops the program with a clear message instead of returning 0."),
        Diag("""
module bad_number;

fn main() {
    print(parse_int("12a"));
}
"""),
    ),
    exercises=(
        Ex("min-max", "Smallest and largest",
           "The first line holds a count `n`. The second line holds `n` integers. Print the smallest, then the largest.",
           """
module min_max;

fn main() {
    let n = parse_int(input());
    let parts = input().words();
    // find the smallest and largest
}
""", """
module min_max;

fn main() {
    let n = parse_int(input());
    let parts = input().words();
    mut lo = parse_int(parts[0]);
    mut hi = lo;
    for (mut i = 1; i < n; i += 1) {
        let v = parse_int(parts[i]);
        lo = min(lo, v);
        hi = max(hi, v);
    }
    print(lo);
    print(hi);
}
""", [("5\n4 -2 9 0 3\n", "-2\n9\n", "mixed"), ("1\n42\n", "42\n42\n", "single value"), ("3\n7 7 7\n", "7\n7\n", "all equal")],
           ("Start both `lo` and `hi` at the first number.", "`min` and `max` are built in.")),
    ),
)

F10 = Lesson(
    slug="switch-and-constants",
    title="switch and constants",
    minutes=10,
    summary="Name fixed values with `const` and pick between many cases with `switch`.",
    goals=("Declare module-level constants", "Replace long `else if` chains with `switch`"),
    parts=("const", "switch", "case", "default"),
    blocks=(
        P("A `const` is a value fixed for the whole program, declared outside any function. Use them for limits "
          "and settings so the number has a name."),
        Code("""
module limits;

const MAX_TRIES = 3;
const GREETING = "Welcome";

fn main() {
    print(GREETING);
    for (mut i = 1; i <= MAX_TRIES; i += 1) {
        print("try " + str(i));
    }
}
""", "Welcome\ntry 1\ntry 2\ntry 3\n"),
        H("switch"),
        P("`switch` compares one value against several cases. A case can list several values, and `default` "
          "catches everything else. There is no fall-through: only one case runs."),
        Code("""
module days;

fn kind(day: int) -> string {
    switch (day) {
        case 6, 7: { return "weekend"; }
        case 1, 2, 3, 4, 5: { return "weekday"; }
        default: { return "not a day"; }
    }
}

fn main() {
    print(kind(3));
    print(kind(7));
    print(kind(9));
}
""", "weekday\nweekend\nnot a day\n"),
    ),
    exercises=(
        Ex("calculator", "Four-function calculator",
           "Read a line like `12 * 3` (number, operator, number). Print the result as an int. Operators are `+ - * /`.",
           """
module calc;

fn main() {
    let parts = input().words();
    let a = parse_int(parts[0]);
    let op = parts[1];
    let b = parse_int(parts[2]);
    // use switch on op
}
""", """
module calc;

fn main() {
    let parts = input().words();
    let a = parse_int(parts[0]);
    let op = parts[1];
    let b = parse_int(parts[2]);
    switch (op) {
        case "+": { print(a + b); }
        case "-": { print(a - b); }
        case "*": { print(a * b); }
        case "/": { print(a / b); }
    }
}
""", [("12 * 3\n", "36\n", "multiply"), ("7 - 10\n", "-3\n", "subtract"), ("17 / 5\n", "3\n", "integer divide"), ("2 + 2\n", "4\n", "add")],
           ("`switch` works on strings as well as ints.",)),
    ),
)


# ===========================================================================
# Track 2: Algorithms & data structures
# ===========================================================================

A1 = Lesson(
    slug="arrays-and-lists",
    title="Arrays and lists",
    minutes=15,
    summary="Store many values in order, with every index checked.",
    goals=("Create arrays and lists", "Add, remove and read elements", "Understand value semantics"),
    parts=("array<T>", "list<T>", "push / pop", "insert / remove", "for (x in xs)"),
    blocks=(
        P("An **array** has a fixed length. A **list** grows and shrinks. Both hold values of one type and start "
          "counting at 0."),
        Code("""
module collections;

fn main() {
    mut seats = array<int>(4, 0);
    seats[2] = 7;
    print(seats);

    mut names = list<string>();
    names.push("ana");
    names.push("ben");
    names.insert(0, "cy");
    print(names);
    print(names.len());
    print(names.pop());
}
""", "[0, 0, 7, 0]\n[\"cy\", \"ana\", \"ben\"]\n3\nben\n"),
        P("A list literal `[1, 2, 3]` makes an array. `for (x in xs)` visits every element in order."),
        Code("""
module total;

fn main() {
    let prices = [120, 45, 300];
    mut sum = 0;
    for (p in prices) {
        sum += p;
    }
    print(sum);
}
""", "465\n"),
        H("Every index is checked"),
        P("Reading or writing outside a collection is the classic C buffer overflow. In C-- it stops the program "
          "and tells you the index and the length:"),
        Diag("""
module overflow;

fn main() {
    let xs = [1, 2, 3];
    print(xs[3]);
}
"""),
        H("Copies are real copies"),
        P("Assigning a collection to a new name copies it. Changing the copy never changes the original, so two "
          "names can never secretly share data."),
        Code("""
module copies;

fn main() {
    mut a = list<int>();
    a.push(1);
    mut b = a;
    b.push(2);
    print(a);
    print(b);
}
""", "[1]\n[1, 2]\n"),
    ),
    exercises=(
        Ex("reverse", "Reverse a list",
           "Read a line of integers and print them reversed, one line, in list form, for example `[3, 2, 1]`. Do it with a loop, not `reverse()`.",
           """
module reverse;

fn main() {
    let parts = input().words();
    mut out = list<int>();
    // fill out in reverse order
    print(out);
}
""", """
module reverse;

fn main() {
    let parts = input().words();
    mut out = list<int>();
    for (mut i = parts.len() - 1; i >= 0; i -= 1) {
        out.push(parse_int(parts[i]));
    }
    print(out);
}
""", [("1 2 3\n", "[3, 2, 1]\n", "three values"), ("5\n", "[5]\n", "one value"), ("9 -1 4 4\n", "[4, 4, -1, 9]\n", "duplicates")],
           ("Loop from the last index `len() - 1` down to 0.",)),
        Ex("second-largest", "Second largest",
           "Read a line of distinct integers (at least two). Print the second largest.",
           """
module second;

fn main() {
    let parts = input().words();
    // track the largest and second largest
}
""", """
module second;

fn main() {
    let parts = input().words();
    mut first = parse_int(parts[0]);
    mut second = parse_int(parts[1]);
    if (second > first) {
        let t = first;
        first = second;
        second = t;
    }
    for (mut i = 2; i < parts.len(); i += 1) {
        let v = parse_int(parts[i]);
        if (v > first) {
            second = first;
            first = v;
        } else if (v > second) {
            second = v;
        }
    }
    print(second);
}
""", [("4 9 2 7\n", "7\n", "middle"), ("1 2\n", "1\n", "two values"), ("-3 -8 -1\n", "-3\n", "negatives")],
           ("Keep two variables, `first` and `second`.", "When a new value beats `first`, the old `first` becomes `second`.")),
    ),
)

A2 = Lesson(
    slug="stacks-and-queues",
    title="Stacks and queues",
    minutes=15,
    summary="Last-in-first-out and first-in-first-out, and the problems each one solves.",
    goals=("Use `stack<T>` and `queue<T>`", "Match brackets with a stack", "Process work in order with a queue"),
    parts=("stack<T>", "queue<T>", "peek", "enqueue / dequeue", "is_empty"),
    blocks=(
        P("A **stack** gives back the last thing you put in, like a pile of plates. A **queue** gives back the "
          "first, like a line at a counter."),
        Code("""
module piles;

fn main() {
    mut plates = stack<string>();
    plates.push("red");
    plates.push("blue");
    print(plates.pop());

    mut line = queue<string>();
    line.enqueue("first");
    line.enqueue("second");
    print(line.dequeue());
}
""", "blue\nfirst\n"),
        P("Taking from an empty stack or queue is a runtime error, not a crash or a garbage value. Check with "
          "`is_empty()` first when the collection might be empty."),
        Diag("""
module empty;

fn main() {
    mut s = stack<int>();
    print(s.pop());
}
"""),
        H("Classic use: matching brackets"),
        P("Push every opening bracket. Each closing bracket must match the one on top of the stack. This is how "
          "editors and compilers check nesting:"),
        Code("""
module brackets;

fn balanced(text: string) -> bool {
    mut open = stack<string>();
    for (c in text) {
        if (c == "(" || c == "[") {
            open.push(c);
        } else if (c == ")" || c == "]") {
            if (open.is_empty()) {
                return false;
            }
            let top = open.pop();
            if ((c == ")" && top != "(") || (c == "]" && top != "[")) {
                return false;
            }
        }
    }
    return open.is_empty();
}

fn main() {
    print(balanced("([]())"));
    print(balanced("(]"));
}
""", "true\nfalse\n"),
    ),
    exercises=(
        Ex("undo", "Undo history",
           "Each input line is a command: `type X` adds word X to the document, `undo` removes the last added word. After the line `end`, print the document words joined by spaces.",
           """
module undo;

fn main() {
    mut doc = stack<string>();
    mut line = input();
    while (line != "end") {
        // handle the command
        line = input();
    }
    // print the words in order
}
""", """
module undo;

fn main() {
    mut doc = stack<string>();
    mut line = input();
    while (line != "end") {
        let parts = line.words();
        if (parts[0] == "type") {
            doc.push(parts[1]);
        } else if (!doc.is_empty()) {
            doc.pop();
        }
        line = input();
    }
    mut words = list<string>();
    while (!doc.is_empty()) {
        words.insert(0, doc.pop());
    }
    print(join(words, " "));
}
""", [("type hello\ntype big\nundo\ntype world\nend\n", "hello world\n", "one undo"),
      ("undo\ntype a\nend\n", "a\n", "undo on empty"),
      ("type x\nundo\nend\n", "\n", "everything undone")],
           ("Push on `type`, pop on `undo`.", "Popping gives the words backwards: insert each at the front of a list.")),
    ),
)

A3 = Lesson(
    slug="searching",
    title="Searching",
    minutes=15,
    summary="Linear search, then binary search on sorted data.",
    goals=("Write a linear search", "Write binary search", "Know when each one fits"),
    parts=("index_of", "contains", "binary search"),
    blocks=(
        P("A linear search checks every element. It works on any list and takes time proportional to its length. "
          "`index_of` and `contains` do exactly this for you."),
        Code("""
module linear;

fn main() {
    let ids = [42, 7, 19, 7];
    print(ids.index_of(7));
    print(ids.index_of(5));
    print(ids.contains(19));
}
""", "1\n-1\ntrue\n"),
        H("Binary search"),
        P("When the data is **sorted**, you can do much better. Look at the middle element: if it is too small, "
          "the answer can only be in the right half, so throw the left half away. Each step halves the work, so "
          "a million elements need about twenty comparisons."),
        Code("""
module binary;

fn find(xs: array<int>, target: int) -> int {
    mut lo = 0; // [[1]]
    mut hi = xs.len() - 1;
    while (lo <= hi) { // [[2]]
        let mid = (lo + hi) / 2; // [[3]]
        if (xs[mid] == target) {
            return mid;
        }
        if (xs[mid] < target) {
            lo = mid + 1; // [[4]]
        } else {
            hi = mid - 1;
        }
    }
    return -1;
}

fn main() {
    let sorted = [2, 5, 8, 12, 16, 23, 38];
    print(find(sorted, 23));
    print(find(sorted, 4));
}
""", "5\n-1\n"),
        P("[[1]] `lo` and `hi` mark the part of the array that could still hold the target. [[2]] Keep going while "
          "that range is not empty. [[3]] Integer division rounds down, so `mid` is always a valid index. "
          "[[4]] The middle was too small, so everything up to and including it can be thrown away."),
        Note("The loop condition is `lo <= hi`, not `lo < hi`. With `<`, a one-element range would never be "
             "checked. Off-by-one mistakes like this are the most common binary search bug."),
    ),
    exercises=(
        Ex("first-at-least", "First value at least x",
           "Line 1 holds sorted integers. Line 2 holds x. Print the index of the first value that is `>= x`, or the list length if there is none. Use binary search.",
           """
module lower_bound;

fn main() {
    let parts = input().words();
    let x = parse_int(input());
    mut xs = list<int>();
    for (p in parts) {
        xs.push(parse_int(p));
    }
    // binary search for the first index with xs[i] >= x
}
""", """
module lower_bound;

fn main() {
    let parts = input().words();
    let x = parse_int(input());
    mut xs = list<int>();
    for (p in parts) {
        xs.push(parse_int(p));
    }
    mut lo = 0;
    mut hi = xs.len();
    while (lo < hi) {
        let mid = (lo + hi) / 2;
        if (xs[mid] < x) {
            lo = mid + 1;
        } else {
            hi = mid;
        }
    }
    print(lo);
}
""", [("1 3 3 5 9\n3\n", "1\n", "first of duplicates"), ("1 3 3 5 9\n4\n", "3\n", "between values"),
      ("1 3 3 5 9\n10\n", "5\n", "past the end"), ("1 3 3 5 9\n-4\n", "0\n", "before the start")],
           ("Search the range `[lo, hi)` with `hi` starting at `len()`.", "If `xs[mid] < x`, the answer is to the right of `mid`; otherwise `mid` might be the answer, so set `hi = mid`.")),
    ),
)

A4 = Lesson(
    slug="sorting",
    title="Sorting",
    minutes=15,
    summary="Use the built-in sort, then build insertion sort yourself.",
    goals=("Sort lists of numbers and strings", "Implement insertion sort", "Reason about swaps and shifts"),
    parts=("sort", "reverse", "insertion sort"),
    blocks=(
        P("`sort()` puts a list or array of numbers or strings into ascending order. `reverse()` flips it. Both "
          "change the collection in place, so it must be `mut`."),
        Code("""
module builtin_sort;

fn main() {
    mut scores = [72, 95, 61, 88];
    scores.sort();
    print(scores);
    scores.reverse();
    print(scores);
    mut names = ["mia", "Leo", "ava"];
    names.sort();
    print(names);
}
""", "[61, 72, 88, 95]\n[95, 88, 72, 61]\n[\"Leo\", \"ava\", \"mia\"]\n"),
        Note("Strings sort by character code, so upper-case letters come before lower-case ones."),
        H("Insertion sort by hand"),
        P("Insertion sort grows a sorted prefix one element at a time: take the next value, shift bigger values "
          "one step right, and drop it into the gap. It is simple, stable, and fast on nearly-sorted data."),
        Code("""
module insertion;

fn main() {
    mut xs = [5, 2, 9, 1, 6];
    for (mut i = 1; i < xs.len(); i += 1) {
        let current = xs[i]; // [[1]]
        mut j = i - 1;
        while (j >= 0 && xs[j] > current) { // [[2]]
            xs[j + 1] = xs[j]; // [[3]]
            j -= 1;
        }
        xs[j + 1] = current; // [[4]]
    }
    print(xs);
}
""", "[1, 2, 5, 6, 9]\n"),
        P("[[1]] Pick up the next value. [[2]] Walk left while the values are bigger. Because `&&` stops early, "
          "`xs[j]` is never read when `j` is `-1`. [[3]] Shift each bigger value one step right. [[4]] Drop the "
          "value into the gap."),
    ),
    exercises=(
        Ex("median", "Median",
           "Read a line with an odd number of integers. Print the median (the middle value after sorting).",
           """
module median;

fn main() {
    mut xs = list<int>();
    for (p in input().words()) {
        xs.push(parse_int(p));
    }
    // sort, then print the middle element
}
""", """
module median;

fn main() {
    mut xs = list<int>();
    for (p in input().words()) {
        xs.push(parse_int(p));
    }
    xs.sort();
    print(xs[xs.len() / 2]);
}
""", [("7 1 5\n", "5\n", "three values"), ("9\n", "9\n", "one value"), ("3 -2 8 8 0\n", "3\n", "five values")],
           ("After sorting, the middle index is `len() / 2`.",)),
        Ex("sort-desc", "Descending insertion sort",
           "Read a line of integers and print them sorted from largest to smallest, as a list. Write insertion sort yourself; do not call `sort()`.",
           """
module desc;

fn main() {
    mut xs = list<int>();
    for (p in input().words()) {
        xs.push(parse_int(p));
    }
    // insertion sort, largest first
    print(xs);
}
""", """
module desc;

fn main() {
    mut xs = list<int>();
    for (p in input().words()) {
        xs.push(parse_int(p));
    }
    for (mut i = 1; i < xs.len(); i += 1) {
        let current = xs[i];
        mut j = i - 1;
        while (j >= 0 && xs[j] < current) {
            xs[j + 1] = xs[j];
            j -= 1;
        }
        xs[j + 1] = current;
    }
    print(xs);
}
""", [("3 1 2\n", "[3, 2, 1]\n", "three values"), ("5 5 1 9\n", "[9, 5, 5, 1]\n", "duplicates"), ("4\n", "[4]\n", "one value")],
           ("Start from the insertion sort above and flip one comparison.",)),
    ),
)

A5 = Lesson(
    slug="maps-and-sets",
    title="Maps and sets",
    minutes=15,
    summary="Look values up by key, count things, and remove duplicates.",
    goals=("Store key-value pairs in a map", "Count with `get_or`", "Track membership with a set"),
    parts=("map<K, V>", "set<T>", "get_or", "contains", "keys / values"),
    blocks=(
        P("A **map** connects keys to values. Keys can be ints, strings or bools. Maps remember the order in "
          "which keys were first added, so printing and looping are predictable."),
        Code("""
module phonebook;

fn main() {
    mut ages = map<string, int>();
    ages["ana"] = 31;
    ages["ben"] = 25;
    ages["ana"] += 1;
    print(ages);
    print(ages["ben"]);
    print(ages.contains("cy"));
    print(ages.get_or("cy", 0));
}
""", "{\"ana\": 32, \"ben\": 25}\n25\nfalse\n0\n"),
        P("Reading a key that is not there stops the program, the same way a bad index does. Use `contains` or "
          "`get_or` when a key may be missing."),
        Diag("""
module missing;

fn main() {
    let ages = map<string, int>();
    print(ages["zed"]);
}
"""),
        H("Counting things"),
        P("The most common map pattern: count how often each item appears."),
        Code("""
module tally;

fn main() {
    mut counts = map<string, int>();
    for (w in "the cat and the hat".words()) {
        counts[w] = counts.get_or(w, 0) + 1;
    }
    for (w in counts) {
        print(w + " " + str(counts[w]));
    }
}
""", "the 2\ncat 1\nand 1\nhat 1\n"),
        H("Sets"),
        P("A **set** keeps each value once. Use one to remember what you have already seen."),
        Code("""
module seen;

fn main() {
    mut seen = set<int>();
    for (x in [3, 1, 3, 2, 1]) {
        seen.add(x);
    }
    print(seen);
    print(seen.len());
}
""", "{3, 1, 2}\n3\n"),
    ),
    exercises=(
        Ex("first-repeat", "First repeated word",
           "Read a line of words. Print the first word that appears for the second time, or `none` if every word is unique.",
           """
module first_repeat;

fn main() {
    mut seen = set<string>();
    // walk the words and stop at the first repeat
    print("none");
}
""", """
module first_repeat;

fn main() {
    mut seen = set<string>();
    for (w in input().words()) {
        if (seen.contains(w)) {
            print(w);
            return;
        }
        seen.add(w);
    }
    print("none");
}
""", [("a b c b a\n", "b\n", "b repeats first"), ("one two three\n", "none\n", "all unique"), ("x x\n", "x\n", "immediate")],
           ("Check `contains` before you `add`.", "`return` inside `main` ends the program early.")),
        Ex("two-sum", "Two sum",
           "Line 1 holds integers, line 2 a target. Print the indexes `i j` (i < j) of the first pair, by j, that adds up to the target, or `none`. Do it in one pass with a map.",
           """
module two_sum;

fn main() {
    let parts = input().words();
    let target = parse_int(input());
    mut index_of = map<int, int>();
    // for each value, look for target - value among earlier values
    print("none");
}
""", """
module two_sum;

fn main() {
    let parts = input().words();
    let target = parse_int(input());
    mut index_of = map<int, int>();
    for (mut j = 0; j < parts.len(); j += 1) {
        let v = parse_int(parts[j]);
        if (index_of.contains(target - v)) {
            print(str(index_of[target - v]) + " " + str(j));
            return;
        }
        if (!index_of.contains(v)) {
            index_of[v] = j;
        }
    }
    print("none");
}
""", [("2 7 11 15\n9\n", "0 1\n", "classic"), ("3 2 4\n6\n", "1 2\n", "not the first value"),
      ("1 2 3\n100\n", "none\n", "no pair"), ("5 5\n10\n", "0 1\n", "same value twice")],
           ("For value `v` at index `j`, you need `target - v` at an earlier index.", "Store each value's first index in the map after checking.")),
    ),
)

A6 = Lesson(
    slug="structs",
    title="Structs",
    minutes=12,
    summary="Group related fields into your own types.",
    goals=("Declare a struct", "Build and update struct values", "Keep lists of structs"),
    parts=("struct", "Name { field: value }", "p.field"),
    blocks=(
        P("A **struct** bundles named fields into one value. Declare it at the top of the file, then build "
          "values with every field filled in:"),
        Code("""
module points;

struct Point {
    x: int,
    y: int,
}

fn main() {
    mut p = Point { x: 3, y: 4 };
    p.x += 10;
    print(p);
    print(p.x * p.x + p.y * p.y);
}
""", "Point { x: 13, y: 4 }\n185\n"),
        P("Leaving out a field is an error, so a struct value is always complete:"),
        Diag("""
module incomplete;

struct Point {
    x: int,
    y: int,
}

fn main() {
    let p = Point { x: 1 };
}
"""),
        H("Lists of structs"),
        P("Structs combine with collections. Fields can be updated through an index, and like everything in "
          "C--, a struct is copied when you assign it."),
        Code("""
module roster;

struct Student {
    name: string,
    score: int,
}

fn main() {
    mut class = list<Student>();
    class.push(Student { name: "Asha", score: 81 });
    class.push(Student { name: "Ben", score: 95 });
    class[0].score += 4;
    mut best = class[0];
    for (s in class) {
        if (s.score > best.score) {
            best = s;
        }
    }
    print(best.name + " " + str(best.score));
}
""", "Ben 95\n"),
    ),
    exercises=(
        Ex("closest", "Closest to the origin",
           "Each input line has two integers `x y`, until a line `end`. Print the point closest to (0, 0) as `x y`. On a tie, keep the earlier one.",
           """
module closest;

struct Point {
    x: int,
    y: int,
}

fn main() {
    mut points = list<Point>();
    mut line = input();
    while (line != "end") {
        // parse the line into a Point
        line = input();
    }
    // find and print the closest point
}
""", """
module closest;

struct Point {
    x: int,
    y: int,
}

fn dist2(p: Point) -> int {
    return p.x * p.x + p.y * p.y;
}

fn main() {
    mut points = list<Point>();
    mut line = input();
    while (line != "end") {
        let parts = line.words();
        points.push(Point { x: parse_int(parts[0]), y: parse_int(parts[1]) });
        line = input();
    }
    mut best = points[0];
    for (p in points) {
        if (dist2(p) < dist2(best)) {
            best = p;
        }
    }
    print(str(best.x) + " " + str(best.y));
}
""", [("3 4\n-1 1\n5 0\nend\n", "-1 1\n", "middle point"), ("2 2\n-2 -2\nend\n", "2 2\n", "tie keeps first"), ("0 7\nend\n", "0 7\n", "single point")],
           ("Compare squared distances: no square root needed.", "Use `<`, not `<=`, so ties keep the earlier point.")),
    ),
)

A7 = Lesson(
    slug="grids-and-bfs",
    title="Grids and breadth-first search",
    minutes=20,
    summary="Model a grid with nested arrays and find shortest paths with a queue.",
    goals=("Use nested collections like `array<array<int>>`", "Run breadth-first search", "Find shortest paths in a maze"),
    parts=("array<array<T>>", "grid[r][c]", "BFS"),
    blocks=(
        P("A grid is an array of rows, and each row is an array. `grid[r][c]` reads row `r`, column `c`, and both "
          "indexes are checked."),
        Code("""
module grid;

fn main() {
    mut g = array<array<int>>(3, array<int>(4, 0));
    g[1][2] = 9;
    g[0][0] += 1;
    for (row in g) {
        print(row);
    }
}
""", "[1, 0, 0, 0]\n[0, 0, 9, 0]\n[0, 0, 0, 0]\n"),
        H("Breadth-first search"),
        P("BFS explores outward in rings: first every cell one step away, then two steps, and so on. A queue "
          "keeps the cells in that order, so the first time BFS reaches a cell, it has found the shortest path."),
        Code("""
module maze;

fn main() {
    let maze = ["..#.", ".#..", "...#", "#..."];
    let rows = 4;
    let cols = 4;
    mut dist = array<array<int>>(rows, array<int>(cols, -1));
    mut q = queue<int>();
    dist[0][0] = 0;
    q.enqueue(0);
    let dr = [1, -1, 0, 0];
    let dc = [0, 0, 1, -1];
    while (!q.is_empty()) {
        let cell = q.dequeue();
        let r = cell / cols;
        let c = cell % cols;
        for (mut k = 0; k < 4; k += 1) {
            let nr = r + dr[k];
            let nc = c + dc[k];
            if (nr >= 0 && nr < rows && nc >= 0 && nc < cols
                && maze[nr][nc] == "." && dist[nr][nc] == -1) {
                dist[nr][nc] = dist[r][c] + 1;
                q.enqueue(nr * cols + nc);
            }
        }
    }
    print(dist[3][3]);
}
""", "6\n"),
        Note("The bounds check `nr >= 0 && nr < rows` comes before `maze[nr][nc]`. Thanks to `&&` stopping early, "
             "the grid is never indexed out of range. If you get the order wrong, C-- tells you at once instead of "
             "reading neighbouring memory."),
    ),
    exercises=(
        Ex("islands", "Count islands",
           "The first line holds `rows cols`, then `rows` lines of `#` (land) and `.` (water). Print how many separate islands there are. Land cells connect up, down, left and right.",
           """
module islands;

fn main() {
    let size = input().words();
    let rows = parse_int(size[0]);
    let cols = parse_int(size[1]);
    mut grid = list<string>();
    for (mut i = 0; i < rows; i += 1) {
        grid.push(input());
    }
    // flood-fill each unvisited land cell with BFS and count them
}
""", """
module islands;

fn main() {
    let size = input().words();
    let rows = parse_int(size[0]);
    let cols = parse_int(size[1]);
    mut grid = list<string>();
    for (mut i = 0; i < rows; i += 1) {
        grid.push(input());
    }
    mut seen = array<array<bool>>(rows, array<bool>(cols, false));
    let dr = [1, -1, 0, 0];
    let dc = [0, 0, 1, -1];
    mut count = 0;
    for (mut r = 0; r < rows; r += 1) {
        for (mut c = 0; c < cols; c += 1) {
            if (grid[r][c] == "#" && !seen[r][c]) {
                count += 1;
                mut q = queue<int>();
                seen[r][c] = true;
                q.enqueue(r * cols + c);
                while (!q.is_empty()) {
                    let cell = q.dequeue();
                    let cr = cell / cols;
                    let cc = cell % cols;
                    for (mut k = 0; k < 4; k += 1) {
                        let nr = cr + dr[k];
                        let nc = cc + dc[k];
                        if (nr >= 0 && nr < rows && nc >= 0 && nc < cols
                            && grid[nr][nc] == "#" && !seen[nr][nc]) {
                            seen[nr][nc] = true;
                            q.enqueue(nr * cols + nc);
                        }
                    }
                }
            }
        }
    }
    print(count);
}
""", [("3 4\n##..\n#..#\n..##\n", "2\n", "two islands"), ("2 2\n..\n..\n", "0\n", "only water"),
      ("1 5\n#.#.#\n", "3\n", "one row"), ("3 3\n###\n#.#\n###\n", "1\n", "a ring")],
           ("Loop over every cell; when you find unvisited land, count it and BFS from it.", "Mark cells as seen when you enqueue them, not when you dequeue them.")),
    ),
)

A8 = Lesson(
    slug="graphs",
    title="Graphs: topological order and shortest paths",
    minutes=25,
    summary="Adjacency lists, Kahn's algorithm, and Dijkstra with structs.",
    goals=("Represent a graph with `array<list<int>>`", "Order tasks with Kahn's algorithm", "Find weighted shortest paths with Dijkstra"),
    parts=("array<list<T>>", "in-degree", "Dijkstra"),
    blocks=(
        P("A graph is a set of nodes with edges between them. The usual representation is an **adjacency list**: "
          "for each node, the list of nodes it points to."),
        Code("""
module adjacency;

fn main() {
    mut adj = array<list<int>>(4, list<int>());
    adj[0].push(1);
    adj[0].push(2);
    adj[2].push(3);
    for (mut u = 0; u < 4; u += 1) {
        print(str(u) + " -> " + str(adj[u]));
    }
}
""", "0 -> [1, 2]\n1 -> []\n2 -> [3]\n3 -> []\n"),
        H("Topological order"),
        P("If edges mean 'must come before', a topological order lists every task after all of its prerequisites. "
          "Kahn's algorithm repeatedly takes a task with no remaining prerequisites."),
        Code("""
module topo;

fn main() {
    let n = 5;
    mut adj = array<list<int>>(n, list<int>());
    mut indeg = array<int>(n, 0);
    let edges = [[0, 2], [1, 2], [2, 3], [3, 4], [1, 4]];
    for (e in edges) {
        adj[e[0]].push(e[1]);
        indeg[e[1]] += 1;
    }
    mut ready = queue<int>();
    for (mut u = 0; u < n; u += 1) {
        if (indeg[u] == 0) {
            ready.enqueue(u);
        }
    }
    mut order = list<int>();
    while (!ready.is_empty()) {
        let u = ready.dequeue();
        order.push(u);
        for (v in adj[u]) {
            indeg[v] -= 1;
            if (indeg[v] == 0) {
                ready.enqueue(v);
            }
        }
    }
    print(order);
}
""", "[0, 1, 2, 3, 4]\n"),
        H("Dijkstra's shortest paths"),
        P("With weighted edges, BFS is not enough. Dijkstra's algorithm repeatedly settles the closest unsettled "
          "node and relaxes its edges. This version uses a simple scan to pick the closest node, which is clear "
          "and fast enough for hundreds of nodes."),
        Code("""
module dijkstra;

const INF = 1000000000;

struct Edge {
    to: int,
    w: int,
}

fn main() {
    let n = 4;
    mut adj = array<list<Edge>>(n, list<Edge>());
    adj[0].push(Edge { to: 1, w: 4 });
    adj[0].push(Edge { to: 2, w: 1 });
    adj[2].push(Edge { to: 1, w: 2 });
    adj[1].push(Edge { to: 3, w: 5 });
    mut dist = array<int>(n, INF);
    mut done = array<bool>(n, false);
    dist[0] = 0;
    for (mut round = 0; round < n; round += 1) {
        mut u = -1;
        for (mut i = 0; i < n; i += 1) {
            if (!done[i] && (u == -1 || dist[i] < dist[u])) {
                u = i;
            }
        }
        if (dist[u] == INF) {
            break;
        }
        done[u] = true;
        for (e in adj[u]) {
            if (dist[u] + e.w < dist[e.to]) {
                dist[e.to] = dist[u] + e.w;
            }
        }
    }
    print(dist);
}
""", "[0, 3, 1, 8]\n"),
    ),
    exercises=(
        Ex("course-order", "Course order",
           "Line 1: `n m` (courses 0..n-1, m prerequisites). Then m lines `a b` meaning a must come before b. Print a valid order with Kahn's algorithm (always take the smallest-numbered ready course first), space-separated, or `impossible` if there is a cycle.",
           """
module course_order;

fn main() {
    let first = input().words();
    let n = parse_int(first[0]);
    let m = parse_int(first[1]);
    // build the graph, then run Kahn's algorithm
}
""", """
module course_order;

fn main() {
    let first = input().words();
    let n = parse_int(first[0]);
    let m = parse_int(first[1]);
    mut adj = array<list<int>>(n, list<int>());
    mut indeg = array<int>(n, 0);
    for (mut i = 0; i < m; i += 1) {
        let e = input().words();
        let a = parse_int(e[0]);
        let b = parse_int(e[1]);
        adj[a].push(b);
        indeg[b] += 1;
    }
    mut taken = array<bool>(n, false);
    mut order = list<string>();
    for (mut step = 0; step < n; step += 1) {
        mut pick = -1;
        for (mut u = 0; u < n; u += 1) {
            if (!taken[u] && indeg[u] == 0) {
                pick = u;
                break;
            }
        }
        if (pick == -1) {
            print("impossible");
            return;
        }
        taken[pick] = true;
        order.push(str(pick));
        for (v in adj[pick]) {
            indeg[v] -= 1;
        }
    }
    print(join(order, " "));
}
""", [("4 3\n1 0\n2 0\n3 1\n", "2 3 1 0\n", "chain and branch"), ("3 0\n", "0 1 2\n", "no prerequisites"),
      ("2 2\n0 1\n1 0\n", "impossible\n", "cycle"), ("3 2\n0 2\n1 2\n", "0 1 2\n", "two parents")],
           ("Picking the smallest ready course each time makes the answer unique.", "If no course is ready before all are taken, there is a cycle.")),
    ),
)

A9 = Lesson(
    slug="dynamic-programming",
    title="Dynamic programming",
    minutes=20,
    summary="Solve big problems by filling a table of smaller answers.",
    goals=("Spot overlapping subproblems", "Fill a 1-D DP table", "Solve 0/1 knapsack with a 2-D table"),
    parts=("DP table", "base case", "recurrence"),
    blocks=(
        P("The recursive Fibonacci from the Foundations track recomputes the same values again and again. Dynamic "
          "programming stores each answer once in a table and builds bigger answers from smaller ones."),
        Code("""
module fib_dp;

fn main() {
    let n = 90;
    mut f = array<int>(n + 1, 0);
    f[1] = 1;
    for (mut i = 2; i <= n; i += 1) {
        f[i] = f[i - 1] + f[i - 2];
    }
    print(f[n]);
}
""", "2880067194370816120\n"),
        P("Recursion would need billions of calls for `n = 90`. The table needs 89 additions."),
        H("0/1 knapsack"),
        P("Each item has a weight and a value, and the bag holds a limited weight. `best[i][w]` is the best value "
          "using the first `i` items with capacity `w`. Each item is either skipped or taken:"),
        Code("""
module knapsack;

fn main() {
    let weights = [1, 3, 4, 5];
    let values = [1, 4, 5, 7];
    let cap = 7;
    let n = 4;
    mut best = array<array<int>>(n + 1, array<int>(cap + 1, 0));
    for (mut i = 1; i <= n; i += 1) {
        for (mut w = 0; w <= cap; w += 1) {
            best[i][w] = best[i - 1][w];
            if (weights[i - 1] <= w) {
                best[i][w] = max(best[i][w], best[i - 1][w - weights[i - 1]] + values[i - 1]);
            }
        }
    }
    print(best[n][cap]);
}
""", "9\n"),
    ),
    exercises=(
        Ex("stairs", "Climbing stairs",
           "You climb 1 or 2 steps at a time. Read n and print how many different ways there are to reach step n (n >= 1).",
           """
module stairs;

fn main() {
    let n = parse_int(input());
    // ways[i] = ways[i - 1] + ways[i - 2]
}
""", """
module stairs;

fn main() {
    let n = parse_int(input());
    mut ways = array<int>(n + 1, 0);
    ways[0] = 1;
    ways[1] = 1;
    for (mut i = 2; i <= n; i += 1) {
        ways[i] = ways[i - 1] + ways[i - 2];
    }
    print(ways[n]);
}
""", [("1\n", "1\n", "one step"), ("2\n", "2\n", "two steps"), ("5\n", "8\n", "five steps"), ("40\n", "165580141\n", "forty steps")],
           ("To reach step i you came from step i - 1 or step i - 2.", "There is exactly one way to stand at step 0.")),
        Ex("lcs", "Longest common subsequence",
           "Read two words, one per line. Print the length of their longest common subsequence.",
           """
module lcs;

fn main() {
    let a = input();
    let b = input();
    // dp[i][j] = LCS length of a's first i chars and b's first j chars
}
""", """
module lcs;

fn main() {
    let a = input();
    let b = input();
    let n = a.len();
    let m = b.len();
    mut dp = array<array<int>>(n + 1, array<int>(m + 1, 0));
    for (mut i = 1; i <= n; i += 1) {
        for (mut j = 1; j <= m; j += 1) {
            if (a[i - 1] == b[j - 1]) {
                dp[i][j] = dp[i - 1][j - 1] + 1;
            } else {
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1]);
            }
        }
    }
    print(dp[n][m]);
}
""", [("abcde\nace\n", "3\n", "classic"), ("abc\nxyz\n", "0\n", "nothing shared"), ("kitten\nsitting\n", "4\n", "kitten and sitting")],
           ("If the last characters match, extend the diagonal answer by 1.", "Otherwise take the better of dropping one character from either word.")),
    ),
)

A10 = Lesson(
    slug="going-native",
    title="Going native: C-- to C99",
    minutes=8,
    summary="Run the same program as a fast native binary.",
    goals=("Transpile a program to C99", "Compile it with a C compiler", "Know what stays the same"),
    parts=("cmm transpile", "cc -std=c99", "-lm"),
    blocks=(
        P("Everything in this course runs in the C-- interpreter. When a program has to handle large inputs, the "
          "same source can be turned into standard C99 and compiled to a native binary."),
        Code("""
module sieve;

fn main() {
    let n = 50;
    mut prime = array<bool>(n + 1, true);
    mut found = list<int>();
    for (mut i = 2; i <= n; i += 1) {
        if (prime[i]) {
            found.push(i);
            for (mut j = i * i; j <= n; j += i) {
                prime[j] = false;
            }
        }
    }
    print(found);
}
""", "[2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47]\n", file="sieve.cmm"),
        P("On your own machine, with Python 3.10+ and any C compiler:"),
        Code("""
python3 -m cmm transpile sieve.cmm -o sieve.c
cc -std=c99 -O2 sieve.c -o sieve -lm
./sieve
""", file="terminal", run=False),
        P("The native program prints exactly what the interpreter prints. It keeps the same checks: an index out "
          "of range or an overflow stops it with the same message and the same exit code."),
        Note("The interpreter's `--max-steps` limit does not exist in native code, so an infinite loop runs until "
             "you stop it. Test in the interpreter first, then go native."),
        P("In the playground, **Transpile C99** shows the generated C for any program."),
    ),
    exercises=(
        Ex("primes-count", "Count primes",
           "Read n and print how many primes are `<= n`, using the sieve above.",
           """
module count_primes;

fn main() {
    let n = parse_int(input());
    // sieve, then count
}
""", """
module count_primes;

fn main() {
    let n = parse_int(input());
    if (n < 2) {
        print(0);
        return;
    }
    mut prime = array<bool>(n + 1, true);
    mut count = 0;
    for (mut i = 2; i <= n; i += 1) {
        if (prime[i]) {
            count += 1;
            for (mut j = i * i; j <= n; j += i) {
                prime[j] = false;
            }
        }
    }
    print(count);
}
""", [("10\n", "4\n", "n = 10"), ("1\n", "0\n", "n = 1"), ("100\n", "25\n", "n = 100"), ("10000\n", "1229\n", "n = 10000")],
           ("Small n need care: `array<bool>(n + 1, true)` with n = 1 is fine, but there are no primes below 2.",)),
    ),
)


TRACKS = (
    Track(
        slug="foundations",
        title="Foundations",
        kicker="Track 1",
        summary="From your first line of code to functions, strings and input. No experience needed.",
        audience="New to programming, or new to typed languages.",
        units=(
            Unit("Getting started", (F1, F2, F3)),
            Unit("Control flow", (F4, F5, F6)),
            Unit("Building blocks", (F7, F8, F9, F10)),
        ),
    ),
    Track(
        slug="algorithms",
        title="Algorithms & Data Structures",
        kicker="Track 2",
        summary="Collections, searching, sorting, graphs and dynamic programming, all with checked memory.",
        audience="You can write loops and functions, and want to learn DSA.",
        units=(
            Unit("Collections", (A1, A2, A5, A6)),
            Unit("Classic algorithms", (A3, A4, A7)),
            Unit("Advanced", (A8, A9, A10)),
        ),
    ),
)

TRACKS_BY_SLUG = {t.slug: t for t in TRACKS}


def all_lessons():
    """Yield (track, unit_index, unit, lesson) in course order."""
    for track in TRACKS:
        for ui, unit in enumerate(track.units):
            for lesson in unit.lessons:
                yield track, ui, unit, lesson


def find_lesson(track_slug: str, lesson_slug: str):
    track = TRACKS_BY_SLUG.get(track_slug)
    if track is None:
        return None
    for ui, unit in enumerate(track.units):
        for lesson in unit.lessons:
            if lesson.slug == lesson_slug:
                return track, ui, unit, lesson
    return None


def find_exercise(track_slug: str, lesson_slug: str, exercise_id: str) -> Optional[Exercise]:
    found = find_lesson(track_slug, lesson_slug)
    if found is None:
        return None
    for ex in found[3].exercises:
        if ex.id == exercise_id:
            return ex
    return None
