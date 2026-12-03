"""Módulo de lectura: entradas, pull-ups y estado de registros del MCP23017."""
from .comunicacion import ComunicacionI2C
from .registros import PUERTOS
from .utilidades import validar_puerto, validar_pin, validar_byte, modificar_bit


class Lectura:
    def __init__(self, com: ComunicacionI2C):
        self.com = com

    # --- Configuración de entradas ---
    def configurar_pullups(self, puerto: str, mascara: int):
        """Máscara GPPU: bit en 1 = pull-up interna (~100 kΩ) activa."""
        p = validar_puerto(puerto)
        self.com.escribir_registro(PUERTOS[p]["GPPU"], validar_byte(mascara))

    def configurar_pullup_pin(self, puerto: str, pin: int, activar: bool = True):
        p = validar_puerto(puerto)
        modificar_bit(self.com, PUERTOS[p]["GPPU"], validar_pin(pin), activar)

    def configurar_polaridad(self, puerto: str, mascara: int):
        """Máscara IPOL: bit en 1 = la lectura de ese pin se invierte."""
        p = validar_puerto(puerto)
        self.com.escribir_registro(PUERTOS[p]["IPOL"], validar_byte(mascara))

    # --- Lecturas ---
    def leer_puerto(self, puerto: str) -> int:
        """Nivel lógico real de los 8 pines (registro GPIO)."""
        p = validar_puerto(puerto)
        return self.com.leer_registro(PUERTOS[p]["GPIO"])

    def leer_pin(self, puerto: str, pin: int) -> bool:
        pin = validar_pin(pin)
        return bool((self.leer_puerto(puerto) >> pin) & 1)

    def leer_salidas(self, puerto: str) -> int:
        """Valor ordenado a las salidas (registro OLAT)."""
        p = validar_puerto(puerto)
        return self.com.leer_registro(PUERTOS[p]["OLAT"])

    def leer_estado(self, puerto: str) -> dict:
        """Todos los registros del puerto, útil para diagnóstico."""
        p = validar_puerto(puerto)
        return {nombre: self.com.leer_registro(reg)
                for nombre, reg in PUERTOS[p].items()}
