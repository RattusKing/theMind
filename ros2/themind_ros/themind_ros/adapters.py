"""Moved to the library: `themind.robot.adapters` (v1.17), so robots without ROS
use the same code. Re-exported here so nothing that imports it from the ROS
package breaks."""
from themind.robot import adapters as _m

globals().update({k: v for k, v in vars(_m).items() if not k.startswith("__")})
