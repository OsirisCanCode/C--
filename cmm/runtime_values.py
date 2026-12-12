"""Runtime representations of C-- v0.2 collections per Section A6.4, A6.6."""

from __future__ import annotations

import copy
from typing import Any, Optional

from cmm.errors import CmmRuntimeError

MAX_COLLECTION_SIZE = 10_000_000


class CmmArray:
    """Fixed-size array with zero-based index access."""

    def __init__(self, elements: list[Any]) -> None:
        self.elements = list(elements)

    def clone(self) -> CmmArray:
        return CmmArray([copy_value(e) for e in self.elements])

    def get(self, index: int, line: int, col: int) -> Any:
        if index < 0 or index >= len(self.elements):
            raise CmmRuntimeError(
                "R006",
                f"index out of range (index {index}, length {len(self.elements)})",
                line,
                col,
                details={
                    "index": index,
                    "length": len(self.elements),
                    "max_index": max(0, len(self.elements) - 1),
                    "kind": "array",
                },
            )
        return self.elements[index]

    def set(self, index: int, val: Any, line: int, col: int) -> None:
        if index < 0 or index >= len(self.elements):
            raise CmmRuntimeError(
                "R006",
                f"index out of range (index {index}, length {len(self.elements)})",
                line,
                col,
                details={
                    "index": index,
                    "length": len(self.elements),
                    "max_index": max(0, len(self.elements) - 1),
                    "kind": "array",
                },
            )
        self.elements[index] = val

    def len(self) -> int:
        return len(self.elements)

    def contains(self, item: Any) -> bool:
        return _index_of(self.elements, item) != -1

    def index_of(self, item: Any) -> int:
        return _index_of(self.elements, item)

    def sort(self) -> None:
        self.elements = _sorted_copy(self.elements)

    def reverse(self) -> None:
        self.elements.reverse()


class CmmList:
    """Dynamic list with push, pop, insert, remove, clear."""

    def __init__(self, elements: list[Any]) -> None:
        self.elements = list(elements)

    def clone(self) -> CmmList:
        return CmmList([copy_value(e) for e in self.elements])

    def get(self, index: int, line: int, col: int) -> Any:
        if index < 0 or index >= len(self.elements):
            raise CmmRuntimeError(
                "R006",
                f"index out of range (index {index}, length {len(self.elements)})",
                line,
                col,
                details={
                    "index": index,
                    "length": len(self.elements),
                    "max_index": max(0, len(self.elements) - 1),
                    "kind": "list",
                },
            )
        return self.elements[index]

    def set(self, index: int, val: Any, line: int, col: int) -> None:
        if index < 0 or index >= len(self.elements):
            raise CmmRuntimeError(
                "R006",
                f"index out of range (index {index}, length {len(self.elements)})",
                line,
                col,
                details={
                    "index": index,
                    "length": len(self.elements),
                    "max_index": max(0, len(self.elements) - 1),
                    "kind": "list",
                },
            )
        self.elements[index] = val

    def len(self) -> int:
        return len(self.elements)

    def is_empty(self) -> bool:
        return len(self.elements) == 0

    def contains(self, item: Any) -> bool:
        return any(type(x) is type(item) and x == item for x in self.elements)

    def push(self, item: Any, line: int, col: int) -> None:
        if len(self.elements) + 1 > MAX_COLLECTION_SIZE:
            raise CmmRuntimeError(
                "R013",
                f"collection size limit exceeded ({MAX_COLLECTION_SIZE})",
                line,
                col,
                details={"limit": MAX_COLLECTION_SIZE, "kind": "list"},
            )
        self.elements.append(item)

    def pop(self, line: int, col: int) -> Any:
        if not self.elements:
            raise CmmRuntimeError("R012", "pop on empty list", line, col, details={"kind": "list"})
        return self.elements.pop()

    def insert(self, index: int, item: Any, line: int, col: int) -> None:
        if index < 0 or index > len(self.elements):
            raise CmmRuntimeError(
                "R006",
                f"index out of range (index {index}, length {len(self.elements)})",
                line,
                col,
                details={
                    "index": index,
                    "length": len(self.elements),
                    "max_index": max(0, len(self.elements) - 1),
                    "kind": "list",
                },
            )
        if len(self.elements) + 1 > MAX_COLLECTION_SIZE:
            raise CmmRuntimeError(
                "R013",
                f"collection size limit exceeded ({MAX_COLLECTION_SIZE})",
                line,
                col,
                details={"limit": MAX_COLLECTION_SIZE, "kind": "list"},
            )
        self.elements.insert(index, item)

    def remove(self, index: int, line: int, col: int) -> Any:
        if index < 0 or index >= len(self.elements):
            raise CmmRuntimeError(
                "R006",
                f"index out of range (index {index}, length {len(self.elements)})",
                line,
                col,
                details={
                    "index": index,
                    "length": len(self.elements),
                    "max_index": max(0, len(self.elements) - 1),
                    "kind": "list",
                },
            )
        return self.elements.pop(index)

    def clear(self) -> None:
        self.elements.clear()

    def index_of(self, item: Any) -> int:
        return _index_of(self.elements, item)

    def sort(self) -> None:
        self.elements = _sorted_copy(self.elements)

    def reverse(self) -> None:
        self.elements.reverse()


