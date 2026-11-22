from Algorithms.flat_earth import FlatEarthApproximator
from Algorithms.point2D import Point2D
from Algorithms.line2D import LinePiece2D
from Application.location import Location


class RouteDecimator:

    c_TOL_DIST_TO_LINESEGMENT = 1
    c_TOL_OVERLAP = 2

    def __init__(self, route: list[Location]):
        self.flag_remove: list[bool] = [False] * len(route)
        flat_earth_approximator = FlatEarthApproximator(route[0])
        self.route_points: list[Point2D] = [flat_earth_approximator.get_2d_point(location) for location in route]

    def decimate(self) -> None:
        """
        Voortschrijdende lijnstukjes waarbij tussenliggende punten gevlagd worden voor verwijdering indien ze dichtbij
        het lijnstukje liggen.

        TODO realtime check
        TODO efficienter algoritme: doorlopen van tussenliggende punten zolang P_1 nog vastligt, hierbij toevoegen dat
            per punt een feasibilityboog wordt bepaald. Bogen zijn makkelijk te combineren. De controle of een volgend
            punt acceptabel is, is dan eenvoudiger en sneller dan zoals het nu is
        """
        completed: bool = False
        i_1 = 0  # wacht op eerste element
        while not completed:
            try:
                i_2 = self.init_interval(i_1)  # wacht op twee elementen
            except IndexError:
                completed = True
                break
            while not completed:
                if self.intermediates_close_to_line(i_1, i_2):  # punt mag verwijderd worden
                    self.flag_remove[self.prev_feasible(i_2)] = True
                    try:
                        i_2 = self.find_next_feasible(i_2)  # wacht tot gelukt
                    except IndexError:
                        completed = True
                else:
                    i_1 = i_2  # start weer een volgend interval
                    break

    def init_interval(self, start_index: int) -> int:
        """
        Probeer het kleinst mogelijke interval aan te maken bestaande uit 3 punten. Geeft de eindindex terug.
        Als uit het array wordt gelopen wordt een IndexError geraised.
        """
        i_next = self.find_next_feasible(start_index)
        return self.find_next_feasible(i_next)

    def find_next_feasible(self, index: int) -> int:
        """
        Vindt de index direct volgend op de gegeven index die voldoet aan de eisen m.b.t. kleinste onderlinge afstand.
        Markeert overlappende punten. Als uit het array wordt gelopen wordt een IndexError geraised.
        """
        i = index + 1
        while self.route_points[index].dist(self.route_points[i]) < self.c_TOL_OVERLAP:
            self.flag_remove[i] = True
            i += 1
        return i

    def prev_feasible(self, index: int) -> int:
        i = index - 1
        while not self.flag_remove[i]:
            i -= 1
        return i

    def intermediates_close_to_line(self, i_1: int, i_2: int) -> bool:
        line_piece = LinePiece2D(self.route_points[i_1], self.route_points[i_2])
        intermediates = [i for i in range(i_1 + 1, i_2) if not self.flag_remove[i]]  # TODO check of range goed gaat
        return all([line_piece.point_distance(self.route_points[intermediate]) < RouteDecimator.c_TOL_DIST_TO_LINESEGMENT
                    for intermediate in intermediates])

    def dump_result(self, filename: str):
        permas = [i for i in range(len(self.route_points)) if not self.flag_remove[i]]
        with open(filename, "w") as file:
            for index, point in enumerate(self.route_points):
                file.write(f"{point.x},{point.y}")
                if index < len(permas) - 1:
                    file.write(f", {self.route_points[permas[index]].x}, {self.route_points[permas[index]].y}")
                file.write(f"\n")



import asyncio
from typing import AsyncGenerator, Optional
from Algorithms.flat_earth import FlatEarthApproximator
from Algorithms.point2D import Point2D
from Algorithms.line2D import LinePiece2D
from Application.location import Location


