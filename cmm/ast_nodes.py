"""Abstract Syntax Tree (AST) node definitions for C-- v0.2.0."""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Union
from cmm.types import Type


@dataclass
class ASTNode:
    """Base class for all AST nodes."""

    line: int
    col: int


@dataclass
class Stmt(ASTNode):
    """Base class for all statement nodes."""

    pass


@dataclass
class Expr(ASTNode):
    """Base class for all expression nodes.

    Every expression node additionally has start_line and start_col = position
    of its first token, including a leading '(' when parenthesized (§12.5).
    """

    start_line: int
    start_col: int


@dataclass
class Param(ASTNode):
    """Function parameter definition."""

    name: str
    type: Type


@dataclass
class FunctionDef(ASTNode):
    """Function definition node.

    fn <name>(<params>) [ -> <ret_type> ] { <body> }
    """

    name: str
    params: list[Param]
    ret_type: Optional[Type]  # None means void function
    body: "Block"
    name_line: int = 1
    name_col: int = 1

    @property
    def return_type(self) -> Optional[Type]:
        return self.ret_type



@dataclass
class Program(ASTNode):
    """Root program node.

    module <module_name>;
    fn function1(...) ...
    fn main() { ... }
    """

    module_name: str
    functions: list[FunctionDef] = field(default_factory=list)
    consts: list["ConstDecl"] = field(default_factory=list)
    structs: list["StructDef"] = field(default_factory=list)

    def __init__(
        self,
        module_name: str,
        functions: Optional[list[FunctionDef]] = None,
        line: int = 1,
        col: int = 1,
        body: Optional["Block"] = None,
        consts: Optional[list["ConstDecl"]] = None,
        structs: Optional[list["StructDef"]] = None,
    ) -> None:
        self.line = line
        self.col = col
        self.module_name = module_name
        self.consts = list(consts) if consts else []
        self.structs = list(structs) if structs else []
        if functions is not None:
            self.functions = functions
        elif body is not None:
            self.functions = [
                FunctionDef(
                    name="main",
                    params=[],
                    ret_type=None,
                    body=body,
                    line=body.line,
                    col=body.col,
                )
            ]
        else:
            self.functions = []

    @property
    def body(self) -> "Block":
        """Compatibility property returning the Block of the 'main' function."""
        for fn in self.functions:
            if fn.name == "main":
                return fn.body
        return Block(statements=[], line=self.line, col=self.col)



@dataclass
class Block(Stmt):
    """A block of statements enclosed in braces { ... }."""

    statements: list[Stmt]


@dataclass
class VarDecl(Stmt):
    """Variable declaration: (let | mut) <name> = <init>;"""

    mutable: bool
    name: str
    name_line: int
    name_col: int
    init: Expr


@dataclass
class Assign(Stmt):
    """Assignment statement: <name> <op> <value>;

    line and col record the position of the target identifier (§12.5).
    op_line and op_col record the position of the operator token.
    """

    name: str
    op: str  # one of '=', '+=', '-=', '*=', '/=', '%='
    op_line: int
    op_col: int
    value: Expr


@dataclass
class IndexAssign(Stmt):
    """Element assignment statement: <name>[<index>] <op> <value>;

    line and col record the position of the target identifier.
    op_line and op_col record the position of the operator token.
    """

    name: str
    index: Expr
    op: str  # one of '=', '+=', '-=', '*=', '/=', '%='
    op_line: int
    op_col: int
    value: Expr


@dataclass
class Print(Stmt):
    """Print statement: print(<expr>);"""

    expr: Expr


@dataclass
class ReturnStmt(Stmt):
    """Return statement: return [ <expr> ];"""

    expr: Optional[Expr]


@dataclass
class Call(Expr):
    """Function call expression or statement: <name>(<args>)"""

    name: str
    args: list[Expr]

    def __init__(
        self,
        name: str,
        args: list[Expr],
        line: int,
        col: int,
        start_line: int = -1,
        start_col: int = -1,
    ) -> None:
        self.name = name
        self.args = args
        self.line = line
        self.col = col
        self.start_line = line if start_line == -1 else start_line
        self.start_col = col if start_col == -1 else start_col


