"""

Cozmo protocol client and high-level API.

``pycozmo/client_upstream.py`` is upstream's client module, kept verbatim so that upstream changes to it rebase without
conflicts. This package composes the ``Client`` class from it and the fork's mixins, one module per theme of the fork
(see FORK.md).

"""

from ..client_upstream import Client as UpstreamClient


__all__ = [
    "Client",
]


class Client(
        UpstreamClient):
    """ Cozmo protocol client and high-level API class. """
