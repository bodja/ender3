# the pi's python evaluates annotations eagerly, so forward references need this
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from configfile import ConfigWrapper
    from extras.exclude_object import ExcludeObject

Point = tuple[float, float]


class PurgeSpot:
    """Publishes where _LINE_PURGE lays its line, clear of everything printed."""

    # mm of filament, laid 1:1 along the line
    LENGTH = 30.0
    # the string breaks over this much travel past the line
    SNAP_TRAVEL = 10.0
    # mm between the line positions tried along a bed edge
    SCAN_STEP = 10.0

    def __init__(self, config: ConfigWrapper) -> None:
        self.printer = config.get_printer()
        # the printable square, which X travels past
        self.bed_size: float = config.getfloat("bed_size", 230.0, above=0.0)
        # the bed lip and its clips start here
        self.bed_inset: float = config.getfloat("bed_inset", 5.0, minval=0.0)
        # wanted clearance between the line and the print
        self.margin: float = config.getfloat("margin", 20.0, above=0.0)
        # any closer and the line fouls the brim
        self.min_margin: float = config.getfloat("min_margin", 3.0, above=0.0)
        self.exclude_object: ExcludeObject = self.printer.load_object(
            config, "exclude_object"
        )
        self.outlines_seen: tuple[tuple[Point, ...], ...] | None = None
        self.status: dict[str, float | str] = {}

    def get_status(self, eventtime: float) -> dict[str, float | str]:
        """_LINE_PURGE reads this as printer.purge_spot."""
        objects = self.exclude_object.get_status(eventtime)["objects"]
        outlines = tuple(
            tuple((point[0], point[1]) for point in obj.get("polygon", ()))
            for obj in objects
        )
        # moonraker polls every status, so only a new set of objects is placed again
        if outlines != self.outlines_seen:
            self.outlines_seen = outlines
            self.status = {
                **self._place(outlines),
                "length": self.LENGTH,
                "snap_travel": self.SNAP_TRAVEL,
            }
        return self.status

    def _place(self, outlines: tuple[tuple[Point, ...], ...]) -> dict[str, float | str]:
        try:
            return PurgeLinePlacement(self, outlines).run().as_status()
        except BedFullError:
            # an empty axis tells the macro to refuse the print
            return {"axis": "", "x": 0.0, "y": 0.0, "end": 0.0}