@dataclass
class MethodCall(Expr):
    """Method call expression or statement: <receiver>.<method>(<args>)"""

    receiver_name: str
    method: str
    args: list[Expr]
    receiver_steps: list["PathStep"] = field(default_factory=list)
    receiver_expr: Optional[Expr] = None  # v0.3: non-variable receiver (non-mutating methods only)

    def __init__(
        self,
        receiver_name: str,
        method: str,
        args: list[Expr],
        line: int,
        col: int,
        start_line: int = -1,
        start_col: int = -1,
        receiver_steps: Optional[list["PathStep"]] = None,
        receiver_expr: Optional[Expr] = None,
    ) -> None:
        self.receiver_name = receiver_name
        self.method = method
        self.args = args
        self.receiver_steps = list(receiver_steps) if receiver_steps else []
        self.receiver_expr = receiver_expr
        self.line = line
        self.col = col
        self.start_line = line if start_line == -1 else start_line
        self.start_col = col if start_col == -1 else start_col


@dataclass
class CallStmt(Stmt):
    """Call statement wrapping a Call or MethodCall."""

    call: Union[Call, MethodCall]


@dataclass
class Index(Expr):
    """Indexing expression: <target>[<index>]"""

    target: Expr
    index: Expr

    def __init__(
        self,
        target: Expr,
        index: Expr,
        line: int,
        col: int,
        start_line: int = -1,
        start_col: int = -1,
    ) -> None:
        self.target = target
        self.index = index
        self.line = line
        self.col = col
        self.start_line = target.start_line if start_line == -1 else start_line
        self.start_col = target.start_col if start_col == -1 else start_col


@dataclass
class ArrayLiteral(Expr):
    """Array literal expression: [<expr>, ...]"""

    elements: list[Expr]

    def __init__(
        self,
        elements: list[Expr],
        line: int,
        col: int,
        start_line: int = -1,
        start_col: int = -1,
    ) -> None:
        self.elements = elements
        self.line = line
        self.col = col
        self.start_line = line if start_line == -1 else start_line
        self.start_col = col if start_col == -1 else start_col


@dataclass
class NewCollection(Expr):
    """New collection expression: array<T>(n, fill) or list<T>() / stack<T>() / queue<T>()"""

    kind: str  # 'array', 'list', 'stack', 'queue', 'set', 'map'
    elem_type: Type  # element type (value type for map)
    args: list[Expr]
    key_type: Optional[Type] = None  # map only

    def __init__(
        self,
        kind: str,
        elem_type: Type,
        args: list[Expr],
        line: int,
        col: int,
        start_line: int = -1,
        start_col: int = -1,
        key_type: Optional[Type] = None,
    ) -> None:
        self.kind = kind
        self.elem_type = elem_type
        self.args = args
        self.key_type = key_type
        self.line = line
        self.col = col
        self.start_line = line if start_line == -1 else start_line
        self.start_col = col if start_col == -1 else start_col


@dataclass
class CaseClause(ASTNode):
    """Case clause inside switch: case <values>: <block>"""

    values: list[Expr]
    body: Block


@dataclass
class SwitchStmt(Stmt):
    """Switch statement: switch (<selector>) { <cases> [ default: <default_body> ] }"""

    selector: Expr
    cases: list[CaseClause]
    default_body: Optional[Block]


@dataclass
class If(Stmt):
    """If statement: if (<cond>) <then_block> [ else (<else_branch>) ]"""

    cond: Expr
    then_block: Block
    else_branch: Optional[Union[Block, "If"]]


@dataclass
class While(Stmt):
    """While loop: while (<cond>) <body>"""

    cond: Expr
    body: Block


@dataclass
class DoWhile(Stmt):
    """Do-while loop: do <body> while (<cond>);"""

    body: Block
    cond: Expr


@dataclass
class For(Stmt):
    """For loop: for (<init>; <cond>; <update>) <body>"""

    init: Optional[Union[VarDecl, Assign, IndexAssign]]
    cond: Optional[Expr]
    update: Optional[Union[Assign, IndexAssign]]
    body: Block


@dataclass
class Literal(Expr):
    """Literal constant: int, float, bool, or string."""

    type: str  # "int", "float", "bool", "string"
    value: object

    def __init__(
        self,
        type: str,
        value: object,
        line: int,
        col: int,
        start_line: int = -1,
        start_col: int = -1,
    ) -> None:
        self.type = type
        self.value = value
        self.line = line
        self.col = col
        self.start_line = line if start_line == -1 else start_line
        self.start_col = col if start_col == -1 else start_col


