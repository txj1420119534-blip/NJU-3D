"""Envelope selection by catalogue type."""
from lanterns import zheng, physics, astronomy, bell

def envelope(g,t,b):
    return {'lecture':zheng,'physics':physics,'observatory':astronomy,'chapel':bell}[b['family']](g,t,b)
