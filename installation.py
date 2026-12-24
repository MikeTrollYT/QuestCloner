from language import tr
import json
import re
import subprocess as sp
from dataclasses import dataclass, asdict, field
from pathlib import Path
from adb import Plan, validar, paquetes, ID, EXCLUIDOS
from processes import Error, ADB, JAVA, SIGNER
from extraction import extraer, originales, hash_local, verificar, MARCA
from rebuild import reconstruir, copiar_obb, dpapi, procesar_apk
from saves import archivos_locales, respaldar, comprobar_origen, pendientes, transferir, carpeta_files


@dataclass
class Resultado:
    plan: Plan
    nuevo: str
    carpeta: Path
    firmados: list
    obb: list
    huellas: dict
    partidas: list = field(default_factory=list)
    conservar: bool = False

    def originales_obb(self):
        return [self.carpeta / self.plan.pkg / n for n, _ in self.plan.obb or ()]

    def comprobar(self, r, solo_original=False):
        archivos = originales(self.plan, self.carpeta) + self.originales_obb()
        archivos += archivos_locales(self.carpeta,self.partidas)
        if not solo_original:
            archivos += self.firmados + self.obb
        for path in archivos:
            if not path.is_file() or hash_local(r, path, "sha256") != self.huellas.get(str(path)):
                raise Error(tr('Falta o ha cambiado la copia local de {}. Operación detenida.').format(f'{path.name}'))

    def guardar(self, r):
        datos = asdict(self)
        recibos = r.home / "recuperacion"
        recibos.mkdir(exist_ok=True)
        ruta = recibo(r, self.plan.serial)
        tmp = ruta.with_suffix(".tmp")
        tmp.write_bytes(dpapi(json.dumps(datos, default=str).encode(), True))
        tmp.replace(ruta)


def recibo(r, serial):
    import hashlib
    return r.home / "recuperacion" / (hashlib.sha256(serial.encode()).hexdigest() + ".bin")


def recuperar(r, serial):
    ruta = recibo(r, serial)
    if not ruta.is_file():
        return None
    data = json.loads(dpapi(ruta.read_bytes(), False))
    p = Plan(**data["plan"])
    d = Path(data["carpeta"])
    if p.serial != serial or not (d / MARCA).is_file() or not (d / "App.apk").is_file():
        return None
    validar(data["nuevo"],p.pkg)
    return Resultado(p, data["nuevo"], d, list(map(Path, data["firmados"])),
                     list(map(Path, data["obb"])), data["huellas"],
                     data.get("partidas",[]), data.get("conservar",False))


def construir(v, p, nuevo, d, fase, copiar_partidas=False, conservar=False,previstos=None):
    validar(nuevo, p.pkg)
    partidas=respaldar(v,p,d,fase,previstos) if copiar_partidas else []
    extraer(v, p, d, fase)
    firmados = reconstruir(v.r, p, nuevo, d, fase, conservar)
    if p.obb:
        fase(tr('Preparando archivos de expansión'), 77)
    obb = copiar_obb(v.r, p, nuevo, d)
    res = Resultado(p, nuevo, d, firmados, obb, {},partidas,conservar)
    fase(tr('Registrando la integridad de las copias'), 80)
    for path in originales(p,d) + res.originales_obb() + firmados + obb + archivos_locales(d,partidas):
        res.huellas[str(path)] = hash_local(v.r, path, "sha256")
    return res


def comando_install(apks):
    return ["install-multiple" if len(apks)>1 else "install", "-r", *apks]


def simular(v, res):
    def mostrar(*args):
        v.r.escribir(tr('SIMULACIÓN · ') + sp.list2cmdline(list(map(str, [ADB,"-s",v.serial,*args]))))
    if not res.conservar:
        mostrar("uninstall", res.plan.pkg)
    else:
        v.r.escribir(tr('SIMULACIÓN · Se mantiene la aplicación original y sus datos.'))
    mostrar(*comando_install(res.firmados))
    if res.obb:
        ruta = "/sdcard/Android/obb/" + res.nuevo
        mostrar("shell","mkdir","-p",ruta)
        for f in res.obb:
            carpeta = ruta_remota(ruta,f,res.carpeta/res.nuevo)
            if carpeta != ruta:
                mostrar("shell","mkdir","-p",carpeta)
            mostrar("push",f,carpeta+"/")
        mostrar("shell","ls","-l",ruta)
        v.r.escribir(tr('Se comprobarían los tamaños de todos los archivos enviados.'))
    if res.partidas:
        for rel in res.partidas:
            dest=carpeta_files(res.nuevo)+"/"+rel
            mostrar("shell","mkdir","-p",dest.rsplit("/",1)[0])
            mostrar("push",res.carpeta/"Partidas"/rel,dest)
        v.r.escribir(tr('Se comprobarían los archivos externos sin sustituir partidas diferentes.'))


