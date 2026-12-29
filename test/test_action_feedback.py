"""Offline regression for delayed HA group echoes; never connects to a device."""
from collections import deque
from pathlib import Path
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]


class Loader(yaml.SafeLoader):
    pass


Loader.add_constructor("!secret", lambda loader, node: "<secret>")
Loader.add_constructor("!lambda", lambda loader, node: loader.construct_scalar(node))
Loader.add_constructor("!include", lambda loader, node: loader.construct_scalar(node))


def load(name):
    return yaml.load((ROOT / name).read_text(), Loader=Loader)


def walk(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


class FeedbackTests(unittest.TestCase):
    def test_origin_is_captured_before_state_callback_and_release_cancels_hold(self):
        for file, channels in [("switchman_m5_1_gang.yaml", "a"), ("switchman_m5_2_gang.yaml", "ab"), ("switchman_m5_3_gang.yaml", "abc")]:
            config = load(file)
            for channel in channels:
                with self.subTest(file=file, channel=channel):
                    switch = next(s for s in config["switch"] if s["id"] == f"channel_{channel}_state")
                    for event, target in [("on_turn_on", True), ("on_turn_off", False)]:
                        call = switch[event][0]["script.execute"]
                        self.assertIs(call["target_state"], target)
                        self.assertEqual(call["send_actions"],
                            f"return id(channel_{channel}_physical_press) || ${{channel_{channel}_forward_remote_actions}};")
                    script = next(s for s in config["script"] if s["id"] == f"channel_{channel}_apply_state")
                    guard = next(node["if"] for node in walk(script) if isinstance(node.get("if"), dict)
                                 and node["if"].get("condition", {}).get("lambda") == "return send_actions;")
                    actions = [n["script.execute"] for n in walk(guard["then"]) if "script.execute" in n]
                    self.assertEqual(actions, [f"channel_{channel}_on_action", f"channel_{channel}_off_action"])
                    button = next(s for s in config["binary_sensor"] if s["id"] == f"channel_{channel}_button")
                    self.assertEqual(button["on_release"][0], {"script.stop": f"channel_{channel}_hold_check"})
                    local = [n["lambda"] for n in walk(button) if "lambda" in n and ".toggle();" in n["lambda"]]
                    self.assertEqual(len(local), 2)  # Coupled and online decoupled.
                    for body in local:
                        self.assertLess(body.index("= true"), body.index(".toggle();"))
                        self.assertLess(body.index(".toggle();"), body.index("= false"))

    @staticmethod
    def echo_trace(remote_actions, presses):
        state = False
        pending = deque()
        sent = 0
        for _ in range(presses):
            state = not state
            pending.append(state)  # Physical action fans out through the HA group.
            sent += 1
        iterations = 0
        while pending and iterations < 100:
            value = pending.popleft()
            if state != value:
                state = value
                if remote_actions:
                    pending.append(value)
                    sent += 1
            iterations += 1
        return state, sent, bool(pending)

    def test_old_two_press_feedback_reproduces_and_opt_out_quiesces(self):
        self.assertTrue(self.echo_trace(True, 2)[2])
        mini = load("minis/wc-2-mirror-light-switch.yaml")
        self.assertEqual(mini["substitutions"]["channel_a_forward_remote_actions"], "false")
        for presses in (1, 2, 3, 10):
            state, sent, unfinished = self.echo_trace(False, presses)
            self.assertFalse(unfinished)
            self.assertEqual(sent, presses, "Incoming group updates must not create new actions")
            self.assertEqual(state, bool(presses % 2))


if __name__ == "__main__":
    unittest.main()
