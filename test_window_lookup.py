import subprocess
import sys
import unittest
from unittest.mock import patch

from evdev_codes import EVDEV_CODES
from input_keys import press, translate, ydotool_events, ydotool_key
from window_lookup import ClassWindow


def completed(stdout="", returncode=0):
    return subprocess.CompletedProcess([], returncode, stdout, "")


def tools(search, active):
    def run(command, **_kwargs):
        action = command[1]
        if action == "search":
            return completed(search, 0 if search else 1)
        if action == "getactivewindow":
            return completed(active)
        return completed()
    return run


class ClassLookupTests(unittest.TestCase):
    def focus(self, search, active, backend="ydotool"):
        with patch("window_lookup.subprocess.run", side_effect=tools(search, active)) as run, \
                patch("window_lookup.time.sleep"), patch("window_lookup.sys.platform", "linux"):
            ClassWindow("game", backend).focus()
        return [call.args[0] for call in run.call_args_list]

    def test_first_of_several_is_activated(self):
        commands = self.focus("aaa\nbbb\n", "aaa\n")
        self.assertEqual(commands[0], ["kdotool", "search", "--class", "game"])
        self.assertEqual(commands[1], ["kdotool", "windowactivate", "aaa"])

    def test_xdotool_backend_uses_xdotool(self):
        self.assertEqual(self.focus("7\n", "7\n", "xdotool")[0][0], "xdotool")

    def test_no_window_is_a_clear_error(self):
        with self.assertRaisesRegex(RuntimeError, "No window with class game; is the game running"):
            self.focus("", "")

    def test_focus_failure_raises(self):
        with self.assertRaisesRegex(RuntimeError, "did not come to the front"):
            self.focus("aaa\n", "other\n")

    def test_missing_binary_is_named(self):
        with patch("window_lookup.subprocess.run", side_effect=FileNotFoundError), \
                patch("window_lookup.sys.platform", "linux"):
            with self.assertRaisesRegex(RuntimeError, "kdotool was not found"):
                ClassWindow("game", "ydotool").focus()

    def test_timeout_is_a_clear_error(self):
        with patch("window_lookup.subprocess.run",
                   side_effect=subprocess.TimeoutExpired("kdotool", 3)), \
                patch("window_lookup.sys.platform", "linux"):
            with self.assertRaisesRegex(RuntimeError, "kdotool timed out"):
                ClassWindow("game", "ydotool").focus()


class YdotoolPressTests(unittest.TestCase):
    def test_modifier_combo_presses_in_order_and_releases_in_reverse(self):
        self.assertEqual(ydotool_events(translate("ctrl F9")), (["29:1", "67:1"], ["67:0", "29:0"]))

    def test_known_evdev_codes(self):
        known = {"F10": 68, "Shift_L": 42, "Control_L": 29, "Alt_L": 56, "KP_0": 82, "a": 30}
        self.assertEqual({name: EVDEV_CODES[name] for name in known}, known)

    def test_ydotool_timeout_is_a_clear_error(self):
        with patch("input_keys.ydotool_socket", return_value="/sock"), \
                patch("input_keys.subprocess.run",
                      side_effect=subprocess.TimeoutExpired("ydotool", 3)):
            with self.assertRaisesRegex(RuntimeError, "ydotool timed out"):
                ydotool_key(["1:1"])

    def test_keypad_and_unmapped_keys(self):
        self.assertEqual(ydotool_events(translate("VK_NUMPAD2"))[0], ["80:1"])
        with self.assertRaises(ValueError):
            ydotool_events([("Bogus", 0)])

    def test_press_sends_down_then_up_after_focus(self):
        window = ClassWindow("game", "ydotool")
        with patch.object(ClassWindow, "focus") as focus, \
                patch("input_keys.ydotool_socket", return_value="/sock"), \
                patch("input_keys.subprocess.run") as run, patch("input_keys.time.sleep"):
            press("ctrl F9", window, 100)
        focus.assert_called_once()
        self.assertEqual([call.args[0] for call in run.call_args_list],
                         [["ydotool", "key", "29:1", "67:1"], ["ydotool", "key", "67:0", "29:0"]])

    def test_failed_focus_sends_nothing(self):
        with patch.object(ClassWindow, "focus", side_effect=RuntimeError("no")), \
                patch("input_keys.subprocess.run") as run:
            with self.assertRaises(RuntimeError):
                press("F8", ClassWindow("game", "ydotool"), 100)
        run.assert_not_called()


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "server.py", "--dll-root", ".", *args],
                              capture_output=True, text=True, timeout=30)

    def test_window_and_class_are_mutually_exclusive(self):
        done = self.run_cli("--window", "5", "--window-class", "game")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("not allowed with", done.stderr)

    def test_ydotool_requires_a_class(self):
        done = self.run_cli("--input", "ydotool")
        self.assertIn("requires --window-class", done.stderr)
