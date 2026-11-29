import asyncio
from typing import AsyncGenerator
from Algorithms.flat_earth import FlatEarthApproximator
from Algorithms.point2D import Point2D
from Algorithms.line2D import LinePiece2D
from Application.GPX.gpx_export import import_gpx
from Application.location import Location


class AsyncRouteDecimator:
    c_TOL_DIST_TO_LINESEGMENT = 1
    c_TOL_OVERLAP = 2

    def __init__(self, max_queue_size: int = 0):
        # max_queue_size > 0 adds automatic backpressure if processing falls behind
        self._queue: asyncio.Queue[Location | None] = asyncio.Queue(maxsize=max_queue_size)

    async def push(self, location: Location) -> None:
        """Called by the GPS reader whenever a new location arrives."""
        await self._queue.put(location)

    async def close(self) -> None:
        """Signals the end of the GPS stream and flushes the final buffered point."""
        await self._queue.put(None)

    async def _wait_next_feasible(self, anchor_pt: Point2D, appr: FlatEarthApproximator) -> tuple[Location, Point2D] | None:
        """
        Asynchronously waits for pushed locations until one exceeds c_TOL_OVERLAP.
        Returns None when the close sentinel is received.
        """
        while True:
            loc = await self._queue.get()
            self._queue.task_done()
            if loc is None:
                return None

            pt = appr.get_2d_point(loc)
            if anchor_pt.dist(pt) >= self.c_TOL_OVERLAP:
                return loc, pt

    async def stream(self) -> AsyncGenerator[tuple[Location, Point2D], None]:
        """
        Async generator that yields kept Location objects as soon as intervals finalize.
        """
        # 1. Wait for the first point (anchor P1)
        first_loc = await self._queue.get()
        self._queue.task_done()
        if first_loc is None:
            return

        approximator = FlatEarthApproximator(first_loc)
        p1_loc = first_loc
        p1_pt = approximator.get_2d_point(p1_loc)
        yield p1_loc, p1_pt  # Always keep the starting point

        # 2. Wait for the second feasible point (candidate P2)
        res = await self._wait_next_feasible(p1_pt, approximator)
        if res is None:
            return
        p2_loc, p2_pt = res

        intermediates: list[Point2D] = []

        while True:
            # 3. Wait for the next feasible point (P3)
            res = await self._wait_next_feasible(p2_pt, approximator)
            if res is None:
                # Stream closed: flush the final buffered point
                yield p2_loc, p2_pt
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
                yield p2_loc, p2_pt
                p1_loc, p1_pt = p2_loc, p2_pt
                p2_loc, p2_pt = p3_loc, p3_pt
                intermediates.clear()


# async def gps_sensor_reader(decimator: AsyncRouteDecimator, incoming_fixes: list[Location]):
#     """Simulates a GPS hardware loop pushing fixes as they arrive."""
#     for loc in incoming_fixes:
#         # await asyncio.sleep(0.1)  # Simulate real-time GPS interval
#         await decimator.push(loc)
#     await decimator.close()
#
#
# async def downstream_processor(decimator: AsyncRouteDecimator):
#     """Consumes decimated points immediately as they are yielded."""
#     async for kept_location in decimator.stream():
#         print(f"{kept_location[1].x}, {kept_location[1].y}")
#
#
# async def main():
#     locations = import_gpx(r"..\data\auto.gpx")
#     decimator = AsyncRouteDecimator(max_queue_size=100)
#
#     async with asyncio.TaskGroup() as tg:
#         tg.create_task(gps_sensor_reader(decimator, locations))
#         tg.create_task(downstream_processor(decimator))
#
# asyncio.run(main())
