"""Modular NavIC hardware receiver interface (serial NMEA/vendor stream)."""

from __future__ import annotations

from typing import Any

from backend.config import get_settings


class NavICReceiverManager:
    """Manages connection state for a physical NavIC receiver without silent GPS fallback."""

    def __init__(self) -> None:
        self._serial_conn: Any = None
        self.connected: bool = False
        self.input_mode: str = get_settings().navic_input_mode
        self.serial_port: str = get_settings().navic_serial_port
        self.baud_rate: int = get_settings().navic_baud_rate
        self.last_error: str | None = None

    def connect(self, input_mode: str = "serial", serial_port: str = "", baud_rate: int = 9600) -> dict[str, Any]:
        """Attempt to open a serial connection to a compatible NavIC hardware receiver."""
        self.input_mode = input_mode
        self.serial_port = serial_port.strip()
        self.baud_rate = baud_rate
        self.last_error = None

        if input_mode != "serial":
            self.connected = False
            return self.status()

        if not self.serial_port:
            self.connected = False
            self.last_error = "No NavIC serial port configured."
            return self.status()

        try:
            import serial  # type: ignore

            if self._serial_conn and getattr(self._serial_conn, "is_open", False):
                self._serial_conn.close()
            self._serial_conn = serial.Serial(self.serial_port, baudrate=self.baud_rate, timeout=1.0)
            self.connected = bool(self._serial_conn.is_open)
            if not self.connected:
                self.last_error = f"Serial port {self.serial_port} could not be opened."
        except Exception as exc:
            self.connected = False
            self._serial_conn = None
            self.last_error = f"NavIC receiver connection failed on {self.serial_port}: {exc}"

        return self.status()

    def disconnect(self) -> None:
        """Close active serial receiver connection."""
        if self._serial_conn is not None:
            try:
                self._serial_conn.close()
            except Exception:
                pass
        self._serial_conn = None
        self.connected = False

    def status(self) -> dict[str, Any]:
        """Return honest receiver status banner."""
        if self.connected:
            banner = f"NAVIC RECEIVER CONNECTED ({self.serial_port})"
            msg = "Live NavIC serial receiver connected; awaiting verified NavIC-only observations."
        else:
            banner = "NAVIC RECEIVER NOT CONNECTED"
            msg = self.last_error or "Live positioning unavailable. Connect a compatible NavIC receiver."
        return {
            "connected": self.connected,
            "positioning_system": "NAVIC_ONLY",
            "gps_enabled": False,
            "multi_constellation_enabled": False,
            "status_banner": banner,
            "message": msg,
            "input_mode": self.input_mode,
            "serial_port": self.serial_port or None,
        }


_RECEIVER_MANAGER = NavICReceiverManager()


def get_receiver_manager() -> NavICReceiverManager:
    """Return singleton NavICReceiverManager."""
    return _RECEIVER_MANAGER