class PurgeLinePlacement:
    """Picks the purge line for one print."""

    # fewer points than a triangle enclose nothing
    TRIANGLE = 3

    def __init__(
        self, spot: PurgeSpot, outlines: tuple[tuple[Point, ...], ...]
    ) -> None:
        self.spot = spot
        self.points = [point for outline in outlines for point in outline]
        # travels between parts stay inside the hull, never crossing a line outside it
        self.hull = self._convex_hull(self.points)
        # bounds per axis, index 0 for X and 1 for Y
        self.low = tuple(min((p[i] for p in self.points), default=0.0) for i in (0, 1))
        self.high = tuple(max((p[i] for p in self.points), default=0.0) for i in (0, 1))

    def run(self) -> PurgeLine:
        if not self.points:
            # unlabelled objects leave no bounds to hug, so the front-left corner it is
            return self._line("X", self.spot.bed_inset)
        # in front of the print first, then left of it, then wherever an edge is clear
        return (
            self._beside_bounds("X")
            or self._beside_bounds("Y")
            or self._on_a_bed_edge()
        )

    def _beside_bounds(self, axis: str) -> PurgeLine | None:
        """Centred on the print, margin away from its bounds."""
        along, across = (0, 1) if axis == "X" else (1, 0)
        # a print reaching the bed edge gets a narrower gap rather than no purge at all
        if self.low[across] - self.spot.min_margin < self.spot.bed_inset:
            return None
        start = self._fit_on_bed(
            (self.low[along] + self.high[along] - self.spot.LENGTH) / 2
        )
        offset = max(self.low[across] - self.spot.margin, self.spot.bed_inset)
        return self._line(axis, start, offset)

    def _on_a_bed_edge(self) -> PurgeLine:
        """Slides the line along the front and left edges, keeping the clearest spot."""
        ranked = []
        for axis in ("X", "Y"):
            along = 0 if axis == "X" else 1
            centre = (self.low[along] + self.high[along]) / 2
            for start in self._edge_starts():
                line = self._line(axis, start)
                clearance = self._clearance(line)
                off_centre = abs(start + self.spot.LENGTH / 2 - centre)
                # past margin every spot is as good, so the front, then the nearest wins
                rank = (min(clearance, self.spot.margin), axis == "X", -off_centre)
                ranked.append((rank, clearance, line))
        best = max(ranked, key=lambda entry: entry[0], default=None)
        if best is None or best[1] < self.spot.min_margin:
            raise BedFullError
        return best[2]

    def _line(self, axis: str, start: float, offset: float | None = None) -> PurgeLine:
        """A line along axis from start, offset across it from the bed edge."""
        across = self.spot.bed_inset if offset is None else offset
        end = start + self.spot.LENGTH
        if axis == "X":
            return PurgeLine(axis="X", x=start, y=across, end=end)
        return PurgeLine(axis="Y", x=across, y=start, end=end)

    def _edge_starts(self) -> list[float]:
        first = self.spot.bed_inset
        count = math.floor((self._last_start() - first) / self.spot.SCAN_STEP) + 1
        return [first + step * self.spot.SCAN_STEP for step in range(max(count, 0))]

    def _fit_on_bed(self, start: float) -> float:
        return min(max(start, self.spot.bed_inset), self._last_start())

    def _last_start(self) -> float:
        """The furthest start whose line and snap travel stay off the bed clips."""
        reach = self.spot.LENGTH + self.spot.SNAP_TRAVEL
        return self.spot.bed_size - self.spot.bed_inset - reach

    def _clearance(self, line: PurgeLine) -> float:
        """How far the line, its snap travel included, stays from the print's hull."""
        near = (line.x, line.y)
        far_end = line.end + self.spot.SNAP_TRAVEL
        far = (far_end, line.y) if line.axis == "X" else (line.x, far_end)
        if self._hull_covers(near):
            return 0.0
        edges = zip(self.hull, self.hull[1:] + self.hull[:1])
        return min(self._segment_gap(near, far, start, end) for start, end in edges)

    def _hull_covers(self, point: Point) -> bool:
        if len(self.hull) < self.TRIANGLE:
            return False
        edges = zip(self.hull, self.hull[1:] + self.hull[:1])
        # the hull runs counter-clockwise, so the inside is left of every edge
        return all(self._turn(start, end, point) >= 0 for start, end in edges)

    @classmethod
    def _convex_hull(cls, points: list[Point]) -> list[Point]:
        """Andrew's monotone chain, counter-clockwise."""
        ordered = sorted(set(points))
        if len(ordered) < cls.TRIANGLE:
            return ordered
        lower: list[Point] = []
        upper: list[Point] = []
        for chain, sequence in ((lower, ordered), (upper, reversed(ordered))):
            for point in sequence:
                # a point that does not turn left leaves the previous one inside
                while chain[1:] and cls._turn(chain[-2], chain[-1], point) <= 0:
                    chain.pop()
                chain.append(point)
        return lower[:-1] + upper[:-1]

    @classmethod
    def _segment_gap(cls, a: Point, b: Point, p: Point, q: Point) -> float:
        crossing = (
            cls._turn(p, q, a) * cls._turn(p, q, b) < 0
            and cls._turn(a, b, p) * cls._turn(a, b, q) < 0
        )
        if crossing:
            return 0.0
        return min(
            cls._point_gap(a, p, q),
            cls._point_gap(b, p, q),
            cls._point_gap(p, a, b),
            cls._point_gap(q, a, b),
        )

    @staticmethod
    def _point_gap(point: Point, start: Point, end: Point) -> float:
        dx, dy = end[0] - start[0], end[1] - start[1]
        rx, ry = point[0] - start[0], point[1] - start[1]
        length2 = dx * dx + dy * dy
        along = min(max((rx * dx + ry * dy) / length2, 0.0), 1.0) if length2 else 0.0
        return math.hypot(rx - along * dx, ry - along * dy)

    @staticmethod
    def _turn(origin: Point, a: Point, b: Point) -> float:
        """Positive when origin, a, b turn counter-clockwise."""
        ax, ay = a[0] - origin[0], a[1] - origin[1]
        bx, by = b[0] - origin[0], b[1] - origin[1]
        return ax * by - ay * bx


@dataclass(frozen=True)
class PurgeLine:
    axis: str
    x: float
    y: float
    end: float

    def as_status(self) -> dict[str, float | str]:
        return {"axis": self.axis, "x": self.x, "y": self.y, "end": self.end}


class PurgeSpotError(Exception):
    pass


class BedFullError(PurgeSpotError):
    """No bed edge leaves min_margin between the line and the print."""


# klipper calls this by name to build the object for a [purge_spot] section
# https://www.klipper3d.org/Code_Overview.html#adding-a-host-module
def load_config(config: ConfigWrapper) -> PurgeSpot:
    return PurgeSpot(config)
