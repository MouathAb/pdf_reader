"""Source package initialization."""

__version__ = "1.0.0"
__author__ = "PDF Organizer Team"

from . import database
from . import core
from . import ml
from . import ui
from . import utils

__all__ = ['database', 'core', 'ml', 'ui', 'utils']
