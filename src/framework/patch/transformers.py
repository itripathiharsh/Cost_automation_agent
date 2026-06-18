"""AST Transformers — LibCST-based code modifications.

Each transformer performs exactly one modification on the AST.
"""

import logging
from typing import Any, Dict, List, Optional
import libcst as cst

logger = logging.getLogger(__name__)


class ImportTransformer(cst.CSTTransformer):
    """Transformer that adds import statements to the top of a python module."""

    def __init__(self, module_name: str, symbol_name: Optional[str] = None):
        """Initialize transformer.

        Args:
            module_name: Import module name.
            symbol_name: Optional imported function or class.
        """
        self.module_name = module_name
        self.symbol_name = symbol_name

    def leave_Module(
        self, original_node: cst.Module, updated_node: cst.Module
    ) -> cst.Module:
        """Prepend or group imports at the module level."""
        # Create import statement node
        if self.symbol_name:
            module_expr = cst.parse_expression(self.module_name)
            if not isinstance(module_expr, (cst.Name, cst.Attribute)):
                raise TypeError(f"Invalid module name: {self.module_name}")
            stmt = cst.SimpleStatementLine(
                body=[
                    cst.ImportFrom(
                        module=module_expr,
                        names=[cst.ImportAlias(name=cst.Name(self.symbol_name))],
                    )
                ]
            )
        else:
            stmt = cst.SimpleStatementLine(
                body=[
                    cst.Import(names=[cst.ImportAlias(name=cst.Name(self.module_name))])
                ]
            )

        # Check if already present in module body code
        stmt_code = cst.Module([]).code_for_node(stmt).strip()
        body_list = list(updated_node.body)

        for existing in body_list:
            existing_code = cst.Module([]).code_for_node(existing).strip()
            if stmt_code in existing_code:
                return updated_node  # Duplicate import, skip

        # Find first non-import/non-docstring statement to place the new import
        insert_idx = 0
        for idx, node in enumerate(body_list):
            # If docstring, skip
            if (
                idx == 0
                and isinstance(node, cst.SimpleStatementLine)
                and len(node.body) == 1
            ):
                expr = node.body[0]
                if isinstance(expr, cst.Expr) and isinstance(
                    expr.value, (cst.SimpleString, cst.ConcatenatedString)
                ):
                    insert_idx = 1
                    continue
            # If import, we can group after it
            if isinstance(node, cst.SimpleStatementLine) and any(
                isinstance(item, (cst.Import, cst.ImportFrom)) for item in node.body
            ):
                insert_idx = idx + 1
            else:
                break

        body_list.insert(insert_idx, stmt)
        return updated_node.with_changes(body=tuple(body_list))


class SignatureTransformer(cst.CSTTransformer):
    """Transformer that updates function parameters list."""

    def __init__(self, function_name: str, new_params: List[Dict[str, Any]]):
        self.function_name = function_name
        self.new_params = new_params

    def leave_FunctionDef(
        self, original_node: cst.FunctionDef, updated_node: cst.FunctionDef
    ) -> cst.FunctionDef:
        if original_node.name.value != self.function_name:
            return updated_node

        current_params = list(updated_node.params.params)
        for p in self.new_params:
            p_name = p["name"]
            # Prevent duplicates
            if any(cp.name.value == p_name for cp in current_params):
                continue

            # Construct default node if specified
            default_node = None
            if "default" in p and p["default"] is not None:
                default_node = cst.Name(p["default"])

            param_node = cst.Param(
                name=cst.Name(p_name),
                default=default_node,
                annotation=(
                    cst.Annotation(annotation=cst.Name(p["type"]))
                    if "type" in p
                    else None
                ),
            )
            current_params.append(param_node)

        new_params_node = updated_node.params.with_changes(params=tuple(current_params))
        return updated_node.with_changes(params=new_params_node)


class CallsiteTransformer(cst.CSTTransformer):
    """Transformer that updates function callsites to pass context arguments."""

    def __init__(
        self, caller_name: str, callee_name: str, new_args: List[Dict[str, Any]]
    ):
        self.caller_name = caller_name
        self.callee_name = callee_name
        self.new_args = new_args
        self.in_caller = False

    def visit_FunctionDef(self, node: cst.FunctionDef) -> Optional[bool]:
        if node.name.value == self.caller_name:
            self.in_caller = True
        return True

    def leave_FunctionDef(
        self, original_node: cst.FunctionDef, updated_node: cst.FunctionDef
    ) -> cst.FunctionDef:
        if original_node.name.value == self.caller_name:
            self.in_caller = False
        return updated_node

    def leave_Call(self, original_node: cst.Call, updated_node: cst.Call) -> cst.Call:
        if not self.in_caller:
            return updated_node

        func = updated_node.func
        is_target = False
        if isinstance(func, cst.Name) and func.value == self.callee_name:
            is_target = True
        elif isinstance(func, cst.Attribute) and func.attr.value == self.callee_name:
            is_target = True

        if not is_target:
            return updated_node

        current_args = list(updated_node.args)
        for arg in self.new_args:
            arg_name = arg["name"]
            arg_val = arg["value"]
            # Prevent duplicate arguments
            if any(ca.keyword and ca.keyword.value == arg_name for ca in current_args):
                continue

            arg_node = cst.Arg(
                value=cst.Name(arg_val),
                keyword=cst.Name(arg_name),
            )
            current_args.append(arg_node)

        return updated_node.with_changes(args=tuple(current_args))


