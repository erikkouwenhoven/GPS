from __future__ import annotations
import numpy as np
import numpy.typing as npt
import math


class Point2D:

    def __init__(self, x, y):
        self.x = x
        self.y = y

    @classmethod
    def origin(cls):
        return cls(0.0, 0.0)

    def cross(self, other: Point2D) -> float:
        return self.x * other.y - self.y * other.x

    def dot(self, other: Point2D) -> float:
        return self.x * other.x + self.y * other.y

    def dist_sq(self, other: Point2D) -> float:
        return (self.x - other.x) ** 2 + (self.y - other.y) ** 2

    def dist(self, other: Point2D) -> float:
        return math.sqrt(self.dist_sq(other))

    def as_tuple(self) -> tuple[float, float]:
        return self.x, self.y

    def as_array(self):
        return np.array((self.x, self.y))

    def norm_sq(self) -> float:
        return self.x ** 2 + self.y ** 2

    def norm(self) -> float:
        return math.sqrt(self.norm_sq())

    def normalized(self) -> Point2D:
        return Point2D(self.x / self.norm(), self.y / self.norm())

    @classmethod
    def from_array(cls, array: npt.NDArray[np.float64]) -> Point2D:
        return cls(array[0], array[1])

    @classmethod
    def avg(cls, points: list[Point2D]):
        total = Point2D(0, 0,)
        for point in points:
            total += point
        return cls(total.x / len(points), total.y / len(points))

    @staticmethod
    def std(points: list[Point2D]) -> float:
        avg = Point2D.avg(points)
        dist_sq = sum([avg.dist_sq(point) for point in points])
        return math.sqrt(dist_sq / len(points))

    def rotate(self, center: Point2D, angle: float) -> Point2D:
        mat = np.asarray([[ math.cos(angle), math.sin(angle)],
                          [-math.sin(angle), math.cos(angle)]])
        return Point2D.from_array(mat.dot((self - center).as_array())) + center

    def __add__(self, other):
        return Point2D(self.x + other.x, self.y + other.y)

    def __sub__(self, other):
        return Point2D(self.x - other.x, self.y - other.y)

    def __neg__(self):
        return Point2D(-self.x, -self.y)

    def __mul__(self, fac: float) -> Point2D:
        return Point2D(fac * self.x, fac * self.y)


    def __rmul__(self, fac: float) -> Point2D:
        return Point2D(fac * self.x, fac * self.y)

    def __repr__(self):
        return f"Point2D: x = {self.x}, y = {self.y}"
