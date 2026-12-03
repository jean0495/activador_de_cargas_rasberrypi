"""Prueba de la etapa 3: leer PB0 (pulsador) y reflejarlo en PA0 (LED)."""
import sys
import time
from config import I2C_BUS, MCP23017_ADDR
from io_expander import ComunicacionI2C, ErrorComunicacion, Escritura, Lectura

DURACION_S = 20     # tiempo de la prueba
PERIODO_S = 0.02    # muestreo cada 20 ms


def main() -> int:
    try:
        with ComunicacionI2C(I2C_BUS, MCP23017_ADDR) as com:
            esc = Escritura(com)
            lec = Lectura(com)
            try:
                # Puerto B: entradas con pull-ups
                esc.configurar_puerto("B", 0xFF)
                lec.configurar_pullups("B", 0xFF)
                valor = lec.leer_puerto("B")
                print(f"GPIOB en reposo = 0x{valor:02X} = 0b{valor:08b} (esperado 0xFF)")

                # PA0 como salida para el LED
                esc.apagar_puerto("A")
                esc.configurar_pin("A", 0, "salida")

                print(f"Presiona el pulsador en PB0 ({DURACION_S} s, Ctrl+C para salir)...")
                anterior = lec.leer_pin("B", 0)
                candidato = anterior
                fin = time.monotonic() + DURACION_S

                while time.monotonic() < fin:
                    actual = lec.leer_pin("B", 0)
                    # Antirrebote: dos lecturas iguales seguidas confirman el cambio
                    if actual == candidato and actual != anterior:
                        anterior = actual
                        presionado = not actual          # activo en bajo
                        esc.escribir_pin("A", 0, presionado)
                        estado = "PRESIONADO" if presionado else "suelto    "
                        print(f"  PB0 {estado} | GPIOB = 0b{lec.leer_puerto('B'):08b}")
                    candidato = actual
                    time.sleep(PERIODO_S)
            finally:
                esc.apagar_puerto("A")
                esc.configurar_puerto("A", 0xFF)
                lec.configurar_pullups("B", 0x00)
                print("Puertos restaurados al estado por defecto.")
    except ErrorComunicacion as e:
        print("Error:", e)
        return 1
    except KeyboardInterrupt:
        print("\nInterrumpido por el usuario.")
        return 1

    print("Lectura OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
