"""Find, raise and verify the game window by class on the host's window tools."""
import os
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


def runtime_dir():
    return os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"


def set_default(env, name, value):
    if not env.get(name):
        env[name] = value


def tool_env():
    """The server's environment plus the session variables a minimal stdio launch drops.

    kdotool needs the session bus and refuses to run without KDE_SESSION_VERSION.
    """
    env = {**os.environ}
    set_default(env, "KDE_SESSION_VERSION", "6")
    # Windows has no getuid, so there is no session directory to look up.
    if not env.get("XDG_RUNTIME_DIR") and not hasattr(os, "getuid"):
        return env

    directory = runtime_dir()
    if os.path.isdir(directory):
        set_default(env, "XDG_RUNTIME_DIR", directory)
        bus = f"{directory}/bus"
        if os.path.exists(bus):
            set_default(env, "DBUS_SESSION_BUS_ADDRESS", f"unix:path={bus}")
    return env


def run_tool(command, allow_failure=False):
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=3, env=tool_env())
    except FileNotFoundError:
        raise RuntimeError(f"{command[0]} was not found on PATH") from None
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"{command[0]} timed out") from None
    # xdotool exits 1 with no stderr for an empty search, which the caller reports as no window;
    # anything on stderr is a real failure.
    if done.returncode and (not allow_failure or done.stderr.strip()):
        raise RuntimeError(f"{' '.join(command)} failed: {done.stderr.strip()}")
    return done.stdout
