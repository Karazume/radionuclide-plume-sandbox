"""Radionuclide Plume Sandbox: an educational steady-state Gaussian-plume model.

Educational demonstration; not a regulatory-grade assessment or emergency-planning tool.
"""

from .errors import PlumeSandboxError, UnsupportedInputError, UnverifiedSourceError
from .plume import PlumeInputs, Status, concentration
from .scenario import Receptor, Scenario

__all__ = [
    "PlumeInputs",
    "PlumeSandboxError",
    "Receptor",
    "Scenario",
    "Status",
    "UnsupportedInputError",
    "UnverifiedSourceError",
    "concentration",
]

__version__ = "0.1.0"
