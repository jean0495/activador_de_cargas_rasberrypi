"""Prueba de la llave maestra: muestra durante 30 s si esta Raspberry tiene el control."""
import socket
import sys
import time
from config import (I2C_BUS, MCP23017_ADDR, RELES, RELES_ACTIVO_EN_BAJO,
                    HABILITACION, HABILITACION_ACTIVA_EN_BAJO, LLAVE)
from io_expander import ComunicacionI2C, ErrorComunicacion, Reles


def main() -> int:
    try:
        with ComunicacionI2C(I2C_BUS, MCP23017_ADDR) as com:
            reles = Reles(com, RELES, RELES_ACTIVO_EN_BAJO, HABILITACION,
                          HABILITACION_ACTIVA_EN_BAJO, LLAVE)
            print("Relés:", reles.inicializar())
            hab = reles.habilitado()
            print(f"/G1 (PB7): {'habilitado' if hab else 'deshabilitado'}")
            print(f"[{socket.gethostname()}] Mueve la llave por sus 3 posiciones "
                  "(30 s, Ctrl+C para salir)")
            anterior = None
            fin = time.monotonic() + 30
            while time.monotonic() < fin:
                control = reles.tengo_control()
                if control != anterior:
                    estado = "CON control" if control else "sin control"
                    print(f"  {time.strftime('%H:%M:%S')}  {estado}")
                    anterior = control
                time.sleep(0.05)
    except ErrorComunicacion as e:
        print("Error:", e)
        return 1
    except KeyboardInterrupt:
        print("\nInterrumpido por el usuario.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
