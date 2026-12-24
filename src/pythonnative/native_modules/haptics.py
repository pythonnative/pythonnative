"""Haptic feedback and raw vibration.

[`Haptics`][pythonnative.Haptics] offers semantic, iOS-style feedback
(impact, notification, selection), and a blunt "buzz for N milliseconds"
for cases where you want an explicit duration. It uses
``UIFeedbackGenerator`` on iOS and short buzzes on Android.

Every method is synchronous (the OS queues the effect and returns).
Missing hardware is not an error: on a device without a Taptic Engine
or vibrator, and off device the native module simply does nothing.
"""

from __future__ import annotations

from typing import Any

from .registry import native_module

ImpactStyle = str  # "light" | "medium" | "heavy" | "soft" | "rigid"
"""The strength of a tap: ``"light"``, ``"medium"``, ``"heavy"``, ``"soft"``, or ``"rigid"``.

A string that isn't one of these plays a medium tap.
"""
NotificationType = str  # "success" | "warning" | "error"
"""What a notification buzz reports: ``"success"``, ``"warning"``, or ``"error"``.

A string that isn't one of these plays ``"success"``.
"""


def _call(method: str, **args: Any) -> None:
    native_module("Haptics").call(method, **args)


class Haptics:
    """Short vibrations that confirm an action.

    Raises:
        NativeModuleError: If the native module fails.
    """

    @staticmethod
    def impact(style: ImpactStyle = "medium") -> None:
        """Play a physical "impact" tap of the given ``style``.

        Args:
            style: ``"light"``, ``"medium"``, ``"heavy"``, ``"soft"``, or
                ``"rigid"``. On Android, each is one buzz of a different
                length.
        """
        _call("impact", style=style)

    @staticmethod
    def notification(type_: NotificationType = "success") -> None:
        """Play the feedback for a success, a warning, or an error.

        Args:
            type_: ``"success"``, ``"warning"``, or ``"error"``. On Android,
                each is one buzz of a different length.
        """
        _call("notification", type=type_)

    @staticmethod
    def selection() -> None:
        """Play the light "selection changed" tick."""
        _call("selection")

    @staticmethod
    def vibrate(duration_ms: int = 400) -> None:
        """Vibrate for ``duration_ms`` milliseconds.

        iOS has no arbitrary-duration API; the native module
        approximates short buzzes with a heavy impact and longer ones
        with the legacy system vibration sound.
        """
        _call("vibrate", duration_ms=int(duration_ms))

    @staticmethod
    def cancel() -> None:
        """Cancel an in-progress vibration (Android only)."""
        _call("cancel")
