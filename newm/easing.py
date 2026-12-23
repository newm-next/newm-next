from __future__ import annotations
from typing import Any, Callable

import logging
import math

from .config import configured_value

logger = logging.getLogger(__name__)

TEasing = Callable[[float], float]

"""
Progress of an animation over time, both from 0 to 1: One of the names below, the four numbers of a CSS cubic-bezier, or a function
"""
conf_anim_curve = configured_value('anim_curve', 'snappy')


def _cubic_bezier(x1: float, y1: float, x2: float, y2: float) -> TEasing:
    def at(t: float, p1: float, p2: float) -> float:
        return 3*(1-t)**2*t*p1 + 3*(1-t)*t**2*p2 + t**3

    # Only monotonous for these
    x1, x2 = min(1., max(0., x1)), min(1., max(0., x2))

    def ease(x: float) -> float:
        lower, upper = 0., 1.
        for _ in range(16):
            t = (lower + upper) / 2
            if at(t, x1, x2) < x:
                lower = t
            else:
                upper = t
        return at((lower + upper) / 2, y1, y2)

    return ease


def ease_out(x: float) -> float:
    return 1 - (1 - x)**3


def _damped_spring(damping: float, frequency: float) -> TEasing:
    """
    Starts at rest: Picks up speed instead of jumping off, and settles after overshooting - the less damping (0..1), the more
    """
    a, w = damping * frequency, frequency * math.sqrt(1 - damping**2)

    def ease(x: float) -> float:
        remaining = math.exp(-a*x) * (math.cos(w*x) + a/w * math.sin(w*x))
        # A spring never really comes to rest, but we have to be there in the end
        return 1 - remaining * (1 - x**6)

    return ease


def _spring(x: float) -> float:
    return 1 + 2.2*(x - 1)**3 + 1.2*(x - 1)**2


_easings: dict[str, TEasing] = {
    'snappy': _damped_spring(.75, 11.),
    'jelly': _damped_spring(.68, 9.),
    'linear': lambda x: x,
    'ease-out': ease_out,
    'ease-in-out': lambda x: x*x*(3 - 2*x),
    'spring': _spring,
}

_cached: tuple[Any, TEasing] = None, _easings['snappy']


def _parse(conf: Any) -> TEasing:
    try:
        if callable(conf):
            float(conf(.5))
            return conf  # type: ignore
        if isinstance(conf, str):
            return _easings[conf]
        x1, y1, x2, y2 = conf
        return _cubic_bezier(float(x1), float(y1), float(x2), float(y2))
    except Exception:
        logger.warning("Unknown anim_curve %s, expected one of %s, four numbers or a function", conf, ", ".join(_easings))
        return _easings['snappy']


def get_easing() -> TEasing:
    global _cached
    conf = conf_anim_curve()
    if _cached[0] is None or conf is not _cached[0]:
        _cached = conf, _parse(conf)

    easing = _cached[1]

    # Never miss the ends, whatever the function does
    def ease(x: float) -> float:
        return float(x) if x <= 0. or x >= 1. else easing(x)
    return ease
