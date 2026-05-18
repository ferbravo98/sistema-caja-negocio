"""Paquete principal de caja del negocio.

Exporta componentes principales para uso desde el script principal.
"""
from .database import Database, DB_NAME
from .validation import ValidationError

__all__ = ["Database", "DB_NAME", "ValidationError"]
