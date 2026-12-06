from __future__ import annotations
from Comm.Messages.nmea_sentence import NMEASentence


class Location:
    """
    Locatie op de wereldbol. Constructor accepteert NMEA01830 conventie:

        4916.45,N    Latitude (breedtegraad) 49 deg. 16.45 min North
        12311.12,W   Longitude (lengtegraad) 123 deg. 11.12 min West

        Latitude can be both positive and negative, depending on which hemisphere the location is in:
        • Positive (+) latitudes are located in the Northern Hemisphere (north of the equator, from 0° to +90°).
        • Negative (-) latitudes are located in the Southern Hemisphere (south of the equator, from 0° to -90°).
        • Zero (0°) is right on the equator.

        Longitude:
        • Positive (+): East (e.g., 4.3° E is positive)
        • Negative (-): West (e.g., 74° W is negative)
        • Range: Values run from -180° to +180°.

    Intern wordt het opgeslagen als floats
    """
    def __init__(self, latitude: float, longitude: float):
        self.latitude = latitude
        self.longitude = longitude

    @classmethod
    def from_nmea_msg(cls, lat_str: str, lat_hemi: str, long_str: str, long_hemi: str) -> Location:
        if not (latitude := NMEASentence.convert_nmea_numeric(lat_str)):
            latitude = 0.0
        if not (longitude := NMEASentence.convert_nmea_numeric(long_str)):
            longitude = 0.0
        if lat_hemi != 'N' and latitude:
            latitude = -latitude
        if long_hemi != 'E' and longitude:
            longitude = -longitude
        return Location(latitude, longitude)

    def __repr__(self):
        return (f"{abs(self.latitude):.5f} {'N' if self.latitude > 0.0 else 'S'}, "
                f"{abs(self.longitude):.5f} {'E' if self.latitude > 0.0 else 'W'}")
