"""Prueba de relés: secuencia uno por uno y todos juntos (SIN cargas conectadas)."""
import sys
import time
from config import I2C_BUS, MCP23017_ADDR, RELES, RELES_ACTIVO_EN_BAJO
from io_expander import ComunicacionI2C, ErrorComunicacion, Reles


def mostrar(reles: Reles):
    print("  " + "  ".join(f"R{n}:{'ON' if e else '--'}"
                           for n, e in reles.estados().items()))


def main() -> int:
    try:
        with ComunicacionI2C(I2C_BUS, MCP23017_ADDR) as com:
            reles = Reles(com, RELES, RELES_ACTIVO_EN_BAJO)
            try:
                print("Relés:", reles.inicializar())
                reles.apagar_todos()
                mostrar(reles)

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
                reles.liberar()
                print("Relés apagados y pines liberados.")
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
