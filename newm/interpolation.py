from __future__ import annotations
from typing import Optional, TypeVar, Generic, TYPE_CHECKING
import logging
import math

from pywm import PyWMViewDownstreamState, PyWMWidgetDownstreamState, PyWMDownstreamState, PyWMWidget

from .config import configured_value
from .camera import CameraMove, find_camera_move

if TYPE_CHECKING:
    from .layout import Layout

logger = logging.getLogger(__name__)

conf_size_adjustment = configured_value("interpolation.size_adjustment", .5)

"""
Windows are squashed in the direction they move to and relax again, by at most this part of their size
"""
conf_squash = configured_value("anim_squash", 0.)

def _squash(start: tuple[float, float], end: tuple[float, float], at: float, front_at: float, limit: float) -> tuple[float, float]:
    """
    One dimension, start and end being position and extent: The edge in front follows a bit later than the one in the back.
    That way round windows never get into the way of their neighbours

    Returns position and extent
    """
    low = start[0] + (end[0] - start[0]) * at
    high = low + start[1] + (end[1] - start[1]) * at

    d_low = end[0] - start[0]
    d_high = d_low + end[1] - start[1]

    max_squash = limit * (high - low)
    if max_squash < .5 or d_low * d_high <= 0.:
        return low, high - low

    if d_high > 0.:
        high += max_squash * math.tanh(d_high * (front_at - at) / max_squash)
    else:
        low += max_squash * math.tanh(d_low * (front_at - at) / max_squash)
    return low, high - low

StateT = TypeVar('StateT')
class Interpolation(Generic[StateT]):
    camera: Optional[CameraMove] = None

    def get(self, at: float, front_at: float) -> StateT:
        """
        at is the progress, front_at the one of whatever is in front in the direction of the movement
        """
        pass

    def start_from(self, state: StateT) -> None:
        """
        Replace the initial state by what is displayed when a previous animation is interrupted
        """
        pass

    def keep_start(self, previous: Interpolation[StateT]) -> None:
        """
        This one replaces previous, which possibly did not start from the initial state
        """
        pass

def _replace(box: tuple[float, float, float, float], dimension: int, position: float, extent: float) -> tuple[float, float, float, float]:
    if dimension == 0:
        return position, box[1], extent, box[3]
    return box[0], position, box[2], extent

class LayoutDownstreamInterpolation(Interpolation[PyWMDownstreamState]):
    def __init__(self, layout: Layout, state0: PyWMDownstreamState, state1: PyWMDownstreamState) -> None:
        self.lock_perc = (state0.lock_perc, state1.lock_perc)

    def start_from(self, state: PyWMDownstreamState) -> None:
        self.lock_perc = (state.lock_perc, self.lock_perc[1])

    def get(self, at: float, front_at: float) -> PyWMDownstreamState:
        at = min(1, max(0, at))
        lock_perc=self.lock_perc[0] + at * (self.lock_perc[1] - self.lock_perc[0])
        if lock_perc < 0.0001:
            lock_perc = 0.0
        return PyWMDownstreamState(lock_perc)