class AsyncRouteDecimator:
    c_TOL_DIST_TO_LINESEGMENT = 1
    c_TOL_OVERLAP = 2

    def __init__(self, max_queue_size: int = 0):
        # max_queue_size > 0 adds automatic backpressure if processing falls behind
        self._queue: asyncio.Queue[Optional[Location]] = asyncio.Queue(maxsize=max_queue_size)
        self.approximator: Optional[FlatEarthApproximator] = None

    async def push(self, location: Location) -> None:
        """Called by the GPS reader whenever a new location arrives."""
        await self._queue.put(location)

    async def close(self) -> None:
        """Signals the end of the GPS stream and flushes the final buffered point."""
        await self._queue.put(None)

    async def _wait_next_feasible(self, anchor_pt: Point2D) -> Optional[tuple[Location, Point2D]]:
        """
        Asynchronously waits for pushed locations until one exceeds c_TOL_OVERLAP.
        Returns None when the close sentinel is received.
        """
        while True:
            loc = await self._queue.get()
            self._queue.task_done()
            if loc is None:
                return None

            pt = self.approximator.get_2d_point(loc)
            if anchor_pt.dist(pt) >= self.c_TOL_OVERLAP:
                return loc, pt

    async def stream(self) -> AsyncGenerator[Location, None]:
        """
        Async generator that yields kept Location objects as soon as intervals finalize.
        """
        # 1. Wait for the first point (anchor P1)
        first_loc = await self._queue.get()
        self._queue.task_done()
        if first_loc is None:
            return

        self.approximator = FlatEarthApproximator(first_loc)
        p1_loc = first_loc
        p1_pt = self.approximator.get_2d_point(p1_loc)
        yield p1_loc  # Always keep the starting point

        # 2. Wait for the second feasible point (candidate P2)
        res = await self._wait_next_feasible(p1_pt)
        if res is None:
            return
        p2_loc, p2_pt = res

        intermediates: list[Point2D] = []

        while True:
            # 3. Wait for the next feasible point (P3)
            res = await self._wait_next_feasible(p2_pt)
            if res is None:
                # Stream closed: flush the final buffered point
                yield p2_loc
                return

            p3_loc, p3_pt = res
            candidates = intermediates + [p2_pt]
            line_piece = LinePiece2D(p1_pt, p3_pt)

            if all(line_piece.point_distance(pt) < self.c_TOL_DIST_TO_LINESEGMENT for pt in candidates):
                # P2 is redundant; absorb it into intermediates and extend to P3
                intermediates.append(p2_pt)
                p2_loc, p2_pt = p3_loc, p3_pt
            else:
                # P2 is needed; emit P2 and start a new segment from P2
                yield p2_loc
                p1_loc, p1_pt = p2_loc, p2_pt
                p2_loc, p2_pt = p3_loc, p3_pt
                intermediates.clear()


async def gps_sensor_reader(decimator: AsyncRouteDecimator, incoming_fixes: list[Location]):
    """Simulates a GPS hardware loop pushing fixes as they arrive."""
    for loc in incoming_fixes:
        await asyncio.sleep(0.1)  # Simulate real-time GPS interval
        await decimator.push(loc)
    await decimator.close()


async def downstream_processor(decimator: AsyncRouteDecimator):
    """Consumes decimated points immediately as they are yielded."""
    async for kept_location in decimator.stream():
        print(f"Processing kept GPS point: {kept_location}")


async def main(gps_fixes: list[Location]):
    decimator = AsyncRouteDecimator(max_queue_size=100)

    async with asyncio.TaskGroup() as tg:
        tg.create_task(gps_sensor_reader(decimator, gps_fixes))
        tg.create_task(downstream_processor(decimator))



import asyncio
import math
from typing import AsyncGenerator, Optional
from Algorithms.flat_earth import FlatEarthApproximator
from Algorithms.point2D import Point2D
from Application.location import Location


def _normalize_angle(angle: float) -> float:
    """Wrap angle to (-pi, pi]."""
    while angle <= -math.pi:
        angle += 2.0 * math.pi
    while angle > math.pi:
        angle -= 2.0 * math.pi
    return angle


