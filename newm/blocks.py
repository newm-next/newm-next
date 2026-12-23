"""
Blocks: Parts of the wall made of several windows, which are moved as a whole.

They are solid, that is no other window ever gets in between, and the others make room for them. What is moved and focused depends on
the point of view: From nearby it is windows, from further away blocks.
"""
from __future__ import annotations
from typing import Any, Callable, Optional, TYPE_CHECKING

import logging
import math

import cairo
from pywm import PyWMCairoWidget, PyWMWidget, PyWMWidgetDownstreamState, PyWMOutput, DamageTracked

from .animate import Animate, Animatable
from .config import configured_value
from .interpolation import WidgetDownstreamInterpolation
from .util import get_color, get_border_color

if TYPE_CHECKING:
    from .layout import Layout
    from .state import LayoutState, ViewState, WorkspaceState
    from .view import View
    from .workspace import Workspace

logger = logging.getLogger(__name__)

# Zoomed out this far (or in the overview), it is blocks which are focused and moved instead of windows
conf_far = configured_value('blocks.far', 3)
# Of new blocks, one after the other
conf_colors = configured_value('blocks.colors', ['#5cc8c0ff', '#ffb454ff', '#e8a0ffff', '#8fd16aff', '#f0716aff', '#7aa8ffff'])
# From further away, windows are this much of their usual size - leaves some space to see the block they are in
conf_window_scale = configured_value('blocks.window_scale', .82)
# Between blocks, pixels
conf_gap = configured_value('blocks.gap', 8)
conf_width = configured_value('blocks.width', 3)
conf_radius = configured_value('blocks.radius', 16)
# Opacity of the area behind the windows in the overview, 0 for none
conf_fill = configured_value('blocks.fill', .75)
# How much of its color this area gets, 0 is black
conf_tint = configured_value('blocks.tint', .45)
# Opacity of the blocks which are not focused
conf_inactive = configured_value('blocks.inactive', .7)
# .. and of all of them when nearby, that is while moving windows. Hidden by default, .6 is a decent hint
conf_nearby = configured_value('blocks.nearby', 0.)
# 'left', 'center' or 'right'
conf_label = configured_value('blocks.label', 'center')
conf_font = configured_value('blocks.font', 'Inter')
conf_font_size = configured_value('blocks.font_size', 17)

TRect = tuple[int, int, int, int]  # x0, y0, x1, y1


class Block:
    def __init__(self, color: str, name: Optional[str] = None) -> None:
        self.color = color
        self.name = name

    def __str__(self) -> str:
        return "<Block %s>" % (self.name if self.name is not None else self.color)


def get_far(ws_state: WorkspaceState) -> float:
    """
    From 0 (nearby, it is about windows) to 1 (it is about blocks)

    Only what is visible counts: It is possible to zoom in from the overview, which looks like any other place but is still called overview
    (which shows at least three tiles per row to begin with)
    """
    return min(1., max(0., ws_state.size - 2.))


class Unit:
    """
    What is moved as a whole: Either a block, or windows not belonging to any (several if they are stacked)
    """
    def __init__(self, block: Any, states: list[ViewState], handles: list[int]) -> None:
        self.block = block
        self.states = states
        self.handles = handles

    @property
    def rect(self) -> TRect:
        return (min(round(s.i) for s in self.states), min(round(s.j) for s in self.states),
                max(round(s.i + s.w) for s in self.states), max(round(s.j + s.h) for s in self.states))

    def shift(self, di: int, dj: int) -> None:
        for s in self.states:
            s.i += di
            s.j += dj


def overlap(a: TRect, b: TRect) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def get_units(ws_state: WorkspaceState, block_of: Callable[[int], Any]) -> list[Unit]:
    units: list[Unit] = []
    for handle, s in ws_state._view_states.items():
        if not s.is_tiled or s.swallowed is not None:
            continue
        block = block_of(handle)
        this = Unit(block, [s], [handle])
        # Getting larger, it possibly overlaps even more
        while len(same := [u for u in units if (u.block is block if block is not None else u.block is None and overlap(u.rect, this.rect))]) > 0:
            for u in same:
                this.states += u.states
                this.handles += u.handles
            units = [u for u in units if u not in same]
        units += [this]
    return units


