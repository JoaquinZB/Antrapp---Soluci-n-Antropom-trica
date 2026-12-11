import hashlib
import hmac
import os
import platform
import subprocess
import uuid
from pathlib import Path

# CAMBIA ESTA CLAVE POR UNA FRASE SECRETA SOLO TUYA ANTES DE COMPILAR EL .EXE
CLAVE_MAESTRA = "doritoantrapp2026"

_CACHE_ID_EQUIPO: str | None = None


def obtener_id_equipo() -> str:
    """Obtiene un identificador estable del PC Windows (sin lanzar ventanas de consola)."""
    global _CACHE_ID_EQUIPO
    if _CACHE_ID_EQUIPO is not None:
        return _CACHE_ID_EQUIPO

    bruto = ""
    if platform.system() == "Windows":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Cryptography",
            ) as clave:
                valor, _ = winreg.QueryValueEx(clave, "MachineGuid")
                bruto = str(valor).strip()
        except Exception:
            try:
                salida = subprocess.check_output(
                    [
                        "reg",
                        "query",
                        r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Cryptography",
                        "/v",
                        "MachineGuid",
                    ],
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                    stderr=subprocess.DEVNULL,
                    text=True,
                )
                for linea in salida.splitlines():
                    if "MachineGuid" in linea:
                        bruto = linea.split()[-1].strip()
                        break
            except Exception:
                bruto = ""

    if not bruto:
        bruto = f"{platform.node()}-{uuid.getnode()}"

    digest = hashlib.sha256(bruto.encode("utf-8")).hexdigest().upper()
    # Formato legible tipo: A4F9-88C1-3D20-9B7E
    _CACHE_ID_EQUIPO = f"{digest[:4]}-{digest[4:8]}-{digest[8:12]}-{digest[12:16]}"
    return _CACHE_ID_EQUIPO


def generar_serial_para_equipo(id_equipo: str) -> str:
    """Genera la clave de activación válida para un ID de equipo específico."""
    limpio = id_equipo.strip().upper()
    firma = hmac.new(
        CLAVE_MAESTRA.encode("utf-8"),
        limpio.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest().upper()
    return f"ANT-{firma[:4]}-{firma[4:8]}-{firma[8:12]}-{firma[12:16]}"


def validar_serial(serial_ingresado: str, id_equipo: str | None = None) -> bool:
    """Verifica si el serial corresponde al equipo actual."""
    if not serial_ingresado:
        return False
    equipo = id_equipo or obtener_id_equipo()
    esperado = generar_serial_para_equipo(equipo)
    return hmac.compare_digest(serial_ingresado.strip().upper(), esperado)


def guardar_licencia(ruta_archivo: Path, serial: str) -> bool:
    """Valida y persiste el serial en disco."""
    if not validar_serial(serial):
        return False
    ruta_archivo.parent.mkdir(parents=True, exist_ok=True)
    ruta_archivo.write_text(serial.strip().upper(), encoding="utf-8")
    return True


def licencia_activa(ruta_archivo: Path) -> bool:
    """Comprueba si existe una licencia válida guardada para este PC."""
    if not ruta_archivo.exists():
        return False
    try:
        serial = ruta_archivo.read_text(encoding="utf-8").strip()
        return validar_serial(serial)
    except Exception:
        return False