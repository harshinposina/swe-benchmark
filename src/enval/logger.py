import logging
import re

from .common import bcolors
from .config import Settings


class MultiLineFormatter(logging.Formatter):
    COLORS = {
        logging.DEBUG: bcolors.OKBLUE,
        logging.INFO: bcolors.OKCYAN,
        logging.WARNING: bcolors.WARNING,
        logging.ERROR: bcolors.FAIL,
        logging.CRITICAL: bcolors.HEADER,
    }

    def format(self, record):
        timestamp = self.formatTime(record, self.datefmt)
        level = record.levelname
        message = record.getMessage()

        color = self.COLORS.get(record.levelno, bcolors.ENDC)

        lines = message.split('\n')
        formatted_lines = []

        formatted_lines.append(
            f'{timestamp} - {color}{bcolors.BOLD}{level}{bcolors.ENDC} - {color}{lines[0]}{bcolors.ENDC}'
        )

        for line in lines[1:]:
            formatted_lines.append(line)

        return '\n'.join(formatted_lines)


class StripAnsiFormatter(logging.Formatter):
    ANSI_ESCAPE = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')

    def format(self, record):
        record.msg = self.ANSI_ESCAPE.sub('', str(record.msg))
        return super().format(record)


def setup_logging(config: Settings):
    log_level = logging.DEBUG if config.debug else logging.INFO

    console_handler = logging.StreamHandler()
    formatter = MultiLineFormatter(
        fmt='%(asctime)s - %(levelname)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(formatter)

    file_handler = logging.FileHandler('validate.log', mode='w')
    file_formatter = StripAnsiFormatter(
        fmt='%(asctime)s - %(levelname)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_formatter)

    logging.basicConfig(
        level=log_level,
        handlers=[
            console_handler,
            file_handler,
        ],
    )
