# XML create: https://docs.python.org/3/library/xml.etree.elementtree.html#building-xml-documents
# https://gpx.studio/app#10.8/52.1726/4.4756
#

from Application.DomainUtil.location import Location
import xml.etree.ElementTree as ET

c_TAGS = {
    "TRK": "trk",
    "TRKSEG": "trkseg",
    "TRKPT": "trkpt",
}


def create_xml(data: list[Location], route_name: str) -> ET.ElementTree:
    root = ET.Element("gpx")
    metadata = ET.SubElement(root, "metadata")
    ET.SubElement(metadata, "name").text = route_name
    author = ET.SubElement(metadata, "author")
    ET.SubElement(author, "name").text = "Arion"

    trk = ET.SubElement(root, c_TAGS["TRK"])
    ET.SubElement(trk, "name").text = route_name
    segment = ET.SubElement(trk, c_TAGS["TRKSEG"])
    for location in data:
        trkpt = ET.SubElement(segment, c_TAGS["TRKPT"], lat=f"{location.latitude:.5f}", lon=f"{location.longitude:.5f}")

    # 1. Format the tree with indentation before writing
    ET.indent(root, space="    ", level=0)
    return ET.ElementTree(root)


def export_gpx(locations: list[Location], trip_name: str, gpx_file_name: str) -> None:
    tree = create_xml(locations, trip_name)
    tree.write(gpx_file_name, encoding="utf-8", xml_declaration=True)


def import_gpx(gpx_file_name: str) -> list[Location]:
    locations: list[Location] = []
    tree = ET.parse(gpx_file_name)
    if trk := tree.getroot().find(c_TAGS["TRK"]):
        if trk_seg := trk.find(c_TAGS["TRKSEG"]):
            for trk_pt in trk_seg.findall(c_TAGS["TRKPT"]):
                if (lat := trk_pt.get('lat')) and (lon := trk_pt.get('lon')):
                    locations.append(Location(float(lat), float(lon)))
    return locations
