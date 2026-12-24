from .idioma import tr
"""Copia voluntaria de almacenamiento externo, sin acceder a directorios privados."""
from .adb import nombre_seguro
from .extraccion import verificar, referencia, normal
from .procesos import Error


def carpeta_files(pkg):
    return f"/sdcard/Android/data/{pkg}/files"


def archivos_locales(d,archivos):
    return [d/"Partidas"/ruta for ruta in archivos]


def respaldar(v,plan,d,fase,previstos=None):
    if v.serial!=plan.serial:
        raise Error(tr('Ha cambiado el visor de origen.'))
    origen=carpeta_files(plan.pkg)
    fase(tr('Buscando partidas y archivos externos'),3)
    filas=v.directorio(origen)
    if previstos is not None and filas!=previstos:
        raise Error(tr('El listado de datos externos ha cambiado. Cierra el juego y vuelve a activar la copia de partidas.'))
    if not filas:
        raise Error(tr('No se encontraron archivos accesibles en Android/data del juego, dentro de files. Puede guardar las partidas en privado o en la nube. El original sigue intacto.'))
    base=d/"Partidas"
    base.mkdir()
    for i,(ruta,tam) in enumerate(filas,1):
        v.r.comprobar()
        archivo=base.joinpath(*(nombre_seguro(n) for n in ruta.split("/")))
        archivo.parent.mkdir(parents=True,exist_ok=True)
        if archivo.exists() or not archivo.resolve().is_relative_to(base.resolve()):
            raise Error(tr('Ruta de partida repetida o no admitida.'))
        fase(tr('Copiando datos externos · {} de {}').format(f'{i}', f'{len(filas)}'),3+2*i/len(filas))
        remoto=origen+"/"+ruta
        v.adb("pull",remoto,archivo,segundos=900)
        verificar(v,remoto,archivo,tam)
    v.r.escribir(tr('Respaldo verificado de {} archivos externos en {}.').format(f'{len(filas)}', f'{base}'))
    return [n for n,_ in filas]


def comparar(v,remoto,archivo,existente=False):
    if not archivo.is_file() or not normal(archivo):
        raise Error(tr('La copia local de {} no está disponible.').format(f'{archivo.name}'))
    esperado,local=referencia(v,remoto,archivo)
    if existente and isinstance(esperado,int):
        raise Error(tr('No se puede confirmar el contenido de un archivo ya existente. Se conserva sin cambios.'))
    return esperado==local()


def comprobar_origen(v,res):
    base=carpeta_files(res.plan.pkg)
    filas=dict(v.directorio(base) or [])
    if set(filas)!=set(res.partidas):
        raise Error(tr('Cambiaron los archivos de origen. Cierra el juego y vuelve a preparar el clon.'))
    for rel in res.partidas:
        archivo=res.carpeta/"Partidas"/rel
        if archivo.stat().st_size!=filas[rel] or not comparar(v,base+"/"+rel,archivo):
            raise Error(tr('Los datos del juego cambiaron después de la copia. Repite la preparación con el juego cerrado.'))


def pendientes(v,res,pkg):
    base=carpeta_files(pkg)
    remotos=dict(v.directorio(base) or [])
    nuevos=[]
    for rel in res.partidas:
        archivo=res.carpeta/"Partidas"/rel
        if rel not in remotos:
            nuevos.append(rel)
        elif archivo.stat().st_size!=remotos[rel] or not comparar(v,base+"/"+rel,archivo,True):
            raise Error(tr('El destino ya tiene datos diferentes. No se sobrescribirán. Usa otro ID o desactiva la copia de partidas.'))
    return nuevos


def transferir(v,res,pkg,fase):
    base=carpeta_files(pkg)
    nuevos=pendientes(v,res,pkg)
    for i,rel in enumerate(nuevos,1):
        v.r.comprobar()
        archivo=res.carpeta/"Partidas"/rel
        destino=base+"/"+rel
        fase(tr('Transfiriendo archivos externos · {} de {}').format(f'{i}', f'{len(nuevos)}'),97+2*i/len(nuevos))
        v.shell("mkdir","-p",destino.rsplit("/",1)[0])
        v.adb("push",archivo,destino,segundos=900)
        if not comparar(v,destino,archivo):
            raise Error(tr('El archivo {} no se copió correctamente. Se conserva el respaldo local.').format(f'{rel}'))
    v.r.escribir(tr('{} archivos externos verificados en {}. Comprueba el progreso dentro del juego.').format(f'{len(res.partidas)}', f'{pkg}'))
