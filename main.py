import sys
import ctypes
import shutil
import tempfile
import traceback
from PyQt6.QtWidgets import QApplication,QMessageBox
from PyQt6.QtCore import Qt
from questcloner.estilo import tema
from questcloner.galeria import Aplicacion
from pathlib import Path
from questcloner.procesos import Ejecutor, ADB, TOOLS, comprobar_herramientas
from questcloner.interfaz import Ventana
from questcloner.ajustes import Ajustes,componer
from questcloner.adb import Plan
from questcloner.reconstruccion import reconstruir, copiar_obb, clave, hash_local


def autoprueba():
    """Sin conexión a un dispositivo. No utiliza datos ni claves de usuario."""
    informe = Path.cwd() / "QuestCloner-autoprueba.txt"
    with informe.open("w",encoding="utf-8") as f:
        def nota(*args):
            print(*args,file=f,flush=True)
        try:
            comprobar_herramientas()
            with tempfile.TemporaryDirectory() as tmp:
                d = Path(tmp) / "prueba local"
                d.mkdir()
                r = Ejecutor(nota,d/"perfil")
                ui = Ventana(r,iniciar=False)
                ui.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
                ui.show()
                ui.encontrados({"TEST":"unauthorized"})
                if "RSA" not in ui.aviso.text():
                    raise ValueError("Aviso de autorización")
                ui.lista.datos.cargar([Aplicacion("org.demo")])
                ui.filtrar()
                ajustes=Ajustes(ui,"com.estudio.juego","personal",1,False)
                if ajustes.ejemplo.text()!="com.personal.estudio.juego" or ui.windowIcon().isNull():
                    raise ValueError("Ajustes de paquete o logotipo")
                for modo in (True,False):
                    ui.vista(modo,False)
                    app.processEvents()
                    if ui.grab().isNull() or ui.lista.mosaico!=modo:
                        raise ValueError("Fallo al mostrar la biblioteca")
                ui.close()
                r.avisar = nota
                nota("Interfaz Qt, logo, mosaico, lista y ajustes de paquete OK")
                nota(r.ejecutar([ADB,"version"])[1])
                p = Plan("QA","org.demo","42",("/base.apk","/split.es.apk"),(("main.42.org.demo.obb",5),),False)
                nuevo = componer(p.pkg,"personal",1)
                for name in ("App.apk","split.es.apk"):
                    shutil.copyfile(TOOLS/"prueba"/name,d/name)
                (d/p.pkg).mkdir()
                (d/p.pkg/p.obb[0][0]).write_bytes(b"datos")
                for ronda in (1,2):
                    carpeta = d if ronda==1 else d/"segunda"
                    if ronda == 2:
                        carpeta.mkdir()
                        shutil.copyfile(d/"App.apk",carpeta/"App.apk")
                        p = Plan("QA","org.demo","42",("/base.apk",),None,False)
                    apks = reconstruir(r,p,nuevo,carpeta,nota)
                    if len(apks)!=len(p.apks):
                        raise ValueError("APK incompleto")
                    ks = hash_local(r,clave(r,nuevo)[0],"sha256")
                    if ronda==1:
                        original = ks
                        obbs = copiar_obb(r,p,nuevo,carpeta)
                        if obbs[0].name!="main.42.org.personal.demo.obb":
                            raise ValueError("OBB")
                    elif ks!=original:
                        raise ValueError("Cambio de clave")
                nota("OK · interfaz, ADB, base, split, cambio de ID, alineación, firma, OBB y reutilización de clave")
        except Exception:
            nota(traceback.format_exc())
            return 1
    return 0


if __name__ == "__main__":
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("QuestCloner.Windows")
    app=QApplication(sys.argv)
    app.setApplicationName("QuestCloner")
    tema(app)
    if "--autoprueba" in sys.argv:
        sys.exit(autoprueba())
    try:
        ventana=Ventana()
        ventana.show()
        sys.exit(app.exec())
    except Exception as exc:
        QMessageBox.critical(None,"QuestCloner",f"Could not start QuestCloner.\n{exc}")
        sys.exit(1)
