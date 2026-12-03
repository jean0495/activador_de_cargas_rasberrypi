"""Validaciones comunes para los módulos de escritura y lectura."""
from .registros import PUERTOS


def validar_puerto(puerto: str) -> str:
    p = str(puerto).upper()
    if p not in PUERTOS:
        raise ValueError(f"Puerto inválido '{puerto}'. Use 'A' o 'B'.")
    return p


def validar_pin(pin: int) -> int:
    if not isinstance(pin, int) or not 0 <= pin <= 7:
        raise ValueError(f"Pin inválido '{pin}'. Debe estar entre 0 y 7.")
    return pin


def validar_byte(valor: int) -> int:
    if not isinstance(valor, int) or not 0 <= valor <= 0xFF:
        raise ValueError(f"Valor inválido '{valor}'. Debe estar entre 0x00 y 0xFF.")
    return valor


def modificar_bit(com, registro: int, bit: int, valor: bool) -> int:
    """Leer-modificar-escribir un solo bit de un registro."""
    actual = com.leer_registro(registro)
    nuevo = (actual | (1 << bit)) if valor else (actual & ~(1 << bit))
    com.escribir_registro(registro, nuevo & 0xFF)
    return nuevo & 0xFF
