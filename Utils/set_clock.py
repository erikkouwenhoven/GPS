import os
import time
import logging
from datetime import datetime

def update_time(dt: datetime):
    if os.name == 'posix':
        logging.info('Updating time')
        time.clock_settime(time.CLOCK_REALTIME, dt.timestamp())
    else:
        logging.info(f'Skipping Updating time, OS is {os.name}')
