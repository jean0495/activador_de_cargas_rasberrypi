"""Módulo de escritura: dirección de pines y salidas del MCP23017."""
from .comunicacion import ComunicacionI2C
from .registros import PUERTOS
from .utilidades import validar_puerto, validar_pin, validar_byte

MODOS = {"salida": 0, "entrada": 1}


class Escritura:
    def __init__(self, com: ComunicacionI2C):
        self.com = com

    # --- Interno: leer-modificar-escribir un bit ---
    def _modificar_bit(self, registro: int, pin: int, valor_bit: bool) -> int:
        actual = self.com.leer_registro(registro)
        nuevo = actual | (1 << pin) if valor_bit else actual & ~(1 << pin)
        self.com.escribir_registro(registro, nuevo)
        return nuevo & 0xFF

    # --- Dirección de pines ---
    def configurar_puerto(self, puerto: str, mascara: int):
        """Máscara IODIR: bit en 1 = entrada, bit en 0 = salida."""
        p = validar_puerto(puerto)
        self.com.escribir_registro(PUERTOS[p]["IODIR"], validar_byte(mascara))

    def configurar_pin(self, puerto: str, pin: int, modo: str):
        p = validar_puerto(puerto)
        modo = modo.lower()
        if modo not in MODOS:
            raise ValueError(f"Modo inválido '{modo}'. Use 'salida' o 'entrada'.")
        self._modificar_bit(PUERTOS[p]["IODIR"], validar_pin(pin), MODOS[modo])

    # --- Salidas ---
    def escribir_puerto(self, puerto: str, valor: int):
        p = validar_puerto(puerto)
        self.com.escribir_registro(PUERTOS[p]["OLAT"], validar_byte(valor))

    def escribir_pin(self, puerto: str, pin: int, estado: bool):
        p = validar_puerto(puerto)
        self._modificar_bit(PUERTOS[p]["OLAT"], validar_pin(pin), bool(estado))

    def alternar_pin(self, puerto: str, pin: int) -> bool:
        p = validar_puerto(puerto)
        pin = validar_pin(pin)
        actual = self.com.leer_registro(PUERTOS[p]["OLAT"])
        nuevo_estado = not (actual >> pin) & 1
        self._modificar_bit(PUERTOS[p]["OLAT"], pin, nuevo_estado)
        return nuevo_estado

    def apagar_puerto(self, puerto: str):
        self.escribir_puerto(puerto, 0x00)
