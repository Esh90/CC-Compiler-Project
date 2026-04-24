#!/usr/bin/env python3
"""Unified mini-compiler built by merging lab work into one optimized pipeline."""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


EPSILON = "e"
END_MARKER = "$"


class CompilerError(Exception):
    """Base compiler error."""


class LexError(CompilerError):
    """Lexical analysis error."""


class ParseError(CompilerError):
    """Parsing error."""


@dataclass
class Token:
    kind: str
    value: str
    line: int
    column: int


# -----------------------------
# AST node definitions
# -----------------------------


@dataclass
class Expr:
    line: int


@dataclass
class LiteralExpr(Expr):
    value: int | float
    literal_type: str


@dataclass
class VarExpr(Expr):
    name: str


@dataclass
class UnaryExpr(Expr):
    op: str
    operand: Expr


@dataclass
class BinaryExpr(Expr):
    left: Expr
    op: str
    right: Expr


@dataclass
class Stmt:
    line: int


@dataclass
class VarDeclStmt(Stmt):
    var_type: str
    name: str
    initializer: Optional[Expr]


@dataclass
class AssignStmt(Stmt):
    name: str
    value: Expr


@dataclass
class PrintStmt(Stmt):
    expr: Expr


@dataclass
class ReturnStmt(Stmt):
    expr: Optional[Expr]


@dataclass
class BlockStmt(Stmt):
    statements: List[Stmt]


@dataclass
class Program:
    statements: List[Stmt]


# -----------------------------
# Lexical analysis
# -----------------------------


class LexicalAnalyzer:
    KEYWORDS = {"int", "float", "print", "return"}

    TOKEN_SPECS = [
        ("NEWLINE", r"\n"),
        ("SKIP", r"[ \t\r]+"),
        ("FLOAT", r"\d+\.\d+(?:[eE][+-]?\d+)?"),
        ("INT", r"\d+"),
        ("IDENTIFIER", r"[a-zA-Z_][a-zA-Z0-9_]*"),
        ("OP", r"==|!=|>=|<=|<<|\+\+|--|[+\-*/%=<>]"),
        ("PUNCT", r"[{}();,]"),
        ("MISMATCH", r"."),
    ]

    COMMENT_REGEX = re.compile(r"/\*.*?\*/|//.*?$", re.DOTALL | re.MULTILINE)

    def __init__(self) -> None:
        self._master_regex = re.compile(
            "|".join(f"(?P<{name}>{pattern})" for name, pattern in self.TOKEN_SPECS)
        )

    def remove_comments(self, source: str) -> str:
        return re.sub(self.COMMENT_REGEX, "", source)

    def tokenize(self, source: str) -> List[Token]:
        source = self.remove_comments(source)
        tokens: List[Token] = []
        line = 1
        line_start = 0

        for match in self._master_regex.finditer(source):
            kind = match.lastgroup
            value = match.group(0)
            column = match.start() - line_start + 1

            if kind == "NEWLINE":
                line += 1
                line_start = match.end()
                continue
            if kind == "SKIP":
                continue
            if kind == "IDENTIFIER" and value in self.KEYWORDS:
                kind = "KEYWORD"
            if kind == "MISMATCH":
                raise LexError(f"Unexpected character {value!r} at line {line}, col {column}")

            tokens.append(Token(kind, value, line, column))

        tokens.append(Token("EOF", "", line, 1))
        return tokens


# -----------------------------
# Parser
# -----------------------------


