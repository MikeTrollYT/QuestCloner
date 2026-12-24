from language import tr
import ctypes as ct
import re
import secrets
from xml.dom import minidom
from processes import Error, JAVA, APKTOOL, AAPT, ALIGN, KEYTOOL, SIGNER
from extraction import originales, hash_local
from adb import validar, nombre_seguro


class Blob(ct.Structure):
    _fields_ = [("cbData", ct.c_uint32), ("pbData", ct.c_void_p)]


def dpapi(datos, cifrar):
    buf = ct.create_string_buffer(datos)
    entrada = Blob(len(datos), ct.addressof(buf))
    salida = Blob()
    crypto = ct.windll.crypt32
    fn = crypto.CryptProtectData if cifrar else crypto.CryptUnprotectData
    if not fn(ct.byref(entrada), None, None, None, None, 1, ct.byref(salida)):
        raise Error(tr('Windows no pudo acceder a las credenciales de firma. Usa el mismo perfil que creó la clave.'))
    try:
        return ct.string_at(salida.pbData, salida.cbData)
    finally:
        ct.windll.kernel32.LocalFree(ct.c_void_p(salida.pbData))


def clave(r, nuevo):
    keys = r.home / "keys"
    keys.mkdir(parents=True, exist_ok=True)
    ks = keys / (nuevo + ".p12")
    cred = keys / (nuevo + ".dpapi")
    if ks.exists() and not cred.exists():
        raise Error(tr('Faltan las credenciales de la clave existente. Restaura la copia de keys.'))
    if not cred.exists():
        with cred.open("xb") as f:
            f.write(dpapi(secrets.token_hex(24).encode(), True))
    env = {"QC_CLAVE": dpapi(cred.read_bytes(), False).decode()}
    if not ks.exists():
        r.escribir(tr('Creando clave de firma para ') + nuevo)
        r.ejecutar([KEYTOOL, "-genkeypair", "-noprompt", "-keystore", ks, "-storetype", "PKCS12",
                    "-storepass:env", "QC_CLAVE", "-alias", "clon", "-keyalg", "RSA", "-keysize", "2048",
                    "-validity", "10000", "-dname", "CN=QuestCloner"], variables=env)
    else:
        r.escribir(tr('Reutilizando clave de firma de ') + nuevo)
    return ks, env


def editar(r, dec, viejo, nuevo, conservar=False):
    manifest = dec / "AndroidManifest.xml"
    doc = minidom.parseString(manifest.read_bytes())
    root = doc.documentElement
    if root.getAttribute("package") != viejo:
        raise Error(tr('El ID del manifiesto no coincide con el seleccionado.'))
    root.setAttribute("package", nuevo)
    # Las clases Dalvik siguen en su espacio de nombres original.
    for el in doc.getElementsByTagName("*"):
        if el.tagName in ("application","activity","activity-alias","service","receiver","provider","instrumentation"):
            for attr in ("name", "targetActivity", "parentActivityName", "backupAgent", "appComponentFactory", "manageSpaceActivity"):
                key = "android:" + attr
                val = el.getAttribute(key)
                if val.startswith(".") or (val and "." not in val and not val.startswith("@")):
                    el.setAttribute(key, viejo + ("" if val.startswith(".") else ".") + val)
        if el.tagName == "provider" and el.parentNode.tagName == "application":
            key = "android:authorities"
            value = el.getAttribute(key)
            if value and conservar:
                el.setAttribute(key, value.replace(viejo, nuevo).replace("${applicationId}", nuevo))
        for key in ("android:targetPackage","android:taskAffinity","android:permission",
                    "android:readPermission","android:writePermission","android:process"):
            if viejo in el.getAttribute(key):
                el.setAttribute(key, el.getAttribute(key).replace(viejo, nuevo))
        if el.tagName in ("permission","uses-permission","permission-group","permission-tree"):
            val = el.getAttribute("android:name")
            if val.startswith(viejo + "."):
                el.setAttribute("android:name", nuevo + val[len(viejo):])
    manifest.write_bytes(doc.toxml(encoding="utf-8"))
    yml = dec / "apktool.yml"
    texto = yml.read_text(encoding="utf-8")
    texto = re.sub(r"(?m)^\s*renameManifestPackage:.*\n?", "\n", texto)
    if root.hasAttribute("split") and "  packageId: 0\n" in texto:
        # AAPT2 identifica los splits sin recursos con una tabla de paquete vacía.
        texto = texto.replace("  packageId: 0\n", "  packageId: 127\n")
    texto = re.sub(r"(?m)^  packageName:.*$", "  packageName: "+nuevo, texto)
    yml.write_text(texto.rstrip()+f"\nrenameManifestPackage: {nuevo}\n", encoding="utf-8")
    total = 0
    for archivo in [dec / "res/values/strings.xml", *dec.rglob("*.smali")]:
        r.comprobar()
        if archivo.is_file():
            anterior = archivo.read_bytes()
            n = anterior.count(viejo.encode())
            if n:
                archivo.write_bytes(anterior.replace(viejo.encode(), nuevo.encode()))
                total += n
    return total


