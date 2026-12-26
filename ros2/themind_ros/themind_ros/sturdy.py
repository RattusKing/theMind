"""What every node here has in common, so a robot's mind stays up and is told
plainly what is wrong.

- One bad message never takes a node down. A callback that fails is logged
  (what failed and where, never what was said) and the next one goes on: a
  mind that has crashed can't hear "stop".
- Settings are read the way people write them: `think_seconds:=300` is as good
  as `300.0`. One that can't be read stops the node with a sentence that says
  what to write, and `ros2 param set` on a running node says no rather than
  seeming to work.
- Its clock never runs backwards, whatever a simulation or a looping
  recording does.
"""
import functools
import os
import time
import traceback

import rclpy
from rcl_interfaces.msg import ParameterDescriptor
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

from themind.robot.adapters import Steady


def as_kind(name, value, default):
    """A setting as the kind its default is, or SystemExit saying what to write."""
    if value is None:
        return default
    if isinstance(default, str):
        if isinstance(value, (list, tuple)):
            return ", ".join(str(v) for v in value)
        if isinstance(value, str):   # quotes a launch file passed on as they were
            return value[1:-1] if len(value) > 1 and value[0] == value[-1] and value[0] in "'\"" else value
        # 02079460000 arrives as another number altogether, from a launch file too
        raise SystemExit("%s is words, but ROS read what you gave as the number %r, and a number loses its "
                         "first zeros. Put it in quotes ROS can see too: \"%s:='...'\"" % (name, value, name))
    try:
        if isinstance(default, bool):
            return {"true": True, "yes": True, "on": True, "1": True, "1.0": True, "false": False, "no": False,
                    "off": False, "0": False, "0.0": False}[str(value).strip().lower()]
        if isinstance(value, bool):
            raise ValueError
        return type(default)(float(value))
    except (KeyError, ValueError, TypeError, OverflowError):
        raise SystemExit("%s should be %s, like %s:=%s; it was %r" % (
            name, "true or false" if isinstance(default, bool) else "a number", name,
            str(default).lower(), value)) from None


def what_failed(e):
    """An error in a few words, without anything it was told: the kind, what
    the system said, and where."""
    said = getattr(e, "strerror", None) or getattr(getattr(e, "reason", None), "strerror", None)
    code = getattr(e, "code", None)
    where = traceback.extract_tb(e.__traceback__)
    return "%s%s%s" % (type(e).__name__, ": %s" % said if said else " %s" % code if isinstance(code, int) else "",
                       ", in %s at %s:%d" % (where[-1].name, os.path.basename(where[-1].filename),
                                             where[-1].lineno) if where else "")


class SturdyNode(Node):
    def __init__(self, name):
        super().__init__(name)
        self.told_trouble = {}
        self.steady = Steady()

    def settings(self, params, secret=()):
        """Declare and read every setting. A secret one is taken off the
        node again once it is read: anyone on the robot's network can ask a
        node for its parameters."""
        out = {}
        for name, default in params:
            value = self.declare_parameter(name, default, ParameterDescriptor(
                dynamic_typing=True, read_only=name not in secret)).value
            if name in secret:
                self.undeclare_parameter(name)
            out[name] = as_kind(name, value, default)
        return out

    def trouble(self, e, doing):
        """Say what went wrong, once a minute for each thing that does."""
        key, t = (doing, what_failed(e)), time.monotonic()
        if t - self.told_trouble.get(key, -60.0) >= 60.0:
            self.told_trouble[key] = t
            self.get_logger().error("%s failed, and it carried on without it (%s)" % key)

    def _carry_on(self, fn):
        @functools.wraps(fn)
        def call(*args):
            try:
                return fn(*args)
            except ExternalShutdownException:
                raise
            except Exception as e:
                if not rclpy.ok():
                    raise   # the context closing under it at Ctrl-C
                self.trouble(e, getattr(fn, "__name__", "a callback").strip("_").replace("_", " "))
        return call

    def create_subscription(self, kind, topic, fn, qos, **more):
        return super().create_subscription(kind, topic, self._carry_on(fn), qos, **more)

    def create_timer(self, seconds, fn, **more):
        return super().create_timer(seconds, self._carry_on(fn), **more)
