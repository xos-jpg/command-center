"""Unit tests for frameless desktop shell resize geometry."""

from __future__ import annotations

import pathlib
import sys

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from server.desktop_shell import DesktopWindowApi, PIP_WINDOW_HTML, PipWindowApi, compute_resized_rect


def test_compute_resized_rect_edges_and_corners() -> None:
    rect = (100, 100, 1100, 800)  # width=1000, height=700
    assert compute_resized_rect(rect, "se", 50, 40, 520, 560) == (100, 100, 1050, 740)
    assert compute_resized_rect(rect, "nw", -30, -20, 520, 560) == (70, 80, 1030, 720)
    assert compute_resized_rect(rect, "e", -100, 99, 520, 560) == (100, 100, 900, 700)
    assert compute_resized_rect(rect, "s", 99, -50, 520, 560) == (100, 100, 1000, 650)
    assert compute_resized_rect(rect, "w", 120, 99, 520, 560) == (220, 100, 880, 700)
    assert compute_resized_rect(rect, "n", 99, 60, 520, 560) == (100, 160, 1000, 640)
    assert compute_resized_rect(rect, "ne", 40, -25, 520, 560) == (100, 75, 1040, 725)
    assert compute_resized_rect(rect, "sw", -40, 35, 520, 560) == (60, 100, 1040, 735)


def test_compute_resized_rect_clamps_to_minimum_without_shifting_anchor() -> None:
    rect = (100, 100, 1100, 800)
    # Shrinking from west past min_w=520 keeps right edge anchored at 1100 (left=580)
    assert compute_resized_rect(rect, "w", 900, 0, 520, 560) == (580, 100, 520, 700)
    # Shrinking from north past min_h=560 keeps bottom edge anchored at 800 (top=240)
    assert compute_resized_rect(rect, "n", 0, 500, 520, 560) == (100, 240, 1000, 560)
    # Shrinking from se keeps top-left anchored at (100, 100)
    assert compute_resized_rect(rect, "se", -900, -500, 520, 560) == (100, 100, 520, 560)


def test_pip_window_html_contains_switcher_and_controls() -> None:
    for token in (
        'data-pip-mode="focus"',
        'data-pip-mode="break"',
        "pywebview-drag-region",
        "pip-toggle-btn",
        "pip-reset-btn",
    ):
        assert token in PIP_WINDOW_HTML


def test_pip_window_api_forwards_and_validates_actions() -> None:
    eval_calls: list[str] = []

    class DummyWin:
        def evaluate_js(self, js: str) -> None:
            eval_calls.append(js)

        def destroy(self) -> None:
            pass

    parent = DesktopWindowApi()
    parent.bind(DummyWin())
    pip_api = PipWindowApi(parent)

    assert pip_api.pip_action("mode", "break") is True
    assert pip_api.pip_action("mode", "focus") is True
    assert pip_api.pip_action("toggle") is True
    assert pip_api.pip_action("reset") is True
    assert pip_api.pip_action("invalid_action") is False
    assert len(eval_calls) == 4
    assert '"mode", "break"' in eval_calls[0]
    assert '"mode", "focus"' in eval_calls[1]
    assert '"toggle", ""' in eval_calls[2]
    assert '"reset", ""' in eval_calls[3]
    assert pip_api.pip_action("close") is True
