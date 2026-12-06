import asyncio
import logging
from Algorithms.route_decimator import AsyncRouteDecimator
from Application.model import Model
from Comm.Messages.NMEA_GGA_message import GGAMessage
from Comm.Messages.NMEA_MTW_message import MTWMessage
from Comm.Messages.NMEA_RMC_message import RMCMessage
from Comm.Messages.NMEA_VHW_message import VHWMessage
from Comm.Messages.NMEA_VLW_message import VLWMessage
from Comm.Messages.NMEA_VTG_message import VTGMessage
from Comm.Messages.nmea_sentence import NMEASentence
from Comm.async_serialconnector import AsyncSerialConnector
from Utils.settings import Settings
from WebServer.web_server import WebServer


class Processor:
    """
    Doen:
        RMC message uit elkaar halen
        Model maken met daarin of er een fix is
            en de posities opslaan met timestamp
        Maar eerst voor de test kijken of een VTG message compleet is
    """
    def __init__(self, rs422_connector: AsyncSerialConnector, decimator: AsyncRouteDecimator, model: Model):
        self.rs422_connector = rs422_connector
        self.decimator = decimator
        self.model = model

    async def proc_rs422_line(self, line_bytes: bytes) -> None:
        logging.debug(f"Received RS422 Message: {line_bytes!r}")
        sentence_id = NMEASentence(line_bytes).sentence_id()
        if sentence_id == MTWMessage.SENTENCE_ID:
            mtw_msg = MTWMessage(line_bytes)
            self.model.set_water_temp(mtw_msg.temp_in_celsius)
        elif sentence_id == VLWMessage.SENTENCE_ID:
            vlw_msg = VLWMessage(line_bytes)
            self.model.set_curr_dist_in_nm(vlw_msg.curr_dist_in_nm)
            self.model.set_total_dist_in_nm(vlw_msg.total_dist_in_nm)
        elif sentence_id == VHWMessage.SENTENCE_ID:
            vhw_msg = VHWMessage(line_bytes)
            self.model.set_water_speed_knots(vhw_msg.water_speed_knots)

    async def proc_gps_line(self, line_bytes: bytes) -> None:
        logging.debug(f"Received GPS Message: {line_bytes!r}")
        sentence_id = NMEASentence(line_bytes).sentence_id()
        if sentence_id == RMCMessage.SENTENCE_ID:
            logging.debug(f"Processing RMC: {line_bytes!r}")
            rmc_msg = RMCMessage(line_bytes)
            if rmc_msg.has_fix:
                if fix_datetime := rmc_msg.fix_datetime:
                    self.model.set_fix_datetime(fix_datetime)
                if (speed := rmc_msg.speed_knots) and (location := rmc_msg.location):
                    await self.model.set_reading(speed, location, self.decimator)
                    if vtg_msg := VTGMessage.from_speed(speed):
                        sentence = vtg_msg.msg.sentence
                        await self.rs422_connector.write_message(sentence)
                        logging.debug(f"Wrote {sentence!r}")
        elif sentence_id == GGAMessage.SENTENCE_ID:
            logging.debug(f"Processing GGA: {line_bytes!r}")
            gga_msg = GGAMessage(line_bytes)
            if gga_msg.has_fix:
                self.model.set_num_satellites(gga_msg.num_satellites)
                self.model.set_height(gga_msg.height)
                self.model.set_height_unit(gga_msg.height_unit)
                self.model.set_hor_dilution(gga_msg.hor_dilution)

    async def downstream_processor(self, decimator: AsyncRouteDecimator):
        """Consumes decimated points immediately as they are yielded."""
        async for kept_location in decimator.stream():
            self.model.set_decimated_location(kept_location)



async def main() -> None:
    model = Model()
    # Load parameters from your config.ini / settings.py configuration files
    gps_connector = AsyncSerialConnector(port=Settings().get_serial_port("GPS"), baudrate=Settings().get_baudrate("GPS"))
    rs422_connector = AsyncSerialConnector(port=Settings().get_serial_port("RS422"), baudrate=Settings().get_baudrate("RS422"))
    web_server = WebServer(model)
    decimator = AsyncRouteDecimator(max_queue_size=100)

    try:
        await gps_connector.connect()
        model.set_is_running("GPS", gps_connector.is_running)
        await rs422_connector.connect()
        model.set_is_running("RS422", rs422_connector.is_running)
        await web_server.start_server()

        processor = Processor(rs422_connector, decimator, model)
        asyncio.create_task(rs422_connector.read_messages(processor.proc_rs422_line))
        asyncio.create_task(gps_connector.read_messages(processor.proc_gps_line))
        asyncio.create_task(processor.downstream_processor(decimator))

        # Keep the app active or run your concurrent tasks here (e.g., UI loop)
        while True:
            await asyncio.sleep(3600)  # Keep running indefinitely

    except asyncio.exceptions.CancelledError:
        logging.info("Stopping application...")
    finally:
        await gps_connector.close()
        await rs422_connector.close()
        await decimator.close()
        await web_server.stop_server()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("Application stopped manually.")
