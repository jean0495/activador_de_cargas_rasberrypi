#!/usr/bin/env python3
"""Consola para controlar el MCP23017 (SG-IO-E017-A) y los relés desde la terminal."""
import cmd
import socket
import sys
import time

from config import (I2C_BUS, MCP23017_ADDR, RELES, RELES_ACTIVO_EN_BAJO,
                    HABILITACION, HABILITACION_ACTIVA_EN_BAJO, LLAVE)
from io_expander import (ComunicacionI2C, ErrorComunicacion, Escritura, Lectura,
                         Reles, SinControl)
from io_expander.registros import PUERTOS

ALIAS_MODO = {"salida": "salida", "out": "salida", "o": "salida",
              "entrada": "entrada", "in": "entrada", "i": "entrada"}


def num(texto: str) -> int:
    """Convierte '255', '0xFF' o '0b11111111' a entero."""
    return int(texto, 0)


def fmt(valor: int) -> str:
    return f"0x{valor:02X}  0b{valor:08b}"


class ConsolaIO(cmd.Cmd):
    prompt = "io> "

    def __init__(self, com: ComunicacionI2C):
        super().__init__()
        self.com = com
        self.esc = Escritura(com)
        self.lec = Lectura(com)
        self.reles = Reles(com, RELES, RELES_ACTIVO_EN_BAJO, HABILITACION,
                           HABILITACION_ACTIVA_EN_BAJO, LLAVE)
        inicio = self.reles.inicializar()
        self.intro = (f"Consola de relés · {socket.gethostname()}\n"
                      f"Relés: {inicio}\n{self._linea_estado()}\n"
                      "'help' lista comandos, 'help <comando>' da detalles, 'salir' termina.")

    # ------------------------------------------------------------ base
    def onecmd(self, linea):
        try:
            return super().onecmd(linea)
        except IndexError:
            print("Faltan argumentos. Usa 'help <comando>'.")
        except SinControl as e:
            print(f"Sin control: {e}")
        except ValueError as e:
            print(f"Argumento inválido: {e}")
        except ErrorComunicacion as e:
            print(f"Error I2C: {e}")
        return False

    def emptyline(self):
        pass

    def default(self, linea):
        print(f"Comando desconocido: '{linea}'. Escribe 'help'.")

    def _linea_estado(self) -> str:
        est = self.reles.estado_sistema()
        control = "SÍ" if est["control"] else "NO (la llave está en otra posición)"
        hab = {True: "sí", False: "no", None: "no configurada"}[est["habilitado"]]
        return f"Llave: control {control} · Habilitación /G1 (PB7): {hab}"

    def _es_entrada(self, puerto: str, pin: int) -> bool:
        iodir = self.com.leer_registro(PUERTOS[puerto.upper()]["IODIR"])
        return bool((iodir >> pin) & 1)

    # ------------------------------------------------------------ relés
    def do_rele(self, arg):
        """rele <n|todos> [on|off|toggle]  → controla un relé o todos
Sin acción muestra el estado. Ej: rele 3 on | rele 3 toggle | rele todos off"""
        a = arg.split()
        objetivo = a[0].lower()
        accion = a[1].lower() if len(a) > 1 else None
        if objetivo == "todos":
            if accion not in ("on", "off"):
                raise ValueError("con 'todos' usa on u off")
            self.reles.fijar_todos(accion == "on")
            print("Todos los relés", "ENCENDIDOS" if accion == "on" else "apagados")
            return
        n = num(objetivo)
        if accion == "on":
            self.reles.encender(n)
        elif accion == "off":
            self.reles.apagar(n)
        elif accion == "toggle":
            self.reles.conmutar(n)
        elif accion is not None:
            raise ValueError("la acción debe ser on, off o toggle")
        print(f"Relé {n}: {'ON' if self.reles.estado(n) else 'off'}")

    def do_reles(self, arg):
        """reles              → estado de relés, llave y habilitación
reles init         → configura los pines (sin encender relés)
reles habilitar    → PB7 habilita /G1 de este lado
reles deshabilitar → PB7 deshabilita /G1 de este lado
reles liberar      → deshabilita, apaga y deja los pines como entrada"""
        sub = arg.strip().lower()
        if sub == "init":
            print("Relés:", self.reles.inicializar())
        elif sub == "habilitar":
            self.reles.habilitar()
        elif sub == "deshabilitar":
            self.reles.deshabilitar()
        elif sub == "liberar":
            self.reles.liberar()
            print("Relés apagados, /G1 deshabilitado y pines liberados.")
        elif sub:
            raise ValueError("opciones: init, habilitar, deshabilitar, liberar")
        print(self._linea_estado())
        print("  ".join(f"R{n}:{'ON' if e else '--'}"
                        for n, e in self.reles.estados().items()))

    # ------------------------------------------------------------ bajo nivel
    def do_dir(self, arg):
        """dir <A|B> <mascara>              → IODIR del puerto (1=entrada, 0=salida)
dir <A|B> <pin> <salida|entrada>  → dirección de un pin
Cuidado: PA0–PA7 son relés, PB6 es la llave y PB7 es /G1."""
        a = arg.split()
        if len(a) == 2:
            self.esc.configurar_puerto(a[0], num(a[1]))
            print(f"IODIR{a[0].upper()} = {fmt(num(a[1]))}")
        elif len(a) == 3:
            modo = ALIAS_MODO.get(a[2].lower())
            if modo is None:
                raise ValueError("el modo debe ser 'salida' o 'entrada'")
            self.esc.configurar_pin(a[0], num(a[1]), modo)
            print(f"P{a[0].upper()}{a[1]} → {modo}")
        else:
            raise IndexError

    def do_pullup(self, arg):
        """pullup <A|B> <mascara>   → pull-ups del puerto (1=activa)
pullup <A|B> <pin> <0|1>  → pull-up de un pin"""
        a = arg.split()
        if len(a) == 2:
            self.lec.configurar_pullups(a[0], num(a[1]))
            print(f"GPPU{a[0].upper()} = {fmt(num(a[1]))}")
        elif len(a) == 3:
            self.lec.configurar_pullup_pin(a[0], num(a[1]), bool(num(a[2])))
            print(f"Pull-up P{a[0].upper()}{a[1]} = {num(a[2])}")
        else:
            raise IndexError

    def do_write(self, arg):
        """write <A|B> <valor>      → escribe el puerto completo (OLAT)
write <A|B> <pin> <0|1>   → escribe un pin"""
        a = arg.split()
        if len(a) == 2:
            self.esc.escribir_puerto(a[0], num(a[1]))
            print(f"OLAT{a[0].upper()} = {fmt(num(a[1]))}")
        elif len(a) == 3:
            pin = num(a[1])
            self.esc.escribir_pin(a[0], pin, bool(num(a[2])))
            print(f"P{a[0].upper()}{pin} = {num(a[2])}")
            if self._es_entrada(a[0], pin):
                print("  Aviso: el pin es entrada; el valor queda en el latch.")
        else:
            raise IndexError

    def do_toggle(self, arg):
        """toggle <A|B> <pin>  → invierte una salida"""
        a = arg.split()
        nuevo = self.esc.alternar_pin(a[0], num(a[1]))
        print(f"P{a[0].upper()}{a[1]} = {int(nuevo)}")

    def do_read(self, arg):
        """read <A|B>        → lee el puerto completo (GPIO)
read <A|B> <pin>  → lee un pin"""
        a = arg.split()
        if len(a) == 1:
            print(f"GPIO{a[0].upper()} = {fmt(self.lec.leer_puerto(a[0]))}")
        elif len(a) == 2:
            print(f"P{a[0].upper()}{a[1]} = {int(self.lec.leer_pin(a[0], num(a[1])))}")
        else:
            raise IndexError

    def do_watch(self, arg):
        """watch <A|B> [segundos]  → muestra cambios del puerto (por defecto 10 s)"""
        a = arg.split()
        puerto = a[0]
        duracion = float(a[1]) if len(a) > 1 else 10.0
        anterior = self.lec.leer_puerto(puerto)
        print(f"Vigilando puerto {puerto.upper()} ({duracion:g} s). Inicial: {fmt(anterior)}")
        fin = time.monotonic() + duracion
        try:
            while time.monotonic() < fin:
                actual = self.lec.leer_puerto(puerto)
                if actual != anterior:
                    cambios = actual ^ anterior
                    pines = [f"P{puerto.upper()}{i}={(actual >> i) & 1}"
                             for i in range(8) if (cambios >> i) & 1]
                    print(f"  {fmt(actual)}   {' '.join(pines)}")
                    anterior = actual
                time.sleep(0.02)
        except KeyboardInterrupt:
            print()
        print("Fin de la vigilancia.")

    # ------------------------------------------------------------ diagnóstico
    def do_estado(self, arg):
        """estado [A|B]  → registros de configuración"""
        puertos = [arg.strip().upper()] if arg.strip() else ["A", "B"]
        for p in puertos:
            print(f"Puerto {p}:")
            for nombre, valor in self.lec.leer_estado(p).items():
                print(f"  {nombre:8s} {fmt(valor)}")

    def do_scan(self, arg):
        """scan  → escanea el bus I2C"""
        encontrados = ComunicacionI2C.escanear(self.com.bus_num)
        print("Dispositivos:", " ".join(f"0x{d:02X}" for d in encontrados) or "ninguno")

    def do_reset(self, arg):
        """reset  → todo como entrada (PB7 deshabilita por la pull-up), latches en 0, sin pull-ups"""
        for p in ("A", "B"):
            self.esc.configurar_puerto(p, 0xFF)   # primero entradas: nada queda forzado
            self.esc.apagar_puerto(p)
            self.lec.configurar_pullups(p, 0x00)
            self.lec.configurar_polaridad(p, 0x00)
        print("MCP23017 restaurado. Usa 'reles init' para volver a configurar los relés.")

    # ------------------------------------------------------------ salida
    def do_salir(self, arg):
        """salir  → cierra la consola"""
        return True

    do_exit = do_salir

    def do_EOF(self, arg):
        print()
        return True


def main() -> int:
    try:
        with ComunicacionI2C(I2C_BUS, MCP23017_ADDR) as com:
            if not com.esta_presente():
                print(f"El MCP23017 no responde en 0x{MCP23017_ADDR:02X}. Revisa conexiones.")
                return 1
            consola = ConsolaIO(com)
            if len(sys.argv) > 1:
                consola.onecmd(" ".join(sys.argv[1:]))
            else:
                try:
                    consola.cmdloop()
                except KeyboardInterrupt:
                    print("\nSaliendo.")
    except ErrorComunicacion as e:
        print("Error:", e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