class ViewDownstreamInterpolation(Interpolation[PyWMViewDownstreamState]):
    def __init__(self, layout: Layout, state0: PyWMViewDownstreamState, state1: PyWMViewDownstreamState) -> None:
        self.z_index = (state0.z_index, state1.z_index)
        self.box = (state0.box, state1.box)
        self.mask = (state0.mask, state1.mask)
        self.corner_radius = (state0.corner_radius, state1.corner_radius)
        self.accepts_input = state1.accepts_input
        self.size = (state0.size, state1.size)
        self.opacity = (state0.opacity, state1.opacity)
        self.lock_enabled = state0.lock_enabled
        self._interrupted = False
        if state1.workspace is not None and not state1.floating:
            self.camera = find_camera_move(layout.camera_moves, state1.workspace[0], state1.workspace[1])
        self.workspace = None
        if state0.workspace is not None and state1.workspace is not None:
            x, y, w, h = state0.workspace
            if state1.workspace[0] < x:
                w += (x - state1.workspace[0])
                x = state1.workspace[0]
            if state1.workspace[1] < y:
                h += (y - state1.workspace[1])
                y = state1.workspace[1]
            if state1.workspace[0] + state1.workspace[2] > x + w:
                w = state1.workspace[0] + state1.workspace[2] - x
            if state1.workspace[1] + state1.workspace[3] > y + h:
                h = state1.workspace[1] + state1.workspace[3] - y
            self.workspace = x, y, w, h

        self.floating = (state0.floating, state1.floating)
        self._limit = conf_squash() if not state0.floating and not state1.floating else 0.
        self.fixed_output = (state0.fixed_output, state1.fixed_output)

        self.anim = True
        if self.workspace is not None:
            for ws in layout.workspaces:
                if not ws.prevent_anim:
                    continue
                if ws.pos_x <= self.workspace[0] <= self.workspace[0] + self.workspace[2] <= ws.pos_x + ws.width and \
                   ws.pos_y <= self.workspace[1] <= self.workspace[1] + self.workspace[3] <= ws.pos_y + ws.height:
                    self.anim = False
                    break

        # If the initial window is not visible - trigger (computationally intensive) size change immediately
        # If the final window is not visible - trigger (computationally intensive) size change only afterwards
        self._size_adjustment = conf_size_adjustment()
        if state0.workspace is not None:
            x, y, w, h = state0.box
            ws_x, ws_y, ws_w, ws_h = state0.workspace
            if (x+w - 1. < ws_x) or \
               (y+h - 1. < ws_y) or \
               (ws_x+ws_w - 1. < x) or \
               (ws_y+ws_h - 1. < y):
                self._size_adjustment = 0.
        if state1.workspace is not None:
            x, y, w, h = state1.box
            ws_x, ws_y, ws_w, ws_h = state1.workspace
            if (x+w - 1. < ws_x) or \
               (y+h - 1. < ws_y) or \
               (ws_x+ws_w - 1. < x) or \
               (ws_y+ws_h - 1. < y):
                self._size_adjustment = 0.99

    def start_from(self, state: PyWMViewDownstreamState) -> None:
        self.box = (state.box, self.box[1])
        self.mask = (state.mask, self.mask[1])
        self.corner_radius = (state.corner_radius, self.corner_radius[1])
        self.opacity = (state.opacity, self.opacity[1])
        self._interrupted = True

    def keep_start(self, previous: Interpolation[PyWMViewDownstreamState]) -> None:
        self.camera = previous.camera
        if not isinstance(previous, ViewDownstreamInterpolation) or not previous._interrupted:
            return
        self._interrupted = True
        self.corner_radius = (previous.corner_radius[0], self.corner_radius[1])
        self.opacity = (previous.opacity[0], self.opacity[1])

        # The actual window stays where it was, but its place within the surface is a different one now
        box, mask = previous.box[0], previous.mask[0]
        new_box, new_mask = self.box[0], self.mask[0]
        if min(mask[2], mask[3], new_mask[2], new_mask[3]) <= 0.:
            return
        x_scale, y_scale = mask[2] / new_mask[2], mask[3] / new_mask[3]
        self.mask = ((new_mask[0] * x_scale, new_mask[1] * y_scale, mask[2], mask[3]), self.mask[1])
        self.box = ((box[0] + mask[0] - self.mask[0][0], box[1] + mask[1] - self.mask[0][1], new_box[2] * x_scale, new_box[3] * y_scale), self.box[1])

    def get(self, at: float, front_at: float) -> PyWMViewDownstreamState:
        if not self.anim:
            at = front_at = 1.

        # Curves might overshoot, this only makes sense for the position
        pos = at
        at = min(1, max(0, at))
        box=(
            self.box[0][0] + (self.box[1][0] - self.box[0][0]) * pos,
            self.box[0][1] + (self.box[1][1] - self.box[0][1]) * pos,
            self.box[0][2] + (self.box[1][2] - self.box[0][2]) * pos,
            self.box[0][3] + (self.box[1][3] - self.box[0][3]) * pos,
        )
        mask=(
            self.mask[0][0] + (self.mask[1][0] - self.mask[0][0]) * pos,
            self.mask[0][1] + (self.mask[1][1] - self.mask[0][1]) * pos,
            self.mask[0][2] + (self.mask[1][2] - self.mask[0][2]) * pos,
            self.mask[0][3] + (self.mask[1][3] - self.mask[0][3]) * pos,
        )
        if self._limit > 0.:
            for d in (0, 1):
                # What is visible of the surface is the actual window, everything else has to follow
                before = box[d] + mask[d], mask[d + 2]
                after = _squash((self.box[0][d] + self.mask[0][d], self.mask[0][d + 2]),
                                (self.box[1][d] + self.mask[1][d], self.mask[1][d + 2]), pos, front_at, self._limit)
                if before[1] > 0.:
                    scale = after[1] / before[1]
                    box = _replace(box, d, after[0] - mask[d] * scale, box[d + 2] * scale)
                    mask = _replace(mask, d, mask[d] * scale, mask[d + 2] * scale)

        scale = 1.
        if self.camera is not None:
            scale = self.camera.scale_at(at)
            box = self.camera.apply(box, scale)
            mask = mask[0] * scale, mask[1] * scale, mask[2] * scale, mask[3] * scale

        res = PyWMViewDownstreamState(
            z_index=self.z_index[1] if at > 0.5 else self.z_index[0],
            box=box,
            mask=mask,
            corner_radius=(self.corner_radius[0] + at * (self.corner_radius[1] - self.corner_radius[0])) * scale,
            accepts_input=self.accepts_input
        )

        res.opacity = self.opacity[0] + at * (self.opacity[1] - self.opacity[0])
        res.size=self.size[1] if at > self._size_adjustment else self.size[0]
        res.floating=self.floating[1] if at > self._size_adjustment else self.floating[0]
        res.lock_enabled=self.lock_enabled
        res.workspace=self.workspace
        res.fixed_output=self.fixed_output[1] if at > self._size_adjustment else self.fixed_output[0]
        return res