class Parser:
    def __init__(self, tokens: List[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    def _current(self) -> Token:
        return self.tokens[self.pos]

    def _check(self, kind: str, value: Optional[str] = None) -> bool:
        tok = self._current()
        if tok.kind != kind:
            return False
        if value is not None and tok.value != value:
            return False
        return True

    def _advance(self) -> Token:
        tok = self._current()
        if tok.kind != "EOF":
            self.pos += 1
        return tok

    def _expect(self, kind: str, value: Optional[str] = None, message: str = "Unexpected token") -> Token:
        if self._check(kind, value):
            return self._advance()
        tok = self._current()
        expected = f"{kind} {value!r}" if value is not None else kind
        raise ParseError(f"{message}: expected {expected}, got {tok.kind} {tok.value!r} at line {tok.line}")

    def parse(self) -> Program:
        statements: List[Stmt] = []
        while not self._check("EOF"):
            statements.append(self._parse_statement())
        return Program(statements)

    def _parse_statement(self) -> Stmt:
        tok = self._current()

        if self._check("KEYWORD", "int") or self._check("KEYWORD", "float"):
            return self._parse_var_decl()
        if self._check("KEYWORD", "print"):
            return self._parse_print_stmt()
        if self._check("KEYWORD", "return"):
            return self._parse_return_stmt()
        if self._check("PUNCT", "{"):
            return self._parse_block_stmt()
        if self._check("IDENTIFIER"):
            return self._parse_assign_stmt()

        raise ParseError(f"Unexpected statement start {tok.value!r} at line {tok.line}")

    def _parse_var_decl(self) -> VarDeclStmt:
        type_tok = self._advance()
        name_tok = self._expect("IDENTIFIER", message="Variable name expected")

        initializer: Optional[Expr] = None
        if self._check("OP", "="):
            self._advance()
            initializer = self._parse_expression()

        self._expect("PUNCT", ";", "Missing ';' after declaration")
        return VarDeclStmt(type_tok.line, type_tok.value, name_tok.value, initializer)

    def _parse_assign_stmt(self) -> AssignStmt:
        name_tok = self._expect("IDENTIFIER")
        self._expect("OP", "=", "Missing '=' in assignment")
        value = self._parse_expression()
        self._expect("PUNCT", ";", "Missing ';' after assignment")
        return AssignStmt(name_tok.line, name_tok.value, value)

    def _parse_print_stmt(self) -> PrintStmt:
        print_tok = self._expect("KEYWORD", "print")
        self._expect("PUNCT", "(", "Missing '(' after print")
        expr = self._parse_expression()
        self._expect("PUNCT", ")", "Missing ')' after print argument")
        self._expect("PUNCT", ";", "Missing ';' after print statement")
        return PrintStmt(print_tok.line, expr)

    def _parse_return_stmt(self) -> ReturnStmt:
        ret_tok = self._expect("KEYWORD", "return")
        expr: Optional[Expr] = None
        if not self._check("PUNCT", ";"):
            expr = self._parse_expression()
        self._expect("PUNCT", ";", "Missing ';' after return")
        return ReturnStmt(ret_tok.line, expr)

    def _parse_block_stmt(self) -> BlockStmt:
        brace_tok = self._expect("PUNCT", "{")
        statements: List[Stmt] = []
        while not self._check("PUNCT", "}") and not self._check("EOF"):
            statements.append(self._parse_statement())
        self._expect("PUNCT", "}", "Missing '}' to close block")
        return BlockStmt(brace_tok.line, statements)

    def _parse_expression(self) -> Expr:
        return self._parse_equality()

    def _parse_equality(self) -> Expr:
        expr = self._parse_comparison()
        while self._check("OP", "==") or self._check("OP", "!="):
            op_tok = self._advance()
            right = self._parse_comparison()
            expr = BinaryExpr(op_tok.line, expr, op_tok.value, right)
        return expr

    def _parse_comparison(self) -> Expr:
        expr = self._parse_term()
        while (
            self._check("OP", ">")
            or self._check("OP", "<")
            or self._check("OP", ">=")
            or self._check("OP", "<=")
        ):
            op_tok = self._advance()
            right = self._parse_term()
            expr = BinaryExpr(op_tok.line, expr, op_tok.value, right)
        return expr

    def _parse_term(self) -> Expr:
        expr = self._parse_factor()
        while self._check("OP", "+") or self._check("OP", "-"):
            op_tok = self._advance()
            right = self._parse_factor()
            expr = BinaryExpr(op_tok.line, expr, op_tok.value, right)
        return expr

    def _parse_factor(self) -> Expr:
        expr = self._parse_unary()
        while self._check("OP", "*") or self._check("OP", "/") or self._check("OP", "%"):
            op_tok = self._advance()
            right = self._parse_unary()
            expr = BinaryExpr(op_tok.line, expr, op_tok.value, right)
        return expr

    def _parse_unary(self) -> Expr:
        if self._check("OP", "-") or self._check("OP", "+"):
            op_tok = self._advance()
            operand = self._parse_unary()
            return UnaryExpr(op_tok.line, op_tok.value, operand)
        return self._parse_primary()

    def _parse_primary(self) -> Expr:
        tok = self._current()

        if self._check("INT"):
            tok = self._advance()
            return LiteralExpr(tok.line, int(tok.value), "int")
        if self._check("FLOAT"):
            tok = self._advance()
            return LiteralExpr(tok.line, float(tok.value), "float")
        if self._check("IDENTIFIER"):
            tok = self._advance()
            return VarExpr(tok.line, tok.value)
        if self._check("PUNCT", "("):
            self._advance()
            expr = self._parse_expression()
            self._expect("PUNCT", ")", "Missing ')' after grouped expression")
            return expr

        raise ParseError(f"Expected expression at line {tok.line}, got {tok.kind} {tok.value!r}")


# -----------------------------
# Semantic analysis
# -----------------------------


class SemanticAnalyzer:
    def __init__(self) -> None:
        self.scopes: List[Dict[str, str]] = [dict()]
        self.errors: List[str] = []
        self.warnings: List[str] = []

    def analyze(self, program: Program) -> Tuple[List[str], List[str]]:
        for stmt in program.statements:
            self._analyze_stmt(stmt)
        return self.errors, self.warnings

    def _current_scope(self) -> Dict[str, str]:
        return self.scopes[-1]

    def _enter_scope(self) -> None:
        self.scopes.append(dict())

    def _exit_scope(self) -> None:
        self.scopes.pop()

    def _lookup(self, name: str) -> Optional[str]:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def _declare(self, name: str, var_type: str, line: int) -> None:
        scope = self._current_scope()
        if name in scope:
            self.errors.append(f"Line {line}: variable '{name}' redeclared in same scope")
            return
        scope[name] = var_type

    def _check_assignment(self, target_type: str, value_type: str, line: int, name: str) -> None:
        if target_type == value_type:
            return
        if target_type == "float" and value_type == "int":
            self.warnings.append(
                f"Line {line}: implicit widening cast applied for '{name}' (int -> float)"
            )
            return
        if target_type == "int" and value_type == "float":
            self.errors.append(
                f"Line {line}: cannot assign float value to int variable '{name}' without explicit cast"
            )
            return
        self.errors.append(
            f"Line {line}: type mismatch in assignment to '{name}' ({target_type} <- {value_type})"
        )

    def _analyze_stmt(self, stmt: Stmt) -> None:
        if isinstance(stmt, VarDeclStmt):
            self._declare(stmt.name, stmt.var_type, stmt.line)
            if stmt.initializer is not None:
                init_type = self._infer_expr_type(stmt.initializer)
                if init_type is not None:
                    self._check_assignment(stmt.var_type, init_type, stmt.line, stmt.name)
            return

        if isinstance(stmt, AssignStmt):
            declared_type = self._lookup(stmt.name)
            if declared_type is None:
                self.errors.append(f"Line {stmt.line}: variable '{stmt.name}' used before declaration")
                return
            value_type = self._infer_expr_type(stmt.value)
            if value_type is not None:
                self._check_assignment(declared_type, value_type, stmt.line, stmt.name)
            return

        if isinstance(stmt, PrintStmt):
            self._infer_expr_type(stmt.expr)
            return

        if isinstance(stmt, ReturnStmt):
            if stmt.expr is not None:
                self._infer_expr_type(stmt.expr)
            return

        if isinstance(stmt, BlockStmt):
            self._enter_scope()
            for nested in stmt.statements:
                self._analyze_stmt(nested)
            self._exit_scope()
            return

    def _infer_expr_type(self, expr: Expr) -> Optional[str]:
        if isinstance(expr, LiteralExpr):
            return expr.literal_type

        if isinstance(expr, VarExpr):
            var_type = self._lookup(expr.name)
            if var_type is None:
                self.errors.append(f"Line {expr.line}: variable '{expr.name}' used before declaration")
                return None
            return var_type

        if isinstance(expr, UnaryExpr):
            operand_type = self._infer_expr_type(expr.operand)
            if operand_type is None:
                return None
            if expr.op in {"+", "-"}:
                return operand_type
            self.errors.append(f"Line {expr.line}: unsupported unary operator '{expr.op}'")
            return None

        if isinstance(expr, BinaryExpr):
            left_type = self._infer_expr_type(expr.left)
            right_type = self._infer_expr_type(expr.right)
            if left_type is None or right_type is None:
                return None

            if expr.op in {"+", "-", "*", "/", "%", "<<"}:
                if expr.op in {"%", "<<"} and (left_type == "float" or right_type == "float"):
                    self.errors.append(
                        f"Line {expr.line}: operator '{expr.op}' requires integer operands"
                    )
                    return None
                if left_type == "float" or right_type == "float":
                    return "float"
                return "int"

            if expr.op in {"==", "!=", ">", "<", ">=", "<="}:
                return "int"

            self.errors.append(f"Line {expr.line}: unsupported binary operator '{expr.op}'")
            return None

        self.errors.append(f"Line {expr.line}: unsupported expression node")
        return None


# -----------------------------
# Optimizer (constant fold + simplification + unreachable elimination)
# -----------------------------


class Optimizer:
    def optimize_program(self, program: Program) -> Program:
        optimized_statements = self._optimize_block(program.statements, {})
        return Program(optimized_statements)

    def _optimize_block(self, statements: List[Stmt], env: Dict[str, LiteralExpr]) -> List[Stmt]:
        optimized: List[Stmt] = []
        local_env = dict(env)
        terminated = False

        for stmt in statements:
            if terminated:
                continue

            if isinstance(stmt, VarDeclStmt):
                init = self._optimize_expr(stmt.initializer, local_env) if stmt.initializer else None
                optimized_stmt = VarDeclStmt(stmt.line, stmt.var_type, stmt.name, init)
                optimized.append(optimized_stmt)
                self._update_env(local_env, stmt.name, init)
                continue

            if isinstance(stmt, AssignStmt):
                value = self._optimize_expr(stmt.value, local_env)
                optimized_stmt = AssignStmt(stmt.line, stmt.name, value)
                optimized.append(optimized_stmt)
                self._update_env(local_env, stmt.name, value)
                continue

            if isinstance(stmt, PrintStmt):
                expr = self._optimize_expr(stmt.expr, local_env)
                optimized.append(PrintStmt(stmt.line, expr))
                continue

            if isinstance(stmt, ReturnStmt):
                expr = self._optimize_expr(stmt.expr, local_env) if stmt.expr else None
                optimized.append(ReturnStmt(stmt.line, expr))
                terminated = True
                continue

            if isinstance(stmt, BlockStmt):
                block_opt = self._optimize_block(stmt.statements, {})
                optimized.append(BlockStmt(stmt.line, block_opt))
                # Conservatively flush constants because nested scopes may mutate outer names.
                local_env.clear()
                continue

            optimized.append(stmt)

        return optimized

    def _update_env(self, env: Dict[str, LiteralExpr], name: str, expr: Optional[Expr]) -> None:
        if isinstance(expr, LiteralExpr):
            env[name] = expr
        else:
            env.pop(name, None)

    def _optimize_expr(self, expr: Optional[Expr], env: Dict[str, LiteralExpr]) -> Optional[Expr]:
        if expr is None:
            return None

        if isinstance(expr, LiteralExpr):
            return expr

        if isinstance(expr, VarExpr):
            if expr.name in env:
                literal = env[expr.name]
                return LiteralExpr(expr.line, literal.value, literal.literal_type)
            return expr

        if isinstance(expr, UnaryExpr):
            operand = self._optimize_expr(expr.operand, env)
            if isinstance(operand, LiteralExpr):
                if expr.op == "+":
                    return operand
                if expr.op == "-":
                    return LiteralExpr(expr.line, -operand.value, operand.literal_type)
            return UnaryExpr(expr.line, expr.op, operand if operand is not None else expr.operand)

        if isinstance(expr, BinaryExpr):
            left = self._optimize_expr(expr.left, env)
            right = self._optimize_expr(expr.right, env)
            if left is None or right is None:
                return expr

            if isinstance(left, LiteralExpr) and isinstance(right, LiteralExpr):
                folded = self._fold_binary(expr.line, left, expr.op, right)
                if folded is not None:
                    return folded

            simplified = self._simplify_binary(expr.line, left, expr.op, right)
            if simplified is not None:
                return simplified

            return BinaryExpr(expr.line, left, expr.op, right)

        return expr

    def _fold_binary(self, line: int, left: LiteralExpr, op: str, right: LiteralExpr) -> Optional[LiteralExpr]:
        try:
            lval = left.value
            rval = right.value
            value: int | float

            if op == "+":
                value = lval + rval
            elif op == "-":
                value = lval - rval
            elif op == "*":
                value = lval * rval
            elif op == "/":
                if rval == 0:
                    return None
                if left.literal_type == "int" and right.literal_type == "int":
                    value = int(lval / rval)
                else:
                    value = lval / rval
            elif op == "%":
                if rval == 0:
                    return None
                value = int(lval) % int(rval)
            elif op == "<<":
                value = int(lval) << int(rval)
            elif op == "==":
                value = int(lval == rval)
            elif op == "!=":
                value = int(lval != rval)
            elif op == ">":
                value = int(lval > rval)
            elif op == "<":
                value = int(lval < rval)
            elif op == ">=":
                value = int(lval >= rval)
            elif op == "<=":
                value = int(lval <= rval)
            else:
                return None

            literal_type = "float" if isinstance(value, float) else "int"
            return LiteralExpr(line, value, literal_type)
        except Exception:
            return None

    def _simplify_binary(self, line: int, left: Expr, op: str, right: Expr) -> Optional[Expr]:
        if op == "+":
            if self._is_zero(left):
                return right
            if self._is_zero(right):
                return left

        if op == "-":
            if self._is_zero(right):
                return left

        if op == "*":
            if self._is_zero(left) or self._is_zero(right):
                return LiteralExpr(line, 0, "int")
            if self._is_one(left):
                return right
            if self._is_one(right):
                return left
            if self._is_int_literal(left, 2):
                return BinaryExpr(line, right, "<<", LiteralExpr(line, 1, "int"))
            if self._is_int_literal(right, 2):
                return BinaryExpr(line, left, "<<", LiteralExpr(line, 1, "int"))

        if op == "/":
            if self._is_zero(left):
                return LiteralExpr(line, 0, "int")
            if self._is_one(right):
                return left

        return None

    @staticmethod
    def _is_zero(expr: Expr) -> bool:
        return isinstance(expr, LiteralExpr) and expr.value == 0

    @staticmethod
    def _is_one(expr: Expr) -> bool:
        return isinstance(expr, LiteralExpr) and expr.value == 1

    @staticmethod
    def _is_int_literal(expr: Expr, value: int) -> bool:
        return isinstance(expr, LiteralExpr) and expr.literal_type == "int" and expr.value == value


# -----------------------------
# IR generation
# -----------------------------


class IRGenerator:
    def __init__(self) -> None:
        self.temp_index = 0
        self.instructions: List[str] = []

    def generate(self, program: Program) -> List[str]:
        self.temp_index = 0
        self.instructions = []
        for stmt in program.statements:
            self._emit_stmt(stmt)
        return self.instructions

    def _new_temp(self) -> str:
        self.temp_index += 1
        return f"t{self.temp_index}"

    def _emit_stmt(self, stmt: Stmt) -> None:
        if isinstance(stmt, VarDeclStmt):
            if stmt.initializer is None:
                default = "0.0" if stmt.var_type == "float" else "0"
                self.instructions.append(f"{stmt.name} = {default}")
            else:
                value = self._emit_expr(stmt.initializer)
                self.instructions.append(f"{stmt.name} = {value}")
            return

        if isinstance(stmt, AssignStmt):
            value = self._emit_expr(stmt.value)
            self.instructions.append(f"{stmt.name} = {value}")
            return

        if isinstance(stmt, PrintStmt):
            value = self._emit_expr(stmt.expr)
            self.instructions.append(f"print {value}")
            return

        if isinstance(stmt, ReturnStmt):
            if stmt.expr is None:
                self.instructions.append("return")
            else:
                value = self._emit_expr(stmt.expr)
                self.instructions.append(f"return {value}")
            return

        if isinstance(stmt, BlockStmt):
            self.instructions.append("begin_block")
            for nested in stmt.statements:
                self._emit_stmt(nested)
            self.instructions.append("end_block")
            return

    def _emit_expr(self, expr: Expr) -> str:
        if isinstance(expr, LiteralExpr):
            return str(expr.value)

        if isinstance(expr, VarExpr):
            return expr.name

        if isinstance(expr, UnaryExpr):
            val = self._emit_expr(expr.operand)
            temp = self._new_temp()
            self.instructions.append(f"{temp} = {expr.op}{val}")
            return temp

        if isinstance(expr, BinaryExpr):
            left = self._emit_expr(expr.left)
            right = self._emit_expr(expr.right)
            temp = self._new_temp()
            self.instructions.append(f"{temp} = {left} {expr.op} {right}")
            return temp

        raise CompilerError("Unsupported expression for IR generation")


# -----------------------------
# DFA utilities merged from lab tasks
# -----------------------------


def dfa_a_bb_star_c(text: str) -> bool:
    if any(ch not in {"a", "b", "c"} for ch in text):
        return False

    state = 0
    for ch in text:
        if state == 0:
            state = 1 if ch == "a" else 4
        elif state == 1:
            if ch == "b":
                state = 2
            elif ch == "c":
                state = 3
            else:
                state = 4
        elif state == 2:
            state = 1 if ch == "b" else 4
        elif state == 3:
            state = 4
        else:
            state = 4

    return state == 3


def dfa_even_a_even_b(text: str) -> bool:
    if any(ch not in {"a", "b"} for ch in text):
        return False

    state = 0
    for ch in text:
        if state == 0:
            state = 1 if ch == "a" else 2
        elif state == 1:
            state = 0 if ch == "a" else 3
        elif state == 2:
            state = 3 if ch == "a" else 0
        elif state == 3:
            state = 2 if ch == "a" else 1

    return state == 0


# -----------------------------
# Grammar utilities (FIRST, FOLLOW, LL(1) table)
# -----------------------------


class GrammarAnalyzer:
    def __init__(self, productions: Dict[str, List[List[str]]]) -> None:
        self.productions = productions
        if not self.productions:
            raise ValueError("No grammar productions provided")

        self.nonterminals = set(self.productions.keys())
        self.start_symbol = next(iter(self.productions.keys()))
        self.terminals = self._collect_terminals()

        self.first: Dict[str, set[str]] = {nt: set() for nt in self.nonterminals}
        self.follow: Dict[str, set[str]] = {nt: set() for nt in self.nonterminals}
        self.follow[self.start_symbol].add(END_MARKER)

        self._compute_first_sets()
        self._compute_follow_sets()

    def _collect_terminals(self) -> set[str]:
        terminals: set[str] = set()
        for alts in self.productions.values():
            for alt in alts:
                for sym in alt:
                    if sym != EPSILON and sym not in self.productions:
                        terminals.add(sym)
        return terminals

    def _first_of_symbol(self, symbol: str) -> set[str]:
        if symbol == EPSILON:
            return {EPSILON}
        if symbol in self.nonterminals:
            return set(self.first[symbol])
        return {symbol}

    def first_of_sequence(self, symbols: List[str]) -> set[str]:
        if not symbols:
            return {EPSILON}

        result: set[str] = set()
        nullable_prefix = True

        for sym in symbols:
            sym_first = self._first_of_symbol(sym)
            result.update(sym_first - {EPSILON})
            if EPSILON not in sym_first:
                nullable_prefix = False
                break

        if nullable_prefix:
            result.add(EPSILON)

        return result

    def _compute_first_sets(self) -> None:
        changed = True
        while changed:
            changed = False
            for lhs, alternatives in self.productions.items():
                before = len(self.first[lhs])
                for alt in alternatives:
                    self.first[lhs].update(self.first_of_sequence(alt))
                if len(self.first[lhs]) != before:
                    changed = True

    def _compute_follow_sets(self) -> None:
        changed = True
        while changed:
            changed = False
            for lhs, alternatives in self.productions.items():
                for alt in alternatives:
                    for idx, symbol in enumerate(alt):
                        if symbol not in self.nonterminals:
                            continue

                        beta = alt[idx + 1 :]
                        first_beta = self.first_of_sequence(beta)

                        before = len(self.follow[symbol])
                        self.follow[symbol].update(first_beta - {EPSILON})

                        if not beta or EPSILON in first_beta:
                            self.follow[symbol].update(self.follow[lhs])

                        if len(self.follow[symbol]) != before:
                            changed = True

    def ll1_table(self) -> Tuple[Dict[Tuple[str, str], str], List[str]]:
        table: Dict[Tuple[str, str], str] = {}
        conflicts: List[str] = []

        for lhs, alternatives in self.productions.items():
            for alt in alternatives:
                rhs_text = " ".join(alt)
                production_text = f"{lhs} -> {rhs_text}"
                first_rhs = self.first_of_sequence(alt)

                for terminal in first_rhs - {EPSILON}:
                    key = (lhs, terminal)
                    if key in table and table[key] != production_text:
                        conflicts.append(
                            f"Conflict at M[{lhs}, {terminal}] between '{table[key]}' and '{production_text}'"
                        )
                    table[key] = production_text

                if EPSILON in first_rhs:
                    for follow_symbol in self.follow[lhs]:
                        key = (lhs, follow_symbol)
                        if key in table and table[key] != production_text:
                            conflicts.append(
                                f"Conflict at M[{lhs}, {follow_symbol}] between '{table[key]}' and '{production_text}'"
                            )
                        table[key] = production_text

        return table, conflicts


def parse_grammar_lines(lines: List[str]) -> Dict[str, List[List[str]]]:
    productions: Dict[str, List[List[str]]] = {}

    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "->" not in line:
            raise ValueError(f"Invalid production line: {line}")

        lhs, rhs = [part.strip() for part in line.split("->", 1)]
        alternatives = [alt.strip() for alt in rhs.split("|")]

        normalized_alts: List[List[str]] = []
        for alt in alternatives:
            if not alt or alt in {EPSILON, "ε"}:
                normalized_alts.append([EPSILON])
            elif " " in alt:
                normalized_alts.append(alt.split())
            else:
                normalized_alts.append(list(alt))

        productions.setdefault(lhs, []).extend(normalized_alts)

    return productions


# -----------------------------
# Utility formatting
# -----------------------------


def format_program(program: Program) -> str:
    lines: List[str] = []
    for stmt in program.statements:
        lines.extend(_format_stmt(stmt, indent=0))
    return "\n".join(lines)


def _format_stmt(stmt: Stmt, indent: int) -> List[str]:
    pad = "    " * indent

    if isinstance(stmt, VarDeclStmt):
        if stmt.initializer is None:
            return [f"{pad}{stmt.var_type} {stmt.name};"]
        return [f"{pad}{stmt.var_type} {stmt.name} = {_format_expr(stmt.initializer)};"]

    if isinstance(stmt, AssignStmt):
        return [f"{pad}{stmt.name} = {_format_expr(stmt.value)};"]

    if isinstance(stmt, PrintStmt):
        return [f"{pad}print({_format_expr(stmt.expr)});"]

    if isinstance(stmt, ReturnStmt):
        if stmt.expr is None:
            return [f"{pad}return;"]
        return [f"{pad}return {_format_expr(stmt.expr)};"]

    if isinstance(stmt, BlockStmt):
        output = [f"{pad}{{"]
        for nested in stmt.statements:
            output.extend(_format_stmt(nested, indent + 1))
        output.append(f"{pad}}}")
        return output

    return [f"{pad}<unknown-stmt>"]


def _format_expr(expr: Expr) -> str:
    if isinstance(expr, LiteralExpr):
        return str(expr.value)
    if isinstance(expr, VarExpr):
        return expr.name
    if isinstance(expr, UnaryExpr):
        return f"({expr.op}{_format_expr(expr.operand)})"
    if isinstance(expr, BinaryExpr):
        return f"({_format_expr(expr.left)} {expr.op} {_format_expr(expr.right)})"
    return "<unknown-expr>"


# -----------------------------
# CLI handlers
# -----------------------------


def compile_source(source: str, optimize: bool, show_tokens: bool, show_ast: bool) -> int:
    lexer = LexicalAnalyzer()
    tokens = lexer.tokenize(source)

    if show_tokens:
        print("--- TOKENS ---")
        for tok in tokens:
            if tok.kind == "EOF":
                continue
            print(f"line={tok.line:>2}, col={tok.column:>2} | {tok.kind:<10} | {tok.value}")
        print()

    parser = Parser(tokens)
    program = parser.parse()

    if show_ast:
        print("--- AST (INPUT) ---")
        print(format_program(program))
        print()

    semantic = SemanticAnalyzer()
    errors, warnings = semantic.analyze(program)

    if warnings:
        print("--- SEMANTIC WARNINGS ---")
        for warn in warnings:
            print(warn)
        print()

    if errors:
        print("--- SEMANTIC ERRORS ---")
        for err in errors:
            print(err)
        return 1

    optimized_program = program
    if optimize:
        optimized_program = Optimizer().optimize_program(program)

    if show_ast:
        print("--- AST (OPTIMIZED) ---")
        print(format_program(optimized_program))
        print()

    ir = IRGenerator().generate(optimized_program)

    print("--- COMPILATION SUCCESS ---")
    print(f"Total tokens: {len(tokens) - 1}")
    print(f"Optimization: {'ON' if optimize else 'OFF'}")
    print()

    print("--- INTERMEDIATE CODE ---")
    for inst in ir:
        print(inst)

    return 0


def handle_compile(args: argparse.Namespace) -> int:
    with open(args.source_file, "r", encoding="utf-8") as f:
        source = f.read()

    result = compile_source(
        source=source,
        optimize=not args.no_opt,
        show_tokens=args.tokens,
        show_ast=args.ast,
    )

    if result == 0 and args.ir_out:
        lexer = LexicalAnalyzer()
        tokens = lexer.tokenize(source)
        program = Parser(tokens).parse()
        semantic = SemanticAnalyzer()
        errors, _ = semantic.analyze(program)
        if errors:
            return 1
        if not args.no_opt:
            program = Optimizer().optimize_program(program)
        ir = IRGenerator().generate(program)

        with open(args.ir_out, "w", encoding="utf-8") as out_file:
            out_file.write("\n".join(ir) + "\n")
        print(f"\nIR written to: {args.ir_out}")

    return result


def handle_dfa(args: argparse.Namespace) -> int:
    if args.machine == "abbc":
        accepted = dfa_a_bb_star_c(args.text)
    else:
        accepted = dfa_even_a_even_b(args.text)

    print("Accepted" if accepted else "Rejected")
    return 0


def handle_grammar(args: argparse.Namespace) -> int:
    with open(args.grammar_file, "r", encoding="utf-8") as f:
        lines = f.readlines()

    productions = parse_grammar_lines(lines)
    analyzer = GrammarAnalyzer(productions)
    table, conflicts = analyzer.ll1_table()

    print("--- FIRST SETS ---")
    for nt in sorted(analyzer.nonterminals):
        vals = ", ".join(sorted(analyzer.first[nt]))
        print(f"FIRST({nt}) = {{ {vals} }}")

    print("\n--- FOLLOW SETS ---")
    for nt in sorted(analyzer.nonterminals):
        vals = ", ".join(sorted(analyzer.follow[nt]))
        print(f"FOLLOW({nt}) = {{ {vals} }}")

    print("\n--- LL(1) TABLE ENTRIES ---")
    for (nt, term) in sorted(table.keys()):
        print(f"M[{nt}, {term}] = {table[(nt, term)]}")

    if conflicts:
        print("\n--- TABLE CONFLICTS ---")
        for conflict in conflicts:
            print(conflict)
    else:
        print("\nNo LL(1) conflicts detected.")

    return 0


def build_cli() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Unified compiler toolkit: lexer, parser, semantic analysis, optimization, DFA, and grammar tools."
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    compile_parser = subparsers.add_parser("compile", help="Compile a source file")
    compile_parser.add_argument("source_file", help="Path to source file")
    compile_parser.add_argument("--tokens", action="store_true", help="Print token stream")
    compile_parser.add_argument("--ast", action="store_true", help="Print AST before and after optimization")
    compile_parser.add_argument("--no-opt", action="store_true", help="Disable optimization")
    compile_parser.add_argument("--ir-out", default="", help="Optional file path to save IR output")
    compile_parser.set_defaults(func=handle_compile)

    dfa_parser = subparsers.add_parser("dfa", help="Run DFA utilities")
    dfa_parser.add_argument("machine", choices=["abbc", "even"], help="abbc for a(bb)*c, even for even-a-even-b")
    dfa_parser.add_argument("text", help="Input string")
    dfa_parser.set_defaults(func=handle_dfa)

    grammar_parser = subparsers.add_parser("grammar", help="Compute FIRST/FOLLOW and LL(1) table")
    grammar_parser.add_argument("grammar_file", help="Grammar text file with productions")
    grammar_parser.set_defaults(func=handle_grammar)

    return parser


def main() -> int:
    parser = build_cli()
    args = parser.parse_args()

    try:
        return args.func(args)
    except CompilerError as err:
        print(f"Compiler error: {err}")
        return 1
    except FileNotFoundError as err:
        print(f"File error: {err}")
        return 1
    except ValueError as err:
        print(f"Input error: {err}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
