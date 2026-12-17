"""Módulo de relés: control por número a través del MCP23017 y el 74LS541.
Habilitación del buffer por /G1 (PB7) y lectura de la llave maestra (PB6)."""
import functools

from .comunicacion import ComunicacionI2C
from .registros import PUERTOS
from .utilidades import validar_puerto, validar_pin, modificar_bit


class SinControl(Exception):
    """La llave maestra no le da el control a esta Raspberry."""


def _atomico(metodo):
    """Ejecuta el método completo con el bus bloqueado para otros procesos."""
    @functools.wraps(metodo)
    def envoltura(self, *args, **kwargs):
        with self.com.bloqueo():
            return metodo(self, *args, **kwargs)
    return envoltura


class Reles:
    def __init__(self, com: ComunicacionI2C, mapa: dict, activo_en_bajo: bool = True,
                 habilitacion: tuple | None = None, habilitacion_activa_en_bajo: bool = True,
                 llave: tuple | None = None):
        self.com = com
        self.activo_en_bajo = activo_en_bajo
        self.hab_en_bajo = habilitacion_activa_en_bajo
        self.mapa = {int(n): (validar_puerto(p), validar_pin(pin))
                     for n, (p, pin) in mapa.items()}
        self.habilitacion = self._pin(habilitacion)
        self.llave = self._pin(llave)
        usados = list(self.mapa.values()) + [x for x in (self.habilitacion, self.llave) if x]
        if len(set(usados)) != len(usados):
            raise ValueError("Hay pines repetidos entre relés, habilitación y llave.")

    # ------------------------------------------------------------ internos
    @staticmethod
    def _pin(par):
        if par is None:
            return None
        p, pin = par
        return validar_puerto(p), validar_pin(pin)

    def _bit(self, par, reg: str) -> bool:
        p, pin = par
        return bool((self.com.leer_registro(PUERTOS[p][reg]) >> pin) & 1)

    def _poner_bit(self, par, reg: str, valor: bool):
        p, pin = par
        modificar_bit(self.com, PUERTOS[p][reg], pin, valor)

    def numeros(self) -> list[int]:
        return sorted(self.mapa)

    def _canal(self, n: int):
        if n not in self.mapa:
            raise ValueError(f"El relé {n} no existe. Disponibles: {self.numeros()}")
        return self.mapa[n]

    def _mascaras(self) -> dict[str, int]:
        m = {}
        for p, pin in self.mapa.values():
            m[p] = m.get(p, 0) | (1 << pin)
        return m

    def _nivel(self, encendido: bool) -> bool:
        return (not encendido) if self.activo_en_bajo else bool(encendido)

    def _a_estado(self, nivel: bool) -> bool:
        return (not nivel) if self.activo_en_bajo else nivel

    def _nivel_hab(self, habilitar: bool) -> bool:
        return (not habilitar) if self.hab_en_bajo else bool(habilitar)

    # ------------------------------------------------------------ llave y habilitación
    def tengo_control(self) -> bool:
        """True si la llave selecciona esta Raspberry (PB6 en 0)."""
        if self.llave is None:
            return True
        return not self._bit(self.llave, "GPIO")

    @_atomico
    def habilitar(self):
        if self.habilitacion:
            self._poner_bit(self.habilitacion, "OLAT", self._nivel_hab(True))

    @_atomico
    def deshabilitar(self):
        if self.habilitacion:
            self._poner_bit(self.habilitacion, "OLAT", self._nivel_hab(False))

    def habilitado(self):
        if self.habilitacion is None:
            return None
        if self._bit(self.habilitacion, "IODIR"):
            return False
        return self._bit(self.habilitacion, "OLAT") == self._nivel_hab(True)

    def estado_sistema(self) -> dict:
        return {"control": self.tengo_control(), "habilitado": self.habilitado()}

    # ------------------------------------------------------------ ciclo de vida
    @_atomico
    def inicializar(self) -> str:
        """Orden seguro: llave como entrada, PB7 deshabilitado, relés apagados como
        salida y, al final, PB7 habilitado. Los pines que ya eran salida conservan su estado."""
        if self.llave:
            self._poner_bit(self.llave, "GPPU", True)
            self._poner_bit(self.llave, "IODIR", True)
        if self.habilitacion and self._bit(self.habilitacion, "IODIR"):
            self._poner_bit(self.habilitacion, "OLAT", self._nivel_hab(False))
            self._poner_bit(self.habilitacion, "IODIR", False)
        hubo_cambios = False
        for p, mascara in self._mascaras().items():
            regs = PUERTOS[p]
            iodir = self.com.leer_registro(regs["IODIR"])
            pendientes = iodir & mascara
            if not pendientes:
                continue
            hubo_cambios = True
            olat = self.com.leer_registro(regs["OLAT"])
            olat = (olat | pendientes) if self.activo_en_bajo else (olat & ~pendientes)
            self.com.escribir_registro(regs["OLAT"], olat & 0xFF)
            self.com.escribir_registro(regs["IODIR"], iodir & ~mascara & 0xFF)
        if not self.tengo_control():
            self.apagar_todos()
        self.habilitar()
        return "inicializados (todos apagados)" if hubo_cambios else "estado conservado"

    @_atomico
    def liberar(self):
        self.deshabilitar()
        self.apagar_todos()
        for p, mascara in self._mascaras().items():
            reg = PUERTOS[p]["IODIR"]
            self.com.escribir_registro(reg, self.com.leer_registro(reg) | mascara)
        if self.habilitacion:
            self._poner_bit(self.habilitacion, "IODIR", True)

    @_atomico
    def apagar_si_sin_control(self) -> bool:
        """Si esta Pi no tiene el control y quedó algún relé guardado como ON,
        lo borra. Devuelve True si borró algo."""
        if self.tengo_control():
            return False
        if any(self.estados().values()):
            self.apagar_todos()
            return True
        return False

    # ------------------------------------------------------------ control individual
    @_atomico
    def fijar(self, n: int, encendido: bool):
        p, pin = self._canal(n)
        if encendido and not self.tengo_control():
            raise SinControl("la llave maestra no selecciona esta Raspberry.")
        if (self.com.leer_registro(PUERTOS[p]["IODIR"]) >> pin) & 1:
            raise ValueError(f"El relé {n} no está inicializado (usa 'reles init').")
        modificar_bit(self.com, PUERTOS[p]["OLAT"], pin, self._nivel(encendido))

    def encender(self, n: int):
        self.fijar(n, True)

    def apagar(self, n: int):
        self.fijar(n, False)

    @_atomico
    def conmutar(self, n: int) -> bool:
        nuevo = not self.estado(n)
        self.fijar(n, nuevo)
        return nuevo

    # ------------------------------------------------------------ control grupal
    @_atomico
    def fijar_todos(self, encendido: bool):
        if encendido and not self.tengo_control():
            raise SinControl("la llave maestra no selecciona esta Raspberry.")
        alto = self._nivel(encendido)
        for p, mascara in self._mascaras().items():
            reg = PUERTOS[p]["OLAT"]
            olat = self.com.leer_registro(reg)
            olat = (olat | mascara) if alto else (olat & ~mascara)
            self.com.escribir_registro(reg, olat & 0xFF)

    def apagar_todos(self):
        self.fijar_todos(False)

    # ------------------------------------------------------------ estado ordenado
    def estado(self, n: int) -> bool:
        p, pin = self._canal(n)
        return self._a_estado(bool((self.com.leer_registro(PUERTOS[p]["OLAT"]) >> pin) & 1))

    def estados(self) -> dict[int, bool]:
        olat = {p: self.com.leer_registro(PUERTOS[p]["OLAT"]) for p in self._mascaras()}
        return {n: self._a_estado(bool((olat[p] >> pin) & 1))
                for n, (p, pin) in sorted(self.mapa.items())}
