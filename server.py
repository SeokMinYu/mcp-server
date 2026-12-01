import ast
import math
import operator
from collections.abc import Callable

from fastmcp import FastMCP

mcp = FastMCP("MCP Server")

_BINARY_OPERATORS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}
_UNARY_OPERATORS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
_MATH_FUNCTIONS: dict[str, Callable[..., float]] = {
    name: getattr(math, name)
    for name in (
        "sin", "cos", "tan", "asin", "acos", "atan", "atan2",
        "sinh", "cosh", "tanh", "asinh", "acosh", "atanh",
        "exp", "expm1", "log", "log10", "log2", "sqrt", "fabs",
        "radians", "degrees",
    )
}
_CONSTANTS = {"pi": math.pi, "e": math.e, "tau": math.tau}


def _parse_expression(expression: str) -> ast.Expression:
    if not expression or len(expression) > 500:
        raise ValueError("수식은 비어 있지 않아야 하며 500자 이하여야 합니다.")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as error:
        raise ValueError("올바른 수식이 아닙니다.") from error
    if sum(1 for _ in ast.walk(tree)) > 100:
        raise ValueError("수식이 너무 복잡합니다.")
    return tree


def _evaluate_node(node: ast.expr, x: float) -> float:
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ValueError("숫자만 수식에 사용할 수 있습니다.")
        result = float(node.value)
    elif isinstance(node, ast.Name):
        if node.id == "x":
            result = x
        elif node.id in _CONSTANTS:
            result = _CONSTANTS[node.id]
        else:
            raise ValueError(f"지원하지 않는 이름입니다: {node.id}")
    elif isinstance(node, ast.BinOp):
        operation = _BINARY_OPERATORS.get(type(node.op))
        if operation is None:
            raise ValueError("지원하지 않는 연산자입니다.")
        left = _evaluate_node(node.left, x)
        right = _evaluate_node(node.right, x)
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise ValueError("거듭제곱의 지수는 -1000에서 1000 사이여야 합니다.")
        result = operation(left, right)
    elif isinstance(node, ast.UnaryOp):
        operation = _UNARY_OPERATORS.get(type(node.op))
        if operation is None:
            raise ValueError("지원하지 않는 단항 연산자입니다.")
        result = operation(_evaluate_node(node.operand, x))
    elif isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _MATH_FUNCTIONS:
            raise ValueError("지원하지 않는 함수입니다.")
        if node.keywords:
            raise ValueError("함수에 키워드 인수를 사용할 수 없습니다.")
        arguments = [_evaluate_node(argument, x) for argument in node.args]
        result = _MATH_FUNCTIONS[node.func.id](*arguments)
    else:
        raise ValueError("지원하지 않는 수식 요소입니다.")

    if not math.isfinite(result):
        raise ValueError("수식 계산 결과가 유한한 실수가 아닙니다.")
    return result


def _evaluate_expression(tree: ast.Expression, x: float) -> float:
    if not math.isfinite(x):
        raise ValueError("x는 유한한 실수여야 합니다.")
    return _evaluate_node(tree.body, x)


@mcp.tool
def add(a: int, b: int) -> int:
    """두 숫자의 합을 반환합니다."""
    return a + b

@mcp.tool
def multiply(a: int, b: int) -> int:
    """두 숫자의 곱을 반환합니다."""
    return a * b

@mcp.tool
def subtraction(a: int, b: int) -> int:
    """두 숫자의 뺄셈을 반환합니다."""
    return a - b

@mcp.tool
def divide(a: int, b: int) -> float:
    """두 숫자의 나누기한 값을 반환합니다."""
    # 0으로 나누는 경우를 처리합니다.
    if b == 0:
        raise ValueError("0으로 나눌 수 없습니다.")
    return a / b

# 사칙연산 함수 추가
@mcp.tool
def arithmetic_operations(a: int, b: int) -> dict:
    """두 숫자에 대한 사칙연산 결과를 반환합니다."""
    return {
        "addition": add(a, b),
        "subtraction": subtraction(a, b),
        "multiplication": multiply(a, b),
        "division": divide(a, b) if b != 0 else None,
    }


@mcp.tool
def differentiate(expression: str, x: float, h: float = 1e-5) -> float:
    """x에서 수식의 도함수 값을 중앙차분으로 근사합니다. 예: expression='x**2', x=3."""
    if not math.isfinite(h) or h <= 0:
        raise ValueError("h는 0보다 큰 유한한 실수여야 합니다.")
    tree = _parse_expression(expression)
    result = (
        _evaluate_expression(tree, x + h) - _evaluate_expression(tree, x - h)
    ) / (2 * h)
    if not math.isfinite(result):
        raise ValueError("미분 결과가 유한한 실수가 아닙니다.")
    return result


@mcp.tool
def integrate(expression: str, a: float, b: float, steps: int = 1000) -> float:
    """[a, b]에서 수식의 정적분을 복합 Simpson 법칙으로 근사합니다."""
    if not math.isfinite(a) or not math.isfinite(b):
        raise ValueError("적분 구간은 유한한 실수여야 합니다.")
    if steps < 2 or steps > 10000 or steps % 2 != 0:
        raise ValueError("steps는 2에서 10000 사이의 짝수여야 합니다.")
    tree = _parse_expression(expression)
    width = (b - a) / steps
    total = _evaluate_expression(tree, a) + _evaluate_expression(tree, b)
    for index in range(1, steps):
        weight = 4 if index % 2 else 2
        total += weight * _evaluate_expression(tree, a + index * width)
    result = total * width / 3
    if not math.isfinite(result):
        raise ValueError("적분 결과가 유한한 실수가 아닙니다.")
    return result


if __name__ == "__main__":
    import os
    port = int(os.getenv("PORT", 8001))
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=port,
        path="/mcp",
    )