def separate(units: list[Unit], first: Unit) -> None:
    """
    Moves units out of each others way, first stays where it is. Only ever pushes to the right or down, hence this comes to an end
    """
    placed = [first]
    for u in sorted([u for u in units if u is not first], key=lambda u: (u.rect[0], u.rect[1])):
        while (obstacle := next((p for p in placed if overlap(p.rect, u.rect)), None)) is not None:
            di, dj = obstacle.rect[2] - u.rect[0], obstacle.rect[3] - u.rect[1]
            # The wall rather gets wider than higher
            if di <= dj + 1:
                u.shift(di, 0)
            else:
                u.shift(0, dj)
        placed += [u]


def move_unit(units: list[Unit], unit: Unit, di: int, dj: int) -> None:
    """
    Changes places with the next one in this direction, or moves on by one tile if there is none
    """
    def ahead(u: Unit) -> Optional[int]:
        a, b = unit.rect, u.rect
        if di != 0 and a[1] < b[3] and b[1] < a[3]:
            d = b[0] - a[2] if di > 0 else a[0] - b[2]
        elif dj != 0 and a[0] < b[2] and b[0] < a[2]:
            d = b[1] - a[3] if dj > 0 else a[1] - b[3]
        else:
            return None
        return d if d >= 0 else None

    others = [(d, u) for u in units if u is not unit and (d := ahead(u)) is not None]
    if len(others) == 0:
        unit.shift(di, dj)
    else:
        other = min(others, key=lambda o: o[0])[1]
        a, b = unit.rect, other.rect
        if di > 0:
            unit.shift(b[2] - (a[2] - a[0]) - a[0], 0)
            other.shift(a[0] - b[0], 0)
        elif di < 0:
            unit.shift(b[0] - a[0], 0)
            other.shift(a[2] - (b[2] - b[0]) - b[0], 0)
        elif dj > 0:
            unit.shift(0, b[3] - (a[3] - a[1]) - a[1])
            other.shift(0, a[1] - b[1])
        else:
            unit.shift(0, b[1] - a[1])
            other.shift(0, a[3] - (b[3] - b[1]) - b[1])
    separate(units, unit)


def find_place(unit: Unit, w: int, h: int) -> tuple[int, int]:
    """
    For another window in a block: A gap if there is one, otherwise the block grows and stays about as wide as high
    """
    x0, y0, x1, y1 = unit.rect
    taken = [(round(s.i), round(s.j), round(s.i + s.w), round(s.j + s.h)) for s in unit.states]
    best: Optional[tuple[float, int, int]] = None
    for i in range(x0, x1 + 1):
        for j in range(y0, y1 + 1):
            new = (i, j, i + w, j + h)
            if any(overlap(new, t) for t in taken) or (i >= x1 and j >= y1):
                continue
            nw, nh = max(x1, i + w) - x0, max(y1, j + h) - y0
            score = max(nw, nh) + .1 * nw * nh + .001 * (j - y0) + .0001 * (i - x0)
            if best is None or score < best[0]:
                best = score, i, j
    assert best is not None
    return best[1], best[2]


