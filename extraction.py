from language import tr
import hashlib
import os
import re
import shutil
import stat
from datetime import datetime
from pathlib import Path
from processes import Error, HOME
from adb import nombre_seguro

MARCA = ".questcloner"
COPIAS = HOME / "Copias"


def carpeta_base(pkg, raiz=COPIAS):
    slug = nombre_seguro(pkg.replace(".", ""))
    if slug.lower() in ("desktop", "escritorio", "programfiles", "windows", "users", "programdata") or "onedrive" in slug.lower():
        raise Error(tr('Ruta de extracción no admitida.'))
    return raiz / slug


def normal(p):
    return not (p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def preparar(pkg, raiz=COPIAS):
    d = carpeta_base(pkg, raiz)
    try:
        if os.path.lexists(d):
            if not normal(d) or not d.is_dir() or not (d / MARCA).is_file() or (d / MARCA).read_text() != pkg:
                raise Error(tr('{} ya existe y no pertenece a esta aplicación. No se modificará.').format(f'{d}'))
            d = d / datetime.now().strftime("copia-%Y%m%d-%H%M%S-%f")
        os.makedirs(d, exist_ok=False)
        (d / MARCA).write_text(pkg)
        return d
    except OSError as e:
        raise Error(tr('No se pudo crear {}. Comprueba los permisos y el espacio en AppData. {}').format(f'{d}', f'{e}')) from e


def validate_backup(d, pkg, raiz):
    base = carpeta_base(pkg, raiz)
    if (not normal(raiz) or not normal(base) or not normal(d) or not (d == base or (d.parent == base and
            re.fullmatch(r"copia-\d{8}-\d{6}-\d{6}", d.name))) or (d / MARCA).read_text() != pkg):
        raise Error(tr('Carpeta no reconocida. Limpieza bloqueada.'))
    return base


def remove_originals(result, root):
    d, plan = result.carpeta, result.plan
    validate_backup(d, plan.pkg, root)
    targets = originales(plan, d) + [d / "framework"]
    if plan.obb:
        targets.append(d / plan.pkg)
    for i in range(len(plan.apks)):
        folder = d if not i else d / "splits" / str(i)
        targets.extend(folder / name for name in ("decoded", "out.apk", "aligned.apk"))
    for path in targets:
        if not path.is_relative_to(d) or ".." in path.parts or path in result.firmados:
            raise Error(tr('Carpeta no reconocida. Limpieza bloqueada.'))
        parent = path
        while parent != d:
            if os.path.lexists(parent) and not normal(parent):
                raise Error(tr('Carpeta no reconocida. Limpieza bloqueada.'))
            parent = parent.parent
    for path in targets:
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink(missing_ok=True)


def limpiar(d, pkg, raiz=COPIAS):
    base = validate_backup(d, pkg, raiz)
    if d == base and any(p.is_dir() for p in d.glob("copia-*")):
        raise Error(tr('Hay otras copias dentro de esta carpeta. Revísalas manualmente antes de limpiar.'))
    shutil.rmtree(d)


def hash_local(r, path, algoritmo="md5"):
    h = hashlib.new(algoritmo)
    with path.open("rb") as f:
        while bloque := f.read(1024 * 1024):
            r.comprobar()
            h.update(bloque)
    return h.hexdigest()


def referencia(v, remoto, local):
    rc, out, err = v.shell("md5sum", remoto, aceptar=True)
    if rc:
        if not re.search(r"md5sum.*(?:not found|inaccessible or not found|unknown command|not installed)|unknown command.*md5sum",
                         err + out, re.I):
            raise Error(tr('No se pudo obtener MD5 de {}: {}').format(f'{remoto}', f'{err or out}'))
        esperado = v.tamano(remoto)
        v.r.escribir(tr('md5sum no disponible. Verificación por tamaño de {}: {} bytes.').format(f'{local.name}', f'{esperado}'))
        comparar = lambda: local.stat().st_size
    else:
        esperado = out.split()[0].lower() if out else ""
        if not re.fullmatch("[0-9a-f]{32}", esperado):
            raise Error(tr('Respuesta MD5 inválida para {}.').format(f'{remoto}'))
        comparar = lambda: hash_local(v.r, local)
    return esperado, comparar


def verificar(v, remoto, local, tam=None):
    esperado, comparar = referencia(v, remoto, local)
    for intento in range(4):
        v.r.comprobar()
        if local.is_file() and normal(local):
            real = comparar()
            v.r.escribir(tr('{} · local {} · visor {}').format(f'{local.name}', f'{real}', f'{esperado}'), False)
            if esperado == real and (tam is None or tam == local.stat().st_size):
                v.r.escribir(tr('Verificado: {}').format(f'{local.name}'))
                return
        if intento < 3:
            v.r.escribir(tr('Verificación fallida. Reintento {}/3 de {}.').format(f'{intento + 1}', f'{local.name}'))
            v.adb("pull", remoto, local, segundos=900)
    raise Error(tr('{} no coincide después de 3 reintentos. Proceso detenido.').format(f'{local.name}'))


def originales(plan, d):
    return [d / ("App.apk" if i == 0 else path.split("/")[-1]) for i, path in enumerate(plan.apks)]


def extraer(v, plan, d, fase):
    if v.serial != plan.serial or v.detectar(plan.pkg) != plan:
        raise Error(tr('El estado del paquete ha cambiado. Selecciónalo de nuevo.'))
    for i, (remoto, local) in enumerate(zip(plan.apks, originales(plan, d))):
        fase(tr('Descargando {}').format(f'{local.name}'), 5 + 25*i/len(plan.apks))
        v.adb("pull", remoto, local, segundos=900)
        fase(tr('Verificando {}').format(f'{local.name}'), 5 + 25*(i+0.5)/len(plan.apks))
        verificar(v, remoto, local)
    if plan.obb:
        fase(tr('Descargando OBB'), 30)
        remote = "/sdcard/Android/obb/" + plan.pkg
        dest = d / plan.pkg
        v.adb("pull", remote, dest, segundos=900)
        if not dest.is_dir() or not normal(dest) or {f.relative_to(dest).as_posix() for f in dest.rglob("*") if f.is_file()} != {n for n, _ in plan.obb}:
            raise Error(tr('El listado OBB descargado no coincide con el plan.'))
        for n, tam in plan.obb:
            fase(tr('Verificando {}').format(f'{n}'), 34)
            verificar(v, remote + "/" + n, dest / n, tam)
    fase(tr('Descargas verificadas'), 38)
