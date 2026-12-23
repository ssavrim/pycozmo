"""

The fork's additions to the protocol declaration.

``pycozmo/protocol_declaration.py`` is upstream's declaration, kept verbatim so that upstream changes rebase without
conflicts. Its last lines pass its ``PROTOCOL`` to ``extend()``, which adds the enumerations, structures and packets
that the fork declares, after upstream's, and applies the fork's changes to upstream's declarations.
``pycozmo/protocol_encoder.py`` is generated from the result with ``python -m pycozmo.tools.protocol_generator``.

"""

from .protocol_ast import Protocol


__all__ = [
    "extend",
]


def extend(protocol: Protocol) -> None:
    """ Add the fork's declarations to upstream's protocol declaration. """
    del protocol
