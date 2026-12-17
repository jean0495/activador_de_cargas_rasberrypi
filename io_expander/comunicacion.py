"""Capa de comunicación I2C con el MCP23017."""
import fcntl
import os
from contextlib import contextmanager

from smbus2 import SMBus

RUTA_BLOQUEO = "/tmp/proyecto_io_i2c.lock"


class ErrorComunicacion(Exception):
    """Fallo de comunicación en el bus I2C."""


class ComunicacionI2C:
    def __init__(self, bus: int = 1, direccion: int = 0x27):
        self.bus_num = bus
        self.direccion = direccion
        self._bus = None
        self._fd_bloqueo = None
        self._nivel_bloqueo = 0

    # --- Ciclo de vida ---
    def abrir(self):
        if self._bus is None:
            try:
                self._bus = SMBus(self.bus_num)
            except (FileNotFoundError, PermissionError) as e:
                raise ErrorComunicacion(
                    f"No se pudo abrir /dev/i2c-{self.bus_num}: {e}") from e
        if self._fd_bloqueo is None:
            try:
                self._fd_bloqueo = os.open(RUTA_BLOQUEO, os.O_CREAT | os.O_RDWR, 0o666)
            except PermissionError:
                self._fd_bloqueo = os.open(RUTA_BLOQUEO, os.O_RDONLY)

    def cerrar(self):
        if self._bus is not None:
            self._bus.close()
            self._bus = None
        if self._fd_bloqueo is not None:
            os.close(self._fd_bloqueo)
            self._fd_bloqueo = None

    def __enter__(self):
        self.abrir()
        return self

    def __exit__(self, *exc):
        self.cerrar()

    # --- Bloqueo entre procesos (consola, vigilante, pruebas) ---
    @contextmanager
    def bloqueo(self):
        """Exclusión entre procesos para operaciones de leer-modificar-escribir.
        Es reentrante dentro del mismo proceso."""
        if self._fd_bloqueo is None:
            yield
            return
        if self._nivel_bloqueo == 0:
            fcntl.flock(self._fd_bloqueo, fcntl.LOCK_EX)
        self._nivel_bloqueo += 1
        try:
            yield
        finally:
            self._nivel_bloqueo -= 1
            if self._nivel_bloqueo == 0:
                fcntl.flock(self._fd_bloqueo, fcntl.LOCK_UN)

    # --- Acceso a registros ---
    def _verificar(self):
        if self._bus is None:
            raise ErrorComunicacion("Bus no abierto. Llama a abrir() primero.")

    def leer_registro(self, registro: int) -> int:
        self._verificar()
        try:
            return self._bus.read_byte_data(self.direccion, registro)
        except OSError as e:
            raise ErrorComunicacion(
                f"Error leyendo 0x{registro:02X} en 0x{self.direccion:02X}: {e}") from e

    def escribir_registro(self, registro: int, valor: int):
        self._verificar()
        try:
            self._bus.write_byte_data(self.direccion, registro, valor & 0xFF)
        except OSError as e:
            raise ErrorComunicacion(
                f"Error escribiendo 0x{valor:02X} en 0x{registro:02X}: {e}") from e

    def esta_presente(self) -> bool:
        try:
            self.leer_registro(0x00)
            return True
        except ErrorComunicacion:
            return False

    # --- Utilidades ---
    @staticmethod
    def escanear(bus: int = 1) -> list[int]:
        """Devuelve las direcciones I2C que responden en el bus."""
        encontrados = []
        with SMBus(bus) as b:
            for addr in range(0x03, 0x78):
                try:
                    b.read_byte(addr)
                    encontrados.append(addr)
                except OSError:
                    pass
        return encontrados
