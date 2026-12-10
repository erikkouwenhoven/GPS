import os
import configparser
from pathlib import Path


class Settings:
    """Betrekt configuratie-instellingen uit config.ini"""

    def __init__(self):
        self.config = configparser.ConfigParser()
        curr_dir = os.path.dirname(__file__)
        config_file_path = os.path.join(curr_dir, 'config.ini')
        self.config.read(config_file_path)

    def get_logging_path(self):
        return self.config.get('PATHS', 'loggingPath')

    def get_abs_gpx_path(self):
        rel_path_point_separated = self.config.get('PATHS', 'relGPXPath')
        rel_path = '/'.join(rel_path_point_separated.split('.'))
        abs_path = Path.cwd() / rel_path
        return abs_path

    def get_serial_port(self, comm_type):
        return self.config.get('SERIALCOMMUNICATION', 'serialPort' + comm_type)

    def get_baudrate(self, comm_type):
        return int(self.config.get('SERIALCOMMUNICATION', 'baudrate' + comm_type))

    def get_timeout(self) -> float | None:
        try:
            return float(self.config.get('SERIALCOMMUNICATION', 'timeout'))
        except ValueError:
            return None

    def get_http_port(self) -> int:
        return int(self.config.get('HTTPSERVER', 'port'))

    def get_tol_dist_linesegment(self) -> float:
        return float(self.config.get('DOMAIN_VALUES', 'tol_dist_linesegment'))

    def get_tol_overlap(self) -> float:
        return float(self.config.get('DOMAIN_VALUES', 'tol_overlap'))

    def get_app_name(self) -> str:
        return self.config.get('APPINFO', 'appname')

    def get_app_version(self) -> str:
        return self.config.get('APPINFO', 'version')