def ruta_remota(ruta, archivo, base):
    parent = archivo.relative_to(base).parent.as_posix()
    return ruta if parent == "." else ruta + "/" + parent


def enviar(v, pkg, archivos, base):
    ruta = "/sdcard/Android/obb/" + pkg
    v.shell("mkdir", "-p", ruta)
    for path in archivos:
        carpeta = ruta_remota(ruta,path,base)
        if carpeta != ruta:
            v.shell("mkdir", "-p", carpeta)
        v.adb("push", path, carpeta + "/", segundos=900)
    remoto = dict(v.directorio(ruta) or ())
    for path in archivos:
        rel = path.relative_to(base).as_posix()
        if remoto.get(rel) != path.stat().st_size:
            raise Error(tr('Fallo de instalación: falta {}/{} o el tamaño no coincide.').format(f'{ruta}', f'{rel}'))
        v.r.escribir(tr('OBB verificado en el visor: {}/{} · {} bytes.').format(f'{ruta}', f'{rel}', f'{remoto[rel]}'))


def ejecutar_cambio(v, *args):
    _, out, err = v.adb(*args, segundos=900 if args[0].startswith("install") else 30)
    if not re.search(r"(?m)^\s*Success\s*$",out+"\n"+err) or "Failure" in out+err:
        raise Error(tr('ADB no confirmó {}: {} {}').format(f'{args[0]}', f'{out}', f'{err}'))


def uninstall_app(v, pkg, expected_path, progress):
    if not re.fullmatch(ID, pkg) or pkg.startswith(EXCLUIDOS):
        raise Error(tr('Paquete no admitido.'))
    progress(tr('Comprobando la aplicación seleccionada…'), 10)
    user = v.shell("am", "get-current-user")[1]
    if not re.fullmatch(r"[0-9]+", user):
        raise Error(tr('No se pudo identificar el perfil activo del visor.'))

    def installed():
        output = v.shell("pm", "list", "packages", "-3", "-f", "--user", user)[1]
        return dict(paquetes(output)).get(pkg)

    path = installed()
    if not path or (expected_path and path != expected_path):
        raise Error(tr('La aplicación ha cambiado o no está en el perfil activo. Pulsa F5 y vuelve a seleccionarla.'))
    progress(tr('Desinstalando {}…').format(pkg), 45)
    _, out, err = v.shell("pm", "uninstall", "--user", user, pkg, segundos=120)
    if "Success" not in out.splitlines() or "Failure" in out + err or installed():
        raise Error(tr('No se pudo confirmar la desinstalación de {}. Pulsa F5 para comprobarlo.').format(pkg))
    registrar(v.r, v.serial, pkg, False)


def ruta_instalada(v, pkg):
    rc, out, err = v.shell("pm","path",pkg,aceptar=True)
    if not out and not err and rc in (0,1):
        return None
    paths = [s[8:] for s in out.splitlines() if s.startswith("package:/")]
    if rc or not paths:
        raise Error(tr('No se pudo confirmar el estado de {}: {}').format(f'{pkg}', f'{err or out}'))
    return next((p for p in paths if p.endswith("/base.apk")), paths[0])


def certificado(r, path):
    out = procesar_apk(r, [JAVA,"-jar",SIGNER,"verify","--print-certs",path])[1]
    firma = re.search(r"certificate SHA-256 digest: ([0-9a-fA-F]+)",out)
    if not firma:
        raise Error(tr('No se pudo identificar la firma de ') + path.name)
    return firma[1]


