from language import tr
import json
import os
import queue
import threading
import traceback
from datetime import datetime
from PyQt6.QtCore import QTimer,Qt
from PyQt6.QtGui import QIcon,QShortcut,QKeySequence
from PyQt6.QtWidgets import QMessageBox
from theme import ACC,SUB,MUTE,GREEN,vector
from panel import Panel
from gallery import Aplicacion,miniatura,recortar,peso
from icons import leer_local,cargar_ficha
from settings import Ajustes,componer
from saves import carpeta_files
from adb import Visor, dispositivos, validar
from extraction import remove_originals, preparar, limpiar, carpeta_base
from installation import uninstall_app, clones,construir, simular, instalar, deshacer, recuperar
from processes import Error, Cancelado, Ejecutor


class Ventana(Panel):
    def __init__(self,runner=None,iniciar=True):
        import language as idioma
        runner=runner or Ejecutor()
        try:
            self.idioma="es" if json.loads((runner.home/"preferencias.json").read_text("utf8")).get("language")=="es" else "en"
        except (OSError,ValueError,AttributeError):self.idioma="en"
        idioma.actual=self.idioma
        super().__init__()
        self.cola=queue.Queue()
        self.r=runner or Ejecutor()
        self.r.avisar=lambda s:self.post(self.anotar,s)
        self.raiz=self.r.home/"Copias"
        self.prefs=self.r.home/"preferencias.json"
        self.vis=self.plan=self.carpeta=self.copia=self.lector=None
        self.actual=self.activo=self.pkg_carpeta=""
        self.estados={}
        self.cerrando=False
        self.cargadas=0
        self.con_icono=0
        self.ficheros_partida=None
        self.aviso_partida=""
        self.orden="Paquete"
        self.ajustar()
        self.edicion()
        self.anotar(tr('Registro local en {}').format(f'{self.r.log}'))
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.eventos)
        self.timer.start(35)
        self.botones()
        self.autorizacion=QTimer(self)
        self.autorizacion.setSingleShot(True)
        self.autorizacion.timeout.connect(self.comprobar_visor)
        if iniciar:self.explorar()

    def ajustar(self):
        try:
            cfg=json.loads(self.prefs.read_text("utf-8"))
            if not isinstance(cfg,dict):cfg={}
        except (ValueError,OSError):cfg={}
        self.cleanup=cfg.get("remove_originals") is True
        self.sim.setChecked(cfg.get("simulate") is True)
        self.fila_sim.setVisible(self.sim.isChecked())
        self.texto_id,self.posicion=cfg.get("texto_id","clone"),cfg.get("posicion",-1)
        try:componer("com.estudio.juego",self.texto_id,self.posicion)
        except Error:self.texto_id,self.posicion="clone",-1
        self.ajustes.clicked.connect(self.configurar)
        self.acciones={}
        for op in ("Paquete","Nombre","Tamaño"):
            act=self.menu.addAction(tr('Por ')+tr(op).lower())
            act.setCheckable(True)
            act.triggered.connect(lambda _,s=op:self.ordenar(s))
            self.acciones[op]=act
        self.sort.clicked.connect(lambda:self.menu.popup(self.sort.mapToGlobal(self.sort.rect().bottomLeft())))
        orden=cfg.get("orden","Paquete")
        self.ordenar(orden if orden in self.acciones else "Paquete",False)
        self.grid.clicked.connect(lambda:self.vista(True))
        self.listado.clicked.connect(lambda:self.vista(False))
        self.vista(bool(cfg.get("mosaico",True)),False)
        self.sel.activated.connect(self.conectar)
        self.retry.clicked.connect(self.explorar)
        self.reintento.clicked.connect(self.explorar)
        self.busqueda=QShortcut(QKeySequence("Ctrl+F"),self)
        self.busqueda.activated.connect(self.buscar.setFocus)
        self.recargar=QShortcut(QKeySequence("F5"),self)
        self.recargar.activated.connect(self.retry.click)
        self.buscar.textChanged.connect(self.filtrar)
        self.lista.seleccion.connect(self.analizar)
        self.cerrar_plan.clicked.connect(self.deseleccionar)
        self.destino.textChanged.connect(self.edicion)
        self.sim.toggled.connect(self.edicion)
        self.sim.toggled.connect(self.fila_sim.setVisible)
        self.sim.toggled.connect(self.guardar_modo)
        self.partidas.toggled.connect(self.cambiar_partidas)
        self.conservar.toggled.connect(self.edicion)
        self.go.clicked.connect(self.iniciar)
        self.cancel.clicked.connect(self.cancelar)
        self.archivos.clicked.connect(lambda:self.abrir_carpeta(self.raiz))
        self.abrir.clicked.connect(lambda:self.abrir_carpeta(self.carpeta))
        self.undo.clicked.connect(self.restaurar)
        self.clean.clicked.connect(self.borrar)
        self.uninstall.clicked.connect(self.confirm_uninstall)

    def guardar_modo(self,*_):self.guardar()

    def guardar(self):
        try:
            self.prefs.write_text(json.dumps({"remove_originals":self.cleanup,"language":self.idioma,"simulate":self.sim.isChecked(),"mosaico":self.grid.isChecked(),"orden":self.orden,
                                             "texto_id":self.texto_id,"posicion":self.posicion}),"utf-8")
        except OSError as exc:self.anotar(str(exc))

    def configurar(self):
        dlg=Ajustes(self,self.plan.pkg if self.plan else "",self.texto_id,self.posicion,
                    bool(self.vis and self.lista.datos.apps and not self.lector))
        def recargar():
            if self.activo or self.lector:return
            self.leer_fichas(self.filas,True)
            dlg.recargar.setText(tr(' Actualizando…'))
            dlg.recargar.setEnabled(False)
        dlg.recargar.clicked.connect(recargar)
        if dlg.exec():
            ajustes=dlg.texto.text(),dlg.pos.currentData()
            cambio=ajustes!=(self.texto_id,self.posicion)
            self.texto_id,self.posicion=ajustes
            self.cleanup=dlg.cleanup.isChecked()
            self.sim.setChecked(dlg.modo.isChecked())
            cambio_idioma=self.idioma!=("en","es")[dlg.language.currentIndex()]
            self.idioma=("en","es")[dlg.language.currentIndex()]
            self.guardar()
            if cambio_idioma:
                from PyQt6.QtWidgets import QApplication
                app=QApplication.instance()
                nueva=Ventana(self.r)
                app.ventana=nueva
                nueva.setGeometry(self.geometry())
                nueva.show()
                self.close()
                return
            if self.plan and cambio:
                self.destino.setText(componer(self.plan.pkg,*ajustes))
                self.destino.setCursorPosition(0)
                self.edicion()
                self.scroll.ensureWidgetVisible(self.destino)

    def vista(self,grid,guardar=True):
        for b,icono,activo in ((self.grid,"grid",grid),(self.listado,"list",not grid)):
            b.setChecked(activo)
            b.setIcon(QIcon(vector(icono,"#d4c7ff" if activo else MUTE,18)))
        self.lista.vista(grid)
        self.lista.marcar(self.actual,True)
        if guardar:self.guardar()

    def ordenar(self,op,guardar=True):
        self.orden=op
        for nombre,a in self.acciones.items():a.setChecked(nombre==op)
        self.sort.setToolTip(tr('Ordenar por ')+tr(op).lower())
        self.lista.ordenar(op)
        self.lista.marcar(self.actual,True)
        if guardar:self.guardar()

    def anotar(self,texto):
        self.log.appendPlainText(f"{datetime.now():%H:%M:%S}   {texto}")

    def progreso(self,texto,pct=0):
        self.fase.setText(texto)
        self.fase.setToolTip(texto)
        self.barra.setVisible(bool(pct))
        self.barra.setValue(int(pct))
        self.pct.setText(f"{int(pct)} %" if pct else "")

    def fase_worker(self,s,pct):
        self.post(self.progreso,s,pct)
        self.r.escribir(s)

    def post(self,fn,*args):
        self.cola.put((fn,args))

    def eventos(self):
        try:
            while True:
                fn,args=self.cola.get_nowait()
                fn(*args)
        except queue.Empty:pass
        except Exception as exc:self.error(exc)

    def lanzar(self,nombre,tarea,fin):
        if self.activo:return
        self.r.stop.clear()
        self.activo=nombre
        self.botones()
        def worker():
            try:
                resultado=tarea()
                self.r.comprobar()
                self.post(self.terminar,fin,resultado,None)
            except Exception as exc:
                try:self.r.escribir(traceback.format_exc(),False)
                finally:self.post(self.terminar,fin,None,exc)
        threading.Thread(target=worker,daemon=True).start()

    def terminar(self,fin,resultado,exc):
        op,self.activo=self.activo,""
        if self.cerrando:
            self.close()
            return
        if exc:
            if op=="autorizacion" and self.estados.get(self.sel.currentData())=="unauthorized":
                self.estado_visor("unauthorized")
                return
            if op in ("dispositivos","autorizacion"):
                self.setEnabled(True)
            if op=="inventario" and "unauthorized" in str(exc).lower():
                self.reset()
                self.estado_visor("unauthorized")
                return
            if op in ("instalar","deshacer"):
                self.copia=recuperar(self.r,self.vis.serial)
            if op in ("dispositivos","inventario","autorizacion"):
                self.vacio(tr('Conexión interrumpida'),tr('Revisa la conexión USB y vuelve a intentarlo.'))
            if op=="plan":
                self.casos.setText(tr('Análisis interrumpido'))
                self.salida.setText(tr('Selecciona de nuevo la aplicación para reintentar.'))
                self.salida.show()
            if op=="partidas":
                self.aviso_partida=tr('Lectura cancelada. Vuelve a marcar la casilla para reintentar.')
                self.edicion()
            self.error(exc)
        else:fin(resultado)
        self.botones()

    def error(self,exc):
        texto=str(exc)
        self.progreso(tr('Cancelado') if isinstance(exc,Cancelado) else tr('Operación detenida · revisa la actividad'))
        self.anotar(texto)
        if not isinstance(exc,Cancelado):
            QMessageBox.warning(self,"QuestCloner",texto[:760]+tr('\n\nRegistro completo en\n{}').format(f'{self.r.log}'))

    def preguntar(self,titulo,texto):
        dialogo=QMessageBox(QMessageBox.Icon.Warning,titulo,"",parent=self)
        dialogo.setTextFormat(Qt.TextFormat.PlainText)
        dialogo.setText(texto)
        continuar=dialogo.addButton(tr('Confirmar'),QMessageBox.ButtonRole.AcceptRole)
        no=dialogo.addButton(tr('Cancelar'),QMessageBox.ButtonRole.RejectRole)
        dialogo.setDefaultButton(no)
        dialogo.setEscapeButton(no)
        dialogo.exec()
        return dialogo.clickedButton()==continuar

    def botones(self,*_):
        libre=not self.activo
        valido=False
        if self.plan:
            try:
                validar(self.destino.text(),self.plan.pkg)
                valido=True
            except Error:pass
        for w in (self.retry,self.sel,self.reintento,self.sim,self.cerrar_plan,self.buscar,self.ajustes):
            w.setEnabled(libre)
        self.lista.setDisabled(not libre)
        if self.partidas.isChecked() and not self.ficheros_partida:
            valido=False
        self.go.setEnabled(libre and valido)
        self.destino.setEnabled(libre and bool(self.plan))
        self.partidas.setEnabled(libre and bool(self.plan and self.plan.datos))
        self.conservar.setEnabled(libre and bool(self.plan))
        self.go.setText(tr('  Simular clonación') if self.sim.isChecked() else tr('  Preparar clon'))
        self.cancel.setVisible(bool(self.activo or self.lector))
        self.undo.setVisible(bool(self.copia))
        self.undo.setEnabled(libre)
        self.abrir.setVisible(bool(self.carpeta))
        self.clean.setVisible(bool(self.carpeta and self.carpeta.is_relative_to(self.raiz)))
        self.clean.setEnabled(libre)
        self.cerrar_plan.setVisible(bool(self.actual))
        selected = self.actual in self.lista.datos.apps and bool(self.vis)
        self.uninstall.setVisible(selected)
        self.uninstall.setEnabled(selected and libre and not self.sim.isChecked())
        self.uninstall.setToolTip(tr('Desactiva la simulación para desinstalar.') if self.sim.isChecked()
                                  else tr('Desinstalar del visor'))
        self.sort.setEnabled(bool(self.vis))
        self.buscar.setEnabled(libre and bool(self.lista.datos.apps))

    def cambiar_partidas(self,copiar):
        self.ficheros_partida=None
        self.aviso_partida=""
        if copiar and self.plan and self.vis:
            self.conservar.setChecked(True)
            ruta=carpeta_files(self.plan.pkg)
            def mirar():
                try:
                    return self.vis.directorio(ruta),None
                except Cancelado:raise
                except Error as exc:
                    self.r.escribir(str(exc),False)
                    return None,tr('ADB no pudo leer todos los archivos. Desmarca la copia de partidas para continuar sin transferirlos.')
            self.aviso_partida=tr('Comprobando el acceso a la carpeta externa…')
            self.progreso(tr('Buscando archivos externos del juego…'))
            self.lanzar("partidas",mirar,self.fin_partidas)
        self.edicion()

    def fin_partidas(self,resultado):
        filas,problema=resultado
        self.ficheros_partida=filas
        if filas:
            total=peso(sum(t for _,t in filas))
            cantidad=tr('1 archivo') if len(filas)==1 else tr('{} archivos').format(f'{len(filas)}')
            self.aviso_partida=(tr('{} en files · {}. Cierra el juego antes de copiar. Se excluyen los datos privados y en la nube.').format(f'{cantidad}', f'{total}'))
            self.progreso(tr('Copia externa disponible. Solo el juego puede confirmar si reconoce la partida.'))
        else:
            self.aviso_partida=problema or tr('No hay archivos en files. Desmarca la copia de partidas para continuar.')
            self.progreso(tr('No se puede transferir la partida desde esta carpeta.'))
        self.edicion()

    def edicion(self,*_):
        sim=self.sim.isChecked()
        guardar=self.conservar.isChecked()
        detalle=tr('Se instalará el clon junto al original.') if guardar else tr('Instalar elimina el original y puede borrar partidas.')
        self.descripcion.setText(tr('Prepara y firma la copia sin modificar el visor.') if sim else detalle)
        self.descripcion.setStyleSheet("color:"+ (SUB if sim or guardar else "#f5bd80"))
        if self.plan:
            if self.partidas.isChecked():
                aviso=self.aviso_partida
            elif self.plan.datos:
                aviso=tr('Se detectaron datos externos. Las partidas privadas no pueden transferirse.')
            else:
                aviso=tr('No se detectaron archivos externos. Las partidas privadas no pueden transferirse.')
            self.datos.setText(aviso)
        self.validacion.hide()
        if self.plan:
            try:validar(self.destino.text(),self.plan.pkg)
            except Error as exc:
                self.validacion.setText(str(exc))
                self.validacion.show()
        self.botones()

    def vacio(self,titulo,ayuda,reintento=True):
        self.biblioteca.setCurrentIndex(1)
        self.titulo_vacio.setText(titulo)
        self.aviso.setText(ayuda)
        self.reintento.setVisible(reintento)

    def deseleccionar(self):
        self.actual=""
        self.plan=None
        self.partidas.setChecked(False)
        self.conservar.setChecked(False)
        self.destino.clear()
        self.lista.clearSelection()
        self.lista.setCurrentIndex(self.lista.filtro.index(-1,0))
        self.plan_stack.setCurrentIndex(0)
        self.botones()

    def reset(self):
        if self.lector:
            self.lector.cancelar()
            self.lector=None
        self.vis=self.copia=None
        self.sel.estado=False
        self.lista.datos.cargar([])
        self.buscar.clear()
        self.cuenta.setText("0")
        self.deseleccionar()
        self.estado.setText(tr('Sin conectar'))
        self.estado.setStyleSheet("color:"+MUTE)

    def explorar(self):
        if self.activo:return
        self.autorizacion.stop()
        self.setEnabled(False)
        self.reset()
        self.sel.clear()
        self.sel.setPlaceholderText(tr('Seleccionar visor'))
        self.vacio(tr('Buscando dispositivos'),tr('Comprobando la conexión por USB…'),False)
        self.progreso(tr('Buscando dispositivos ADB…'))
        self.lanzar("dispositivos",lambda:dispositivos(self.r),self.encontrados)

    def encontrados(self,estados):
        self.autorizacion.stop()
        self.setEnabled(True)
        self.estados=estados
        self.estado.setText(tr('Sin conectar'))
        self.sel.clear()
        for serial,estado in estados.items():
            tipo={"device":tr('Disponible'),"offline":tr('Sin conexión'),"unauthorized":tr('Autorizar')}.get(estado,estado)
            self.sel.addItem(f"{serial}   ·   {tipo}",serial)
        self.sel.setCurrentIndex(-1)
        self.progreso(tr('Esperando conexión'))
        if len(estados)==1:
            self.sel.setCurrentIndex(0)
            self.estado_visor(self.estados[self.sel.currentData()])
        elif estados:
            self.vacio(tr('Elige un dispositivo'),tr('Hay varios visores conectados. Elige un número de serie en el menú superior.'))
        else:
            self.vacio(tr('Conecta tu visor'),tr('Conecta el visor por USB y activa la depuración. Acepta el permiso dentro del visor y pulsa Reintentar.'))

    def conectar(self,*_):
        if self.activo or not self.sel.currentData():return
        self.autorizacion.stop()
        self.reset()
        self.setEnabled(False)
        self.vacio(tr('Buscando dispositivos'),tr('Comprobando la conexión por USB…'),False)
        self.comprobar_visor()

    def comprobar_visor(self):
        # El permiso puede haber cambiado desde que se abrió el desplegable.
        serie=self.sel.currentData()
        self.lanzar("autorizacion",lambda:dispositivos(self.r).get(serie),self.estado_visor)

    def estado_visor(self,estado):
        serie=self.sel.currentData()
        if estado=="unauthorized" or (estado=="offline" and self.estados.get(serie)=="unauthorized"):
            self.estados[serie]="unauthorized"
            self.setEnabled(False)
            self.estado.setText(tr('Falta autorización'))
            self.progreso(tr('Falta autorización'))
            self.vacio(tr('Falta autorización'),tr('Acepta el permiso RSA de depuración USB en el visor. La biblioteca se abrirá automáticamente. Si lo denegaste, reconecta el cable USB.'),False)
            self.autorizacion.start(1500)
            return
        self.autorizacion.stop()
        self.setEnabled(True)
        if estado is None:
            self.encontrados({})
            self.botones()
            return
        self.estados[serie]=estado
        if estado!="device":
            self.vacio(tr('Visor sin conexión'),tr('Estado {}. Reconecta el USB y pulsa Reintentar.').format(f'{estado}'))
            self.botones()
            return
        self.sel.setItemText(self.sel.currentIndex(),f"{serie}   ·   "+tr('Disponible'))
        self.vis=v=Visor(self.r,serie)
        self.sel.estado=True
        self.estado.setText(tr('●  Conectado'))
        self.estado.setStyleSheet("color:"+GREEN)
        self.vacio(tr('Cargando biblioteca'),tr('Leyendo las aplicaciones instaladas…'),False)
        self.progreso(tr('Leyendo paquetes de terceros…'))
        def cargar():
            modelo=v.shell("getprop","ro.product.model",aceptar=True)[1]
            return v.listar(),recuperar(self.r,serie),modelo
        self.lanzar("inventario",cargar,self.inventario)

    def inventario(self,valor,leer=True):
        filas,self.copia,modelo=valor
        self.filas=filas
        if self.sel.currentIndex()>=0 and modelo:
            self.sel.setItemText(self.sel.currentIndex(),f"{modelo}   ·   {self.vis.serial}")
        registrados=clones(self.r,self.vis.serial)
        if self.copia:registrados.add(self.copia.nuevo)
        self.lista.datos.cargar([Aplicacion(pkg,clon=pkg in registrados) for pkg,_ in filas])
        if self.copia:
            self.anotar(tr('Deshacer disponible para {} · {}').format(f'{self.copia.nuevo}', f'{self.copia.carpeta}'))
            self.carpeta,self.pkg_carpeta=self.copia.carpeta,self.copia.plan.pkg
        self.filtrar()
        if not filas:
            self.vacio(tr('Biblioteca vacía'),tr('No se encontraron paquetes de terceros compatibles.'))
            self.progreso(tr('No hay aplicaciones disponibles.'))
            return
        self.cargadas=self.con_icono=0
        self.progreso(tr('Cargando nombres e iconos…'))
        if not leer:return
        self.leer_fichas(filas)

    def leer_fichas(self,filas,forzar=False):
        self.cargadas=self.con_icono=self.en_cache=0
        if forzar:self.progreso(tr('Actualizando iconos desde el visor…'))
        self.lector=lector=Ejecutor(carpeta=self.r.home)
        lector.escribir=self.r.escribir
        v=Visor(lector,self.vis.serial)
        self.botones()
        def cargar():
            try:
                pendientes=[]
                for pkg,ruta in filas:
                    lector.comprobar()
                    datos=None if forzar else leer_local(lector.home,v.serial,pkg,ruta)
                    if datos is None:
                        pendientes.append((pkg,ruta))
                    else:
                        self.post(self.actualizar,lector,pkg,*datos,True)
                for pkg,ruta in pendientes:
                    lector.comprobar()
                    try:
                        version,tam,nombre,img=cargar_ficha(v,pkg,ruta,forzar)
                    except Cancelado:raise
                    except Exception as exc:
                        lector.escribir(tr('{} · Icono no disponible. {}').format(f'{pkg}', f'{exc}'),False)
                        version,tam=tr('Sin datos'),None
                        nombre,img=None,None
                    self.post(self.actualizar,lector,pkg,version,tam,nombre,img)
            except Cancelado:pass
            except Exception as exc:self.post(self.anotar,str(exc))
            finally:self.post(self.fin_lectura,lector)
        threading.Thread(target=cargar,daemon=True).start()

    def actualizar(self,lector,pkg,version,tam,nombre,img,local=False):
        if self.lector is not lector or pkg not in self.lista.datos.apps:return
        if local:self.en_cache+=1
        a=self.lista.datos.apps[pkg]
        a.version,a.tam=version,tam
        if nombre:a.nombre=nombre
        a.definir_icono(img)
        self.lista.datos.cambio(pkg)
        if self.actual==pkg:self.repintar()
        self.cargadas+=1
        self.con_icono+=int(img is not None)
        if self.buscar.text():self.filtrar()
        if not self.activo and not self.actual:
            self.progreso(tr('Cargando biblioteca   ·   {} de {}').format(f'{self.cargadas}', f'{len(self.lista.datos.apps)}'))

    def fin_lectura(self,lector):
        if lector is not self.lector:return
        self.lector=None
        msg=tr('{} aplicaciones   ·   {} iconos   ·   {} fichas en caché').format(f'{self.cargadas}', f'{self.con_icono}', f'{self.en_cache}')
        if lector.stop.is_set():msg=tr('Lectura cancelada   ·   ')+msg
        self.anotar(msg)
        if not self.activo and (not self.actual or self.fase.text().startswith(tr('Actualizando iconos'))):self.progreso(msg)
        self.botones()

    def filtrar(self,*_):
        texto=self.buscar.text()
        self.lista.buscar(texto)
        n=self.lista.filtro.rowCount()
        self.cuenta.setText(str(n))
        if n:
            self.biblioteca.setCurrentIndex(0)
            self.lista.marcar(self.actual)
        elif self.lista.datos.apps:
            self.vacio(tr('Sin coincidencias'),tr('Prueba con otro nombre o identificador de paquete.'),False)

    def repintar(self):
        a=self.lista.datos.apps.get(self.actual)
        if not a:return
        self.foto.setPixmap(miniatura(a,58))
        for w,txt in ((self.nombre,a.nombre),(self.id_actual,a.pkg),(self.info_app,f"v{a.version or '…'}   ·   {peso(a.tam)}")):
            w.setText(recortar(txt,w.font(),self.rail.width()-182))
            w.setToolTip(txt)

    def analizar(self,pkg):
        if self.activo or (self.plan and self.actual==pkg):return
        self.deseleccionar()
        self.actual=pkg
        self.lista.marcar(pkg)
        self.plan_stack.setCurrentIndex(1)
        self.scroll.verticalScrollBar().setValue(0)
        self.repintar()
        for w in (self.resumen,self.campo,self.salida,self.datos,self.opciones_datos):w.hide()
        self.casos.setText(tr('Analizando archivos…'))
        self.progreso(tr('Comprobando APK, OBB y datos externos…'))
        self.lanzar("plan",lambda:self.vis.detectar(pkg),self.ver_plan)

    def ver_plan(self,p):
        self.actual=p.pkg
        self.plan=p
        self.plan_stack.setCurrentIndex(1)
        self.repintar()
        self.resumen.show()
        self.campo.show()
        self.casos.setText("  /  ".join(tr(s.strip()) for s in p.casos.split(chr(183))))
        self.casos.setToolTip(self.casos.text())
        self.apk.setText(tr('{} APK   ·   Código de versión {}').format(f'{len(p.apks)}', f'{p.codigo}'))
        n=len(p.obb or ())
        tipo=tr('archivo') if n==1 else tr('archivos')
        self.obb.setText(f"{n} {tipo} OBB   ·   {peso(sum(t for _,t in p.obb))}" if p.obb else tr('Sin archivos OBB'))
        self.ficheros.setVisible(bool(p.obb))
        self.ficheros.setPlainText("\n".join(f"{n}\n{t:,} bytes".replace(","," ") for n,t in p.obb or ()))
        self.opciones_datos.show()
        self.partidas.setChecked(False)
        self.conservar.setChecked(False)
        self.datos.show()
        try:nuevo=componer(p.pkg,self.texto_id,self.posicion)
        except Error:nuevo=p.pkg.lower()
        self.destino.setText(nuevo)
        self.destino.setCursorPosition(0)
        self.destino.setToolTip(str(carpeta_base(p.pkg,self.raiz)))
        self.salida.hide()
        self.progreso(tr('Revisa el ID antes de preparar el clon.'))
        self.edicion()

    def asignar(self,d,pkg):
        self.carpeta,self.pkg_carpeta=d,pkg
        self.anotar(tr('Carpeta de salida en {}').format(f'{d}'))
        self.abrir.setToolTip(str(d))
        self.botones()

    def iniciar(self):
        p,v,nuevo,prueba=self.plan,self.vis,self.destino.text(),self.sim.isChecked()
        copiar,guardar=self.partidas.isChecked(),self.conservar.isChecked()
        previstos=self.ficheros_partida
        if not p or self.activo:return
        if copiar and not previstos:return
        def trabajo():
            validar(nuevo,p.pkg)
            d=preparar(p.pkg,self.raiz)
            self.post(self.asignar,d,p.pkg)
            res=construir(v,p,nuevo,d,self.fase_worker,copiar,guardar,previstos)
            if prueba:simular(v,res)
            return res
        self.progreso(tr('Preparando la carpeta de extracción'),1)
        self.salida.hide()
        self.lanzar("preparar",trabajo,self.preparado)

    def mostrar_salida(self,texto):
        self.salida.setText(texto)
        self.salida.show()
        QTimer.singleShot(60,lambda:self.scroll.ensureWidgetVisible(self.salida,0,8))

    def preparado(self,res):
        archivos=(tr('Respaldo verificado de {} archivos externos. El juego debe reconocerlos.').format(f'{len(res.partidas)}') if res.partidas
                  else tr('No se copiarán partidas.'))
        if self.sim.isChecked():
            self.progreso(tr('Simulación completada · visor sin cambios'),100)
            self.mostrar_salida(tr('Clon firmado en {}\n{}\nConsulta los comandos previstos en Actividad.').format(f'{res.carpeta}', f'{archivos}'))
            return
        accion=(tr('Se conservará {}.').format(res.plan.pkg) if res.conservar else
                tr('Se eliminará {}. Puedes perder partidas y datos privados.').format(res.plan.pkg))
        mensaje=tr('¿Instalar o actualizar {} en {}?\n\n{}').format(res.nuevo,res.plan.serial,accion)
        cleanup = self.cleanup
        if cleanup:
            mensaje += "\n" + tr('Se borrará la copia original del PC. No podrás deshacer.')
        if self.preguntar(tr('Confirmar instalación'),mensaje):
            def install():
                instalar(self.vis,res,self.fase_worker)
                self.r.comprobar()
                if cleanup:
                    self.fase_worker(tr('Limpiando archivos locales…'),100)
                    try:
                        remove_originals(res,self.raiz)
                    except (OSError,Error) as exc:
                        return str(exc)
                return None
            self.lanzar("instalar",install,lambda warning:self.final(res,cleanup,warning))
        else:
            self.progreso(tr('Instalación omitida · se conserva el clon firmado'),100)
            self.mostrar_salida(tr('El visor sigue sin cambios.\nArchivos en {}').format(f'{res.carpeta}'))

    def final(self,res,cleanup=False,warning=None):
        self.copia=None if cleanup else res
        if self.lector:
            self.lector.cancelar()
            self.lector=None
        anterior=self.lista.datos.apps.get(res.plan.pkg)
        if not res.conservar:self.lista.datos.apps.pop(res.plan.pkg,None)
        self.lista.datos.apps[res.nuevo]=Aplicacion(res.nuevo,anterior.nombre if anterior else "",imagen=anterior.imagen if anterior else None,clon=True)
        self.lista.datos.cargar(list(self.lista.datos.apps.values()))
        self.filtrar()
        self.plan=None
        self.campo.hide()
        self.opciones_datos.hide()
        self.datos.hide()
        datos=tr('{} archivos externos verificados. Comprueba el progreso dentro del juego.\n').format(f'{len(res.partidas)}') if res.partidas else ""
        self.mostrar_salida(tr('Instalado · {}\n{}Salida en {}\nAbre el juego desde Fuentes desconocidas. Pulsa F5 para actualizar.').format(f'{res.nuevo}', f'{datos}', f'{res.carpeta}'))
        message=tr('Se ha instalado {}.\nÁbrelo desde Fuentes desconocidas.').format(res.nuevo)
        if warning:
            message+="\n"+tr('Limpieza incompleta. Revisa la carpeta de salida.')+"\n"+warning
        QMessageBox.information(self,tr('Instalación completada'),message)

    def confirm_uninstall(self):
        pkg, visor = self.actual, self.vis
        app = self.lista.datos.apps.get(pkg)
        if not app or not visor or self.activo or self.sim.isChecked():
            return
        path = dict(self.filas).get(pkg)
        message = tr('¿Desinstalar {} del perfil activo de {}?\n{}\n\nSe eliminarán sus datos locales y puedes perder partidas.').format(app.nombre or pkg, visor.serial, pkg)
        if not self.preguntar(tr('Desinstalar del visor'), message):
            return
        if self.vis is not visor or self.actual != pkg or self.sim.isChecked():
            return
        self.lanzar("uninstall", lambda: uninstall_app(visor, pkg, path, self.fase_worker),
                    lambda _: self.uninstalled(pkg))

    def uninstalled(self, pkg):
        self.deseleccionar()
        self.filas = [(name, path) for name, path in self.filas if name != pkg]
        apps = self.lista.datos.apps
        self.lista.datos.cargar([app for name, app in apps.items() if name != pkg])
        self.filtrar()
        if not self.lista.datos.apps:
            self.vacio(tr('Biblioteca vacía'), tr('No se encontraron paquetes de terceros compatibles.'))
        self.progreso(tr('Aplicación desinstalada · {}').format(pkg), 100)

    def restaurar(self):
        res=self.copia
        if not res:return
        accion=(tr('Se conservará {} tal como está.').format(f'{res.plan.pkg}') if res.conservar else
                tr('Se reinstalará {} con sus OBB y {} archivos externos respaldados. No se recuperarán las partidas privadas.').format(f'{res.plan.pkg}', f'{len(res.partidas)}'))
        if self.preguntar(tr('Deshacer instalación'),
            tr('Visor {}\n¿Desinstalar {}?\n\n{}\n\nSe perderán los datos del clon, incluido el progreso posterior a la copia.').format(f'{res.plan.serial}', f'{res.nuevo}', f'{accion}')):
            self.lanzar("deshacer",lambda:deshacer(self.vis,res,self.fase_worker),lambda _:self.restaurado(res))

    def restaurado(self,res):
        self.copia=None
        self.deseleccionar()
        self.lista.datos.apps.setdefault(res.plan.pkg,Aplicacion(res.plan.pkg))
        self.lista.datos.apps.pop(res.nuevo,None)
        self.lista.datos.cargar(list(self.lista.datos.apps.values()))
        self.filtrar()
        self.asignar(res.carpeta,res.plan.pkg)
        estado=tr('Original conservado') if res.conservar else tr('Original reinstalado')
        self.progreso(tr('{} · {} · Pulsa F5 para actualizar.').format(f'{estado}', f'{res.plan.pkg}'),100)

    def abrir_carpeta(self,d):
        try:
            if d==self.raiz:d.mkdir(parents=True,exist_ok=True)
            os.startfile(d)
        except OSError as exc:self.error(exc)

    def borrar(self):
        d,pkg=self.carpeta,self.pkg_carpeta
        if self.preguntar(tr('Eliminar copia local'),tr('¿Eliminar permanentemente la carpeta y todo su contenido?\n{}\n\nPerderás la posibilidad de deshacer esta copia.').format(f'{d}')):
            self.lanzar("limpiar",lambda:limpiar(d,pkg,self.raiz),lambda _:self.limpio(d))

    def limpio(self,d):
        self.carpeta=None
        if self.copia and self.copia.carpeta==d:self.copia=None
        self.salida.hide()
        self.progreso(tr('Copia eliminada. Las claves de firma se mantienen.'))

    def cancelar(self):
        if self.lector:self.lector.cancelar()
        self.r.cancelar()
        self.anotar(tr('Cancelación solicitada…'))

    def closeEvent(self,event):
        if self.activo in ("dispositivos","autorizacion"):
            self.r.cancelar()
            self.autorizacion.stop()
            self.timer.stop()
            event.accept()
        elif self.activo:
            event.ignore()
            if not self.cerrando and self.preguntar(tr('Cerrar'),tr('Hay una operación en curso. ¿Cancelar y salir?')):
                self.cerrando=True
                self.cancelar()
        else:
            if self.lector:self.lector.cancelar()
            self.autorizacion.stop()
            self.timer.stop()
            event.accept()

