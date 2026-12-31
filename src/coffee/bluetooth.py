"""Bluetooth power on macOS before a recording.

With Bluetooth off every device fails at once ("Bluetooth device is turned off", 31-12). The recorder
first switches it on by itself (IOBluetooth's controller power switch, the call `blueutil` uses; no
install needed), and when that does not work it asks aloud up to three times, 30 s apart, and waits.
Elsewhere than macOS nothing is checked.
"""
from __future__ import annotations

import ctypes
import subprocess
import sys
import time
from typing import Callable

ASK = "Блютус на маке выключен. Включи блютус."
DONE = "Блютус был выключен, я его включил."


class Power:
    """get() -> bool, set(on) for the Mac's Bluetooth controller."""

    def __init__(self) -> None:
        self.lib = ctypes.CDLL("/System/Library/Frameworks/IOBluetooth.framework/IOBluetooth")

    def get(self) -> bool:
        return bool(self.lib.IOBluetoothPreferenceGetControllerPowerState())

    def set(self, on: bool) -> None:
        self.lib.IOBluetoothPreferenceSetControllerPowerState(1 if on else 0)


def power() -> Power | None:
    if sys.platform != "darwin":
        return None
    try:
        return Power()
    except OSError:
        return None


def speak(text: str) -> None:
    try:
        subprocess.run(["say", text], timeout=30)
    except (OSError, subprocess.SubprocessError):
        pass


def wait_on(p: Power, seconds: float, sleep: Callable[[float], None]) -> bool:
    for _ in range(int(seconds)):
        if p.get():
            return True
        sleep(1.0)
    return p.get()


def ensure_on(p: Power | None = None, say: Callable[[str], None] = speak, tries: int = 3, gap: float = 30.0,
              sleep: Callable[[float], None] = time.sleep, out: Callable[[str], None] = print) -> bool:
    """True when Bluetooth is on (or cannot be checked); False when it stayed off after the asks."""
    p = p if p is not None else power()
    if p is None or p.get():
        return True
    try:
        p.set(True)
    except Exception:  # noqa: BLE001 - any failure of the private call: fall back to asking
        pass
    if wait_on(p, 5, sleep):
        out("Bluetooth was off: switched it on")
        say(DONE)
        return True
    for _ in range(tries):
        out("Bluetooth is off: asking the owner to switch it on")
        say(ASK)
        if wait_on(p, gap, sleep):
            out("Bluetooth is on")
            return True
    return False
