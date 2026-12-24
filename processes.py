from language import tr
import os
import hashlib
import tempfile
from functools import lru_cache
import sys
import subprocess as sp
import threading
from datetime import datetime
from pathlib import Path

TOOLS = (Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "tools").resolve()
HOME = Path(os.environ["APPDATA"]) / "QuestCloner"
ADB = TOOLS / "platform-tools/adb.exe"
JAVA = TOOLS / "java/bin/java.exe"
KEYTOOL = TOOLS / "java/bin/keytool.exe"
APKTOOL = TOOLS / "apktool.jar"
ALIGN = TOOLS / "android/zipalign.exe"
AAPT = TOOLS / "android/aapt2.exe"
SIGNER = TOOLS / "android/apksigner.jar"


class Error(Exception):
    pass


class Cancelado(Error):
    pass


def comprobar_herramientas():
    for path in (ADB, JAVA, KEYTOOL, APKTOOL, ALIGN, AAPT, SIGNER,
                 ADB.with_name("AdbWinApi.dll"), ADB.with_name("AdbWinUsbApi.dll")):
        if not path.is_file():
            raise Error(tr('Falta una herramienta incluida: {}. Vuelve a extraer la distribución.').format(f'{path.name}'))


def cache_adb(source, root):
    # The ADB server outlives the one-file launcher. Keep the executable
    # and both DLLs together, versioned by content so updates never overwrite
    # a running server. Check existing files before using them.
    files = ("adb.exe", "AdbWinApi.dll", "AdbWinUsbApi.dll")
    contents = {name: (source / name).read_bytes() for name in files}
    digest = hashlib.sha256()
    for data in contents.values():
        digest.update(hashlib.sha256(data).digest())
    folder = root / digest.hexdigest()[:24]
    root.mkdir(parents=True, exist_ok=True)
    if not folder.exists():
        # Publish a complete set in one rename. Only one launcher wins.
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            staging = Path(tmp) / "platform-tools"
            staging.mkdir()
            for name, data in contents.items():
                (staging / name).write_bytes(data)
            try:
                staging.rename(folder)
            except OSError:
                if not folder.is_dir():
                    raise
    for name, data in contents.items():
        dest = folder / name
        if dest.is_file() and dest.read_bytes() == data:
            continue
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            replacement = Path(tmp) / name
            replacement.write_bytes(data)
            replacement.replace(dest)
    return folder / "adb.exe"


@lru_cache(maxsize=1)
def runtime_adb():
    if not getattr(sys, "frozen", False):
        return ADB
    root = Path(os.environ["LOCALAPPDATA"]) / "QuestCloner" / "platform-tools"
    return cache_adb(ADB.parent, root)


class Ejecutor:
    def __init__(self, avisar=lambda s: None, carpeta=HOME):
        self.home = carpeta
        self.avisar = avisar
        self.stop = threading.Event()
        self.lock = threading.RLock()
        self.proceso = None
        (carpeta / "logs").mkdir(parents=True, exist_ok=True)
        self.log = carpeta / "logs" / (datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".log")

    def escribir(self, mensaje, mostrar=True):
        with self.lock:
            with self.log.open("a", encoding="utf-8", errors="replace") as f:
                f.write(f"[{datetime.now():%H:%M:%S}] {mensaje}\n")
        if mostrar:
            self.avisar(mensaje)

    def cancelar(self):
        self.stop.set()
        with self.lock:
            if self.proceso is not None:
                try:
                    self.proceso.kill()
                except OSError:
                    pass

    def comprobar(self):
        if self.stop.is_set():
            raise Cancelado(tr('Operación cancelada. Se conservan los archivos locales. Comprueba el estado del visor.'))

    def ejecutar(self, args, segundos=30, aceptar=False, variables=None, binario=False):
        args = list(map(str, args))
        if not Path(args[0]).is_absolute():
            raise Error(tr('Se requiere una herramienta incluida con ruta absoluta.'))
        if args[0] == str(ADB):
            self.comprobar()
            try:
                args[0] = str(runtime_adb())
            except OSError as exc:
                raise Error(tr('No se pudo ejecutar {}: {}').format("ADB", str(exc))) from exc
        cmd = sp.list2cmdline(args)
        env = os.environ.copy()
        for k in ("JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS", "JDK_JAVA_OPTIONS", "ADB_SERVER_SOCKET",
                  "ANDROID_ADB_SERVER_ADDRESS", "ANDROID_ADB_SERVER_PORT", "ANDROID_SERIAL"):
            env.pop(k, None)
        env.update(variables or {})
        self.escribir("$ " + cmd, False)
        try:
            with self.lock:
                self.comprobar()
                p = self.proceso = sp.Popen(args, stdin=sp.DEVNULL, stdout=sp.PIPE,
                                            stderr=sp.PIPE, env=env, shell=False,
                                            creationflags=sp.CREATE_NO_WINDOW)
            try:
                out, err = p.communicate(timeout=segundos)
            except sp.TimeoutExpired:
                p.kill()
                out, err = p.communicate()
                self.escribir(((b"" if binario else out) + err).decode("utf-8", "replace"), False)
                raise Error(tr('{} superó el límite de {} s.').format(f'{Path(args[0]).name}', f'{segundos}'))
            if binario:
                self.comprobar()
                mensaje = err.decode("utf-8","replace")
                self.escribir(tr('Salida {} · {} bytes de recursos gráficos\n{}').format(f'{p.returncode}', f'{len(out)}', f'{mensaje}'), False)
                if p.returncode and not aceptar:
                    raise Error(mensaje or tr('Recurso de icono no disponible.'))
                return p.returncode, out, mensaje
            out, err = (b.decode("utf-8", "replace") for b in (out, err))
            self.escribir(tr('Salida {}\n{}\n{}').format(f'{p.returncode}', f'{out}', f'{err}'), False)
            self.comprobar()
            if p.returncode and not aceptar:
                detalle = (err.strip() or out.strip())[:1200]
                raise Error(f"{Path(args[0]).name} ({p.returncode}): {detalle}")
            return p.returncode, out.strip(), err.strip()
        except OSError as exc:
            raise Error(tr('No se pudo ejecutar {}: {}').format(f'{args[0]}', f'{exc}')) from exc
        finally:
            with self.lock:
                self.proceso = None
