from aiohttp import web
from bs4 import BeautifulSoup
from datetime import datetime
from Application.model import Model
from Utils.constants import kmh_to_knots
from Utils.settings import Settings
from Utils.utils import pretty_time_diff


NO_DATA = '--'

def main_form(document: str, model: Model):
    s = open(document, "r")
    soup = BeautifulSoup(s.read(), 'html.parser')

    if title_label := soup.find(id="title"):
        title_label.string = Settings().get_app_name()

    if header_label := soup.find(id="header"):
        header_label.string = Settings().get_app_name()

    for i, (key, val) in enumerate(model.is_running_connector.items()):
        if conn_label := soup.find(id=f"conn_{i + 1}"):
            conn_label.string = key
            conn_label['style'] = "color: green;" if val else "color: red;"

    if running_since_label := soup.find(id="running_since"):
        running_since_label.string = pretty_time_diff(model.start_time_stamp, datetime.now().timestamp())

    if fix_date_time_label := soup.find(id="fix_date_time"):
        fix_date_time_label.string = model.fix_datetime.strftime("%d/%m/%Y, %H:%M:%S") if model.fix_datetime else "NO FIX"

    if speed_label := soup.find(id="speed"):
        if model.speed_knots:
            speed_label.string = f"{model.speed_knots:.2f} knots {model.speed_knots / kmh_to_knots:.2f} km/h"

    if location_label := soup.find(id="position"):
        location_label.string = f"{model.last_location}"

    if satellites_label := soup.find(id="satellites"):
        satellites_label.string = f"{model.num_satellites}"

    if height_label := soup.find(id="height"):
        height_label.string = f"{model.height}"
    if (height_unit_label := soup.find(id="height_unit")) and (height_unit := model.height_unit):
        height_unit_label.string = f"{height_unit.decode('utf8')}"

    if hor_dilution_label := soup.find(id="hor_dilution"):
        hor_dilution_label.string = f"{model.hor_dilution}"

    if speed_water_label := soup.find(id="speed_water"):
        try:
            speed_water_label.string = f"{model.water_speed_knots:.1f} knots"
        except TypeError:
            speed_water_label.string = f"{NO_DATA}"

    if water_temp_label := soup.find(id="water_temp"):
        try:
            water_temp_label.string = f"{model.water_temp:.1f} °C"
        except TypeError:
            water_temp_label.string = f"{NO_DATA}"

    if trip_label := soup.find(id="trip"):
        try:
            trip_label.string = f"{model.curr_dist_in_nm:.1f} nm"
        except TypeError:
            trip_label.string = f"{NO_DATA}"

    if total_label := soup.find(id="total"):
        try:
            total_label.string = f"{model.total_dist_in_nm:.1f} nm"
        except TypeError:
            total_label.string = f"{NO_DATA}"

    if traveled_label := soup.find(id="traveled_dist"):
        traveled_label.string = f"{model.cum_dist:.1f} m"

    if num_points_label := soup.find(id="data_points"):
        num_points_label.string = f"{len(model.locations)}"

    if num_decimated_label := soup.find(id="decimated_points"):
        num_decimated_label.string = f"{len(model.decimated_locations)}"

    return web.Response(text=soup.prettify(), content_type='text/html')
