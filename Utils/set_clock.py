import os
import time
import logging
from datetime import datetime

def update_time(dt: datetime) -> bool:
    if os.name == 'posix':
        try:
            ts = dt.timestamp()
            time.clock_settime(time.CLOCK_REALTIME, dt.timestamp())
            logging.info(f'Updating time: delta = {ts - time.clock_gettime(time.CLOCK_REALTIME)} s')
            return True
        except Exception as e:
            logging.error(f'Time Update failed: {e}')
    else:
        logging.info(f'Skipping Updating time, OS is {os.name}')
    return False
