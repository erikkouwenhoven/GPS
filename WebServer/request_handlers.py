import os
import logging
from pathlib import Path
from aiohttp import web
from datetime import datetime
from WebServer.HTML.forms import main_form
from Application.GPX.gpx_export import export_gpx
from Utils.settings import Settings


class RequestHandlers:
    def __init__(self, model):
        self.model = model

    async def home(self, request):
        return main_form(r'WebServer/HTML/main.html', self.model)

    async def handle_download_raw(self, request):
        if file_name := RequestHandlers.handle_export(self.model.locations, 'raw'):
            return web.FileResponse(path=file_name, headers={'Content-Disposition': f'attachment; filename="{file_name}"'})
        else:
            return web.Response(text=f"File export ruwe data niet gelukt", status=404)

    async def handle_download_decimated(self, request):
        if file_name := RequestHandlers.handle_export(self.model.decimated_locations):
            return web.FileResponse(path=file_name, headers={'Content-Disposition': f'attachment; filename="{file_name}"'})
        else:
            return web.Response(text=f"File export gedecimeerde data niet gelukt", status=404)

    async def handle_stop(self, request):
        # Voer hier je stop-logica uit

        # Logische return voor een actie: Redirect terug naar de hoofdpagina
        raise web.HTTPFound(location='/')

    async def handle_start(self, request):
        # Voer hier je start-logica uit

        # Logische return voor een actie: Redirect terug naar de hoofdpagina
        raise web.HTTPFound(location='/')

    @staticmethod
    def handle_export(data, name_suffix: str = '') -> str | None:
        """
        Retourneert de lokaal geschreven filenaam bij succes, anders None
        """
        file_path = Path.cwd() / '/'.join(Settings().get_rel_gpx_path().split('.'))
        trip_name = f"trip{datetime.now().strftime("%d%m%y")}{name_suffix}"
        file_name = (file_path / f"{trip_name}.gpx").name
        if not os.path.exists(file_path):
            Path.mkdir(file_path, parents=True)
            logging.info(f"Created new folder {file_path}")
        export_gpx(data, trip_name, file_name)
        if not os.path.exists(file_name):
            return None
        logging.debug(f"Downloading {file_name}")
        return file_name
