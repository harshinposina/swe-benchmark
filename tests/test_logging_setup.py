import sys

from enval.config import Settings
from enval.logger import setup_logging


def test_setup_logging():
    sys.argv = ['enval', '--commit-hash', '40b6bfcb1729b8aa55acc4eeffd7550150dcd37e']
    setup_logging(Settings())
