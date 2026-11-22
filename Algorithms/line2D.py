from __future__ import annotations
import math
import numpy as np
from Algorithms.point2D import Point2D


class Line2D:

    def __init__(self, P1: Point2D, P2: Point2D):
        self.P1 = P1
        self.P2 = P2

    @classmethod
    def from_arrays(cls, P1: np.ndarray, P2: np.ndarray):
        return cls(Point2D(P1[0], P1[1]), Point2D(P2[0], P2[1]))

    @classmethod
    def from_support_dir(cls, S: Point2D, direction: Point2D):
        return cls(S, S + direction)

    def normal_vector(self) -> np.array:
        normal = np.array((self.P1.y - self.P2.y, self.P2.x - self.P1.x))
        return normal / np.linalg.norm(normal)

    def direction_vector(self) -> Point2D:
        dir_vec = Point2D(self.P2.x - self.P1.x, self.P2.y - self.P1.y)
        return dir_vec.normalized()

    def normal_form(self) -> np.array:
        return np.array((
            self.P1.y - self.P2.y,
            self.P2.x - self.P1.x,
            self.P1.cross(self.P2))
        )

    def angle_to_ref(self, ref_point: Point2D) -> float:
        n = np.array((self.P1.y - self.P2.y, -self.P1.x + self.P2.x))
        n /= np.linalg.norm(n)
        s = np.dot(np.subtract(self.P1, ref_point), n) * n
        fi = math.atan2(s[1], s[0])
        return fi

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

    @staticmethod
    def internal_points(point1: Point2D, point2: Point2D, extend: int = 0, num: int = 100) -> list[Point2D]:
        """
        Array van num 2d-punten op lijnstuk van point1 naar point2.
        Verder nog een aantal van extend punten aan begin en eind.
        """
        direction = point1.as_array() - point2.as_array()
        length = np.linalg.norm(direction)
        dir_nrm = direction / length
        point_array = np.linspace(point1.as_array() + extend * length / num * dir_nrm,
                                  point2.as_array() - extend * length / num * dir_nrm, num + 2 * extend)
        return [Point2D(point[0], point[1]) for point in point_array]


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

    def point_distance(self, point: Point2D) -> float:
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
