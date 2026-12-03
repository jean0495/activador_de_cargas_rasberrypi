"""Mapa de registros del MCP23017 (modo IOCON.BANK = 0, por defecto)."""

IODIRA   = 0x00  # Dirección puerto A (1 = entrada, 0 = salida)
IODIRB   = 0x01
IPOLA    = 0x02  # Inversión de polaridad de entradas
IPOLB    = 0x03
GPINTENA = 0x04  # Habilitar interrupción por cambio
GPINTENB = 0x05
DEFVALA  = 0x06  # Valor de comparación para interrupción
DEFVALB  = 0x07
INTCONA  = 0x08  # Modo de interrupción (cambio / comparación)
INTCONB  = 0x09
IOCON    = 0x0A  # Configuración general
GPPUA    = 0x0C  # Pull-ups internas (~100 kΩ)
GPPUB    = 0x0D
INTFA    = 0x0E  # Flags de interrupción
INTFB    = 0x0F
INTCAPA  = 0x10  # Captura del puerto al ocurrir la interrupción
INTCAPB  = 0x11
GPIOA    = 0x12  # Lectura del puerto
GPIOB    = 0x13
OLATA    = 0x14  # Latch de salida
OLATB    = 0x15

# Acceso agrupado por puerto, usado por escritura/lectura
PUERTOS = {
    "A": {"IODIR": IODIRA, "IPOL": IPOLA, "GPPU": GPPUA,
          "GPIO": GPIOA, "OLAT": OLATA, "GPINTEN": GPINTENA},
    "B": {"IODIR": IODIRB, "IPOL": IPOLB, "GPPU": GPPUB,
          "GPIO": GPIOB, "OLAT": OLATB, "GPINTEN": GPINTENB},
}