class FeasibilityCone:
    """
    Tracks the intersection of angular feasibility arcs around anchor P1
    in O(1) time and O(1) memory.
    """

    def __init__(self, anchor: Point2D, tolerance: float):
        self.anchor = anchor
        self.tol = tolerance
        self.is_full_circle = True
        self.min_angle = -math.pi
        self.max_angle = math.pi
        self.max_dist_sq = 0.0

    def add_intermediate(self, pt: Point2D) -> bool:
        """
        Narrows the feasible cone using a new intermediate point.
        Returns False if the intersection becomes empty (no straight line possible).
        """
        dx = pt.x - self.anchor.x
        dy = pt.y - self.anchor.y
        dist_sq = dx * dx + dy * dy
        self.max_dist_sq = max(self.max_dist_sq, dist_sq)
        dist = math.sqrt(dist_sq)

        # If intermediate point is within tolerance of anchor P1 itself,
        # any ray leaving P1 passes within tolerance of it.
        if dist <= self.tol:
            return True

        center = math.atan2(dy, dx)
        half_angle = math.asin(self.tol / dist)
        new_min = _normalize_angle(center - half_angle)
        new_max = _normalize_angle(center + half_angle)

        if self.is_full_circle:
            self.min_angle = new_min
            self.max_angle = new_max
            self.is_full_circle = False
            return True

        # Intersect current arc [min_angle, max_angle] with [new_min, new_max]
        # using relative offsets from self.min_angle to handle -pi/pi wrap-around cleanly.
        span = _normalize_angle(self.max_angle - self.min_angle)
        if span < 0:
            span += 2.0 * math.pi

        rel_new_min = _normalize_angle(new_min - self.min_angle)
        if rel_new_min < 0:
            rel_new_min += 2.0 * math.pi

        rel_new_max = _normalize_angle(new_max - self.min_angle)
        if rel_new_max < 0:
            rel_new_max += 2.0 * math.pi

        # Check if the new arc wraps across self.min_angle
        if rel_new_min > rel_new_max:
            # New arc covers [0, rel_new_max] and [rel_new_min, 2*pi)
            if rel_new_min <= span:
                # Both ends overlap; keep the tighter upper bound if disjoint
                self.min_angle = _normalize_angle(self.min_angle + rel_new_min)
            else:
                self.max_angle = _normalize_angle(self.min_angle + min(span, rel_new_max))
            return True

        # Standard non-wrapping overlap in [0, 2*pi)
        inter_start = max(0.0, rel_new_min)
        inter_end = min(span, rel_new_max)

        if inter_start > inter_end:
            return False  # Empty intersection: no single line can satisfy all intermediates

        self.max_angle = _normalize_angle(self.min_angle + inter_end)
        self.min_angle = _normalize_angle(self.min_angle + inter_start)
        return True

    def is_feasible(self, candidate: Point2D) -> bool:
        """
        Checks in O(1) whether segment (anchor -> candidate) stays within tolerance
        of all accumulated intermediate points.
        """
        dx = candidate.x - self.anchor.x
        dy = candidate.y - self.anchor.y
        dist_sq = dx * dx + dy * dy

        # Guard against hairpin turns where candidate folds back closer than an intermediate
        if dist_sq + self.tol * self.tol < self.max_dist_sq:
            return False

        if self.is_full_circle:
            return True

        angle = math.atan2(dy, dx)
        span = _normalize_angle(self.max_angle - self.min_angle)
        if span < 0:
            span += 2.0 * math.pi

        rel_angle = _normalize_angle(angle - self.min_angle)
        if rel_angle < 0:
            rel_angle += 2.0 * math.pi

        return rel_angle <= span


class FastAsyncRouteDecimator:
    c_TOL_DIST_TO_LINESEGMENT = 1.0
    c_TOL_OVERLAP = 2.0

    def __init__(self, max_queue_size: int = 0):
        self._queue: asyncio.Queue[Optional[Location]] = asyncio.Queue(maxsize=max_queue_size)
        self.approximator: Optional[FlatEarthApproximator] = None

    async def push(self, location: Location) -> None:
        await self._queue.put(location)

    async def close(self) -> None:
        await self._queue.put(None)

    async def _wait_next_feasible(self, anchor_pt: Point2D) -> Optional[tuple[Location, Point2D]]:
        while True:
            loc = await self._queue.get()
            self._queue.task_done()
            if loc is None:
                return None

            pt = self.approximator.get_2d_point(loc)
            if anchor_pt.dist(pt) >= self.c_TOL_OVERLAP:
                return loc, pt

    async def stream(self) -> AsyncGenerator[Location, None]:
        first_loc = await self._queue.get()
        self._queue.task_done()
        if first_loc is None:
            return

        self.approximator = FlatEarthApproximator(first_loc)
        p1_loc = first_loc
        p1_pt = self.approximator.get_2d_point(p1_loc)
        yield p1_loc

        res = await self._wait_next_feasible(p1_pt)
        if res is None:
            return
        p2_loc, p2_pt = res

        cone = FeasibilityCone(p1_pt, self.c_TOL_DIST_TO_LINESEGMENT)

        while True:
            res = await self._wait_next_feasible(p2_pt)
            if res is None:
                yield p2_loc
                return

            p3_loc, p3_pt = res

            # 1. Narrow the cone with P2, then check if P3 lies inside the resulting arc
            if cone.add_intermediate(p2_pt) and cone.is_feasible(p3_pt):
                # P2 is absorbed into the cone in O(1); no list of intermediates needed!
                p2_loc, p2_pt = p3_loc, p3_pt
            else:
                # P2 cannot be skipped: emit P2 and reset the cone at P2
                yield p2_loc
                p1_loc, p1_pt = p2_loc, p2_pt
                p2_loc, p2_pt = p3_loc, p3_pt
                cone = FeasibilityCone(p1_pt, self.c_TOL_DIST_TO_LINESEGMENT)
