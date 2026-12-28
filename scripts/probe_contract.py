"""Typed geometry-only outcomes; both exceptions preserve old ValueError API."""
class ProfileMismatch(ValueError):
    """Observed nominal geometry contradicts an explicit profile condition."""

class ProfileUnsupported(ValueError):
    """Representation, orientation, range or CAD reconstruction is unsupported."""

class ProbeSourceChanged(ValueError):
    """Input bytes changed during the measured geometry gate."""
