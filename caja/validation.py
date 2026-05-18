"""Validaciones y errores para la aplicación de caja."""
from datetime import datetime

TIPOS_VALIDOS = {"Ingreso", "Egreso"}


class ValidationError(ValueError):
    """Error de validación de entrada."""
    pass


def validar_fecha(fecha_texto: str) -> bool:
    try:
        datetime.strptime(fecha_texto, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def normalizar_monto(monto_texto) -> float:
    if isinstance(monto_texto, (int, float)):
        monto = float(monto_texto)
    else:
        monto = float(str(monto_texto).strip().replace(",", "."))

    if monto <= 0:
        raise ValidationError("El monto debe ser un número mayor a 0.")
    return monto


def validar_movimiento(fecha: str, tipo: str, categoria: str, monto) -> float:
    if not validar_fecha(fecha):
        raise ValidationError("La fecha debe estar en formato AAAA-MM-DD.")

    if tipo not in TIPOS_VALIDOS:
        raise ValidationError("El tipo debe ser 'Ingreso' o 'Egreso'.")

    if not categoria or not categoria.strip():
        raise ValidationError("Debe ingresar una categoría.")

    return normalizar_monto(monto)
