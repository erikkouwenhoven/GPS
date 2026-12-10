"""
Local Flat-Earth Approximation (Short Distances) to convert latitude (φ) and longitude (λ) to 2D

For nearby points (within a few kilometers) around a reference point (φ₀, λ₀), convert degree differences (Δφ, Δλ)
in radians into local meters:

    Δx = R Δλ cos(φ₀)   Δy = R Δφ

where R ≈ 6,371,000 m is the mean Earth radius.
"""
import math
from Utils.constants import earth_radius
from Algorithms.point2D import Point2D
from Application.DomainUtil.location import Location


class FlatEarthApproximator:

    def __init__(self, reference: Location):
        self.reference = reference
        self.cos_ref_lat = math.cos(reference.latitude * math.pi / 180)

    def get_2d_point(self, location: Location) -> Point2D:
        delta_longitude = (location.longitude - self.reference.longitude) * math.pi / 180
        delta_latitude = (location.latitude - self.reference.latitude) * math.pi / 180
        return Point2D(earth_radius * delta_longitude * self.cos_ref_lat,
                       earth_radius * delta_latitude)
