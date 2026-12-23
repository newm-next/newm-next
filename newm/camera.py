"""
Moving to a place further away on the wall: The camera pulls back, flies over what is in between, and dives in again
"""
from __future__ import annotations
from typing import Optional, TYPE_CHECKING

import math

from .config import configured_value

if TYPE_CHECKING:
    from .state import LayoutState
    from .workspace import Workspace

conf_enabled = configured_value('camera.enabled', True)
# How far to pull back
conf_strength = configured_value('camera.strength', .35)
# Things are at least this large compared to their usual size
conf_min_scale = configured_value('camera.min_scale', .45)
# How much longer it takes, for each additional screen on the way
conf_slowdown = configured_value('camera.slowdown', .25)


class CameraMove:
    def __init__(self, workspace: Workspace, distance: float) -> None:
        """
        distance: In screens, more than one
        """
        self._area = workspace.pos_x, workspace.pos_y, workspace.width, workspace.height
        self._center = workspace.pos_x + workspace.width / 2., workspace.pos_y + workspace.height / 2.
        self._min_scale = max(conf_min_scale(), 1. / (1. + conf_strength() * (distance - 1.)))
        self.duration_factor = 1. + conf_slowdown() * math.log2(distance) * 2.

    def concerns(self, x: float, y: float) -> bool:
        return self._area[0] <= x < self._area[0] + self._area[2] and self._area[1] <= y < self._area[1] + self._area[3]

    @staticmethod
    def ease(x: float) -> float:
        # Unhurried at both ends, there has to be time to pull back
        return x**3 * (x * (6. * x - 15.) + 10.)

    def scale_at(self, at: float) -> float:
        at = min(1., max(0., at))
        return 1. - (1. - self._min_scale) * math.sin(math.pi * at)

    def apply(self, box: tuple[float, float, float, float], scale: float) -> tuple[float, float, float, float]:
        return (self._center[0] + (box[0] - self._center[0]) * scale, self._center[1] + (box[1] - self._center[1]) * scale,
                box[2] * scale, box[3] * scale)


def get_camera_moves(workspaces: list[Workspace], old_state: LayoutState, new_state: LayoutState) -> list[CameraMove]:
    result = []
    if not conf_enabled():
        return result

    for ws in workspaces:
        try:
            old, new = old_state.get_workspace_state(ws), new_state.get_workspace_state(ws)
        except Exception:
            continue
        if ws.prevent_anim or old.is_in_overview() or new.is_in_overview():
            continue

        # Distance of the centers, in screens - zooming in or out at the same time is a movement of its own
        size = max(old.size, new.size)
        distance = math.hypot(new.i + new.size / 2. - old.i - old.size / 2., new.j + new.size / 2. - old.j - old.size / 2.) / size
        if distance > 1.01:
            result += [CameraMove(ws, distance)]
    return result


def find_camera_move(moves: list[CameraMove], x: float, y: float) -> Optional[CameraMove]:
    return next((m for m in moves if m.concerns(x, y)), None)