@dataclass
class Variable(Expr):
    """Variable reference identifier."""

    name: str

    def __init__(
        self,
        name: str,
        line: int,
        col: int,
        start_line: int = -1,
        start_col: int = -1,
    ) -> None:
        self.name = name
        self.line = line
        self.col = col
        self.start_line = line if start_line == -1 else start_line
        self.start_col = col if start_col == -1 else start_col


@dataclass
class UnaryOp(Expr):
    """Unary prefix operation: (! | -) <operand>"""

    op: str
    operand: Expr

    def __init__(
        self,
        op: str,
        operand: Expr,
        line: int,
        col: int,
        start_line: int = -1,
        start_col: int = -1,
    ) -> None:
        self.op = op
        self.operand = operand
        self.line = line
        self.col = col
        self.start_line = line if start_line == -1 else start_line
        self.start_col = col if start_col == -1 else start_col


@dataclass
class BinaryOp(Expr):
    """Binary operation: <left> <op> <right>"""

    op: str
    left: Expr
    right: Expr

    def __init__(
        self,
        op: str,
        left: Expr,
        right: Expr,
        line: int,
        col: int,
        start_line: int = -1,
        start_col: int = -1,
    ) -> None:
        self.op = op
        self.left = left
        self.right = right
        self.line = line
        self.col = col
        self.start_line = left.start_line if start_line == -1 else start_line
        self.start_col = left.start_col if start_col == -1 else start_col


# ---------------------------------------------------------------------------
# v0.3 additions (algorithms edition)
# ---------------------------------------------------------------------------


@dataclass
class BreakStmt(Stmt):
    """break; -- leave the innermost enclosing loop."""

    pass


@dataclass
class ContinueStmt(Stmt):
    """continue; -- skip to the next iteration of the innermost enclosing loop."""

    pass


@dataclass
class ForIn(Stmt):
    """For-each loop: for (<var> in <iterable>) <body>

    <var> is a fresh immutable binding for each element. The loop iterates over
    a snapshot of the iterable (value semantics), so changing the collection in
    the body does not affect the iteration.
    """

    var_name: str
    var_line: int
    var_col: int
    iterable: Expr
    body: Block


@dataclass
class ConstDecl(ASTNode):
    """Module-level constant: const <name> = <init>;"""

    name: str
    name_line: int
    name_col: int
    init: Expr


@dataclass
class StructDef(ASTNode):
    """Struct type definition: struct <name> { <field>: <type>, ... }"""

    name: str
    fields: list[Param]
    name_line: int = 1
    name_col: int = 1


@dataclass
class FieldInit(ASTNode):
    """One field initializer inside a struct literal: <name>: <value>"""

    name: str
    value: Expr


@dataclass
class StructLiteral(Expr):
    """Struct construction expression: <Name> { <field>: <expr>, ... }"""

    struct_name: str
    fields: list[FieldInit]

    def __init__(
        self,
        struct_name: str,
        fields: list[FieldInit],
        line: int,
        col: int,
        start_line: int = -1,
        start_col: int = -1,
    ) -> None:
        self.struct_name = struct_name
        self.fields = fields
        self.line = line
        self.col = col
        self.start_line = line if start_line == -1 else start_line
        self.start_col = col if start_col == -1 else start_col


@dataclass
class FieldAccess(Expr):
    """Struct field read: <target>.<field>"""

    target: Expr
    field: str

    def __init__(
        self,
        target: Expr,
        field: str,
        line: int,
        col: int,
        start_line: int = -1,
        start_col: int = -1,
    ) -> None:
        self.target = target
        self.field = field
        self.line = line
        self.col = col
        self.start_line = target.start_line if start_line == -1 else start_line
        self.start_col = target.start_col if start_col == -1 else start_col


@dataclass
class PathStep(ASTNode):
    """One step of an assignment target or method receiver path.

    kind == "index": ``[index]``;  kind == "field": ``.field``.
    line/col point at the '[' or the field name.
    """

    kind: str
    index: Optional[Expr] = None
    field: Optional[str] = None


@dataclass
class PathAssign(Stmt):
    """Assignment to a nested place: <name><steps> <op> <value>;

    Used for every target that is more than a single index, e.g.
    ``grid[i][j] = 1;``, ``p.x += 2;`` or ``people[0].age = 30;``.
    line/col record the position of the root identifier.
    """

    name: str
    steps: list[PathStep]
    op: str
    op_line: int
    op_col: int
    value: Expr
