"""Paquete de control del expansor MCP23017 (SG-IO-E017-A)."""
from .comunicacion import ComunicacionI2C, ErrorComunicacion
from .escritura import Escritura
from .lectura import Lectura
from .reles import Reles, SinControl

__all__ = ["ComunicacionI2C", "ErrorComunicacion", "Escritura", "Lectura",
           "Reles", "SinControl"]
