from __future__ import annotations
from typing import TYPE_CHECKING, Optional, Any

if TYPE_CHECKING:
    from ..state import LayoutState
    from ..view import View
    from ..layout import Layout

import logging
import time

from pywm import PyWMWidget, PyWMWidgetDownstreamState, PyWMOutput, DamageTracked

from ..animate import Animate, Animatable
from ..interpolation import WidgetDownstreamInterpolation
from ..config import configured_value
from ..util import get_border_color
from ..easing import ease_out

logger = logging.getLogger(__name__)

conf_view_corner_radius = configured_value('view.corner_radius', 12)
conf_focus_d = configured_value('focus.distance', 4)
conf_focus_w = configured_value('focus.width', 2)
conf_anim_time = configured_value('focus.anim_time', 0.3)
conf_animate_on_change = configured_value('focus.animate_on_change', False)
conf_enabled = configured_value('focus.enabled', True)
conf_color = configured_value('focus.color', '#19CEEB55')
conf_gradient_primary = configured_value('focus.gradient.primary', '')
conf_gradient_secondary = configured_value('focus.gradient.secondary', '')
conf_gradient_angle = configured_value('focus.gradient.angle', 0)
# The gradient turns by this angle whenever another window is focused, and comes to rest again after turn_time seconds
conf_gradient_turn = configured_value('focus.gradient.turn', 180)
conf_gradient_turn_time = configured_value('focus.gradient.turn_time', .8)

class FocusBorder(Animate[PyWMWidgetDownstreamState], PyWMWidget):
    def __init__(self, wm: Layout, output: PyWMOutput, parent: FocusBorders, *args: Any, **kwargs: Any):
        self._output = output
        self._parent = parent
        PyWMWidget.__init__(self, wm, output, *args, **kwargs)
        Animate.__init__(self)

        self._corner_radius = -1.
        self._angle: float = 0.
        self.set_corner_radius(conf_view_corner_radius() + conf_focus_d())

    def set_corner_radius(self, radius: float) -> None:
        angle = self._parent.get_angle()
        if abs(radius - self._corner_radius) < 0.01 and angle == self._angle:
            return
        self._corner_radius = radius
        self._angle = angle
        self.set_primitive("rounded_corners_border", [], [
            # Color
            *get_border_color(conf_color(), (conf_gradient_primary(), conf_gradient_secondary(), self._angle if self._parent.has_gradient() else 0)),
            # Corner radius
            self._corner_radius * self._output.scale,
            # Width
            conf_focus_w() * self._output.scale])

    def reducer(self, box: tuple[float, float, float, float, float, Optional[tuple[float, float, float, float]]], opacity: float) -> PyWMWidgetDownstreamState:
        intersects = True
        if (ws := box[5]) is not None:
            o_box = (self._output.pos[0], self._output.pos[1], self._output.width, self._output.height)
            if o_box[0] + o_box[2] <= ws[0]:
                intersects = False
            elif o_box[1] + o_box[3] <= ws[1]:
                intersects = False
            elif ws[0] + ws[2] <= o_box[0]:
                intersects = False
            elif ws[1] + ws[3] <= o_box[1]:
                intersects = False

        if box[2] == 0 or box[3] == 0 or not intersects:
            return PyWMWidgetDownstreamState(0, (self._output.pos[0] - conf_focus_d() - self._corner_radius,
                                                 self._output.pos[1] - conf_focus_d() - self._corner_radius,
                                                 self._output.width + 2*conf_focus_d() + 2*self._corner_radius,
                                                 self._output.height + 2*conf_focus_d() + 2*self._corner_radius), lock_enabled=False, opacity=opacity)
        else:
            return PyWMWidgetDownstreamState(box[0], (box[1] - conf_focus_d(), box[2] - conf_focus_d(), box[3] + 2*conf_focus_d(), box[4] + 2*conf_focus_d()), lock_enabled=False, opacity=opacity)

    def animate(self, old_box: tuple[float, float, float, float, float, Optional[tuple[float, float, float, float]]], old_opacity: float, new_box: tuple[float, float, float, float, float, Optional[tuple[float, float, float, float]]], new_opacity: float, dt: float) -> None:
        cur = self.reducer(old_box, old_opacity)
        nxt = self.reducer(new_box, new_opacity)

        view = self._parent.current_view
        tiled = view is not None and view.is_tiled(self.wm.state)
        d = float(conf_focus_d())
        self._animate(WidgetDownstreamInterpolation(self.wm, self, cur, nxt, margins=(d, d, d, d) if tiled else None), dt)

    def process(self) -> PyWMWidgetDownstreamState:
        if self._parent.is_turning():
            self.set_corner_radius(self._corner_radius)
            self.damage(False)
        return self._process(self.reducer(self._parent.current_box, 1.))

    def _anim_damage(self) -> None:
        self.damage(False)

