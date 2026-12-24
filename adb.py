from language import tr
import re
import shlex
from dataclasses import dataclass
from pathlib import PureWindowsPath
from processes import ADB, Error, Cancelado, comprobar_herramientas

ID = r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+"
EXCLUIDOS = ("com.oculus.", "com.meta.", "com.facebook.")


def validar(nuevo, viejo):
    if (len(nuevo) > 200 or not re.fullmatch(ID, nuevo) or nuevo != nuevo.lower()
            or nuevo == viejo.lower() or PureWindowsPath(nuevo).is_reserved()):
        raise Error(tr('Elige otro ID en minúsculas, con al menos dos segmentos que empiecen por letra. Ejemplo: com.juego.clone'))
    return nuevo


def nombre_seguro(nombre):
    if (not nombre or re.search(r'[\\/:*?"<>|\x00-\x1f]', nombre) or
            nombre.endswith((" ", ".")) or PureWindowsPath(nombre).is_reserved()):
        raise Error(tr('Nombre de archivo incompatible con Windows: {}').format(f'{nombre!r}'))
    return nombre


@dataclass(frozen=True)
class Plan:
    serial: str
    pkg: str
    codigo: str
    apks: tuple
    obb: tuple | None
    datos: bool

    @property
    def casos(self):
        return "  ·  ".join(filter(None, ("CON_OBB" if self.obb else "SOLO_APK",
                                         "DIVIDIDO" if len(self.apks) > 1 else "",
                                         "DATOS_EXTERNOS" if self.datos else "")))


def dispositivos(r):
    comprobar_herramientas()
    out = r.ejecutar([ADB, "devices"])[1]
    result = {}
    for linea in out.splitlines():
        m = re.match(r"^(\S+)\s+(device|offline|unauthorized|recovery|bootloader|sideload|no permissions)\b", linea)
        if m:
            result[m[1]] = m[2]
    return result


def paquetes(texto):
    for line in texto.splitlines():
        if line.startswith("package:"):
            ruta, _, pkg = line[8:].rpartition("=")
            if (ruta.startswith("/") and not ruta.startswith(("/system/", "/product/"))
                    and re.fullmatch(ID, pkg) and not pkg.startswith(EXCLUIDOS)):
                yield pkg, ruta


class Visor:
    def __init__(self, r, serial):
        if not serial or re.search(r"\s", serial):
            raise Error(tr('Selecciona el número de serie del visor.'))
        self.r, self.serial = r, serial

    def adb(self, *args, **kw):
        return self.r.ejecutar([ADB, "-s", self.serial, *args], **kw)

    def shell(self, *args, **kw):
        return self.adb("shell", *(shlex.quote(str(s)) for s in args), **kw)

    def listar(self):
        return sorted(paquetes(self.shell("pm", "list", "packages", "-3", "-f")[1]))

    def version(self, pkg):
        out = self.shell("dumpsys", "package", pkg)[1]
        code = re.search(r"\bversionCode=(\d+)", out)
        name = re.search(r"\bversionName=([^\r\n]+)", out)
        if not code:
            raise Error(tr('No se encontró versionCode para {}. Actualiza la lista.').format(f'{pkg}'))
        return code[1], name[1].strip() if name else code[1]

    def tamano(self, ruta):
        dato = self.shell("stat", "-c", "%s", ruta)[1]
        if not dato.isdigit():
            raise Error(tr('No se pudo leer el tamaño de {}.').format(f'{ruta}'))
        return int(dato)

    def metadatos(self, pkg, ruta):
        try:
            return self.version(pkg)[1], self.tamano(ruta)
        except Cancelado:
            raise
        except Error as exc:
            self.r.escribir(str(exc))
            return tr('Sin datos'), None

    def directorio(self, ruta, solo_contenido=False, nivel=0):
        if nivel > 32:
            raise Error(tr('La carpeta tiene demasiados niveles.'))
        flag = "-lA" if ruta.startswith("/sdcard/Android/data/") and not solo_contenido else "-l"
        rc, out, err = self.shell("ls", flag, ruta, aceptar=True)
        if rc:
            if "no such file or directory" in (err + out).lower() and not (err and out):
                return None
            raise Error(tr('No se pudo inspeccionar {}: {}').format(f'{ruta}', f'{err or out}'))
        filas = [s for s in out.splitlines() if s and not re.fullmatch(r"total\s+\d+", s)]
        if solo_contenido:
            return bool(filas)
        result = []
        for fila in filas:
            m = re.match(r"^[-d]\S+\s+(?:\d+\s+)?\S+\s+\S+\s+(\d+)\s+\d{4}-\d\d-\d\d\s+\d\d:\d\d(?::\d\d)?\s(.+)$", fila)
            if not m:
                raise Error(tr('Listado no admitido (se requieren archivos normales): {}').format(f'{fila}'))
            nombre = nombre_seguro(m[2])
            if fila.startswith("d"):
                hijos = self.directorio(ruta + "/" + nombre, nivel=nivel+1)
                if hijos is None:
                    raise Error(tr('Cambió el contenido de la carpeta. Repite el análisis.'))
                result.extend((nombre + "/" + n,t) for n,t in hijos)
            else:
                result.append((nombre, int(m[1])))
        if len({n.casefold() for n, _ in result}) != len(result):
            raise Error(tr('Dos archivos tienen el mismo nombre en Windows.'))
        return tuple(sorted(result))

    def detectar(self, pkg):
        if not re.fullmatch(ID, pkg) or pkg.startswith(EXCLUIDOS):
            raise Error(tr('Paquete no admitido.'))
        out = self.shell("pm", "path", pkg)[1]
        rutas = [line[8:] for line in out.splitlines() if line.startswith("package:")]
        if not rutas or any(not p.startswith("/") or p.startswith(("/system/", "/product/"))
                            or not p.endswith(".apk") or "/../" in p for p in rutas):
            raise Error(tr('APK no disponible para {}.').format(f'{pkg}'))
        if len(rutas) > 1:
            rutas.sort(key=lambda p: (not p.endswith("/base.apk"), p))
            if not rutas[0].endswith("/base.apk"):
                raise Error(tr('Falta base.apk en el conjunto dividido.'))
            nombres = [nombre_seguro(p.split("/")[-1]).lower() for p in rutas[1:]]
            if len(set(nombres + ["app.apk", "out.apk", "aligned.apk", "firmado.apk", "base.apk"])) != len(nombres) + 5:
                raise Error(tr('Nombres de splits en conflicto.'))
        obb = self.directorio("/sdcard/Android/obb/" + pkg)
        # Android puede crear el directorio incluso para juegos sin expansión.
        expansiones = [n for n, _ in obb or () if n.lower().endswith(".obb")]
        if not expansiones:
            obb = None
        elif not any("/" not in n and not n.lower().startswith("patch.") for n in expansiones):
            raise Error(tr('La carpeta OBB no contiene un archivo principal. Instalación detenida.'))
        datos = self.directorio("/sdcard/Android/data/" + pkg, True)
        return Plan(self.serial, pkg, self.version(pkg)[0], tuple(rutas), obb, bool(datos))