class _BlockWidget(Animate[PyWMWidgetDownstreamState], Animatable):
    """
    Mixin for frame and label, to be used with a PyWMWidget
    """
    wm: Layout

    def _init_block(self, workspace: Workspace, block: Block) -> None:
        Animate.__init__(self)
        self._workspace = workspace
        self._block = block

    def _to_box(self, x0: float, y0: float, x1: float, y1: float) -> tuple[float, float, float, float]:
        raise NotImplementedError

    def _get_margins(self) -> tuple[float, float, float, float]:
        return 0., 0., 0., 0.

    _z_index = 0.
    _dimmed = True
    _shown_nearby = True
    _only_in_overview = False

    def reducer(self, state: LayoutState) -> PyWMWidgetDownstreamState:
        ws = self._workspace
        try:
            ws_state = state.get_workspace_state(ws)
        except Exception:
            return PyWMWidgetDownstreamState(opacity=0.)
        extent = next((u.rect for u in self.wm.blocks.get_units(ws_state) if u.block is self._block), None)
        if extent is None:
            return PyWMWidgetDownstreamState(opacity=0.)

        fx = ws.width / ws_state.size
        fy = (ws.height - ws_state.top_excluded - ws_state.bottom_excluded) / ws_state.size
        gap = max(1., .5 * conf_gap() * get_far(ws_state))
        box = self._to_box(ws.pos_x + (extent[0] - ws_state.i) * fx + gap, ws.pos_y + ws_state.top_excluded + (extent[1] - ws_state.j) * fy + gap,
                           ws.pos_x + (extent[2] - ws_state.i) * fx - gap, ws.pos_y + ws_state.top_excluded + (extent[3] - ws_state.j) * fy - gap)

        far = get_far(ws_state)
        if ws_state.is_fullscreen() or (self._only_in_overview and not ws_state.is_in_overview()):
            opacity = 0.
        elif self._only_in_overview:
            opacity = far
        else:
            nearby = min(1., max(0., float(conf_nearby()))) if self._shown_nearby else 0.
            opacity = nearby + (1. - nearby) * far
        if self._dimmed and not self.wm.blocks.is_active(self._block):
            opacity *= min(1., max(0., float(conf_inactive())))
        return PyWMWidgetDownstreamState(self._z_index, box, lock_enabled=False, opacity=opacity * state.background_opacity,
                                         workspace=(ws.pos_x, ws.pos_y, ws.width, ws.height))

    def animate(self, old_state: LayoutState, new_state: LayoutState, dt: float) -> None:
        cur, nxt = self.reducer(old_state), self.reducer(new_state)
        if cur.box[2] == 0. or nxt.box[2] == 0.:
            # Fade in or out at the only place we know
            cur.box = nxt.box = nxt.box if cur.box[2] == 0. else cur.box
        if self._displayed is None:
            # Just created
            cur.opacity = 0.
        interpolation = WidgetDownstreamInterpolation(self.wm, self, cur, nxt, margins=self._get_margins())  # type: ignore
        interpolation.show_in_camera = new_state.background_opacity if nxt.box[2] > 0. and not self._only_in_overview else 0.
        self._animate(interpolation, dt)

    def process(self) -> PyWMWidgetDownstreamState:
        return self._process(self.reducer(self.wm.state))

    def _anim_damage(self) -> None:
        self.damage(False)  # type: ignore


class BlockFrame(_BlockWidget, PyWMWidget):
    _z_index = 400.

    def __init__(self, wm: Layout, output: Optional[PyWMOutput], workspace: Workspace, block: Block, *args: Any, **kwargs: Any):
        PyWMWidget.__init__(self, wm, output, *args, **kwargs)
        self._init_block(workspace, block)
        scale = workspace.outputs[0].scale
        self.set_primitive("rounded_corners_border", [], [
            *get_border_color(block.color, ('', '', 0)), conf_radius() * scale, conf_width() * scale])

    def _to_box(self, x0: float, y0: float, x1: float, y1: float) -> tuple[float, float, float, float]:
        return x0, y0, x1 - x0, y1 - y0


class BlockFill(_BlockWidget, PyWMWidget):
    # Behind the windows and their shadows
    _z_index = -500.
    _only_in_overview = True

    def __init__(self, wm: Layout, output: Optional[PyWMOutput], workspace: Workspace, block: Block, *args: Any, **kwargs: Any):
        PyWMWidget.__init__(self, wm, output, *args, **kwargs)
        self._init_block(workspace, block)
        scale = workspace.outputs[0].scale
        red, green, blue, _ = get_color(block.color)  # type: ignore
        tint = conf_tint()
        self.set_primitive("rounded_corners_rect", [], [red * tint, green * tint, blue * tint, conf_fill(), max(0., conf_radius() - 1.) * scale])

    def _to_box(self, x0: float, y0: float, x1: float, y1: float) -> tuple[float, float, float, float]:
        # Its edge is hidden by the frame
        return x0 + 1., y0 + 1., x1 - x0 - 2., y1 - y0 - 2.