class FocusBorders(Animatable, DamageTracked):
    def __init__(self, wm: Layout):
        DamageTracked.__init__(self, wm)
        self.wm = wm
        self.borders: list[FocusBorder] = []

        self._skip_next_animate: bool = False

        # See conf_gradient_turn
        self._turned: float = 0.
        self._turn_started: Optional[float] = None

        self.current_view: Optional[View] = None
        self.current_box: tuple[float, float, float, float, float, Optional[tuple[float, float, float, float]]] = -999, 0, 0, 0, 0, None

    @staticmethod
    def has_gradient() -> bool:
        return conf_gradient_primary() != '' or conf_gradient_secondary() != ''

    def is_turning(self) -> bool:
        if self._turn_started is None:
            return False
        if time.time() - self._turn_started > conf_gradient_turn_time() + .1:
            # The last frame is at the final angle
            self._turned = (self._turned + conf_gradient_turn()) % 360.
            self._turn_started = None
        return self._turn_started is not None

    def get_angle(self) -> float:
        angle = float(conf_gradient_angle()) + self._turned
        if self._turn_started is not None:
            angle += conf_gradient_turn() * ease_out(min(1., max(0., (time.time() - self._turn_started) / conf_gradient_turn_time())))
        return angle

    def update(self) -> None:
        for b in self.borders:
            b.destroy()
        if conf_enabled():
            self.borders = [self.wm.create_widget(FocusBorder, o, self) for o in self.wm.layout]

    def _set_box_and_radius(self, layout_state: Optional[LayoutState]=None) -> None:
        if layout_state is None:
            layout_state = self.wm.state

        if self.current_view is not None and self.current_view.up_state is not None:
            view_down_state = self.current_view.reducer(self.current_view.up_state, layout_state)
            self.current_box = view_down_state.z_index - 0.01, *view_down_state.logical_box, view_down_state.workspace
            if view_down_state.is_fullscreen:
                self.current_box = -999, 0, 0, 0, 0, None
            for b in self.borders:
                b.set_corner_radius(view_down_state.corner_radius + conf_focus_d())
        else:
            self.current_box = -999, 0, 0, 0, 0, None
            for b in self.borders:
                b.set_corner_radius(conf_view_corner_radius() + conf_focus_d())

    def update_focus(self, view: View, present_states: Optional[tuple[Optional[LayoutState], Optional[LayoutState]]]=None) -> None:
        if id(view) == id(self.current_view):
            return

        if self.has_gradient() and conf_gradient_turn() != 0 and conf_gradient_turn_time() > 0:
            self._turned = self.get_angle() - conf_gradient_angle()
            self._turn_started = time.time()

        animate = conf_animate_on_change()
        if present_states is not None:
            self._skip_next_animate = True
            animate = True

        old_box = self.current_box
        self.current_view = view
        self._set_box_and_radius(layout_state=present_states[1] if present_states is not None else None)
        new_box = self.current_box

        if animate:
            for b in self.borders:
                b.animate(old_box, 1., new_box, 1., conf_anim_time())
        else:
            self.damage()

    def unfocus(self) -> None:
        self._skip_next_animate = True
        old_box = self.current_box
        self.current_view = None
        self._set_box_and_radius()
        new_box = self.current_box

        for b in self.borders:
            b.animate(old_box, 1., new_box, 1., conf_anim_time())

    def animate(self, old_state: LayoutState, new_state: LayoutState, dt: float) -> None:
        if self._skip_next_animate:
            self._skip_next_animate = False
            return

        if self.current_view is not None and self.current_view.up_state is not None:
            view_old_down_state = self.current_view.reducer(self.current_view.up_state, old_state)
            view_new_down_state = self.current_view.reducer(self.current_view.up_state, new_state)

            old_opacity = old_state.background_opacity
            new_opacity = new_state.background_opacity

            old_box = view_old_down_state.z_index - 0.01, *view_old_down_state.logical_box, view_old_down_state.workspace
            new_box = view_new_down_state.z_index - 0.01, *view_new_down_state.logical_box, view_new_down_state.workspace

            if view_old_down_state.is_fullscreen:
                old_box = -999, 0, 0, 0, 0, None
            if view_new_down_state.is_fullscreen:
                new_box = -999, 0, 0, 0, 0, None

            self.current_box = new_box
            for b in self.borders:
                b.animate(old_box, old_opacity, new_box, new_opacity, dt)

    def flush_animation(self) -> None:
        for b in self.borders:
            b.flush_animation()

    def damage(self, propagate: bool=False) -> None:
        self._set_box_and_radius()

        for b in self.borders:
            b.damage()
