"""Prueba de la etapa 1: detección y lectura de registros."""
import sys
from config import I2C_BUS, MCP23017_ADDR
from io_expander.comunicacion import ComunicacionI2C, ErrorComunicacion
from io_expander import registros as reg


def main() -> int:
    print(f"Escaneando bus I2C-{I2C_BUS}...")
    encontrados = ComunicacionI2C.escanear(I2C_BUS)
    print("Dispositivos:", [hex(d) for d in encontrados] or "ninguno")

    if MCP23017_ADDR not in encontrados:
        print(f"MCP23017 no encontrado en {hex(MCP23017_ADDR)}")
        return 1

    try:
        with ComunicacionI2C(I2C_BUS, MCP23017_ADDR) as com:
            for nombre, r in (("IODIRA", reg.IODIRA),
                              ("IODIRB", reg.IODIRB),
                              ("IOCON", reg.IOCON)):
                print(f"{nombre:7s} (0x{r:02X}) = 0x{com.leer_registro(r):02X}")
    except ErrorComunicacion as e:
        print("Error:", e)
        return 1

    print("Comunicación OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
