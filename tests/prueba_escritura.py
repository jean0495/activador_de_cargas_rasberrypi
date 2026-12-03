"""Prueba de la etapa 2: parpadeo de PA0 y barrido del puerto A."""
import sys
import time
from config import I2C_BUS, MCP23017_ADDR
from io_expander import ComunicacionI2C, ErrorComunicacion, Escritura
from io_expander import registros as reg


def main() -> int:
    try:
        with ComunicacionI2C(I2C_BUS, MCP23017_ADDR) as com:
            esc = Escritura(com)
            try:
                esc.apagar_puerto("A")            # latch en 0 antes de activar salidas
                esc.configurar_puerto("A", 0x00)  # PA0–PA7 como salidas
                print(f"IODIRA = 0x{com.leer_registro(reg.IODIRA):02X} (esperado 0x00)")

                print("Parpadeo de PA0 (5 veces)...")
                for _ in range(5):
                    esc.escribir_pin("A", 0, True)
                    time.sleep(0.5)
                    esc.escribir_pin("A", 0, False)
                    time.sleep(0.5)

                print("Barrido PA0 → PA7:")
                for pin in range(8):
                    esc.escribir_puerto("A", 1 << pin)
                    print(f"  OLATA = 0b{com.leer_registro(reg.OLATA):08b}")
                    time.sleep(0.3)
            finally:
                esc.apagar_puerto("A")
                esc.configurar_puerto("A", 0xFF)  # volver a entradas (estado seguro)
                print("Puerto A restaurado a entradas.")
    except ErrorComunicacion as e:
        print("Error:", e)
        return 1
    except KeyboardInterrupt:
        print("\nInterrumpido por el usuario.")
        return 1

    print("Escritura OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
