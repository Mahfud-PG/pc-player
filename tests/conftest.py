import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pytest
from PyQt6.QtWidgets import QApplication


@pytest.fixture(scope='session')
def app():
    """Satu QApplication untuk seluruh sesi; QApplication kedua membuat proses crash."""
    return QApplication.instance() or QApplication([])
