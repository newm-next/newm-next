from __future__ import annotations
from typing import TYPE_CHECKING, Optional, Any

if TYPE_CHECKING:
    from ..state import LayoutState
    from ..view import View, CustomDownstreamState
    from ..layout import Layout

from pywm import PyWMWidget, PyWMWidgetDownstreamState, PyWMOutput

from ..animate import Animate, Animatable
from ..config import configured_value
from ..interpolation import WidgetDownstreamInterpolation
from ..util import get_color

conf_size = configured_value('view.shadow.size', 14)
conf_offset = configured_value('view.shadow.offset', (0, 4))
conf_color = configured_value('view.shadow.color', '#00000090')


class Shadow(PyWMWidget, Animate[PyWMWidgetDownstreamState], Animatable):
    def __init__(self, wm: Layout, output: Optional[PyWMOutput], view: View, *args: Any, **kwargs: Any):
        PyWMWidget.__init__(self, wm, output, *args, **kwargs)
        Animate.__init__(self)

        self._size = float(conf_size())
        self._offset = conf_offset()
        self._margins = (self._size - self._offset[0], self._size - self._offset[1], self._size + self._offset[0], self._size + self._offset[1])
        self.set_primitive("shadow", [], [*get_color(conf_color()), self._size, *self._offset])

        self.view = view
        self.view_state: Optional[CustomDownstreamState] = None

    def reducer(self, state: CustomDownstreamState) -> PyWMWidgetDownstreamState:
        x, y, w, h = state.logical_box
        visible = w > 0 and h > 0 and not state.is_fullscreen
        return PyWMWidgetDownstreamState(
            # Below the focus border
            state.z_index - 0.02,
            (x + self._offset[0] - self._size, y + self._offset[1] - self._size, w + 2*self._size, h + 2*self._size),
            lock_enabled=False, opacity=state.opacity if visible else 0., corner_radius=state.corner_radius, workspace=state.workspace)

    def animate(self, old_state: LayoutState, new_state: LayoutState, dt: float) -> None:
        if self.view.up_state is not None:
            view_old_down_state = self.view.reducer(self.view.up_state, old_state)
            view_new_down_state = self.view.reducer(self.view.up_state, new_state)

            self.view_state = view_new_down_state

            cur = self.reducer(view_old_down_state)
            nxt = self.reducer(view_new_down_state)

            self._animate(WidgetDownstreamInterpolation(self.wm, self, cur, nxt, margins=self._margins if not view_new_down_state.floating else None), dt)

    def process(self) -> PyWMWidgetDownstreamState:
        if self.view_state is None:
            return PyWMWidgetDownstreamState()
        else:
            return self._process(self.reducer(self.view_state))

    def damage(self, propagate: bool=True) -> None:
        if self.view.up_state is not None:
            self.view_state = self.view.reducer(self.view.up_state, self.wm.state)
        super().damage(False)

    def _anim_damage(self) -> None:
        self.damage(False)
