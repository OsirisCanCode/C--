"""Type definitions, Symbol dataclass, and operator typing tables for C-- per SPEC §7.2 and v0.2.0 §A4."""

from __future__ import annotations
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Type:
    """Type representation in C--.

    Can be a primitive type ('int', 'float', 'bool', 'string'),
    a collection type ('array<T>', 'list<T>', 'stack<T>', 'queue<T>',
    'set<T>', 'map<K, V>'), a user-defined struct type, or the internal
    'void' / 'invalid' types.

    Since v0.3 collection element types may themselves be any type, so
    nested collections such as ``array<array<int>>`` or
    ``map<string, list<int>>`` are allowed.
    """

    name: str  # "int", "float", "bool", "string", "array", "list", "stack", "queue", "set", "map", "struct", "void", "invalid"
    elem: Optional[Type] = None   # element type (value type for map)
    key: Optional[Type] = None    # key type (map only)
    sname: Optional[str] = None   # struct name (struct only)

    def __str__(self) -> str:
        if self.name == "struct":
            return self.sname or "<struct>"
        if self.name == "map":
            return f"map<{self.key}, {self.elem}>"
        if self.elem is not None:
            return f"{self.name}<{self.elem}>"
        return self.name

    def is_primitive(self) -> bool:
        return self.name in ("int", "float", "bool", "string")

    def is_collection(self) -> bool:
        return self.name in ("array", "list", "stack", "queue", "set", "map")

    def is_struct(self) -> bool:
        return self.name == "struct"

    def is_indexable(self) -> bool:
        return self.name in ("string", "array", "list", "map")

    def is_hashable(self) -> bool:
        """Types allowed as map keys and set elements."""
        return self.name in ("int", "string", "bool")

    def is_comparable(self) -> bool:
        """Types whose values can be compared with == / ordered by sort()."""
        return self.is_primitive()

    @classmethod
    def coll(cls, kind: str, elem: Type) -> Type:
        return cls(kind, elem)

    @classmethod
    def map_of(cls, key: Type, value: Type) -> Type:
        return cls("map", value, key)

    @classmethod
    def struct(cls, name: str) -> Type:
        return cls("struct", sname=name)


# Class constants matching v0.1 enum interface
Type.INT = Type("int")
Type.FLOAT = Type("float")
Type.BOOL = Type("bool")
Type.STRING = Type("string")
Type.VOID = Type("void")
Type.INVALID = Type("invalid")


@dataclass
class Symbol:
    """A symbol table entry recording variable metadata.

    Attributes:
        type: The inferred or declared C-- type of the variable.
        mutable: True if declared with 'mut', False if declared with 'let'.
        decl_line: Line number of the variable name in its declaration.
        decl_col: Column number of the variable name in its declaration.
    """

    type: Type
    mutable: bool
    decl_line: int
    decl_col: int
    is_const: bool = False  # module-level 'const' (v0.3)


# Unary operators table: (operator, operand_type) -> result_type (§7.2)
UNARY_OPERATORS: dict[tuple[str, Type], Type] = {
    ("-", Type.INT): Type.INT,
    ("-", Type.FLOAT): Type.FLOAT,
    ("!", Type.BOOL): Type.BOOL,
}

# Binary operators table: (operator, left_type, right_type) -> result_type (§7.2)
BINARY_OPERATORS: dict[tuple[str, Type, Type], Type] = {
    # Binary arithmetic (+, -, *, /)
    ("+", Type.INT, Type.INT): Type.INT,
    ("+", Type.FLOAT, Type.FLOAT): Type.FLOAT,
    ("+", Type.INT, Type.FLOAT): Type.FLOAT,
    ("+", Type.FLOAT, Type.INT): Type.FLOAT,

    ("-", Type.INT, Type.INT): Type.INT,
    ("-", Type.FLOAT, Type.FLOAT): Type.FLOAT,
    ("-", Type.INT, Type.FLOAT): Type.FLOAT,
    ("-", Type.FLOAT, Type.INT): Type.FLOAT,

    ("*", Type.INT, Type.INT): Type.INT,
    ("*", Type.FLOAT, Type.FLOAT): Type.FLOAT,
    ("*", Type.INT, Type.FLOAT): Type.FLOAT,
    ("*", Type.FLOAT, Type.INT): Type.FLOAT,

    ("/", Type.INT, Type.INT): Type.INT,
    ("/", Type.FLOAT, Type.FLOAT): Type.FLOAT,
    ("/", Type.INT, Type.FLOAT): Type.FLOAT,
    ("/", Type.FLOAT, Type.INT): Type.FLOAT,

    # Integer modulo (%)
    ("%", Type.INT, Type.INT): Type.INT,

    # Relational comparison (<, <=, >, >=)
    ("<", Type.INT, Type.INT): Type.BOOL,
    ("<", Type.FLOAT, Type.FLOAT): Type.BOOL,
    ("<", Type.INT, Type.FLOAT): Type.BOOL,
    ("<", Type.FLOAT, Type.INT): Type.BOOL,

    ("<=", Type.INT, Type.INT): Type.BOOL,
    ("<=", Type.FLOAT, Type.FLOAT): Type.BOOL,
    ("<=", Type.INT, Type.FLOAT): Type.BOOL,
    ("<=", Type.FLOAT, Type.INT): Type.BOOL,

    (">", Type.INT, Type.INT): Type.BOOL,
    (">", Type.FLOAT, Type.FLOAT): Type.BOOL,
    (">", Type.INT, Type.FLOAT): Type.BOOL,
    (">", Type.FLOAT, Type.INT): Type.BOOL,

    (">=", Type.INT, Type.INT): Type.BOOL,
    (">=", Type.FLOAT, Type.FLOAT): Type.BOOL,
    (">=", Type.INT, Type.FLOAT): Type.BOOL,
    (">=", Type.FLOAT, Type.INT): Type.BOOL,

    # Equality comparison (==, !=)
    ("==", Type.INT, Type.INT): Type.BOOL,
    ("==", Type.FLOAT, Type.FLOAT): Type.BOOL,
    ("==", Type.INT, Type.FLOAT): Type.BOOL,
    ("==", Type.FLOAT, Type.INT): Type.BOOL,
    ("==", Type.BOOL, Type.BOOL): Type.BOOL,
    ("==", Type.STRING, Type.STRING): Type.BOOL,

    ("!=", Type.INT, Type.INT): Type.BOOL,
    ("!=", Type.FLOAT, Type.FLOAT): Type.BOOL,
    ("!=", Type.INT, Type.FLOAT): Type.BOOL,
    ("!=", Type.FLOAT, Type.INT): Type.BOOL,
    ("!=", Type.BOOL, Type.BOOL): Type.BOOL,
    ("!=", Type.STRING, Type.STRING): Type.BOOL,

    # String concatenation and lexicographic ordering (v0.3)
    ("+", Type.STRING, Type.STRING): Type.STRING,
    ("<", Type.STRING, Type.STRING): Type.BOOL,
    ("<=", Type.STRING, Type.STRING): Type.BOOL,
    (">", Type.STRING, Type.STRING): Type.BOOL,
    (">=", Type.STRING, Type.STRING): Type.BOOL,

    # Logical operators (&&, ||)
    ("&&", Type.BOOL, Type.BOOL): Type.BOOL,
    ("||", Type.BOOL, Type.BOOL): Type.BOOL,
}


COMPOUND_TO_BINARY: dict[str, str] = {
    "+=": "+",
    "-=": "-",
    "*=": "*",
    "/=": "/",
    "%=": "%",
}