class CmmStack:
    """LIFO stack."""

    def __init__(self, elements: list[Any]) -> None:
        self.elements = list(elements)

    def clone(self) -> CmmStack:
        return CmmStack([copy_value(e) for e in self.elements])

    def push(self, item: Any, line: int, col: int) -> None:
        if len(self.elements) + 1 > MAX_COLLECTION_SIZE:
            raise CmmRuntimeError(
                "R013",
                f"collection size limit exceeded ({MAX_COLLECTION_SIZE})",
                line,
                col,
                details={"limit": MAX_COLLECTION_SIZE, "kind": "stack"},
            )
        self.elements.append(item)

    def pop(self, line: int, col: int) -> Any:
        if not self.elements:
            raise CmmRuntimeError("R012", "pop on empty stack", line, col, details={"kind": "stack"})
        return self.elements.pop()

    def peek(self, line: int, col: int) -> Any:
        if not self.elements:
            raise CmmRuntimeError("R012", "peek on empty stack", line, col, details={"kind": "stack"})
        return self.elements[-1]

    def len(self) -> int:
        return len(self.elements)

    def is_empty(self) -> bool:
        return len(self.elements) == 0

    def clear(self) -> None:
        self.elements.clear()


class CmmQueue:
    """FIFO queue."""

    def __init__(self, elements: list[Any]) -> None:
        self.elements = list(elements)

    def clone(self) -> CmmQueue:
        return CmmQueue([copy_value(e) for e in self.elements])

    def enqueue(self, item: Any, line: int, col: int) -> None:
        if len(self.elements) + 1 > MAX_COLLECTION_SIZE:
            raise CmmRuntimeError(
                "R013",
                f"collection size limit exceeded ({MAX_COLLECTION_SIZE})",
                line,
                col,
                details={"limit": MAX_COLLECTION_SIZE, "kind": "queue"},
            )
        self.elements.append(item)

    def dequeue(self, line: int, col: int) -> Any:
        if not self.elements:
            raise CmmRuntimeError("R012", "dequeue on empty queue", line, col, details={"kind": "queue"})
        return self.elements.pop(0)

    def peek(self, line: int, col: int) -> Any:
        if not self.elements:
            raise CmmRuntimeError("R012", "peek on empty queue", line, col, details={"kind": "queue"})
        return self.elements[0]

    def len(self) -> int:
        return len(self.elements)

    def is_empty(self) -> bool:
        return len(self.elements) == 0

    def clear(self) -> None:
        self.elements.clear()


def _key_repr(key: Any) -> str:
    if isinstance(key, bool):
        return "true" if key else "false"
    if isinstance(key, str):
        return '"' + key.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return str(key)


