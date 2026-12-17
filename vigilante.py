#!/usr/bin/env python3
"""Servicio vigilante de la llave maestra.

Si esta Raspberry no tiene el control, mantiene el estado de sus relés en
"todo apagado". Así, al devolverle la llave, los relés arrancan apagados.
También inicializa el MCP al arrancar la Raspberry."""
import logging
import signal
import socket
import time

from config import (I2C_BUS, MCP23017_ADDR, RELES, RELES_ACTIVO_EN_BAJO,
                    HABILITACION, HABILITACION_ACTIVA_EN_BAJO, LLAVE)
from io_expander import ComunicacionI2C, ErrorComunicacion, Reles

PERIODO_S = 0.05          # lectura de la llave cada 50 ms
LECTURAS_CONFIRMAR = 3    # 3 lecturas seguidas "sin control" (150 ms) antes de borrar

log = logging.getLogger("vigilante")
_parar = False


def _senal(*_):
    global _parar
    _parar = True


def vigilar(reles: Reles):
    anterior = None
    sin_control_seguidas = 0
    while not _parar:
        control = reles.tengo_control()
        if control != anterior:
            log.info("Llave: %s", "CON control" if control else "sin control")
            anterior = control
        sin_control_seguidas = 0 if control else sin_control_seguidas + 1
        if sin_control_seguidas >= LECTURAS_CONFIRMAR and reles.apagar_si_sin_control():
            log.info("Sin control: estado de los relés borrado (todos apagados).")
        time.sleep(PERIODO_S)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    signal.signal(signal.SIGTERM, _senal)
    signal.signal(signal.SIGINT, _senal)
    log.info("Vigilante iniciado en %s", socket.gethostname())
    while not _parar:                       # reintenta si falla el bus
        try:
            with ComunicacionI2C(I2C_BUS, MCP23017_ADDR) as com:
                reles = Reles(com, RELES, RELES_ACTIVO_EN_BAJO, HABILITACION,
                              HABILITACION_ACTIVA_EN_BAJO, LLAVE)
                log.info("Relés: %s", reles.inicializar())
                vigilar(reles)
        except ErrorComunicacion as e:
            log.warning("Error I2C: %s. Reintentando en 2 s.", e)
            time.sleep(2)
    log.info("Vigilante detenido.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
