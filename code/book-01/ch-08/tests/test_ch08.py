"""Pytest verification suite for Book 1, Chapter 8."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

CH08_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = CH08_DIR / "project"
EXAMPLES_DIR = CH08_DIR / "examples"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


m1 = load_module(PROJECT_DIR / "m1_mixin_diamond.py", "b01_c08_m1")
notif = load_module(PROJECT_DIR / "notifications.py", "b01_c08_notifications")
ex_diamond = load_module(
    EXAMPLES_DIR / "diamond_mro_demo.py", "b01_c08_ex_diamond"
)
ex_vs = load_module(EXAMPLES_DIR / "mixin_vs_pipeline.py", "b01_c08_ex_vs")
ex_bug = load_module(
    EXAMPLES_DIR / "errors" / "diamond_double_call_bug.py", "b01_c08_ex_bug"
)
ex_mro_err = load_module(
    EXAMPLES_DIR / "errors" / "inconsistent_mro_bug.py", "b01_c08_ex_mro_err"
)


def test_cooperative_mixin_mro_visits_base_once() -> None:
    fmt = notif.UrgentMixinFormatter()
    result = fmt.format_message("  Room   201   ready  ")
    assert result == "(09:15) [URGENT] Room 201 ready"
    assert fmt.base_calls == 1
    assert notif.mro_names(notif.UrgentMixinFormatter) == [
        "UrgentMixinFormatter",
        "TimestampMixin",
        "PrefixMixin",
        "BaseFormatter",
        "object",
    ]


def test_composition_pipeline_order_is_explicit_and_testable() -> None:
    pipe_a = notif.NotificationPipeline(
        [
            notif.CollapseWhitespaceTransform(),
            notif.PrefixTransform("[URGENT]"),
            notif.TimestampTransform("09:15"),
        ]
    )
    assert (
        pipe_a.format_message("  room  201  ") == "(09:15) [URGENT] room 201"
    )

    # Reversing step order requires ZERO new classes!
    pipe_b = notif.NotificationPipeline(
        [
            notif.CollapseWhitespaceTransform(),
            notif.TimestampTransform("09:15"),
            notif.PrefixTransform("[URGENT]"),
            notif.UppercaseTransform(),
        ]
    )
    assert (
        pipe_b.format_message("  room  201  ") == "[URGENT] (09:15) ROOM 201"
    )


def test_pipeline_defensively_copies_step_list() -> None:
    steps = [notif.CollapseWhitespaceTransform()]
    pipe = notif.NotificationPipeline(steps)
    steps.append(notif.UppercaseTransform())
    assert pipe.format_message("  hello  ") == "hello"


def test_truncate_transform_and_validation() -> None:
    trunc = notif.TruncateTransform(12)
    assert trunc.transform("short") == "short"
    assert trunc.transform("123456789012") == "123456789012"
    assert trunc.transform("1234567890123") == "123456789..."

    with pytest.raises(ValueError):
        notif.TruncateTransform(3)
    with pytest.raises(ValueError):
        notif.PrefixTransform("  ")
    with pytest.raises(ValueError):
        notif.TimestampTransform("")


def test_m1_and_examples() -> None:
    f1 = m1.UrgentAlertFormatter()
    assert f1.format_message("  a   b  ") == "(09:15) [URGENT] a b"
    assert f1.base_calls == 1

    alert = ex_diamond.AlertFormatter()
    assert alert.format_text("  hi  ") == "[HI]"
    assert alert.trace == ["BracketMixin", "UppercaseMixin", "BaseFormatter"]

    tag = ex_vs.RoomTag("201", 2)
    assert repr(tag) == "RoomTag(room_id='201', floor=2)"
    pipe = ex_vs.SimplePipeline(
        [ex_vs.TrimStep(), ex_vs.PrefixStep("[INFO]")]
    )
    assert pipe.run("  ok ") == "[INFO] ok"


def test_debugging_lab_diamond_double_call_raises_runtime_error() -> None:
    with pytest.raises(RuntimeError, match="executed 2 times"):
        ex_bug.trigger_bug()


def test_inconsistent_mro_raises_type_error() -> None:
    with pytest.raises(TypeError, match="method resolution order"):
        ex_mro_err.trigger_inconsistent_mro()