def _sorted_copy(elements: list[Any]) -> list[Any]:
    # Elements are statically known to be one primitive type. Strings sort by
    # Unicode code point; false < true.
    return sorted(elements)


def _index_of(elements: list[Any], item: Any) -> int:
    for i, e in enumerate(elements):
        if type(e) is type(item) and e == item:
            return i
    return -1


class CmmMap:
    """Hash map with insertion-ordered keys (v0.3). Keys are int, string or bool."""

    def __init__(self, entries: Optional[dict] = None) -> None:
        self.entries: dict = dict(entries) if entries else {}

    def clone(self) -> "CmmMap":
        return CmmMap({k: copy_value(v) for k, v in self.entries.items()})

    def get(self, key: Any, line: int, col: int) -> Any:
        if key not in self.entries:
            raise CmmRuntimeError(
                "R015",
                f"key {_key_repr(key)} not found in map",
                line,
                col,
                details={"key": _key_repr(key), "kind": "map"},
            )
        return self.entries[key]

    def get_or(self, key: Any, default: Any) -> Any:
        return self.entries.get(key, default)

    def set(self, key: Any, val: Any, line: int, col: int) -> None:
        if key not in self.entries and len(self.entries) >= MAX_COLLECTION_SIZE:
            raise CmmRuntimeError("R013", f"collection size limit exceeded ({MAX_COLLECTION_SIZE})", line, col, details={"limit": MAX_COLLECTION_SIZE})
        self.entries[key] = val

    put = set

    def contains(self, key: Any) -> bool:
        return key in self.entries

    def remove(self, key: Any, line: int, col: int) -> Any:
        val = self.get(key, line, col)
        del self.entries[key]
        return val

    def keys(self) -> list[Any]:
        return list(self.entries.keys())

    def values(self) -> list[Any]:
        return [copy_value(v) for v in self.entries.values()]

    def len(self) -> int:
        return len(self.entries)

    def is_empty(self) -> bool:
        return len(self.entries) == 0

    def clear(self) -> None:
        self.entries.clear()


class CmmSet:
    """Set with insertion-ordered elements (v0.3). Elements are int, string or bool."""

    def __init__(self, elements: Optional[list[Any]] = None) -> None:
        self.items: dict = dict.fromkeys(elements or [])

    def clone(self) -> "CmmSet":
        return CmmSet(list(self.items.keys()))

    def add(self, item: Any, line: int, col: int) -> None:
        if item not in self.items and len(self.items) >= MAX_COLLECTION_SIZE:
            raise CmmRuntimeError("R013", f"collection size limit exceeded ({MAX_COLLECTION_SIZE})", line, col, details={"limit": MAX_COLLECTION_SIZE})
        self.items[item] = None

    def remove(self, item: Any, line: int, col: int) -> None:
        if item not in self.items:
            raise CmmRuntimeError(
                "R015",
                f"value {_key_repr(item)} not found in set",
                line,
                col,
                details={"key": _key_repr(item), "kind": "set"},
            )
        del self.items[item]

    def contains(self, item: Any) -> bool:
        return item in self.items

    def to_list(self) -> list[Any]:
        return list(self.items.keys())

    def len(self) -> int:
        return len(self.items)

    def is_empty(self) -> bool:
        return len(self.items) == 0

    def clear(self) -> None:
        self.items.clear()


class CmmStruct:
    """Value of a user-defined struct type (v0.3). Fields keep declaration order."""

    def __init__(self, name: str, fields: dict) -> None:
        self.name = name
        self.fields: dict = dict(fields)

    def clone(self) -> "CmmStruct":
        return CmmStruct(self.name, {k: copy_value(v) for k, v in self.fields.items()})


def copy_value(val: Any) -> Any:
    """Ensure collections and structs are deeply cloned on assignment, parameter passing, and return."""
    if isinstance(val, (CmmArray, CmmList, CmmStack, CmmQueue, CmmMap, CmmSet, CmmStruct)):
        return val.clone()
    return val