class FunctionTransformer(cst.CSTTransformer):
    """Transformer that appends a record_event telemetry statement to a function body."""

    def __init__(
        self, function_name: str, provider: str, feature_name: str, use_case: str
    ):
        self.function_name = function_name
        self.provider = provider
        self.feature_name = feature_name
        self.use_case = use_case

    def leave_FunctionDef(
        self, original_node: cst.FunctionDef, updated_node: cst.FunctionDef
    ) -> cst.FunctionDef:
        if original_node.name.value != self.function_name:
            return updated_node

        # Build telemetry statement:
        # record_event(provider="...", feature_name="...", use_case="...")
        stmt = cst.parse_statement(
            f"record_event(provider={repr(self.provider)}, "
            f"feature_name={repr(self.feature_name)}, "
            f"use_case={repr(self.use_case)})"
        )

        block = updated_node.body
        if isinstance(block, cst.IndentedBlock):
            current_body = list(block.body)
            insert_idx = 0

            # Keep docstring as the first statement if present
            if current_body:
                first = current_body[0]
                if isinstance(first, cst.SimpleStatementLine) and len(first.body) == 1:
                    expr = first.body[0]
                    if isinstance(expr, cst.Expr) and isinstance(
                        expr.value, (cst.SimpleString, cst.ConcatenatedString)
                    ):
                        insert_idx = 1

            # Prevent duplicate instrumentation
            stmt_code = cst.Module([]).code_for_node(stmt).strip()
            body_codes = [cst.Module([]).code_for_node(s).strip() for s in current_body]
            if stmt_code in body_codes:
                return updated_node

            current_body.insert(insert_idx, stmt)
            new_block = block.with_changes(body=tuple(current_body))
            return updated_node.with_changes(body=new_block)

        return updated_node


class LoggerTransformer(cst.CSTTransformer):
    """Transformer that prepends log logger statements to handler function bodies."""

    def __init__(self, function_name: str, message: str, level: str = "INFO"):
        self.function_name = function_name
        self.message = message
        self.level = level.lower()

    def leave_FunctionDef(
        self, original_node: cst.FunctionDef, updated_node: cst.FunctionDef
    ) -> cst.FunctionDef:
        if original_node.name.value != self.function_name:
            return updated_node

        stmt = cst.parse_statement(f"logging.{self.level}({repr(self.message)})")
        block = updated_node.body
        if isinstance(block, cst.IndentedBlock):
            current_body = list(block.body)
            insert_idx = 0

            # Keep docstring as first statement if present
            if current_body:
                first = current_body[0]
                if isinstance(first, cst.SimpleStatementLine) and len(first.body) == 1:
                    expr = first.body[0]
                    if isinstance(expr, cst.Expr) and isinstance(
                        expr.value, (cst.SimpleString, cst.ConcatenatedString)
                    ):
                        insert_idx = 1

            # Prevent duplicate logger statements
            stmt_code = cst.Module([]).code_for_node(stmt).strip()
            body_codes = [cst.Module([]).code_for_node(s).strip() for s in current_body]
            if stmt_code in body_codes:
                return updated_node

            current_body.insert(insert_idx, stmt)
            new_block = block.with_changes(body=tuple(current_body))
            return updated_node.with_changes(body=new_block)

        return updated_node


class LatencyTransformer(cst.CSTTransformer):
    """Transformer that inserts latency timers around the start of a function."""

    def __init__(self, function_name: str):
        self.function_name = function_name

    def leave_FunctionDef(
        self, original_node: cst.FunctionDef, updated_node: cst.FunctionDef
    ) -> cst.FunctionDef:
        if original_node.name.value != self.function_name:
            return updated_node

        stmt = cst.parse_statement("start_time = time.monotonic()")
        block = updated_node.body
        if isinstance(block, cst.IndentedBlock):
            current_body = list(block.body)
            insert_idx = 0

            # Keep docstring as first statement if present
            if current_body:
                first = current_body[0]
                if isinstance(first, cst.SimpleStatementLine) and len(first.body) == 1:
                    expr = first.body[0]
                    if isinstance(expr, cst.Expr) and isinstance(
                        expr.value, (cst.SimpleString, cst.ConcatenatedString)
                    ):
                        insert_idx = 1

            # Prevent duplicate timer statements
            stmt_code = cst.Module([]).code_for_node(stmt).strip()
            body_codes = [cst.Module([]).code_for_node(s).strip() for s in current_body]
            if stmt_code in body_codes:
                return updated_node

            current_body.insert(insert_idx, stmt)
            new_block = block.with_changes(body=tuple(current_body))
            return updated_node.with_changes(body=new_block)

        return updated_node
