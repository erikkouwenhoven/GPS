import asyncio
import logging
import serial_asyncio
from serial.serialutil import SerialException
from Utils.settings import Settings


class AsyncSerialConnector:
    def __init__(self, port, baudrate):
        self.port = port
        self.baudrate = baudrate
        self.reader: asyncio.StreamReader | None = None
        self.writer: asyncio.StreamWriter | None = None
        self.is_running: bool = False

    async def connect(self):
        """Establishes an asynchronous connection to the serial port."""
        logging.debug(f"Connecting to {self.port} at {self.baudrate} baud...")
        # open_serial_connection creates an asyncio StreamReader and StreamWriter
        try:
            self.reader, self.writer = await serial_asyncio.open_serial_connection(
                url=self.port,
                baudrate=self.baudrate
            )
            self.is_running = True
            logging.debug(f"Connector: {self.reader}, {self.writer} connected successfully")
        except SerialException as e:
            logging.error(f"Error connecting to {self.port}: {e}")

    async def read_messages(self, message_callback):
        """Asynchronously reads data line-by-line and triggers a callback function."""
        buffer = bytearray()
        delimiter = b"\n"

        while self.is_running:
            try:
                chunk = await asyncio.wait_for(self.reader.read(128), timeout=Settings().get_timeout())
                if not chunk:
                    break
                buffer.extend(chunk)

                while delimiter in buffer:
                    line, _, buffer = buffer.partition(delimiter)
                    if line:
                        await message_callback(bytes(line))

            except asyncio.TimeoutError:
                # No new data arrived within timeout; loop around to re-check self.is_running
                continue
            except asyncio.CancelledError:
                break
            except Exception as e:
                logging.error(f"Error reading serial data: {e}")
                await asyncio.sleep(1)

    async def write_message(self, line_bytes: bytes):
        """Asynchronously writes data line-by-line and triggers a callback function."""
        if self.is_running:
            try:
                # Execution yields here until a complete NMEA sentence ending in \n arrives
                self.writer.write(line_bytes)
                await self.writer.drain()
            except asyncio.CancelledError:
                pass
            except Exception as e:
                logging.error(f"Error writing serial data: {e}")
                await asyncio.sleep(1)  # Simple retry backoff

    async def close(self):
        """Gracefully closes the connection."""
        self.is_running = False
        if self.writer:
            self.writer.close()
            await self.writer.wait_closed()
        logging.info("Serial connection closed.")