def comprobar_destino(v, res, para_deshacer=False):
    ruta = ruta_instalada(v, res.nuevo)
    if not ruta:
        return False
    if not ruta.startswith("/data/"):
        raise Error(tr('El ID elegido pertenece a una aplicación protegida.'))
    v.r.escribir(tr('Comprobando la firma de la aplicación que ya usa el ID de destino.'))
    control = v.r.home / "Comprobaciones"
    control.mkdir(exist_ok=True)
    local = control / ("verificar-clon.apk" if para_deshacer else "destino-anterior.apk")
    v.adb("pull",ruta,local,segundos=900)
    verificar(v,ruta,local)
    if hash_local(v.r,res.firmados[0],"sha256") != res.huellas[str(res.firmados[0])]:
        raise Error(tr('Ha cambiado la copia del clon. No se puede verificar la firma de destino.'))
    if certificado(v.r, local) != certificado(v.r, res.firmados[0]):
        raise Error(tr('El ID de destino tiene otra firma. Se ha detenido la operación antes de desinstalar.'))
    return True


def registro(r,serial):
    return recibo(r,serial).with_suffix(".clones.json")


def clones(r,serial):
    try:
        datos=json.loads(registro(r,serial).read_text("utf-8"))
        if isinstance(datos,list):return set(datos)
    except (OSError,ValueError,TypeError):
        pass
    return set()


def registrar(r,serial,pkg,agregar):
    ruta=registro(r,serial)
    ids=clones(r,serial)
    (ids.add if agregar else ids.discard)(pkg)
    try:
        ruta.parent.mkdir(exist_ok=True)
        ruta.write_text(json.dumps(sorted(ids)),"utf-8")
    except OSError as exc:
        r.escribir(str(exc))


def instalar(v, res, fase):
    p = res.plan
    fase(tr('Verificando copias y estado del visor'), 82)
    res.comprobar(v.r)
    if v.serial != p.serial or v.detectar(p.pkg) != p:
        raise Error(tr('El paquete o el visor ha cambiado desde la detección.'))
    firmas = {certificado(v.r, apk) for apk in originales(p, res.carpeta)}
    if len(firmas) != 1:
        raise Error(tr('La copia original contiene firmas distintas.'))
    comprobar_destino(v, res)
    if res.partidas:
        fase(tr('Comprobando partidas de origen y destino'),84)
        pendientes(v,res,res.nuevo)
        comprobar_origen(v,res)
    if not res.conservar:
        res.guardar(v.r)
        fase(tr('Desinstalando el original'), 85)
        ejecutar_cambio(v, "uninstall", p.pkg)
    fase(tr('Instalando el clon'), 90)
    ejecutar_cambio(v, *comando_install(res.firmados))
    if res.conservar:
        res.guardar(v.r)
    if not ruta_instalada(v,res.nuevo):
        raise Error(tr('ADB no encuentra el clon instalado.'))
    registrar(v.r,v.serial,res.nuevo,True)
    if res.obb:
        fase(tr('Enviando y comprobando OBB'), 95)
        enviar(v,res.nuevo,res.obb,res.carpeta/res.nuevo)
    if res.partidas:
        transferir(v,res,res.nuevo,fase)
    fase(tr('Instalación verificada'), 100)


def deshacer(v, res, fase):
    p = res.plan
    if v.serial != p.serial:
        raise Error(tr('Selecciona el visor original.'))
    fase(tr('Verificando copia de recuperación'), 10)
    res.comprobar(v.r, solo_original=True)
    if res.conservar and not ruta_instalada(v,p.pkg):
        raise Error(tr('No se encuentra el original que se conservó. No se quitará el clon.'))
    if not res.conservar and res.partidas:
        pendientes(v,res,p.pkg)
    if comprobar_destino(v,res,True):
        fase(tr('Desinstalando el clon'), 35)
        ejecutar_cambio(v,"uninstall",res.nuevo)
    if not res.conservar:
        fase(tr('Reinstalando el original'), 60)
        ejecutar_cambio(v,*comando_install(originales(p,res.carpeta)))
        if not ruta_instalada(v,p.pkg):
            raise Error(tr('El visor no confirma la reinstalación del original.'))
        if p.obb:
            fase(tr('Restaurando los OBB originales'), 90)
            enviar(v,p.pkg,res.originales_obb(),res.carpeta/p.pkg)
        if res.partidas:
            transferir(v,res,p.pkg,fase)
    registrar(v.r,v.serial,res.nuevo,False)
    ruta = recibo(v.r,v.serial)
    if ruta.exists():
        ruta.unlink()
    fase(tr('Original conservado') if res.conservar else tr('Original reinstalado'),100)