class BlockLabel(_BlockWidget, PyWMCairoWidget):
    _z_index = 401.
    _dimmed = False
    # Would be on top of the windows
    _shown_nearby = False

    def __init__(self, wm: Layout, output: Optional[PyWMOutput], workspace: Workspace, block: Block, *args: Any, **kwargs: Any):
        self._scale = workspace.outputs[0].scale
        size = conf_font_size() * self._scale

        ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
        self._set_font(ctx, size)
        self._extents = ctx.text_extents(block.name or '')

        PyWMCairoWidget.__init__(self, wm, output, math.ceil(self._extents.x_advance + 1.8 * size), math.ceil(2. * size), *args, **kwargs)
        self._init_block(workspace, block)
        self._size = self.width / self._scale, self.height / self._scale
        self.render()

    @staticmethod
    def _set_font(ctx: Any, size: float) -> None:
        ctx.select_font_face(conf_font(), cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(size)

    def _render(self, surface: cairo.ImageSurface) -> None:
        size = conf_font_size() * self._scale
        ctx = cairo.Context(surface)
        r = self.height / 2.
        ctx.arc(r, r, r, .5 * math.pi, 1.5 * math.pi)
        ctx.arc(self.width - r, r, r, 1.5 * math.pi, .5 * math.pi)
        ctx.close_path()

        red, green, blue, _ = get_color(self._block.color)  # type: ignore
        ctx.set_source_rgb(red, green, blue)
        ctx.fill()

        dark = .3 * red + .6 * green + .1 * blue > .5
        ctx.set_source_rgb(*((.06, .08, .1) if dark else (1., 1., 1.)))
        self._set_font(ctx, size)
        ctx.move_to((self.width - self._extents.x_advance) / 2., self.height / 2. + .36 * size)
        ctx.show_text(self._block.name or '')
        surface.flush()

    def _get_margins(self) -> tuple[float, float, float, float]:
        # Does not get any smaller
        return self._size[0] / 2., self._size[1] / 2., self._size[0] / 2., self._size[1] / 2.

    def _to_box(self, x0: float, y0: float, x1: float, y1: float) -> tuple[float, float, float, float]:
        align = {'left': 0., 'right': 1.}.get(conf_label(), .5)
        inset = conf_radius()
        x = x0 + inset + (x1 - x0 - 2. * inset - self._size[0]) * align
        return x, y0 - self._size[1] / 2., self._size[0], self._size[1]


class Blocks(Animatable, DamageTracked):
    def __init__(self, wm: Layout) -> None:
        DamageTracked.__init__(self, wm)
        self.wm = wm
        self._widgets: dict[tuple[int, Block], list[Any]] = {}
        self._n_created = 0

    """
    Information
    """
    def _block_of(self, handle: int) -> Optional[Block]:
        view = self.wm._views.get(handle)
        return view.block if view is not None else None

    def get_units(self, ws_state: WorkspaceState) -> list[Unit]:
        return get_units(ws_state, self._block_of)

    def any(self) -> bool:
        return any(v.block is not None for v in list(self.wm._views.values()))

    def _get_current_view(self) -> Optional[View]:
        order = self.wm._focus_order
        return self.wm._views.get(order[-1]) if len(order) > 0 else None

    def is_active(self, block: Block) -> bool:
        view = self._get_current_view()
        return view is not None and view.block is block

    def is_far(self) -> bool:
        """
        Whether blocks instead of windows are to be focused and moved
        """
        if not self.any():
            return False
        ws_state = self.wm.state.get_workspace_state(self.wm.get_active_workspace())
        return (ws_state.is_in_overview() and get_far(ws_state) >= 1.) or (ws_state.size >= conf_far() and not ws_state.is_fullscreen())

    """
    Placement
    """
    def on_show(self, view: View) -> None:
        """
        New windows belong to the block they have been opened in
        """
        if view.block is None:
            previous = next((v for h in reversed(self.wm._focus_order) if (v := self.wm._views.get(h)) is not None and v is not view), None)
            if previous is not None and previous.is_tiled(self.wm.state):
                view.block = previous.block

    def place(self, view: View, ws_state: WorkspaceState, w: int, h: int) -> Optional[tuple[int, int]]:
        if view.block is None:
            return None
        unit = next((u for u in self.get_units(ws_state) if u.block is view.block and view._handle not in u.handles), None)
        return find_place(unit, w, h) if unit is not None else None

    def make_room(self, ws_state: WorkspaceState, view: View) -> None:
        """
        After view has been placed: Its block stays where it is, but no window without a block gets into one
        """
        units = self.get_units(ws_state)
        if not any(u.block is not None for u in units):
            return
        this = next((u for u in units if view._handle in u.handles), None)
        if this is None:
            return
        if this.block is not None:
            separate(units, this)
        else:
            blocks = [u for u in units if u.block is not None]
            separate(units, next((u for u in blocks if overlap(u.rect, this.rect)), this))

    def validate(self, state: LayoutState) -> None:
        """
        To be called with every new state, whatever might have led there
        """
        if not self.any():
            return
        current = self._get_current_view()
        for ws in self.wm.workspaces:
            ws_state = state.get_workspace_state(ws)
            if ws_state.is_fullscreen():
                continue

            units = self.get_units(ws_state)
            this = next((u for u in units if current is not None and current._handle in u.handles), None)
            if this is not None and this.block is None and current is not None:
                target = next((u for u in units if u.block is not None and overlap(u.rect, this.rect)), None)
                if target is not None:
                    # Dropped onto it, e.g. using the touchpad
                    current.block = target.block
                    units = self.get_units(ws_state)
                    this = next(u for u in units if current._handle in u.handles)
            if len(units) > 1:
                separate(units, this if this is not None else units[0])

    """
    Actions, called with a copy of the state
    """
    def move_window(self, ws_state: WorkspaceState, view: View, di: int, dj: int) -> None:
        units = self.get_units(ws_state)
        this = next(u for u in units if view._handle in u.handles)
        s = ws_state.get_view_state(view)
        target = round(s.i + di), round(s.j + dj), round(s.i + di + s.w), round(s.j + dj + s.h)

        other = next((u for u in units if u is not this and u.block is not None and overlap(u.rect, target)), None)
        if other is not None and not (this.block is not None and len(this.handles) == 1):
            # Enter the block next to us
            view.block = other.block
            s.i, s.j = find_place(other, round(s.w), round(s.h))
            # .. at the side we are coming from
            if di != 0:
                side = other.rect[0] - round(s.w) if di > 0 else other.rect[2]
                s.i, s.j = side, min(max(round(target[1]), other.rect[1]), other.rect[3] - 1)
            else:
                side = other.rect[1] - round(s.h) if dj > 0 else other.rect[3]
                s.i, s.j = min(max(round(target[0]), other.rect[0]), other.rect[2] - 1), side

        elif this.block is not None:
            if len(this.handles) == 1:
                move_unit(units, this, di, dj)
                return
            s.i, s.j = target[0], target[1]
            # Still next to one of the others, counting corners? Otherwise it has been taken out
            grown = target[0] - 1, target[1] - 1, target[2] + 1, target[3] + 1
            members = [Unit(None, [m], [h]) for m, h in zip(this.states, this.handles) if h != view._handle]
            if not any(overlap(grown, m.rect) for m in members):
                view.block = None
        else:
            s.i, s.j = target[0], target[1]

        units = self.get_units(ws_state)
        separate(units, next(u for u in units if view._handle in u.handles))

    def move_block(self, ws_state: WorkspaceState, view: View, di: int, dj: int) -> None:
        units = self.get_units(ws_state)
        move_unit(units, next(u for u in units if view._handle in u.handles), di, dj)

    def _create(self) -> Block:
        used = {v.block.color for v in list(self.wm._views.values()) if v.block is not None}
        colors = conf_colors()
        color = next((c for c in colors if c not in used), colors[self._n_created % len(colors)])
        self._n_created += 1
        return Block(color)

    def merge(self, ws_state: WorkspaceState, view: View, find: Callable[[list[Unit], Unit], Optional[Unit]]) -> None:
        """
        One block out of two units, the one of view and the one found next to it. Whatever is not in a block yet comes over to the other one
        """
        units = self.get_units(ws_state)
        this = next(u for u in units if view._handle in u.handles)
        other = find(units, this)
        if other is None or other is this:
            return

        stays, comes = (this, other) if other.block is None and this.block is not None else (other, this)
        block = stays.block if stays.block is not None else self._create()
        if comes.block is not None and block.name is None:
            block.name = comes.block.name

        # Right next to it, on the side where it has been
        a, b = stays.rect, comes.rect
        di = a[2] - b[0] if b[0] >= a[2] else a[0] - b[2] if b[2] <= a[0] else 0
        dj = a[3] - b[1] if b[1] >= a[3] else a[1] - b[3] if b[3] <= a[1] else 0
        if di != 0 or (dj == 0 and (b[0] >= a[2] or b[2] <= a[0])):
            # Side by side, on the same level
            if dj != 0 or b[1] >= a[3] or b[3] <= a[1]:
                dj = a[1] - b[1]
        comes.shift(di, dj)

        for handle in stays.handles + comes.handles:
            if (v := self.wm._views.get(handle)) is not None:
                v.block = block

        units = self.get_units(ws_state)
        separate(units, next(u for u in units if u.block is block))

    def group(self, ws_state: WorkspaceState, view: View) -> None:
        """
        A new block for this window, next to the one it has been in. Dissolves a block consisting of nothing else
        """
        units = self.get_units(ws_state)
        this = next(u for u in units if view._handle in u.handles)
        if this.block is not None and len(this.handles) == 1:
            view.block = None
            return

        s = ws_state.get_view_state(view)
        if this.block is not None or len(this.handles) > 1:
            s.i, s.j = this.rect[2], this.rect[1]
        view.block = self._create()
        units = self.get_units(ws_state)
        separate(units, next(u for u in units if view._handle in u.handles))

    def dissolve(self, view: View) -> None:
        block = view.block
        if block is not None:
            for v in list(self.wm._views.values()):
                if v.block is block:
                    v.block = None

    """
    Display
    """
    def _validate_widgets(self) -> None:
        needed = {}
        for ws in self.wm.workspaces:
            for u in self.get_units(self.wm.state.get_workspace_state(ws)):
                if u.block is not None:
                    needed[(ws._handle, u.block)] = ws

        for key in list(self._widgets.keys()):
            if key not in needed:
                for w in self._widgets.pop(key):
                    w.destroy()
        for key, ws in needed.items():
            if key not in self._widgets:
                classes: list[Any] = [BlockFrame] if conf_width() > 0 else []
                if conf_fill() > 0.:
                    classes += [BlockFill]
                if key[1].name:
                    classes += [BlockLabel]
                self._widgets[key] = [self.wm.create_widget(c, None, ws, key[1], override_parent=self) for c in classes]

    def update(self) -> None:
        """
        After outputs, the configuration, or a name have changed
        """
        for widgets in self._widgets.values():
            for w in widgets:
                w.destroy()
        self._widgets = {}
        self._validate_widgets()

    def animate(self, old_state: LayoutState, new_state: LayoutState, dt: float) -> None:
        self._validate_widgets()
        for widgets in self._widgets.values():
            for w in widgets:
                w.animate(old_state, new_state, dt)

    def flush_animation(self) -> None:
        for widgets in self._widgets.values():
            for w in widgets:
                w.flush_animation()
