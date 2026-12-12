"""Built-in function and method signatures for C-- v0.2.0 per §A6.2 and §A6.4."""

from dataclasses import dataclass
from typing import Optional
from cmm.types import Type


@dataclass(frozen=True)
class FunctionSignature:
    """Signature of a function."""

    name: str
    param_types: list[Type]
    return_type: Type  # Type.VOID for void functions


@dataclass(frozen=True)
class MethodSignature:
    """Signature of a collection method."""

    name: str
    param_types: list[str]  # e.g. ["int", "T"] or ["T"]
    return_type: str        # e.g. "int", "bool", "void", "T"
    mutates: bool


# Built-in functions.
# v0.2: input, parse_int, parse_float.
# v0.3 (algorithms edition): conversions, character codes, math and join.
BUILTIN_FUNCTION_NAMES: set[str] = {
    "input", "parse_int", "parse_float",
    "str", "to_int", "to_float", "ord", "chr",
    "abs", "min", "max", "sqrt", "pow", "floor", "ceil",
    "join",
}

# Short human-readable signatures, used in diagnostics and documentation.
BUILTIN_FUNCTION_DOCS: dict[str, str] = {
    "input": "input() -> string, input(prompt: string) -> string",
    "parse_int": "parse_int(s: string) -> int",
    "parse_float": "parse_float(s: string) -> float",
    "str": "str(value) -> string",
    "to_int": "to_int(x: float) -> int",
    "to_float": "to_float(x: int) -> float",
    "ord": "ord(c: string) -> int",
    "chr": "chr(code: int) -> string",
    "abs": "abs(x: int) -> int, abs(x: float) -> float",
    "min": "min(a, b)",
    "max": "max(a, b)",
    "sqrt": "sqrt(x: float) -> float",
    "pow": "pow(base: int, exp: int) -> int, pow(base: float, exp: float) -> float",
    "floor": "floor(x: float) -> int",
    "ceil": "ceil(x: float) -> int",
    "join": "join(parts: list<string>, sep: string) -> string",
}

# Method tables per receiver kind.
# Parameter / return type specs: "T" element type, "K" map key type,
# "V" map value type, a primitive name, "void", or "list<T>" / "list<K>" /
# "list<V>" / "list<string>".
COLLECTION_METHODS: dict[str, dict[str, MethodSignature]] = {
    "string": {
        "len": MethodSignature("len", [], "int", False),
        "contains": MethodSignature("contains", ["string"], "bool", False),
        "find": MethodSignature("find", ["string"], "int", False),
        "starts_with": MethodSignature("starts_with", ["string"], "bool", False),
        "ends_with": MethodSignature("ends_with", ["string"], "bool", False),
        "substring": MethodSignature("substring", ["int", "int"], "string", False),
        "upper": MethodSignature("upper", [], "string", False),
        "lower": MethodSignature("lower", [], "string", False),
        "trim": MethodSignature("trim", [], "string", False),
        "split": MethodSignature("split", ["string"], "list<string>", False),
        "words": MethodSignature("words", [], "list<string>", False),
        "replace": MethodSignature("replace", ["string", "string"], "string", False),
    },
    "array": {
        "len": MethodSignature("len", [], "int", False),
        "contains": MethodSignature("contains", ["T"], "bool", False),
        "index_of": MethodSignature("index_of", ["T"], "int", False),
        "sort": MethodSignature("sort", [], "void", True),
        "reverse": MethodSignature("reverse", [], "void", True),
    },
    "list": {
        "len": MethodSignature("len", [], "int", False),
        "is_empty": MethodSignature("is_empty", [], "bool", False),
        "contains": MethodSignature("contains", ["T"], "bool", False),
        "index_of": MethodSignature("index_of", ["T"], "int", False),
        "push": MethodSignature("push", ["T"], "void", True),
        "pop": MethodSignature("pop", [], "T", True),
        "insert": MethodSignature("insert", ["int", "T"], "void", True),
        "remove": MethodSignature("remove", ["int"], "T", True),
        "clear": MethodSignature("clear", [], "void", True),
        "sort": MethodSignature("sort", [], "void", True),
        "reverse": MethodSignature("reverse", [], "void", True),
    },
    "stack": {
        "push": MethodSignature("push", ["T"], "void", True),
        "pop": MethodSignature("pop", [], "T", True),
        "peek": MethodSignature("peek", [], "T", False),
        "len": MethodSignature("len", [], "int", False),
        "is_empty": MethodSignature("is_empty", [], "bool", False),
        "clear": MethodSignature("clear", [], "void", True),
    },
    "queue": {
        "enqueue": MethodSignature("enqueue", ["T"], "void", True),
        "dequeue": MethodSignature("dequeue", [], "T", True),
        "peek": MethodSignature("peek", [], "T", False),
        "len": MethodSignature("len", [], "int", False),
        "is_empty": MethodSignature("is_empty", [], "bool", False),
        "clear": MethodSignature("clear", [], "void", True),
    },
    "set": {
        "add": MethodSignature("add", ["T"], "void", True),
        "remove": MethodSignature("remove", ["T"], "void", True),
        "contains": MethodSignature("contains", ["T"], "bool", False),
        "len": MethodSignature("len", [], "int", False),
        "is_empty": MethodSignature("is_empty", [], "bool", False),
        "clear": MethodSignature("clear", [], "void", True),
        "to_list": MethodSignature("to_list", [], "list<T>", False),
    },
    "map": {
        "put": MethodSignature("put", ["K", "V"], "void", True),
        "get": MethodSignature("get", ["K"], "V", False),
        "get_or": MethodSignature("get_or", ["K", "V"], "V", False),
        "contains": MethodSignature("contains", ["K"], "bool", False),
        "remove": MethodSignature("remove", ["K"], "V", True),
        "keys": MethodSignature("keys", [], "list<K>", False),
        "values": MethodSignature("values", [], "list<V>", False),
        "len": MethodSignature("len", [], "int", False),
        "is_empty": MethodSignature("is_empty", [], "bool", False),
        "clear": MethodSignature("clear", [], "void", True),
    },
}

# Methods whose element type must be comparable (primitive) -- E043.
METHODS_NEEDING_COMPARABLE: set[str] = {"contains", "index_of", "sort"}
