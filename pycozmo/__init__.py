"""

PyCozmo - a pure-Python Cozmo robot communication library.

"""

import sys

from .logger import *
from .run import *

from .frame import Frame
from .conn import ROBOT_ADDR
from .client import Client
from .robot import *
from .event import *

from . import exception
from . import util
from . import resources
from . import window
from . import protocol_base
from . import protocol_declaration
from . import protocol_generator
from . import protocol_encoder
from . import protocol_utils
from . import lights
from . import camera
from . import sensors
from . import object
from . import filter
from . import anim
from . import anim_encoder
from . import image_encoder
from . import procedural_face
from . import activity
from . import behavior
from . import emotions
from . import needs
from . import cube_lights
from . import freeplay_engine
from . import audiokinetic
from . import expressions


def __getattr__(name):
    # ``brain`` is lazy: importing the package or a pure engine must not load
    # the session-owning Brain. ``pycozmo.brain`` still works on demand.
    if name == "brain":
        import importlib
        module = importlib.import_module(".brain", __name__)
        globals()["brain"] = module
        return module
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__version__ = "0.9.0"

__all__ = [
    "logger",
    "logger_protocol",
    "logger_robot",

    "Frame",
    "ROBOT_ADDR",
    "Client",

    "setup_basic_logging",
    "connect",
]

if sys.version_info < (3, 11, 0):
    sys.exit("ERROR: PyCozmo requires Python 3.11.0 or newer.")
del sys
