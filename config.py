"""Configuración global del proyecto (igual en la Pi 5 y en la Pi 3)."""
I2C_BUS = 1             # /dev/i2c-1
MCP23017_ADDR = 0x27    # cada Pi tiene su propio MCP en su propio bus

# --- Relés ---
# Relé -> (puerto, pin) del MCP. Relés 1–8 por U1 (Pi 5) o U3 (Pi 3).
RELES = {n: ("A", n - 1) for n in range(1, 9)}
# Relés 9–13 por U2 / U4, cuando se conecten:
# RELES.update({n: ("B", n - 9) for n in range(9, 14)})
RELES_ACTIVO_EN_BAJO = True

# --- Habilitación del buffer (/G1) y llave maestra (/G2) ---
HABILITACION = ("B", 7)              # PB7 -> /G1 del buffer (pull-up 10 kΩ a 3.3 V)
HABILITACION_ACTIVA_EN_BAJO = True   # PB7 = 0 habilita el buffer
LLAVE = ("B", 6)                     # PB6 <- /G2 a través del diodo; 0 = la llave selecciona esta Pi