class WidgetDownstreamInterpolation(Interpolation[PyWMWidgetDownstreamState]):
    def __init__(self, layout: Layout, widget: PyWMWidget, state0: PyWMWidgetDownstreamState, state1: PyWMWidgetDownstreamState, margins: Optional[tuple[float, float, float, float]]=None, squash: bool=True) -> None:
        """
        margins (left, top, right, bottom): Set for whatever follows a tiled window, how much larger than it this is
        """
        self._margins = margins
        self._limit = conf_squash() if margins is not None and squash else 0.
        self.z_index = (state0.z_index, state1.z_index)
        self.box = (state0.box, state1.box)
        self.workspace = (state0.workspace, state1.workspace)
        self.opacity = (state0.opacity, state1.opacity)
        self.lock_enabled = state0.lock_enabled
        self.corner_radius = (state0.corner_radius, state1.corner_radius)

        # Opacity at the furthest point of a camera movement
        self.show_in_camera: float = 0.

        if margins is not None:
            if state1.workspace is not None:
                self.camera = find_camera_move(layout.camera_moves, state1.workspace[0], state1.workspace[1])
            elif widget.output is not None:
                self.camera = find_camera_move(layout.camera_moves, widget.output.pos[0], widget.output.pos[1])

        self.anim = True
        if widget.output is not None:
            for ws in layout.workspaces:
                if ws.pos_x <= widget.output.pos[0] <= widget.output.pos[0] + widget.output.width <= ws.pos_x + ws.width and \
                    ws.pos_y <= widget.output.pos[1] <= widget.output.pos[1] + widget.output.height <= ws.pos_y + ws.height:
                    if ws.prevent_anim:
                        self.anim = False
                        break

    def start_from(self, state: PyWMWidgetDownstreamState) -> None:
        self.box = (state.box, self.box[1])
        self.opacity = (state.opacity, self.opacity[1])
        self.corner_radius = (state.corner_radius, self.corner_radius[1])

    def get(self, at: float, front_at: float) -> PyWMWidgetDownstreamState:
        if not self.anim:
            at = front_at = 1.

        # Curves might overshoot, this only makes sense for the position
        pos = at
        at = min(1, max(0, at))
        box=(
            self.box[0][0] + (self.box[1][0] - self.box[0][0]) * pos,
            self.box[0][1] + (self.box[1][1] - self.box[0][1]) * pos,
            self.box[0][2] + (self.box[1][2] - self.box[0][2]) * pos,
            self.box[0][3] + (self.box[1][3] - self.box[0][3]) * pos,
        )
        workspace=(
            self.workspace[0][0] + (self.workspace[1][0] - self.workspace[0][0]) * at,
            self.workspace[0][1] + (self.workspace[1][1] - self.workspace[0][1]) * at,
            self.workspace[0][2] + (self.workspace[1][2] - self.workspace[0][2]) * at,
            self.workspace[0][3] + (self.workspace[1][3] - self.workspace[0][3]) * at,
        ) if self.workspace[0] is not None and self.workspace[1] is not None else None
        if self._limit > 0.:
            for d in (0, 1):
                box = _replace(box, d, *_squash((self.box[0][d], self.box[0][d + 2]), (self.box[1][d], self.box[1][d + 2]), pos, front_at, self._limit))

        scale = 1.
        if self.camera is not None and self._margins is not None:
            scale = self.camera.scale_at(at)
            l, t, r, b = self._margins
            x, y, w, h = self.camera.apply((box[0] + l, box[1] + t, box[2] - l - r, box[3] - t - b), scale)
            box = x - l, y - t, w + l + r, h + t + b

        res = PyWMWidgetDownstreamState(
            z_index=self.z_index[1] if at > 0.5 else self.z_index[0],
            box=box,
        )
        res.workspace = workspace
        res.opacity = self.opacity[0] + at * (self.opacity[1] - self.opacity[0])
        if self.camera is not None:
            res.opacity = max(res.opacity, self.show_in_camera * min(1., 4. * (1. - scale)))
        res.lock_enabled = self.lock_enabled
        res.corner_radius = (self.corner_radius[0] + at * (self.corner_radius[1] - self.corner_radius[0])) * scale
        return res
