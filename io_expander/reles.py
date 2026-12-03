"""Módulo de relés: control de relés por número a través del MCP23017 (+ 74LS541)."""
from .comunicacion import ComunicacionI2C
from .registros import PUERTOS
from .utilidades import validar_puerto, validar_pin, modificar_bit


class Reles:
    def __init__(self, com: ComunicacionI2C, mapa: dict, activo_en_bajo: bool = True):
        self.com = com
        self.activo_en_bajo = activo_en_bajo
        self.mapa = {int(n): (validar_puerto(p), validar_pin(pin))
                     for n, (p, pin) in mapa.items()}
        if len(set(self.mapa.values())) != len(self.mapa):
            raise ValueError("Dos relés comparten el mismo pin en el mapa.")

    # --- Internos ---
    def numeros(self) -> list[int]:
        return sorted(self.mapa)

    def _canal(self, n: int):
        if n not in self.mapa:
            raise ValueError(f"El relé {n} no existe. Disponibles: {self.numeros()}")
        return self.mapa[n]

    def _mascaras(self) -> dict[str, int]:
        """Pines usados por relés en cada puerto."""
        m = {}
        for p, pin in self.mapa.values():
            m[p] = m.get(p, 0) | (1 << pin)
        return m

    def _nivel(self, encendido: bool) -> bool:
        """Nivel eléctrico del pin para el estado pedido."""
        return (not encendido) if self.activo_en_bajo else bool(encendido)

    def _a_estado(self, nivel: bool) -> bool:
        return (not nivel) if self.activo_en_bajo else nivel

    # --- Ciclo de vida ---
    def inicializar(self) -> str:
        """Pone los pines de relés como salida SIN encender ninguno.
        Los pines que ya eran salida conservan su estado (reinicio sin saltos)."""
        hubo_cambios = False
        for p, mascara in self._mascaras().items():
            regs = PUERTOS[p]
            iodir = self.com.leer_registro(regs["IODIR"])
            pendientes = iodir & mascara          # pines de relé aún como entrada
            if not pendientes:
                continue
            hubo_cambios = True
            olat = self.com.leer_registro(regs["OLAT"])
            olat = (olat | pendientes) if self.activo_en_bajo else (olat & ~pendientes)
            self.com.escribir_registro(regs["OLAT"], olat & 0xFF)           # 1) apagado
            self.com.escribir_registro(regs["IODIR"], iodir & ~mascara & 0xFF)  # 2) salidas
        return "inicializados (todos apagados)" if hubo_cambios else "estado conservado"

    def liberar(self):
        """Apaga todos y deja los pines como entrada (salidas del MCP en alta impedancia)."""
        self.apagar_todos()
        for p, mascara in self._mascaras().items():
            reg = PUERTOS[p]["IODIR"]
            self.com.escribir_registro(reg, self.com.leer_registro(reg) | mascara)

    # --- Control individual ---
    def fijar(self, n: int, encendido: bool):
        p, pin = self._canal(n)
        if (self.com.leer_registro(PUERTOS[p]["IODIR"]) >> pin) & 1:
            raise ValueError(f"El relé {n} no está inicializado (usa 'reles init').")
        modificar_bit(self.com, PUERTOS[p]["OLAT"], pin, self._nivel(encendido))

    def encender(self, n: int):
        self.fijar(n, True)

    def apagar(self, n: int):
        self.fijar(n, False)

    def conmutar(self, n: int) -> bool:
        nuevo = not self.estado(n)
        self.fijar(n, nuevo)
        return nuevo

    # --- Control grupal (una escritura por puerto: cambian a la vez) ---
    def fijar_todos(self, encendido: bool):
        alto = self._nivel(encendido)
        for p, mascara in self._mascaras().items():
            reg = PUERTOS[p]["OLAT"]
            olat = self.com.leer_registro(reg)
            olat = (olat | mascara) if alto else (olat & ~mascara)
            self.com.escribir_registro(reg, olat & 0xFF)

    def apagar_todos(self):
        self.fijar_todos(False)

    # --- Estado ordenado (lo que el programa mandó; el real vendrá de los auxiliares) ---
    def estado(self, n: int) -> bool:
        p, pin = self._canal(n)
        return self._a_estado(bool((self.com.leer_registro(PUERTOS[p]["OLAT"]) >> pin) & 1))

    def estados(self) -> dict[int, bool]:
        olat = {p: self.com.leer_registro(PUERTOS[p]["OLAT"]) for p in self._mascaras()}
        return {n: self._a_estado(bool((olat[p] >> pin) & 1))
                for n, (p, pin) in sorted(self.mapa.items())}
