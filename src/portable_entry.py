"""Report unavailable frozen modules before starting the Qt application."""

import ctypes
import sys


if __name__ == "__main__":
    try:
        import frida
        import mido.backends.rtmidi
        import rtmidi
        import shiboken6

        from app import main
    except (ImportError, OSError) as error:
        ctypes.windll.user32.MessageBoxW(
            None,
            f"Could not load a portable component. Extract a fresh copy of the complete ZIP.\n\n{error}",
            "Inpulse Extended",
            0x30,
        )
        sys.exit(1)
    sys.exit(main())
