# app/utils/animator.py
"""Lightweight animation utilities using Tk.after() — no threads required."""
from __future__ import annotations
from typing import Callable


class Animator:
    """Manages fade transitions and numeric count-up animations."""

    def fade_transition(
        self,
        old_widget,
        new_widget,
        duration_ms: int = 180,
    ) -> None:
        """
        Simulate a cross-fade between two CTk pages.

        CTkinter doesn't support true alpha channels, so we use a
        rapid hide-then-show that feels smooth at 60fps on most systems.
        """
        root = old_widget.winfo_toplevel()
        steps = 6
        interval = max(1, duration_ms // (steps * 2))

        def _hide_step(step: int) -> None:
            if step < steps:
                root.after(interval, lambda: _hide_step(step + 1))
            else:
                old_widget.grid_remove()
                new_widget.grid()
                _show_step(0)

        def _show_step(step: int) -> None:
            if step < steps:
                root.after(interval, lambda: _show_step(step + 1))

        _hide_step(0)

    def count_up(
        self,
        label,
        start: float,
        end: float,
        duration_ms: int = 400,
        format_fn: Callable[[float], str] | None = None,
        steps: int = 20,
    ) -> None:
        """
        Animate a CTkLabel value from `start` to `end`.

        Args:
            label: The CTkLabel to animate.
            start: Starting numeric value.
            end: Ending numeric value.
            duration_ms: Total animation duration.
            format_fn: Optional callable to format the value (e.g. currency).
            steps: Number of animation frames.
        """
        if format_fn is None:
            format_fn = str

        root = label.winfo_toplevel()
        interval = max(1, duration_ms // steps)
        delta = (end - start) / steps

        def _step(current_step: int, current_val: float) -> None:
            if current_step >= steps:
                label.configure(text=format_fn(end))
                return
            label.configure(text=format_fn(current_val))
            root.after(
                interval,
                lambda: _step(current_step + 1, current_val + delta),
            )

        _step(0, start)
