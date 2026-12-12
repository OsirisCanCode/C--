"""Semantic analyzer and type-checking engine for C-- v0.2.0 per §A6 and §A7.1."""

from __future__ import annotations

from typing import Optional, Any
from cmm.ast_nodes import (
    ArrayLiteral,
    Assign,
    BinaryOp,
    Block,
    BreakStmt,
    Call,
    CallStmt,
    CaseClause,
    ConstDecl,
    ContinueStmt,
    DoWhile,
    Expr,
    FieldAccess,
    For,
    ForIn,
    FunctionDef,
    If,
    Index,
    IndexAssign,
    Literal,
    MethodCall,
    NewCollection,
    Param,
    PathAssign,
    PathStep,
    Print,
    Program,
    ReturnStmt,
    Stmt,
    StructDef,
    StructLiteral,
    SwitchStmt,
    UnaryOp,
    VarDecl,
    Variable,
    While,
)
from cmm.builtins import BUILTIN_FUNCTION_NAMES, COLLECTION_METHODS, METHODS_NEEDING_COMPARABLE
from cmm.errors import SemanticError
from cmm.suggest import find_suggestion
from cmm.types import (
    BINARY_OPERATORS,
    Symbol,
    Type,
    UNARY_OPERATORS,
)


class SemanticAnalyzer:
    """Two-pass semantic analyzer implementing C-- v0.2.0 semantics."""

    def __init__(self) -> None:
        self._scopes: list[dict[str, Symbol]] = []
        self._functions: dict[str, FunctionDef] = {}
        self._errors: list[SemanticError] = []
        self._current_function: Optional[FunctionDef] = None
        self._structs: dict[str, StructDef] = {}
        self._globals: dict[str, Symbol] = {}
        self._loop_depth = 0

    def _push_scope(self) -> None:
        self._scopes.append({})

    def _pop_scope(self) -> None:
        self._scopes.pop()

    def _lookup(self, name: str) -> Optional[Symbol]:
        for scope in reversed(self._scopes):
            if name in scope:
                return scope[name]
        return None

    def _define(self, name: str, symbol: Symbol) -> None:
        if self._scopes:
            self._scopes[-1][name] = symbol

    def _visible_variable_names(self) -> list[str]:
        names: list[str] = []
        for scope in self._scopes:
            names.extend(scope.keys())
        return names

    def _record_error(
        self,
        code: str,
        message: str,
        line: int,
        col: int,
        details: Optional[dict[str, Any]] = None,
    ) -> None:
        self._errors.append(SemanticError(code, message, line, col, details=details))

    def analyze_program(self, program: Program) -> list[SemanticError]:
        """Analyze full program per §A8.3 (plus v0.3 structs and constants)."""
        # Pass 0: Collect struct definitions, then validate their fields
        for sd in program.structs:
            if sd.name in self._structs:
                self._record_error("E036", f"struct '{sd.name}' is already defined", sd.name_line, sd.name_col, details={"name": sd.name, "token_len": len(sd.name)})
            else:
                self._structs[sd.name] = sd
        for sd in program.structs:
            if self._structs.get(sd.name) is not sd:
                continue
            seen_fields: set[str] = set()
            for f in sd.fields:
                if f.name in seen_fields:
                    self._record_error("E039", f"duplicate field '{f.name}' in struct '{sd.name}'", f.line, f.col, details={"name": f.name, "struct": sd.name, "token_len": len(f.name)})
                seen_fields.add(f.name)
                self._check_type(f.type, f.line, f.col)
        self._check_struct_cycles()

        # Pass 1: Collect function signatures
        for fn in program.functions:
            fn_name = fn.name
            if fn_name in BUILTIN_FUNCTION_NAMES:
                self._record_error("E010", f"cannot redefine built-in function '{fn_name}'", fn.line, fn.col, details={"name": fn_name, "token_len": len(fn_name)})
            elif fn_name in self._functions:
                self._record_error("E009", f"function '{fn_name}' is already defined", fn.line, fn.col, details={"name": fn_name, "token_len": len(fn_name)})
            else:
                self._functions[fn_name] = fn

        # Verify 'main' exists and signature
        if "main" not in self._functions:
            self._record_error("E008", "undefined function 'main'", program.line, program.col, details={"name": "main", "token_len": 4})
        else:
            main_fn = self._functions["main"]
            if len(main_fn.params) > 0 or main_fn.ret_type is not None:
                self._record_error("E017", "'main' must have no parameters and no return type", main_fn.line, main_fn.col, details={"name": "main", "token_len": 4})

        for fn in program.functions:
            for p in fn.params:
                self._check_type(p.type, p.line, p.col)
            if fn.ret_type is not None:
                self._check_type(fn.ret_type, fn.name_line, fn.name_col)

        # Module-level constants, in source order (each may use earlier ones)
        self._scopes = [self._globals]
        for cd in program.consts:
            self._analyze_const(cd)
        self._scopes = []

        # Pass 2: Check each function body
        for fn in program.functions:
            self._analyze_function(fn)

        # Sort errors by (line, col)
        self._errors.sort(key=lambda e: (e.line, e.col))
        return self._errors

    def _analyze_function(self, fn: FunctionDef) -> None:
        self._current_function = fn
        self._loop_depth = 0
        self._scopes = [self._globals]  # constants are visible everywhere
        self._push_scope()  # Parameter scope

        param_names: set[str] = set()
        for p in fn.params:
            if p.name in param_names:
                self._record_error("E031", f"duplicate parameter '{p.name}'", p.line, p.col, details={"name": p.name, "token_len": len(p.name)})
            else:
                param_names.add(p.name)
                # Parameters are immutable bindings (like 'let')
                self._define(p.name, Symbol(type=p.type, mutable=False, decl_line=p.line, decl_col=p.col))

        # Check body block in child scope (so body can shadow parameters)
        self._analyze_block(fn.body)
        self._pop_scope()
        self._scopes = []

        # Check definitely returns rule (§A6.1.8)
        if fn.ret_type is not None:
            if not self._definitely_returns(fn.body):
                self._record_error(
                    "E013",
                    f"function '{fn.name}' does not return a value on all paths",
                    fn.name_line,
                    fn.name_col,
                    details={"name": fn.name, "ret": str(fn.ret_type), "token_len": len(fn.name)},
                )

    def _definitely_returns(self, stmt: Stmt) -> bool:
        """Conservative 'definitely returns' checker per §A6.1.8."""
        if isinstance(stmt, ReturnStmt):
            return True
        elif isinstance(stmt, Block):
            return any(self._definitely_returns(s) for s in stmt.statements)
        elif isinstance(stmt, If):
            if stmt.else_branch is None:
                return False
            then_ret = self._definitely_returns(stmt.then_block)
            else_ret = self._definitely_returns(stmt.else_branch)
            return then_ret and else_ret
        elif isinstance(stmt, SwitchStmt):
            if stmt.default_body is None:
                return False
            default_ret = self._definitely_returns(stmt.default_body)
            cases_ret = all(self._definitely_returns(c.body) for c in stmt.cases)
            return default_ret and cases_ret
        elif isinstance(stmt, DoWhile):
            return self._definitely_returns(stmt.body) and not self._contains_break(stmt.body)
        elif isinstance(stmt, While):
            # 'while (true)' without 'break' never finishes normally.
            return (
                isinstance(stmt.cond, Literal)
                and stmt.cond.value is True
                and not self._contains_break(stmt.body)
            )
        elif isinstance(stmt, For):
            # 'for (...; ; ...)' without a condition and without 'break' never finishes normally.
            return stmt.cond is None and not self._contains_break(stmt.body)
        return False

    def _contains_break(self, stmt: Stmt) -> bool:
        """True if stmt contains a 'break' that targets the enclosing loop
        (breaks inside nested loops do not count)."""
        if isinstance(stmt, BreakStmt):
            return True
        if isinstance(stmt, Block):
            return any(self._contains_break(s) for s in stmt.statements)
        if isinstance(stmt, If):
            if self._contains_break(stmt.then_block):
                return True
            return stmt.else_branch is not None and self._contains_break(stmt.else_branch)
        if isinstance(stmt, SwitchStmt):
            if any(self._contains_break(c.body) for c in stmt.cases):
                return True
            return stmt.default_body is not None and self._contains_break(stmt.default_body)
        return False

    def _analyze_block(self, block: Block) -> None:
        self._push_scope()
        try:
            for stmt in block.statements:
                self._analyze_stmt(stmt)
        finally:
            self._pop_scope()

    def _analyze_stmt(self, stmt: Stmt) -> None:
        if isinstance(stmt, VarDecl):
            self._analyze_var_decl(stmt)
        elif isinstance(stmt, Assign):
            self._analyze_assign(stmt)
        elif isinstance(stmt, IndexAssign):
            self._analyze_index_assign(stmt)
        elif isinstance(stmt, CallStmt):
            self._analyze_call_stmt(stmt)
        elif isinstance(stmt, Print):
            self._analyze_print(stmt)
        elif isinstance(stmt, ReturnStmt):
            self._analyze_return_stmt(stmt)
        elif isinstance(stmt, If):
            self._analyze_if(stmt)
        elif isinstance(stmt, While):
            self._analyze_while(stmt)
        elif isinstance(stmt, DoWhile):
            self._analyze_do_while(stmt)
        elif isinstance(stmt, For):
            self._analyze_for(stmt)
        elif isinstance(stmt, SwitchStmt):
            self._analyze_switch_stmt(stmt)
        elif isinstance(stmt, Block):
            self._analyze_block(stmt)
        elif isinstance(stmt, PathAssign):
            self._analyze_path_assign(stmt)
        elif isinstance(stmt, ForIn):
            self._analyze_for_in(stmt)
        elif isinstance(stmt, (BreakStmt, ContinueStmt)):
            if self._loop_depth == 0:
                word = "break" if isinstance(stmt, BreakStmt) else "continue"
                self._record_error("E032", f"'{word}' can only be used inside a loop", stmt.line, stmt.col, details={"word": word, "token_len": len(word)})

    def _analyze_var_decl(self, stmt: VarDecl) -> None:
        init_type = self._analyze_expr(stmt.init)
        current_scope = self._scopes[-1]
        if stmt.name in current_scope:
            existing = current_scope[stmt.name]
            self._record_error(
                "E002",
                f"variable '{stmt.name}' is already declared in this scope (at line {existing.decl_line}, column {existing.decl_col})",
                stmt.name_line,
                stmt.name_col,
                details={"name": stmt.name, "decl_line": existing.decl_line, "decl_col": existing.decl_col, "token_len": len(stmt.name)},
            )
        else:
            self._define(stmt.name, Symbol(type=init_type, mutable=stmt.mutable, decl_line=stmt.name_line, decl_col=stmt.name_col))

    def _analyze_assign(self, stmt: Assign) -> None:
        symbol = self._lookup(stmt.name)
        val_type = self._analyze_expr(stmt.value)
        if symbol is None:
            sugg = find_suggestion(stmt.name, self._visible_variable_names())
            self._record_error("E001", f"undeclared variable '{stmt.name}'", stmt.line, stmt.col, details={"name": stmt.name, "token_len": len(stmt.name), "suggestion": sugg})
            return

        if symbol.is_const:
            self._record_const_modification(stmt.name, symbol, stmt.line, stmt.col)
            return

        if not symbol.mutable:
            self._record_error(
                "E003",
                f"cannot assign to immutable variable '{stmt.name}' (declared with 'let' at line {symbol.decl_line}, column {symbol.decl_col}); declare it with 'mut' to allow assignment",
                stmt.line,
                stmt.col,
                details={"name": stmt.name, "decl_line": symbol.decl_line, "decl_col": symbol.decl_col, "token_len": len(stmt.name)},
            )
            return

        if symbol.type == Type.INVALID or val_type == Type.INVALID:
            return

        if stmt.op == "=":
            if symbol.type != val_type:
                self._record_error(
                    "E007",
                    f"cannot assign value of type {val_type} to variable '{stmt.name}' of type {symbol.type}",
                    stmt.line,
                    stmt.col,
                    details={"name": stmt.name, "ltype": str(symbol.type), "rtype": str(val_type), "token_len": len(stmt.name)},
                )
        else:
            from cmm.types import COMPOUND_TO_BINARY
            base_op = COMPOUND_TO_BINARY[stmt.op]
            if (base_op, symbol.type, val_type) not in BINARY_OPERATORS:
                self._record_error(
                    "E006",
                    f"operator '{stmt.op}' cannot be applied to {symbol.type} and {val_type}",
                    stmt.op_line,
                    stmt.op_col,
                    details={"op": stmt.op, "ltype": str(symbol.type), "rtype": str(val_type), "token_len": len(stmt.op)},
                )
            else:
                op_result = BINARY_OPERATORS[(base_op, symbol.type, val_type)]
                if op_result != symbol.type:
                    self._record_error(
                        "E007",
                        f"cannot assign value of type {op_result} to variable '{stmt.name}' of type {symbol.type}",
                        stmt.line,
                        stmt.col,
                        details={"name": stmt.name, "ltype": str(symbol.type), "rtype": str(op_result), "token_len": len(stmt.name)},
                    )

    def _analyze_index_assign(self, stmt: IndexAssign) -> None:
        symbol = self._lookup(stmt.name)
        idx_type = self._analyze_expr(stmt.index)
        val_type = self._analyze_expr(stmt.value)

        if symbol is None:
            sugg = find_suggestion(stmt.name, self._visible_variable_names())
            self._record_error("E001", f"undeclared variable '{stmt.name}'", stmt.line, stmt.col, details={"name": stmt.name, "token_len": len(stmt.name), "suggestion": sugg})
            return

        if symbol.type == Type.STRING:
            self._record_error("E030", "strings are immutable; cannot assign to an element", stmt.line, stmt.col, details={"v": stmt.name, "token_len": len(stmt.name)})
            return

        if symbol.is_const:
            self._record_const_modification(stmt.name, symbol, stmt.line, stmt.col)
            return

        if not symbol.mutable:
            self._record_error("E029", f"cannot assign to element of immutable variable '{stmt.name}'", stmt.line, stmt.col, details={"v": stmt.name, "token_len": len(stmt.name)})
            return

        if symbol.type == Type.INVALID:
            return

        if symbol.type.name not in ("array", "list", "map"):
            self._record_error("E024", f"type {symbol.type} cannot be indexed", stmt.line, stmt.col, details={"type": str(symbol.type), "token_len": len(stmt.name)})
            return

        if symbol.type.name == "map":
            self._check_map_key(symbol.type, idx_type, stmt.index)
        elif idx_type != Type.INT and idx_type != Type.INVALID:
            self._record_error("E025", f"index must be int, got {idx_type}", stmt.index.start_line, stmt.index.start_col, details={"type": str(idx_type), "token_len": 1})

        elem_type = symbol.type.elem if symbol.type.elem else Type.INVALID
        if elem_type == Type.INVALID or val_type == Type.INVALID:
            return

        if stmt.op == "=":
            if elem_type != val_type:
                self._record_error(
                    "E007",
                    f"cannot assign value of type {val_type} to variable '{stmt.name}' of type {elem_type}",
                    stmt.line,
                    stmt.col,
                    details={"name": stmt.name, "ltype": str(elem_type), "rtype": str(val_type), "token_len": len(stmt.name)},
                )
        else:
            from cmm.types import COMPOUND_TO_BINARY
            base_op = COMPOUND_TO_BINARY[stmt.op]
            if (base_op, elem_type, val_type) not in BINARY_OPERATORS:
                self._record_error("E006", f"operator '{stmt.op}' cannot be applied to {elem_type} and {val_type}", stmt.op_line, stmt.op_col, details={"op": stmt.op, "ltype": str(elem_type), "rtype": str(val_type), "token_len": len(stmt.op)})
            else:
                op_result = BINARY_OPERATORS[(base_op, elem_type, val_type)]
                if op_result != elem_type:
                    self._record_error("E007", f"cannot assign value of type {op_result} to variable '{stmt.name}' of type {elem_type}", stmt.line, stmt.col, details={"name": stmt.name, "ltype": str(elem_type), "rtype": str(op_result), "token_len": len(stmt.name)})


    def _analyze_call_stmt(self, stmt: CallStmt) -> None:
        # In statement context, returning void is allowed
        self._analyze_expr(stmt.call, is_statement=True)

    def _analyze_print(self, stmt: Print) -> None:
        self._analyze_expr(stmt.expr)

    def _analyze_return_stmt(self, stmt: ReturnStmt) -> None:
        if self._current_function is None:
            return
        if self._current_function.ret_type is None:
            # Void function
            if stmt.expr is not None:
                self._analyze_expr(stmt.expr)
                self._record_error("E014", f"void function '{self._current_function.name}' cannot return a value", stmt.line, stmt.col, details={"name": self._current_function.name, "token_len": 6})
        else:
            # Non-void function
            if stmt.expr is None:
                self._record_error("E015", f"function '{self._current_function.name}' must return a value of type {self._current_function.ret_type}", stmt.line, stmt.col, details={"name": self._current_function.name, "ret": str(self._current_function.ret_type), "token_len": 6})
            else:
                ret_val_type = self._analyze_expr(stmt.expr)
                if ret_val_type != Type.INVALID and ret_val_type != self._current_function.ret_type:
                    self._record_error(
                        "E016",
                        f"cannot return {ret_val_type} from function '{self._current_function.name}' declared to return {self._current_function.ret_type}",
                        stmt.expr.start_line,
                        stmt.expr.start_col,
                        details={"name": self._current_function.name, "expected_ret": str(self._current_function.ret_type), "got_ret": str(ret_val_type), "token_len": 6},
                    )

    def _analyze_if(self, stmt: If) -> None:
        cond_type = self._analyze_expr(stmt.cond)
        if cond_type != Type.BOOL and cond_type != Type.INVALID:
            self._record_error("E004", f"condition must be of type bool, found {cond_type}", stmt.cond.start_line, stmt.cond.start_col, details={"type": str(cond_type), "token_len": 1})
        self._analyze_block(stmt.then_block)
        if stmt.else_branch is not None:
            if isinstance(stmt.else_branch, Block):
                self._analyze_block(stmt.else_branch)
            else:
                self._analyze_if(stmt.else_branch)

    def _analyze_while(self, stmt: While) -> None:
        cond_type = self._analyze_expr(stmt.cond)
        if cond_type != Type.BOOL and cond_type != Type.INVALID:
            self._record_error("E004", f"condition must be of type bool, found {cond_type}", stmt.cond.start_line, stmt.cond.start_col, details={"type": str(cond_type), "token_len": 1})
        self._loop_depth += 1
        try:
            self._analyze_block(stmt.body)
        finally:
            self._loop_depth -= 1

    def _analyze_do_while(self, stmt: DoWhile) -> None:
        self._loop_depth += 1
        try:
            self._analyze_block(stmt.body)
        finally:
            self._loop_depth -= 1
        cond_type = self._analyze_expr(stmt.cond)
        if cond_type != Type.BOOL and cond_type != Type.INVALID:
            self._record_error("E004", f"condition must be of type bool, found {cond_type}", stmt.cond.start_line, stmt.cond.start_col, details={"type": str(cond_type), "token_len": 1})

    def _analyze_for(self, stmt: For) -> None:
        self._push_scope()
        try:
            if stmt.init is not None:
                if isinstance(stmt.init, VarDecl):
                    self._analyze_var_decl(stmt.init)
                elif isinstance(stmt.init, Assign):
                    self._analyze_assign(stmt.init)
                elif isinstance(stmt.init, IndexAssign):
                    self._analyze_index_assign(stmt.init)
                elif isinstance(stmt.init, PathAssign):
                    self._analyze_path_assign(stmt.init)

            if stmt.cond is not None:
                cond_type = self._analyze_expr(stmt.cond)
                if cond_type != Type.BOOL and cond_type != Type.INVALID:
                    self._record_error("E004", f"condition must be of type bool, found {cond_type}", stmt.cond.start_line, stmt.cond.start_col, details={"type": str(cond_type), "token_len": 1})

            if stmt.update is not None:
                if isinstance(stmt.update, Assign):
                    self._analyze_assign(stmt.update)
                elif isinstance(stmt.update, IndexAssign):
                    self._analyze_index_assign(stmt.update)
                elif isinstance(stmt.update, PathAssign):
                    self._analyze_path_assign(stmt.update)

            self._loop_depth += 1
            try:
                self._analyze_block(stmt.body)
            finally:
                self._loop_depth -= 1
        finally:
            self._pop_scope()

    def _analyze_switch_stmt(self, stmt: SwitchStmt) -> None:
        sel_type = self._analyze_expr(stmt.selector)
        if sel_type != Type.INVALID and sel_type not in (Type.INT, Type.STRING):
            self._record_error("E021", f"switch selector must be int or string, got {sel_type}", stmt.selector.start_line, stmt.selector.start_col, details={"type": str(sel_type), "token_len": 1})

        seen_values: set[object] = set()
        for clause in stmt.cases:
            for val_expr in clause.values:
                val_type = self._analyze_expr(val_expr)
                if sel_type in (Type.INT, Type.STRING) and val_type != Type.INVALID and val_type != sel_type:
                    self._record_error("E022", f"case value of type {val_type} does not match switch selector of type {sel_type}", val_expr.start_line, val_expr.start_col, details={"case_type": str(val_type), "selector_type": str(sel_type), "token_len": 1})
                if isinstance(val_expr, Literal):
                    if val_expr.value in seen_values:
                        self._record_error("E023", f"duplicate case value {val_expr.value}", val_expr.line, val_expr.col, details={"val": str(val_expr.value), "token_len": 1})
                    else:
                        seen_values.add(val_expr.value)
            self._analyze_block(clause.body)

        if stmt.default_body is not None:
            self._analyze_block(stmt.default_body)

    # -------------------------------------------------------------------------
    # Expression Analysis
    # -------------------------------------------------------------------------

    def _analyze_expr(self, expr: Expr, is_statement: bool = False) -> Type:
        if isinstance(expr, Literal):
            if expr.type == "int":
                return Type.INT
            elif expr.type == "float":
                return Type.FLOAT
            elif expr.type == "bool":
                return Type.BOOL
            elif expr.type == "string":
                return Type.STRING
            return Type.INVALID

        elif isinstance(expr, Variable):
            sym = self._lookup(expr.name)
            if sym is None:
                sugg = find_suggestion(expr.name, self._visible_variable_names())
                self._record_error("E001", f"undeclared variable '{expr.name}'", expr.line, expr.col, details={"name": expr.name, "token_len": len(expr.name), "suggestion": sugg})
                return Type.INVALID
            return sym.type

        elif isinstance(expr, UnaryOp):
            operand_type = self._analyze_expr(expr.operand)
            if operand_type == Type.INVALID:
                return Type.INVALID
            if (expr.op, operand_type) not in UNARY_OPERATORS:
                self._record_error(
                    "E005",
                    f"operator '{expr.op}' cannot be applied to {operand_type}",
                    expr.line,
                    expr.col,
                    details={"op": expr.op, "type": str(operand_type), "token_len": len(expr.op)},
                )
                return Type.INVALID
            return UNARY_OPERATORS[(expr.op, operand_type)]

        elif isinstance(expr, BinaryOp):
            left_type = self._analyze_expr(expr.left)
            right_type = self._analyze_expr(expr.right)
            if left_type == Type.INVALID or right_type == Type.INVALID:
                return Type.INVALID

            if (expr.op, left_type, right_type) not in BINARY_OPERATORS:
                self._record_error(
                    "E006",
                    f"operator '{expr.op}' cannot be applied to {left_type} and {right_type}",
                    expr.line,
                    expr.col,
                    details={"op": expr.op, "ltype": str(left_type), "rtype": str(right_type), "token_len": len(expr.op)},
                )
                return Type.INVALID
            return BINARY_OPERATORS[(expr.op, left_type, right_type)]


        elif isinstance(expr, Call):
            return self._analyze_call(expr, is_statement=is_statement)

        elif isinstance(expr, MethodCall):
            return self._analyze_method_call(expr, is_statement=is_statement)

        elif isinstance(expr, Index):
            target_type = self._analyze_expr(expr.target)
            idx_type = self._analyze_expr(expr.index)

            if target_type != Type.INVALID and not target_type.is_indexable():
                self._record_error("E024", f"type {target_type} cannot be indexed", expr.line, expr.col, details={"type": str(target_type), "token_len": 1})
                return Type.INVALID

            if target_type.name == "map":
                self._check_map_key(target_type, idx_type, expr.index)
                return target_type.elem if target_type.elem else Type.INVALID

            if idx_type != Type.INVALID and idx_type != Type.INT:
                self._record_error("E025", f"index must be int, got {idx_type}", expr.index.start_line, expr.index.start_col, details={"type": str(idx_type), "token_len": 1})

            if target_type == Type.STRING:
                return Type.STRING
            elif target_type.elem is not None:
                return target_type.elem
            return Type.INVALID

        elif isinstance(expr, ArrayLiteral):
            if not expr.elements:
                return Type.INVALID
            elem_types = [self._analyze_expr(e) for e in expr.elements]
            t0 = elem_types[0]
            if t0 == Type.VOID:
                self._record_error("E027", "array literal elements must all have the same type", expr.elements[0].start_line, expr.elements[0].start_col, details={"token_len": 1})
                return Type.INVALID
            if t0 == Type.INVALID:
                return Type.INVALID

            for i, et in enumerate(elem_types[1:], start=1):
                if et != t0 and et != Type.INVALID:
                    self._record_error("E027", "array literal elements must all have the same type", expr.elements[i].start_line, expr.elements[i].start_col, details={"token_len": 1})
                    return Type.INVALID

            return Type.coll("array", t0)

        elif isinstance(expr, NewCollection):
            arg_types = [self._analyze_expr(a) for a in expr.args]
            if expr.kind == "map":
                coll_t = Type.map_of(expr.key_type, expr.elem_type)
            else:
                coll_t = Type.coll(expr.kind, expr.elem_type)
            if not self._check_type(coll_t, expr.line, expr.col):
                return Type.INVALID
            if expr.kind == "array":
                if len(arg_types) != 2:
                    self._record_error("E011", f"constructor 'array' expects 2 argument(s), got {len(arg_types)}", expr.line, expr.col, details={"name": "array", "kind": "constructor", "expected_count": 2, "got_count": len(arg_types), "token_len": 5})
                else:
                    if arg_types[0] != Type.INT and arg_types[0] != Type.INVALID:
                        self._record_error("E012", f"argument 1 of constructor 'array' must be int, got {arg_types[0]}", expr.args[0].start_line, expr.args[0].start_col, details={"name": "array", "kind": "constructor", "arg_idx": 1, "expected_type": "int", "got_type": str(arg_types[0]), "token_len": 1})
                    if arg_types[1] != expr.elem_type and arg_types[1] != Type.INVALID:
                        self._record_error("E012", f"argument 2 of constructor 'array' must be {expr.elem_type}, got {arg_types[1]}", expr.args[1].start_line, expr.args[1].start_col, details={"name": "array", "kind": "constructor", "arg_idx": 2, "expected_type": str(expr.elem_type), "got_type": str(arg_types[1]), "token_len": 1})
            elif expr.kind in ("list", "stack", "queue", "set", "map"):
                if len(arg_types) != 0:
                    self._record_error("E011", f"constructor '{expr.kind}' expects 0 argument(s), got {len(arg_types)}", expr.line, expr.col, details={"name": expr.kind, "kind": "constructor", "expected_count": 0, "got_count": len(arg_types), "token_len": len(expr.kind)})

            return coll_t

        elif isinstance(expr, FieldAccess):
            target_type = self._analyze_expr(expr.target)
            return self._field_type(target_type, expr.field, expr.line, expr.col)

        elif isinstance(expr, StructLiteral):
            return self._analyze_struct_literal(expr)

        return Type.INVALID

    def _analyze_call(self, call: Call, is_statement: bool = False) -> Type:
        name = call.name
        arg_types = [self._analyze_expr(a) for a in call.args]

        if name == "main":
            self._record_error("E019", "'main' cannot be called", call.line, call.col, details={"name": "main", "token_len": 4})
            return Type.INVALID

        if name in BUILTIN_FUNCTION_NAMES:
            if name == "input":
                if len(arg_types) == 0:
                    ret_t = Type.STRING
                elif len(arg_types) == 1:
                    if arg_types[0] != Type.STRING and arg_types[0] != Type.INVALID:
                        self._record_error("E012", f"argument 1 of function 'input' must be string, got {arg_types[0]}", call.args[0].start_line, call.args[0].start_col, details={"name": "input", "kind": "function", "arg_idx": 1, "expected_type": "string", "got_type": str(arg_types[0]), "token_len": 1})
                    ret_t = Type.STRING
                else:
                    self._record_error("E011", f"function 'input' expects 1 argument(s), got {len(arg_types)}", call.line, call.col, details={"name": "input", "kind": "function", "expected_count": 1, "got_count": len(arg_types), "token_len": 5})
                    ret_t = Type.STRING
            elif name in ("parse_int", "parse_float"):
                exp_t = Type.INT if name == "parse_int" else Type.FLOAT
                if len(arg_types) != 1:
                    self._record_error("E011", f"function '{name}' expects 1 argument(s), got {len(arg_types)}", call.line, call.col, details={"name": name, "kind": "function", "expected_count": 1, "got_count": len(arg_types), "token_len": len(name)})
                else:
                    if arg_types[0] != Type.STRING and arg_types[0] != Type.INVALID:
                        self._record_error("E012", f"argument 1 of function '{name}' must be string, got {arg_types[0]}", call.args[0].start_line, call.args[0].start_col, details={"name": name, "kind": "function", "arg_idx": 1, "expected_type": "string", "got_type": str(arg_types[0]), "token_len": 1})
                ret_t = exp_t
            else:
                ret_t = self._analyze_v03_builtin(call, arg_types)
            return ret_t

        if name not in self._functions:
            sugg = find_suggestion(name, list(self._functions.keys()) + list(BUILTIN_FUNCTION_NAMES))
            self._record_error("E008", f"undefined function '{name}'", call.line, call.col, details={"name": name, "token_len": len(name), "suggestion": sugg})
            return Type.INVALID

        fn = self._functions[name]
        if len(arg_types) != len(fn.params):
            self._record_error("E011", f"function '{name}' expects {len(fn.params)} argument(s), got {len(arg_types)}", call.line, call.col, details={"name": name, "kind": "function", "expected_count": len(fn.params), "got_count": len(arg_types), "token_len": len(name)})
        else:
            for i, (at, p) in enumerate(zip(arg_types, fn.params), start=1):
                if at != p.type and at != Type.INVALID:
                    self._record_error("E012", f"argument {i} of function '{name}' must be {p.type}, got {at}", call.args[i - 1].start_line, call.args[i - 1].start_col, details={"name": name, "kind": "function", "arg_idx": i, "expected_type": str(p.type), "got_type": str(at), "token_len": 1})

        ret_type = fn.ret_type if fn.ret_type is not None else Type.VOID
        if ret_type == Type.VOID and not is_statement:
            self._record_error("E020", f"function '{name}' returns no value and cannot be used in an expression", call.line, call.col, details={"name": name, "kind": "function", "token_len": len(name)})
        return ret_type

    def _analyze_method_call(self, call: MethodCall, is_statement: bool = False) -> Type:
        if call.receiver_expr is not None:
            return self._analyze_temp_method_call(call, is_statement)
        receiver_sym = self._lookup(call.receiver_name)
        if receiver_sym is None:
            for st in call.receiver_steps:
                if st.kind == "index" and st.index is not None:
                    self._analyze_expr(st.index)
            arg_types = [self._analyze_expr(a) for a in call.args]
            sugg = find_suggestion(call.receiver_name, self._visible_variable_names())
            self._record_error("E001", f"use of undeclared variable '{call.receiver_name}'", call.line, call.col, details={"name": call.receiver_name, "token_len": len(call.receiver_name), "suggestion": sugg})
            return Type.INVALID

        rec_type = self._resolve_steps(receiver_sym.type, call.receiver_steps)
        arg_types = [self._analyze_expr(a) for a in call.args]
        if rec_type == Type.INVALID:
            return Type.INVALID

        kind = rec_type.name
        methods = COLLECTION_METHODS.get(kind, {})

        if call.method not in methods:
            sugg = find_suggestion(call.method, list(methods.keys()))
            available = ", ".join(sorted(methods.keys())) if methods else "(none)"
            self._record_error("E026", f"type {rec_type} has no method '{call.method}'", call.line, call.col, details={"name": call.method, "type": str(rec_type), "available_methods": available, "token_len": len(call.method), "suggestion": sugg})
            return Type.INVALID

        sig = methods[call.method]
        if sig.mutates:
            if receiver_sym.is_const:
                self._record_const_modification(call.receiver_name, receiver_sym, call.line, call.col)
            elif not receiver_sym.mutable:
                self._record_error("E028", f"cannot call mutating method '{call.method}' on immutable variable '{call.receiver_name}'", call.line, call.col, details={"name": call.method, "v": call.receiver_name, "token_len": len(call.method)})

        if call.method in METHODS_NEEDING_COMPARABLE and kind in ("array", "list") and rec_type.elem is not None and not rec_type.elem.is_comparable():
            self._record_error("E043", f"method '{call.method}' needs comparable elements, but {rec_type} holds {rec_type.elem}", call.line, call.col, details={"name": call.method, "type": str(rec_type), "elem": str(rec_type.elem), "token_len": len(call.method)})

        if len(arg_types) != len(sig.param_types):
            self._record_error("E011", f"method '{call.method}' expects {len(sig.param_types)} argument(s), got {len(arg_types)}", call.line, call.col, details={"name": call.method, "kind": "method", "expected_count": len(sig.param_types), "got_count": len(arg_types), "token_len": len(call.method)})
        else:
            for i, (at, exp_pt) in enumerate(zip(arg_types, sig.param_types), start=1):
                exp_t = self._method_type_spec(exp_pt, rec_type)
                if at != exp_t and at != Type.INVALID and exp_t != Type.INVALID:
                    self._record_error("E012", f"argument {i} of method '{call.method}' must be {exp_t}, got {at}", call.args[i - 1].start_line, call.args[i - 1].start_col, details={"name": call.method, "kind": "method", "arg_idx": i, "expected_type": str(exp_t), "got_type": str(at), "token_len": 1})

        ret_t = self._method_type_spec(sig.return_type, rec_type)

        if ret_t == Type.VOID and not is_statement:
            self._record_error("E020", f"method '{call.method}' returns no value and cannot be used in an expression", call.line, call.col, details={"name": call.method, "kind": "method", "token_len": len(call.method)})

        return ret_t

    # -------------------------------------------------------------------------
    # v0.3 helpers: types, structs, constants, paths, loops, builtins
    # -------------------------------------------------------------------------

    def _analyze_temp_method_call(self, call: MethodCall, is_statement: bool) -> Type:
        """Method call on a computed value (not a variable)."""
        rec_type = self._analyze_expr(call.receiver_expr)
        arg_types = [self._analyze_expr(a) for a in call.args]
        if rec_type == Type.INVALID:
            return Type.INVALID
        methods = COLLECTION_METHODS.get(rec_type.name, {})
        if call.method not in methods:
            sugg = find_suggestion(call.method, list(methods.keys()))
            available = ", ".join(sorted(methods.keys())) if methods else "(none)"
            self._record_error("E026", f"type {rec_type} has no method '{call.method}'", call.line, call.col, details={"name": call.method, "type": str(rec_type), "available_methods": available, "token_len": len(call.method), "suggestion": sugg})
            return Type.INVALID
        sig = methods[call.method]
        if sig.mutates:
            self._record_error("E046", f"mutating method '{call.method}' can only be called on a variable, not on a temporary value", call.line, call.col, details={"name": call.method, "token_len": len(call.method)})
        if call.method in METHODS_NEEDING_COMPARABLE and rec_type.name in ("array", "list") and rec_type.elem is not None and not rec_type.elem.is_comparable():
            self._record_error("E043", f"method '{call.method}' needs comparable elements, but {rec_type} holds {rec_type.elem}", call.line, call.col, details={"name": call.method, "type": str(rec_type), "elem": str(rec_type.elem), "token_len": len(call.method)})
        if len(arg_types) != len(sig.param_types):
            self._record_error("E011", f"method '{call.method}' expects {len(sig.param_types)} argument(s), got {len(arg_types)}", call.line, call.col, details={"name": call.method, "kind": "method", "expected_count": len(sig.param_types), "got_count": len(arg_types), "token_len": len(call.method)})
        else:
            for i, (at, exp_pt) in enumerate(zip(arg_types, sig.param_types), start=1):
                exp_t = self._method_type_spec(exp_pt, rec_type)
                if at != exp_t and at != Type.INVALID and exp_t != Type.INVALID:
                    self._record_error("E012", f"argument {i} of method '{call.method}' must be {exp_t}, got {at}", call.args[i - 1].start_line, call.args[i - 1].start_col, details={"name": call.method, "kind": "method", "arg_idx": i, "expected_type": str(exp_t), "got_type": str(at), "token_len": 1})
        ret_t = self._method_type_spec(sig.return_type, rec_type)
        if ret_t == Type.VOID and not is_statement:
            self._record_error("E020", f"method '{call.method}' returns no value and cannot be used in an expression", call.line, call.col, details={"name": call.method, "kind": "method", "token_len": len(call.method)})
        return ret_t

    @staticmethod
    def _method_type_spec(spec: str, rec_type: Type) -> Type:
        """Resolve a method signature type spec against the receiver type."""
        simple = {"int": Type.INT, "float": Type.FLOAT, "bool": Type.BOOL, "string": Type.STRING, "void": Type.VOID}
        if spec in simple:
            return simple[spec]
        if spec in ("T", "V"):
            return rec_type.elem if rec_type.elem else Type.INVALID
        if spec == "K":
            return rec_type.key if rec_type.key else Type.INVALID
        if spec.startswith("list<") and spec.endswith(">"):
            inner = SemanticAnalyzer._method_type_spec(spec[5:-1], rec_type)
            return Type.coll("list", inner) if inner != Type.INVALID else Type.INVALID
        return Type.INVALID

    def _check_type(self, t: Optional[Type], line: int, col: int) -> bool:
        """Validate a written type: struct names must exist (E035) and map keys /
        set elements must be int, string or bool (E034). Returns True if valid."""
        if t is None:
            return True
        if t.name == "struct":
            if t.sname not in self._structs:
                sugg = find_suggestion(t.sname or "", list(self._structs.keys()))
                self._record_error("E035", f"undefined type '{t.sname}'", line, col, details={"name": t.sname, "token_len": len(t.sname or "x"), "suggestion": sugg})
                return False
            return True
        ok = True
        if t.name == "map":
            if t.key is not None and not self._check_type(t.key, line, col):
                ok = False
            elif t.key is not None and not t.key.is_hashable():
                self._record_error("E034", f"type {t.key} cannot be used as a map key", line, col, details={"type": str(t.key), "kind": "map key", "token_len": 3})
                ok = False
        if t.elem is not None:
            if not self._check_type(t.elem, line, col):
                ok = False
            elif t.name == "set" and not t.elem.is_hashable():
                self._record_error("E034", f"type {t.elem} cannot be used as a set element", line, col, details={"type": str(t.elem), "kind": "set element", "token_len": 3})
                ok = False
        return ok

    def _check_struct_cycles(self) -> None:
        """A struct may not contain itself directly by value (E040).
        Containing itself inside a collection (e.g. list<Node>) is fine."""
        def direct_struct_fields(name: str) -> list[str]:
            sd = self._structs.get(name)
            if sd is None:
                return []
            return [f.type.sname for f in sd.fields if f.type.name == "struct" and f.type.sname in self._structs]

        reported: set[str] = set()
        for start in self._structs:
            stack = [(start, [start])]
            visited: set[str] = set()
            while stack:
                cur, path = stack.pop()
                for nxt in direct_struct_fields(cur):
                    if nxt == start:
                        if start not in reported:
                            sd = self._structs[start]
                            chain = " -> ".join(path + [start])
                            self._record_error("E040", f"struct '{start}' contains itself ({chain}); wrap the field in a list to make it finite", sd.name_line, sd.name_col, details={"name": start, "chain": chain, "token_len": len(start)})
                            reported.add(start)
                    elif nxt not in visited:
                        visited.add(nxt)
                        stack.append((nxt, path + [nxt]))

    def _field_type(self, target_type: Type, field: str, line: int, col: int) -> Type:
        if target_type == Type.INVALID:
            return Type.INVALID
        if target_type.name != "struct" or target_type.sname not in self._structs:
            self._record_error("E037", f"type {target_type} has no field '{field}'", line, col, details={"name": field, "type": str(target_type), "available_fields": "(none)", "token_len": len(field), "suggestion": None})
            return Type.INVALID
        sd = self._structs[target_type.sname]
        for f in sd.fields:
            if f.name == field:
                return f.type
        names = [f.name for f in sd.fields]
        sugg = find_suggestion(field, names)
        self._record_error("E037", f"struct '{sd.name}' has no field '{field}'", line, col, details={"name": field, "type": sd.name, "available_fields": ", ".join(names) if names else "(none)", "token_len": len(field), "suggestion": sugg})
        return Type.INVALID

    def _analyze_struct_literal(self, expr: StructLiteral) -> Type:
        sd = self._structs.get(expr.struct_name)
        if sd is None:
            for fi in expr.fields:
                self._analyze_expr(fi.value)
            sugg = find_suggestion(expr.struct_name, list(self._structs.keys()))
            self._record_error("E035", f"undefined type '{expr.struct_name}'", expr.line, expr.col, details={"name": expr.struct_name, "token_len": len(expr.struct_name), "suggestion": sugg})
            return Type.INVALID
        declared = {f.name: f.type for f in sd.fields}
        given: set[str] = set()
        for fi in expr.fields:
            val_t = self._analyze_expr(fi.value)
            if fi.name in given:
                self._record_error("E039", f"duplicate field '{fi.name}' in struct literal '{sd.name}'", fi.line, fi.col, details={"name": fi.name, "struct": sd.name, "token_len": len(fi.name)})
                continue
            given.add(fi.name)
            if fi.name not in declared:
                names = list(declared.keys())
                self._record_error("E037", f"struct '{sd.name}' has no field '{fi.name}'", fi.line, fi.col, details={"name": fi.name, "type": sd.name, "available_fields": ", ".join(names) if names else "(none)", "token_len": len(fi.name), "suggestion": find_suggestion(fi.name, names)})
                continue
            want = declared[fi.name]
            if val_t != Type.INVALID and val_t != want:
                self._record_error("E044", f"field '{fi.name}' of struct '{sd.name}' has type {want}, got {val_t}", fi.value.start_line, fi.value.start_col, details={"name": fi.name, "struct": sd.name, "expected_type": str(want), "got_type": str(val_t), "token_len": 1})
        for f in sd.fields:
            if f.name not in given:
                self._record_error("E038", f"missing field '{f.name}' in struct literal '{sd.name}'", expr.line, expr.col, details={"name": f.name, "struct": sd.name, "type": str(f.type), "token_len": len(sd.name)})
        return Type.struct(sd.name)

    def _check_map_key(self, map_type: Type, key_type: Type, key_expr: Expr) -> None:
        if key_type != Type.INVALID and map_type.key is not None and key_type != map_type.key:
            self._record_error("E045", f"map key must be {map_type.key}, got {key_type}", key_expr.start_line, key_expr.start_col, details={"expected_type": str(map_type.key), "got_type": str(key_type), "token_len": 1})

    def _resolve_steps(self, base: Type, steps: list[PathStep]) -> Type:
        """Type of base followed by index/field steps (receiver or target path)."""
        t = base
        for st in steps:
            if st.kind == "index":
                idx_t = self._analyze_expr(st.index) if st.index is not None else Type.INVALID
                if t == Type.INVALID:
                    continue
                if t.name == "map":
                    self._check_map_key(t, idx_t, st.index)
                    t = t.elem if t.elem else Type.INVALID
                elif t.name in ("array", "list", "string"):
                    if idx_t != Type.INVALID and idx_t != Type.INT:
                        self._record_error("E025", f"index must be int, got {idx_t}", st.index.start_line, st.index.start_col, details={"type": str(idx_t), "token_len": 1})
                    t = Type.STRING if t.name == "string" else (t.elem if t.elem else Type.INVALID)
                else:
                    self._record_error("E024", f"type {t} cannot be indexed", st.line, st.col, details={"type": str(t), "token_len": 1})
                    t = Type.INVALID
            else:
                if t == Type.INVALID:
                    continue
                t = self._field_type(t, st.field or "", st.line, st.col)
        return t

    def _record_const_modification(self, name: str, symbol: Symbol, line: int, col: int) -> None:
        self._record_error(
            "E042",
            f"cannot modify constant '{name}' (declared with 'const' at line {symbol.decl_line}, column {symbol.decl_col})",
            line,
            col,
            details={"name": name, "decl_line": symbol.decl_line, "decl_col": symbol.decl_col, "token_len": len(name)},
        )

    def _analyze_path_assign(self, stmt: PathAssign) -> None:
        symbol = self._lookup(stmt.name)
        if symbol is None:
            for st in stmt.steps:
                if st.kind == "index" and st.index is not None:
                    self._analyze_expr(st.index)
            self._analyze_expr(stmt.value)
            sugg = find_suggestion(stmt.name, self._visible_variable_names())
            self._record_error("E001", f"undeclared variable '{stmt.name}'", stmt.line, stmt.col, details={"name": stmt.name, "token_len": len(stmt.name), "suggestion": sugg})
            return

        # Type of the container the last step applies to
        parent_t = self._resolve_steps(symbol.type, stmt.steps[:-1])
        last = stmt.steps[-1]
        if last.kind == "index":
            idx_t = self._analyze_expr(last.index) if last.index is not None else Type.INVALID
        val_type = self._analyze_expr(stmt.value)

        if parent_t == Type.STRING and last.kind == "index":
            self._record_error("E030", "strings are immutable; cannot assign to an element", stmt.line, stmt.col, details={"v": stmt.name, "token_len": len(stmt.name)})
            return
        if symbol.is_const:
            self._record_const_modification(stmt.name, symbol, stmt.line, stmt.col)
            return
        if not symbol.mutable:
            self._record_error("E029", f"cannot assign to element of immutable variable '{stmt.name}'", stmt.line, stmt.col, details={"v": stmt.name, "token_len": len(stmt.name)})
            return
        if parent_t == Type.INVALID:
            return

        if last.kind == "index":
            if parent_t.name == "map":
                self._check_map_key(parent_t, idx_t, last.index)
                target_t = parent_t.elem if parent_t.elem else Type.INVALID
            elif parent_t.name in ("array", "list"):
                if idx_t != Type.INVALID and idx_t != Type.INT:
                    self._record_error("E025", f"index must be int, got {idx_t}", last.index.start_line, last.index.start_col, details={"type": str(idx_t), "token_len": 1})
                target_t = parent_t.elem if parent_t.elem else Type.INVALID
            else:
                self._record_error("E024", f"type {parent_t} cannot be indexed", last.line, last.col, details={"type": str(parent_t), "token_len": 1})
                return
        else:
            target_t = self._field_type(parent_t, last.field or "", last.line, last.col)

        if target_t == Type.INVALID or val_type == Type.INVALID:
            return
        target_desc = stmt.name if last.kind == "index" else f"{stmt.name}.{last.field}"
        if stmt.op == "=":
            if target_t != val_type:
                self._record_error("E007", f"cannot assign value of type {val_type} to variable '{target_desc}' of type {target_t}", stmt.line, stmt.col, details={"name": target_desc, "ltype": str(target_t), "rtype": str(val_type), "token_len": len(stmt.name)})
        else:
            from cmm.types import COMPOUND_TO_BINARY
            base_op = COMPOUND_TO_BINARY[stmt.op]
            if (base_op, target_t, val_type) not in BINARY_OPERATORS:
                self._record_error("E006", f"operator '{stmt.op}' cannot be applied to {target_t} and {val_type}", stmt.op_line, stmt.op_col, details={"op": stmt.op, "ltype": str(target_t), "rtype": str(val_type), "token_len": len(stmt.op)})
            else:
                op_result = BINARY_OPERATORS[(base_op, target_t, val_type)]
                if op_result != target_t:
                    self._record_error("E007", f"cannot assign value of type {op_result} to variable '{target_desc}' of type {target_t}", stmt.line, stmt.col, details={"name": target_desc, "ltype": str(target_t), "rtype": str(op_result), "token_len": len(stmt.name)})

    def _analyze_for_in(self, stmt: ForIn) -> None:
        it_t = self._analyze_expr(stmt.iterable)
        elem_t = Type.INVALID
        if it_t != Type.INVALID:
            if it_t.name in ("array", "list", "set"):
                elem_t = it_t.elem if it_t.elem else Type.INVALID
            elif it_t.name == "map":
                elem_t = it_t.key if it_t.key else Type.INVALID
            elif it_t == Type.STRING:
                elem_t = Type.STRING
            else:
                self._record_error("E033", f"cannot iterate over a value of type {it_t}", stmt.iterable.start_line, stmt.iterable.start_col, details={"type": str(it_t), "token_len": 1})
        self._push_scope()
        try:
            self._define(stmt.var_name, Symbol(type=elem_t, mutable=False, decl_line=stmt.var_line, decl_col=stmt.var_col))
            self._loop_depth += 1
            try:
                self._analyze_block(stmt.body)
            finally:
                self._loop_depth -= 1
        finally:
            self._pop_scope()

    def _analyze_const(self, cd: ConstDecl) -> None:
        self._check_const_expr(cd.init)
        init_type = self._analyze_expr(cd.init)
        if init_type == Type.VOID:
            init_type = Type.INVALID
        if cd.name in self._globals:
            existing = self._globals[cd.name]
            self._record_error(
                "E002",
                f"variable '{cd.name}' is already declared in this scope (at line {existing.decl_line}, column {existing.decl_col})",
                cd.name_line,
                cd.name_col,
                details={"name": cd.name, "decl_line": existing.decl_line, "decl_col": existing.decl_col, "token_len": len(cd.name)},
            )
            return
        self._globals[cd.name] = Symbol(type=init_type, mutable=False, decl_line=cd.name_line, decl_col=cd.name_col, is_const=True)

    def _check_const_expr(self, expr: Expr) -> None:
        """Constant initializers may not call functions or methods (E041)."""
        def walk(e: Expr) -> bool:
            if isinstance(e, (Call, MethodCall)):
                name = e.name if isinstance(e, Call) else e.method
                self._record_error("E041", f"constant initializers cannot call functions or methods ('{name}')", e.line, e.col, details={"name": name, "token_len": len(name)})
                return False
            children: list[Expr] = []
            if isinstance(e, BinaryOp):
                children = [e.left, e.right]
            elif isinstance(e, UnaryOp):
                children = [e.operand]
            elif isinstance(e, Index):
                children = [e.target, e.index]
            elif isinstance(e, ArrayLiteral):
                children = list(e.elements)
            elif isinstance(e, NewCollection):
                children = list(e.args)
            elif isinstance(e, FieldAccess):
                children = [e.target]
            elif isinstance(e, StructLiteral):
                children = [fi.value for fi in e.fields]
            return all(walk(c) for c in children)
        walk(expr)

    def _builtin_arg_error(self, call: Call, i: int, expected: str, got: Type) -> None:
        self._record_error("E012", f"argument {i} of function '{call.name}' must be {expected}, got {got}", call.args[i - 1].start_line, call.args[i - 1].start_col, details={"name": call.name, "kind": "function", "arg_idx": i, "expected_type": expected, "got_type": str(got), "token_len": 1})

    def _builtin_count_error(self, call: Call, expected: int, got: int) -> None:
        self._record_error("E011", f"function '{call.name}' expects {expected} argument(s), got {got}", call.line, call.col, details={"name": call.name, "kind": "function", "expected_count": expected, "got_count": got, "token_len": len(call.name)})

    def _analyze_v03_builtin(self, call: Call, arg_types: list[Type]) -> Type:
        """Typing rules for the v0.3 built-in functions."""
        name = call.name
        INT, FLOAT, STRING = Type.INT, Type.FLOAT, Type.STRING
        numeric = (INT, FLOAT)

        def want_count(n: int) -> bool:
            if len(arg_types) != n:
                self._builtin_count_error(call, n, len(arg_types))
                return False
            return True

        def check(i: int, allowed: tuple, desc: str) -> bool:
            t = arg_types[i - 1]
            if t == Type.INVALID:
                return False
            if t not in allowed:
                self._builtin_arg_error(call, i, desc, t)
                return False
            return True

        if name == "str":
            if want_count(1) and arg_types[0] == Type.VOID:
                self._builtin_arg_error(call, 1, "a value", arg_types[0])
            return STRING
        if name == "to_int":
            if want_count(1):
                check(1, numeric, "float")
            return INT
        if name == "to_float":
            if want_count(1):
                check(1, numeric, "int")
            return FLOAT
        if name == "ord":
            if want_count(1):
                check(1, (STRING,), "string")
            return INT
        if name == "chr":
            if want_count(1):
                check(1, (INT,), "int")
            return STRING
        if name == "abs":
            if want_count(1) and check(1, numeric, "int or float"):
                return arg_types[0]
            return Type.INVALID if len(arg_types) == 1 and arg_types[0] == Type.INVALID else INT
        if name in ("min", "max"):
            if not want_count(2):
                return Type.INVALID
            a, b = arg_types
            if a == Type.INVALID or b == Type.INVALID:
                return Type.INVALID
            if a == STRING and b == STRING:
                return STRING
            ok_a = check(1, numeric, "int or float") if a != STRING or b != STRING else True
            ok_b = check(2, numeric, "int or float") if ok_a else False
            if not (ok_a and ok_b):
                return Type.INVALID
            return INT if (a == INT and b == INT) else FLOAT
        if name == "sqrt":
            if want_count(1):
                check(1, numeric, "float")
            return FLOAT
        if name == "pow":
            if not want_count(2):
                return Type.INVALID
            ok = check(1, numeric, "int or float")
            ok = check(2, numeric, "int or float") and ok
            if not ok:
                return Type.INVALID
            return INT if (arg_types[0] == INT and arg_types[1] == INT) else FLOAT
        if name in ("floor", "ceil"):
            if want_count(1):
                check(1, numeric, "float")
            return INT
        if name == "join":
            if want_count(2):
                t0 = arg_types[0]
                if t0 != Type.INVALID and not (t0.name in ("list", "array") and t0.elem == STRING):
                    self._builtin_arg_error(call, 1, "list<string>", t0)
                check(2, (STRING,), "string")
            return STRING
        return Type.INVALID

    analyze = analyze_program


def analyze(program: Program) -> list[SemanticError]:
    """Public API: run two-pass semantic analysis on Program AST."""
    analyzer = SemanticAnalyzer()
    return analyzer.analyze_program(program)


