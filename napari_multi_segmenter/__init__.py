"""Segment with model: Cellpose 4, Cellpose 3 or StarDist on a napari image layer."""

from .provenance import Proposal, describe

__all__ = ["Proposal", "PresegmentWidget", "describe"]


def __getattr__(name):
    # The widget imports napari and Qt: load it only when asked for.
    if name == "PresegmentWidget":
        from ._widget import PresegmentWidget

        return PresegmentWidget
    raise AttributeError(name)
