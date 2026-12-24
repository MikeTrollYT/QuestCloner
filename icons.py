from language import tr
"""Lee los recursos de la ficha sin instalar servicios ni copiar el APK completo."""
import hashlib
import json
import re
import tempfile
import time
import zipfile
from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QColor, QPainter
from processes import AAPT, Error, Cancelado


def nombre_corto(pkg):
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", pkg.split(".")[-1].replace("_"," ")).strip() or pkg


def titulo(s,pkg):
    limpio = " ".join(s.replace("\\'", "'").split())
    if not limpio or limpio.startswith("@") or limpio == pkg:
        return nombre_corto(pkg)
    return limpio[:128]


def recurso(v,ruta,nombre):
    if not re.fullmatch(r"/[A-Za-z0-9._~+/@=-]+\.apk",ruta):
        raise Error(tr('Ruta de APK no compatible con el extractor de iconos.'))
    if (nombre not in ("AndroidManifest.xml","resources.arsc") and
        not re.fullmatch(r"res/[A-Za-z0-9_./+~-]+\.(?:png|webp|jpg|jpeg|xml)",nombre,re.I)):
        raise Error(tr('Recurso de icono no admitido.'))
    # exec-out se encarga de escapar los argumentos posteriores al ejecutable.
    datos = v.adb("exec-out","unzip","-p",ruta,nombre,binario=True)[1]
    if not datos or datos.startswith(b"unzip:") or len(datos)>32*1024*1024:
        raise Error(tr('Recurso gráfico no disponible.'))
    return datos


def opciones(texto):
    return sorted(((int(d),f) for d,f in re.findall(r"(?m)^application-icon-(\d+):'([^']+)'",texto)),
                  reverse=True)


def mapa_recursos(tabla):
    return {i:b for i,b in re.findall(r"(?ms)^\s*resource (0x[\da-f]+) (.*?)(?=^\s*resource 0x|\Z)",tabla)}


def imagenes(bloque):
    densidades = ["ldpi","mdpi","hdpi","xhdpi","xxhdpi","xxxhdpi"]
    def escala(par):
        return max((i+1 for i,d in enumerate(densidades) if d in par[0]),default=0)
    return [f for _,f in sorted(re.findall(r"\(([^()\r\n]*)\) \(file\) (res/\S+\.(?:png|jpg|jpeg|webp))\b",bloque),
                               key=escala,reverse=True)]


def raster(datos):
    if not datos.startswith((b"\x89PNG",b"\xff\xd8",b"RIFF")):
        return None
    img = QImage.fromData(datos)
    if img.isNull() or img.width()<2 or img.height()<2:
        return None
    return img.scaled(320,320,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)


