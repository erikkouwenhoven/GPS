from __future__ import annotations

import doctest
import math
import numpy as np
import numpy.typing as npt
from Algorithms.point2D import Point2D


class Line2D:

    def __init__(self, P1: Point2D, P2: Point2D):
        self.P1 = P1
        self.P2 = P2

    @classmethod
    def from_arrays(cls, P1: npt.NDArray[np.float64], P2: npt.NDArray[np.float64]) -> Line2D:
        return cls(Point2D(P1[0], P1[1]), Point2D(P2[0], P2[1]))

    @classmethod
    def from_support_dir(cls, S: Point2D, direction: Point2D):
        return cls(S, S + direction)

    def normal_vector(self) -> np.ndarray:
        normal = np.array((self.P1.y - self.P2.y, self.P2.x - self.P1.x))
        return normal / np.linalg.norm(normal)

    def direction_vector(self) -> Point2D:
        dir_vec = Point2D(self.P2.x - self.P1.x, self.P2.y - self.P1.y)
        return dir_vec.normalized()

    def normal_form(self) -> npt.NDArray[np.float64]:
        return np.array((
            self.P1.y - self.P2.y,
            self.P2.x - self.P1.x,
            self.P1.cross(self.P2))
        )

    def intersect(self, other_line: Line2D) -> Point2D | None:
        homogeneous = np.cross(self.normal_form(), other_line.normal_form())
        if abs(homogeneous[2]) > np.finfo(np.float32).eps:
            return Point2D(
                homogeneous[0] / homogeneous[2],
                homogeneous[1] / homogeneous[2])
        else:
            return None

    def point_distance(self, point: Point2D) -> float:
        normal_form = self.normal_form()
        return (abs(normal_form[0] * point.x + normal_form[1] * point.y + normal_form[2]) /
                math.sqrt(normal_form[0] * normal_form[0] + normal_form[1] * normal_form[1]))

    def get_lambda(self, P: Point2D) -> float:
        """Berekent de lambda van een punt op de lijn. 0 komt overeen met P1, 1 komt overeen met P2."""
        lab = ((P.as_array() - self.P1.as_array()).dot(self.P2.as_array() - self.P1.as_array()) /
               np.linalg.norm(self.P2.as_array() - self.P1.as_array()) ** 2)
        return lab

    def set_lambda(self, lambd: float) -> Point2D:
        return Point2D.from_array(self.P1.as_array() + lambd * (self.P2.as_array() - self.P1.as_array()))

    def line_angle(self, other: Line2D) -> float:
        return math.acos(self.direction_vector().dot(other.direction_vector())) * 180 / math.pi


class LinePiece2D(Line2D):
    """
    Een begrensde lijn.
    """
    def __init__(self, P1: Point2D, P2: Point2D):
        super().__init__(P1, P2)

    def length(self) -> float:
        return self.P1.dist(self.P2)

    def contains(self, P: Point2D) -> bool:
        if 0 <= self.get_lambda(P) <= 1:
            return True
        else:
            return False

    def extend(self, rel_extension: float) -> LinePiece2D:
        return LinePiece2D(self.P1 + (1.0 + rel_extension) * (self.P2 - self.P1), self.P1 - rel_extension * (self.P2 - self.P1))

    def point_distance(self, point: Point2D) -> float:  # TODO testen
        if (self.P2 - self.P1).dot(point - self.P1) >= 0.0:  # punt in halfvlak begrensd door P1 dat lijnstuk bevat
            if (self.P2 - self.P1).dot(point - self.P2) <= 0.0:  # punt in halfvlak begrensd door P2 dat lijnstuk bevat
                return super().point_distance(point)
            else:
                return self.P2.dist(point)
        else:
            return self.P1.dist(point)


class Ray(Line2D):
    """
    Een lijn die aan één zijde wordt begrensd
    """
    def __init__(self, pivot: Point2D, P2: Point2D):
        super().__init__(pivot, P2)

    def contains(self, P: Point2D) -> bool:
        if 0 <= self.get_lambda(P):
            return True
        else:
            return False

    def intersects_line_piece(self, line_piece: LinePiece2D) -> Point2D | None:
        if intersection := self.intersect(line_piece):
            if self.contains(intersection) and line_piece.contains(intersection):
                return intersection
        return None


if __name__ == "__main__":

    l: LinePiece2D = LinePiece2D(Point2D(0, 0), Point2D(10, 0))
    p: Point2D = Point2D(5, 0)
    print(f"dist to ({p}) = {l.point_distance(p)}")
    p: Point2D = Point2D(-10, 3)
    print(f"dist to ({p}) = {l.point_distance(p)}")
    p: Point2D = Point2D(15, 0)
    print(f"dist to ({p}) = {l.point_distance(p)}")
