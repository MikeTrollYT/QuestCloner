import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from questcloner.interfaz import Ventana
from questcloner.estilo import tema
from questcloner.galeria import Aplicacion
from questcloner.adb import Plan,Visor
from questcloner.procesos import Ejecutor,HOME
from questcloner.extraccion import COPIAS,carpeta_base
from questcloner.ajustes import componer,Ajustes
from questcloner.procesos import Error
from dataclasses import replace

app=QApplication.instance() or QApplication([])
tema(app)


class Interfaz(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory()
        self.ui=Ventana(Ejecutor(carpeta=Path(self.t.name)),iniciar=False)
        self.ui.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        self.ui.show()
        app.processEvents()
        self.p=Plan("QA","org.demo","42",("/base.apk",),None,False)

    def tearDown(self):
        self.ui.close()
        app.processEvents()
        self.t.cleanup()

    def biblioteca(self):
        w=self.ui
        w.vis=Visor(w.r,"QA")
        w.inventario(([("org.demo",None),("es.app",None)],None,"Quest 3"),False)
        w.actualizar(None,"org.demo","1",100,"Juego de prueba",None)
        w.actualizar(None,"es.app","2",200,"Segunda aplicación",None)
        w.botones()
        app.processEvents()

    def test_dispositivos(self):
        ui=self.ui
        ui.encontrados({})
        self.assertIn("Connect",ui.aviso.text())
        ui.encontrados({"uno":"device","dos":"device"})
        self.assertEqual(-1,ui.sel.currentIndex())
        self.assertIsNone(ui.vis)
        ui.encontrados({"uno":"unauthorized"})
        self.assertIn("RSA",ui.aviso.text())
        with patch.object(ui,"lanzar") as lanzar:
            ui.encontrados({"uno":"device"})
            self.assertEqual("uno",ui.vis.serial)
            lanzar.assert_called_once()

    def test_autorizacion_inicio(self):
        ui=self.ui
        with patch("questcloner.interfaz.dispositivos",return_value={"uno":"unauthorized"}):
            ui.explorar()
            self.assertFalse(ui.isEnabled())
            self.esperar_consulta()
        self.assertTrue(ui.autorizacion.isActive())
        self.assertFalse(ui.ajustes.isEnabled())
        self.assertFalse(ui.sel.isEnabled())
        self.assertIsNone(ui.vis)
        ui.estado_visor("offline")
        self.assertFalse(ui.isEnabled())
        ui.estado_visor(None)
        self.assertTrue(ui.isEnabled())
        self.assertFalse(ui.autorizacion.isActive())
        self.assertIsNone(ui.vis)

    def esperar_consulta(self):
        for _ in range(100):
            if not self.ui.activo:return
            QTest.qWait(20)
        self.fail("ADB query did not finish")

    def test_autorizacion_seleccion(self):
        ui=self.ui
        ui.encontrados({"uno":"device","dos":"device"})
        ui.sel.setCurrentIndex(1)
        with patch("questcloner.interfaz.dispositivos",side_effect=[
                {"uno":"device","dos":"unauthorized"},{"uno":"device","dos":"device"}]), \
                patch.object(Visor,"shell",return_value=(0,"Quest","")), \
                patch.object(Visor,"listar",return_value=[]) as listar:
            ui.conectar()
            self.esperar_consulta()
            self.assertFalse(ui.isEnabled())
            listar.assert_not_called()
            ui.autorizacion.start(1)
            QTest.qWait(50)
            self.esperar_consulta()
            self.assertTrue(ui.isEnabled())
            self.assertFalse(ui.autorizacion.isActive())
            self.assertEqual(ui.vis.serial,"dos")
            listar.assert_called_once()

    def test_bloqueo(self):
        ui=self.ui
        ui.ver_plan(self.p)
        self.assertFalse(ui.go.isEnabled())
        ui.confirmo.setChecked(True)
        self.assertTrue(ui.go.isEnabled())
        ui.destino.setText("sin espacios")
        self.assertFalse(ui.go.isEnabled())
        ui.destino.setText("org.demo.clon")
        self.assertFalse(ui.confirmo.isChecked())
        ui.confirmo.setChecked(True)
        ui.sim.click()
        self.assertFalse(ui.confirmo.isChecked())

    def test_vistas_filtro(self):
        self.biblioteca()
        w=self.ui
        w.buscar.setText("JuEG")
        self.assertEqual(w.lista.filtro.rowCount(),1)
        w.lista.marcar("org.demo")
        w.ver_plan(self.p)
        w.listado.click()
        self.assertFalse(w.lista.mosaico)
        self.assertEqual(w.lista.currentIndex().data(Qt.ItemDataRole.UserRole).pkg,"org.demo")
        self.assertEqual(w.buscar.text(),"JuEG")
        w.grid.click()
        self.assertTrue(w.lista.mosaico)
        w.buscar.clear()
        w.ordenar("Tamaño")
        self.assertEqual(w.lista.filtro.index(0,0).data(Qt.ItemDataRole.UserRole).pkg,"es.app")
        w.buscar.setText("sin coincidencias")
        self.assertEqual(w.biblioteca.currentIndex(),1)
        w.buscar.setText("org.demo")
        self.assertEqual(w.biblioteca.currentIndex(),0)

    def test_persistencia(self):
        self.biblioteca()
        self.ui.listado.click()
        self.ui.ordenar("Nombre")
        self.ui.sim.click()
        win=Ventana(self.ui.r,False)
        self.assertTrue(win.sim.isChecked())
        self.assertFalse(win.lista.mosaico)
        self.assertEqual(win.orden,"Nombre")
        win.close()

    def test_click(self):
        self.biblioteca()
        w=self.ui
        w.buscar.setText("org.demo")
        app.processEvents()
        with patch.object(w.vis,"detectar",return_value=self.p):
            pos=w.lista.visualRect(w.lista.model().index(0,0)).center()
            QTest.mouseClick(w.lista.viewport(),Qt.MouseButton.LeftButton,pos=pos)
            QTest.qWait(120)
            self.assertEqual(w.plan,self.p)
            self.assertEqual(w.destino.text(),"org.demo.clone")
            w.actividad.click()
            self.assertTrue(w.log.isVisible())

    def test_appdata(self):
        self.assertEqual(COPIAS,HOME/"Copias")
        self.assertEqual(carpeta_base("org.demo"),HOME/"Copias/orgdemo")
        self.biblioteca()
        w=self.ui
        w.ver_plan(self.p)
        w.confirmo.setChecked(True)
        w.sim.setChecked(True)
        w.confirmo.setChecked(True)
        with patch("questcloner.interfaz.construir") as construir,patch("questcloner.interfaz.simular") as simular:
            construir.return_value.carpeta=w.raiz/"orgdemo"
            w.go.click()
            QTest.qWait(200)
            self.assertTrue((w.raiz/"orgdemo"/".questcloner").exists())
            self.assertEqual(w.carpeta,w.raiz/"orgdemo")
            simular.assert_called_once()
            self.assertTrue(w.abrir.isVisible())

    def test_segmentos(self):
        for i,correcto in [(-1,"com.a.b.mi"),(0,"mi.com.a.b"),(1,"com.mi.a.b"),(2,"com.a.mi.b"),(4,"com.a.b.mi")]:
            self.assertEqual(componer("com.A.b","mi",i),correcto)
        for malo in ["2mal","esp acio","uno..dos",".fin","", "UPPER"]:
            with self.assertRaises(Error):componer("com.a.b",malo,1)
        dlg=Ajustes(self.ui,"com.estudio.juego","personal",1,True)
        self.assertEqual(dlg.ejemplo.text(),"com.personal.estudio.juego")
        dlg.texto.setText("123")
        self.assertFalse(dlg.aceptar.isEnabled())
        dlg.restablecer()
        self.assertEqual(dlg.ejemplo.text(),"com.estudio.juego.clone")

    def test_regla_persistente(self):
        self.biblioteca()
        w=self.ui
        w.ver_plan(self.p)
        w.confirmo.setChecked(True)
        with patch.object(Ajustes,"exec",lambda d: (d.texto.setText("personal"),d.pos.setCurrentIndex(2),True)[2]):
            w.configurar()
        self.assertFalse(w.confirmo.isChecked())
        self.assertEqual(w.destino.text(),"org.personal.demo")
        otra=Ventana(w.r,False)
        otra.ver_plan(self.p)
        self.assertEqual(otra.destino.text(),"org.personal.demo")
        otra.close()

    def test_opciones_partidas(self):
        self.biblioteca()
        w=self.ui
        w.ver_plan(replace(self.p,datos=True))
        with patch.object(w.vis,"directorio",return_value=(("save",10),)):
            w.partidas.click()
            QTest.qWait(120)
            self.assertTrue(w.conservar.isChecked())
            self.assertTrue(w.confirmo.isEnabled())
            self.assertIn("files",w.datos.text())
        w.partidas.click()
        with patch.object(w.vis,"directorio",side_effect=Error("Permission denied")):
            w.partidas.click()
            QTest.qWait(120)
            self.assertFalse(w.confirmo.isEnabled())
            self.assertIn("ADB",w.datos.text())