def adaptativo(v,ruta,apk,nombre):
    r = v.r
    tabla = mapa_recursos(r.ejecutar([AAPT,"dump","resources",apk])[1])
    for bloque in tabla.values():
        if "(file) "+nombre+" " in bloque:
            for archivo in imagenes(bloque)[:2]:
                img=raster(recurso(v,ruta,archivo))
                if img is not None:
                    return img
    with zipfile.ZipFile(apk,"a") as z:
        z.writestr(nombre,recurso(v,ruta,nombre))
    xml=r.ejecutar([AAPT,"dump","xmltree","--file",nombre,apk])[1]
    capas = dict(re.findall(r"E: (background|foreground)[^\n]*\n\s*A: [^\n]*?drawable\([^)]+\)=@(0x[0-9a-f]+)",xml))
    if "foreground" not in capas:
        return None
    img=QImage(432,432,QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(QColor("#272a40"))
    for tipo in ("background","foreground"):
        contenido=tabla.get(capas.get(tipo),"")
        archivos=imagenes(contenido)
        color=re.search(r"#[a-fA-F0-9]{6,8}\b",contenido)
        if archivos:
            capa=raster(recurso(v,ruta,archivos[0]))
            if capa is None:
                return None
            pintor=QPainter(img)
            pintor.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            pintor.drawImage(img.rect(),capa)
            pintor.end()
        elif tipo=="foreground":
            return None
        elif color:
            img.fill(QColor(color[0]))
    return img.copy(72,72,288,288)


def clave_icono(serial,pkg,ruta,version,tam):
    return hashlib.sha256(repr((serial,pkg,ruta,version,tam)).encode()).hexdigest()


def indice(home,serial,pkg):
    clave=hashlib.sha256(repr((serial,pkg)).encode()).hexdigest()
    return home/"Iconos"/"indice"/(clave+".json")


def leer_local(home,serial,pkg,ruta):
    """Solo usa disco. La ruta devuelta por pm identifica la instalación concreta."""
    try:
        archivo=indice(home,serial,pkg)
        if not archivo.is_file():return None
        meta=json.loads(archivo.read_text("utf-8"))
        if meta["ruta"]!=ruta:return None
        ver,tam=meta["version"],meta["tam"]
        if not isinstance(ver,str) or not isinstance(tam,int) or tam<0:return None
        if not isinstance(meta["nombre"],str) or not meta["nombre"]:return None
        img=None
        if meta["imagen"]:
            png=home/"Iconos"/(clave_icono(serial,pkg,ruta,ver,tam)+".png")
            img=QImage(str(png))
            if img.isNull():return None
        elif time.time()-meta["fecha"]>86400:
            return None
        return ver,tam,meta["nombre"],img
    except (ValueError,TypeError,KeyError,OSError):
        return None


def cargar_ficha(v,pkg,ruta,forzar=False):
    version,tam=v.metadatos(pkg,ruta)
    try:
        nombre,img=ficha(v,pkg,ruta,version,tam,forzar)
    except Cancelado:
        raise
    except (Error,OSError) as exc:
        v.r.escribir(tr('{} · No se pudo obtener el icono. {}').format(f'{pkg}', f'{exc}'),False)
        nombre,img=nombre_corto(pkg),None
    if tam is not None:
        destino=indice(v.r.home,v.serial,pkg)
        try:
            destino.parent.mkdir(parents=True,exist_ok=True)
            data=dict(ruta=ruta,version=version,tam=tam,nombre=nombre,imagen=img is not None,fecha=time.time())
            with tempfile.NamedTemporaryFile("w",dir=destino.parent,encoding="utf-8",delete=False) as f:
                json.dump(data,f)
            Path(f.name).replace(destino)
        except OSError as exc:
            v.r.escribir(tr('No se pudo indexar el icono de {}. {}').format(f'{pkg}', f'{exc}'),False)
    return version,tam,nombre,img


def ficha(v,pkg,ruta,version,tam,forzar=False):
    cache=v.r.home/"Iconos"
    cache.mkdir(parents=True,exist_ok=True)
    llave=clave_icono(v.serial,pkg,ruta,version,tam)
    info=cache/(llave+".json")
    png=cache/(llave+".png")
    if not forzar and info.is_file() and png.is_file():
        try:
            img=QImage(str(png))
            if not img.isNull():
                return json.loads(info.read_text("utf-8"))["nombre"],img
        except (ValueError,KeyError,OSError):
            pass
    nombre=nombre_corto(pkg)
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        apk=Path(tmp)/"recursos.apk"
        with zipfile.ZipFile(apk,"w") as z:
            for item in ("AndroidManifest.xml","resources.arsc"):
                z.writestr(item,recurso(v,ruta,item))
        texto=v.r.ejecutar([AAPT,"dump","badging",apk])[1]
        for idioma in ("-es",""):
            etiqueta=re.search(r"(?m)^application-label"+idioma+r":'(.*)'\s*$",texto)
            if etiqueta:
                nombre=titulo(etiqueta[1],pkg)
                break
        rutas=list(dict.fromkeys(f for _,f in opciones(texto)))
        rutas += re.findall(r"(?m)^application: .*?icon='(res/[^']+)'",texto)
        for archivo in sorted(set(rutas),key=lambda f:(f.endswith(".xml"),rutas.index(f)))[:4]:
            try:
                img=(adaptativo(v,ruta,apk,archivo) if archivo.endswith(".xml")
                     else raster(recurso(v,ruta,archivo)))
                if img is not None:
                    if img.save(str(png),"PNG"):
                        info.write_text(json.dumps({"nombre":nombre}),"utf-8")
                    return nombre,img
            except Cancelado:
                raise
            except Error as exc:
                v.r.escribir(f"{pkg} · {exc}",False)
    return nombre,None
