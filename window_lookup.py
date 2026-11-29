"""Find, raise and verify the game window by class on the host's window tools."""
import subprocess
import sys
import time
from dataclasses import dataclass

WINDOW_TOOLS = {"xdotool": "xdotool", "ydotool": "kdotool"}
ACTIVATE_SETTLE_SECONDS = 0.3


@dataclass(frozen=True)
class ClassWindow:
    window_class: str
    backend: str = "xdotool"

    def focus(self):
        """Raise the first window of the class, so keys never land in another app."""
        if sys.platform != "linux":
            raise RuntimeError("Finding a window by class requires Linux")
        tool = WINDOW_TOOLS[self.backend]
        found = run_tool([tool, "search", "--class", self.window_class], allow_failure=True).split()
        if not found:
            raise RuntimeError(f"No window with class {self.window_class}; is the game running?")

        window = found[0]
        run_tool([tool, "windowactivate", window])
        time.sleep(ACTIVATE_SETTLE_SECONDS)
        if run_tool([tool, "getactivewindow"]).strip() != window:
            raise RuntimeError(
                f"The window with class {self.window_class} did not come to the front"
            )


def run_tool(command, allow_failure=False):
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=3)
    except FileNotFoundError:
        raise RuntimeError(f"{command[0]} was not found on PATH") from None
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"{command[0]} timed out") from None
    # Some tools exit 1 for an empty search, which the caller reports as no window.
    if done.returncode and not allow_failure:
        raise RuntimeError(f"{' '.join(command)} failed: {done.stderr.strip()}")
    return done.stdout
