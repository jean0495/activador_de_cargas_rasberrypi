"""Configuración global del proyecto."""
I2C_BUS = 1             # /dev/i2c-1 en Raspberry Pi 3
MCP23017_ADDR = 0x27    # Dirección por defecto (DIP switch en alto)

# --- Relés ---
# Relé -> (puerto, pin) del MCP de escritura. Relés 1–8 por el chip 1 (74LS541).
RELES = {n: ("A", n - 1) for n in range(1, 9)}
# Relés 9–13 por el chip 2, cuando se conecten:
# RELES.update({n: ("B", n - 9) for n in range(9, 14)})
RELES_ACTIVO_EN_BAJO = True
