from __future__ import annotations
from typing import TypeVar, Generic, Optional

from abc import abstractmethod
import logging
import time
from threading import Lock

from .interpolation import Interpolation
from .state import LayoutState
from .easing import get_easing


logger = logging.getLogger(__name__)

StateT = TypeVar('StateT')

# See Interpolation.get
FRONT_LAG = .12

class _Start:
    """
    Usually an animation starts from the old layout state. Set (by LayoutThread) if something apart from it has changed, that is if
    only what is displayed knows about how it was before
    """
    from_display = False

start = _Start()

class Animatable:
    @abstractmethod
    def flush_animation(self) -> None:
        pass
    @abstractmethod
    def animate(self, old_state: LayoutState, new_state: LayoutState, dt: float) -> None:
        pass

class Animate(Generic[StateT]):
    def __init__(self) -> None:
        self._animation: Optional[tuple[Interpolation[StateT], float, float, float, int]] = None
        self._animation_lock = Lock()
        self._displayed: Optional[StateT] = None

    def _process(self, default_state: StateT) -> StateT:
        with self._animation_lock:
            if self._animation is not None:
                interpolation, s, d, last_ts, frame = self._animation
                frame += 1

                if frame == 1:
                    t = time.time()
                    s = t - 1./120.

                ts = time.time()
                self._animation = interpolation, s, d, ts, frame

                self._anim_damage()
                self._displayed = self._interpolate(interpolation, min((ts - s) / d, 1.0))
                return self._displayed
            else:
                self._displayed = default_state
                return default_state

    def flush_animation(self) -> None:
        with self._animation_lock:
            self._animation = None

    @staticmethod
    def _interpolate(interpolation: Interpolation[StateT], perc: float) -> StateT:
        easing = get_easing() if interpolation.camera is None else interpolation.camera.ease
        return interpolation.get(easing(perc), easing(max(0., perc - FRONT_LAG) / (1. - FRONT_LAG)))

    def _animate(self, interp: Interpolation[StateT], dt: float) -> None:
        with self._animation_lock:
            if self._animation is not None:
                # Interrupted, carry on from what is displayed right now
                previous, s, d, last_ts, frame = self._animation
                interp.start_from(self._interpolate(previous, min(max(0., last_ts - s) / d, 1.) if frame > 0 else 0.))
            elif start.from_display and self._displayed is not None:
                interp.start_from(self._displayed)
            self._animation = (interp, -1, dt, -1, 0)
        self._anim_damage()

    def is_animated(self) -> bool:
        return self._animation is not None

    def _replace_animation(self, interp: Interpolation[StateT]) -> None:
        """
        Carry on with different states, but the same timing
        """
        with self._animation_lock:
            if self._animation is not None:
                interp.keep_start(self._animation[0])
                self._animation = interp, *self._animation[1:]

    def get_final_time(self) -> Optional[float]:
        if self._animation is not None and self._animation[1] > 0.:
            return self._animation[1] + self._animation[2]
        return None

    @abstractmethod
    def _anim_damage(self) -> None:
        pass
