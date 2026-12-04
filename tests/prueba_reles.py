"""Prueba de relés con llave maestra: secuencia y todos juntos (SIN cargas)."""
import sys
import time
from config import (I2C_BUS, MCP23017_ADDR, RELES, RELES_ACTIVO_EN_BAJO,
                    HABILITACION, HABILITACION_ACTIVA_EN_BAJO, LLAVE)
from io_expander import ComunicacionI2C, ErrorComunicacion, Reles


def mostrar(reles: Reles):
    print("  " + "  ".join(f"R{n}:{'ON' if e else '--'}" for n, e in reles.estados().items()))


def main() -> int:
    try:
        with ComunicacionI2C(I2C_BUS, MCP23017_ADDR) as com:
            reles = Reles(com, RELES, RELES_ACTIVO_EN_BAJO, HABILITACION,
                          HABILITACION_ACTIVA_EN_BAJO, LLAVE)
            print("Relés:", reles.inicializar())
            if not reles.tengo_control():
                print("Sin control: pon la llave en la posición de esta Raspberry y repite.")
                return 1
            try:
                reles.apagar_todos()
                print("Secuencia uno por uno...")
                for n in reles.numeros():
                    reles.encender(n)
                    mostrar(reles)
                    time.sleep(0.7)
                    reles.apagar(n)
                print("Todos encendidos 2 s...")
                reles.fijar_todos(True)
                mostrar(reles)
                time.sleep(2)
                reles.apagar_todos()
                mostrar(reles)
            finally:
                reles.apagar_todos()
                print("Relés apagados.")
    except ErrorComunicacion as e:
        print("Error:", e)
        return 1
    except KeyboardInterrupt:
        print("\nInterrumpido por el usuario.")
        return 1
    print("Relés OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
