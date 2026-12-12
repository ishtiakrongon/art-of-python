"""Before Command: plain RPN evaluator loses popped operands (no Undo)."""

from __future__ import annotations


def eval_rpn_no_undo(expression: str) -> int:
    """Evaluates postfix integers, but discards history after every op."""
    stack: list[int] = []
    for token in expression.split():
        if token in {"+", "-", "*", "//"}:
            right = stack.pop()
            left = stack.pop()
            if token == "+":
                stack.append(left + right)
            elif token == "-":
                stack.append(left - right)
            elif token == "*":
                stack.append(left * right)
            else:
                stack.append(left // right)
        else:
            stack.append(int(token))
    return stack[-1]


if __name__ == "__main__":
    expr = "3 4 + 2 *"
    print(f"{expr!r} => {eval_rpn_no_undo(expr)}")