def procesar_apk(r, args, **opciones):
    # La duración depende del tamaño del APK y del disco. Cancelar sigue disponible.
    return r.ejecutar(args, segundos=None, **opciones)


def firmar(r, apk, destino, ks, env):
    procesar_apk(r, [JAVA, "-jar", SIGNER, "sign", "--ks", ks, "--ks-key-alias", "clon",
                "--ks-pass", "env:QC_CLAVE", "--key-pass", "env:QC_CLAVE", "--v4-signing-enabled",
                "false", "--out", destino, apk], variables=env)
    salida = procesar_apk(r, [JAVA, "-jar", SIGNER, "verify", "--print-certs", destino])[1]
    firma = re.search(r"certificate SHA-256 digest: ([0-9a-fA-F]+)", salida)
    if not firma:
        raise Error(tr('No se pudo verificar el certificado de ') + destino.name)
    return firma[1]


def identidad(r, apk):
    xml = r.ejecutar([AAPT,"dump","xmltree","--file","AndroidManifest.xml",apk])[1]
    split = re.search(r' A: split="([^"]+)"',xml)
    version = re.search(r':versionCode\([^)]+\)=(\d+)',xml)
    if not version:
        raise Error(tr('No se pudo validar la versión de {}.').format(f'{apk.name}'))
    return version[1],split[1] if split else ""


def reconstruir(r, plan, nuevo, d, fase, conservar=False):
    validar(nuevo, plan.pkg)
    ks, env = clave(r, nuevo)
    total = 0
    certificados = set()
    firmados = []
    fw = d / "framework"
    fw.mkdir()
    for i, apk in enumerate(originales(plan, d)):
        base = d if not i else d / "splits" / str(i)
        base.mkdir(parents=True, exist_ok=True)
        dec, out, aligned = (base / n for n in ("decoded", "out.apk", "aligned.apk"))
        destino = base / (apk.name if i else "firmado.apk")
        pct = lambda parte: 38 + 38*(i+parte)/len(plan.apks)
        fase(tr('Decodificando {}').format(f'{apk.name}'), pct(0))
        procesar_apk(r, [JAVA, "-jar", APKTOOL, "d", "-f", "-p", fw, "-o", dec, apk])
        fase(tr('Actualizando {}').format(f'{apk.name}'), pct(.3))
        cambios = editar(r, dec, plan.pkg, nuevo, conservar)
        total += cambios
        r.escribir(tr('{} · {} sustituciones en smali y strings.xml.').format(f'{apk.name}', f'{cambios}'))
        fase(tr('Reconstruyendo {}').format(f'{apk.name}'), pct(.5))
        procesar_apk(r, [JAVA, "-jar", APKTOOL, "b", dec, "-p", fw, "-o", out, "--aapt", AAPT])
        fase(tr('Alineando y firmando {}').format(f'{apk.name}'), pct(.8))
        procesar_apk(r, [ALIGN, "-p", "-f", "4", out, aligned])
        certificados.add(firmar(r, aligned, destino, ks, env))
        procesar_apk(r, [ALIGN, "-c", "-p", "4", destino])
        if r.ejecutar([AAPT, "dump", "packagename", destino])[1] != nuevo:
            raise Error(tr('El APK firmado contiene un ID diferente al solicitado.'))
        antes = identidad(r,apk)
        if antes != identidad(r,destino) or bool(i) != bool(antes[1]):
            raise Error(tr('Cambió la versión o la identidad del split en {}.').format(f'{apk.name}'))
        firmados.append(destino)
    if len(certificados) != 1:
        raise Error(tr('Las firmas de los splits no coinciden.'))
    r.escribir(tr('Total de sustituciones en código y recursos: {}.').format(f'{total}'))
    return firmados


def copiar_obb(r, plan, nuevo, d):
    if not plan.obb:
        return []
    dest = d / nombre_seguro(nuevo)
    dest.mkdir()
    lista = []
    for nombre, size in plan.obb:
        origen = d / plan.pkg / nombre
        if "/" in nombre:
            final = nombre
        elif nombre.lower().endswith(".obb"):
            tipo = "patch" if nombre.lower().startswith("patch.") else "main"
            final = f"{tipo}.{plan.codigo}.{nuevo}.obb"
        else:
            final = nombre.replace(plan.pkg, nuevo)
        archivo = dest.joinpath(*(nombre_seguro(n) for n in final.split("/")))
        archivo.parent.mkdir(parents=True,exist_ok=True)
        if archivo.exists():
            raise Error(tr('Varios OBB producen el mismo nombre de salida. Se conservan los originales.'))
        with origen.open("rb") as src, archivo.open("xb") as dst:
            while bloque := src.read(1024*1024):
                r.comprobar()
                dst.write(bloque)
        if archivo.stat().st_size != size or hash_local(r, origen) != hash_local(r, archivo):
            raise Error(tr('Error al copiar {}.').format(f'{nombre}'))
        lista.append(archivo)
    if not any(x.name == f"main.{plan.codigo}.{nuevo}.obb" for x in lista):
        raise Error(tr('La carpeta OBB no contiene un archivo principal. Instalación detenida.'))
    return lista
