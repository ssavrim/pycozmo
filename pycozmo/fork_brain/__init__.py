"""

The fork's companion brain: ``brain.Brain``, its behaviors, and the decision engine of the original application (mood,
needs, choice of behaviors and arbitration of reactions), which Cozmonaute runs without the ``Brain``.

It is separate from upstream's modules of the same names in ``pycozmo``, which are upstream's, unchanged. Unlike
upstream's, this ``Brain`` does not drive unless it is created with ``motion=True``. Nothing is imported here, so that
the decision modules can be used alone.

"""
