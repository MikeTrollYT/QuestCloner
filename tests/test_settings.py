import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from questcloner import idioma
from questcloner.interfaz import Ventana
from questcloner.ajustes import Ajustes
from questcloner.procesos import Ejecutor
from questcloner.instalacion import registrar,clones
from questcloner.adb import Visor
from questcloner.estilo import tema

app=QApplication.instance() or QApplication([])
tema(app)

class Settings(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.r=Ejecutor(carpeta=Path(self.tmp.name))
        self.w=Ventana(self.r,False)
        self.w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        self.w.show()
        app.processEvents()

    def tearDown(self):
        self.w.close()
        self.tmp.cleanup()
        idioma.actual="en"

    def test_defaults(self):
        w=self.w
        self.assertFalse(w.sim.isChecked())
        self.assertFalse(w.fila_sim.isVisible())
        self.assertEqual(w.ajustes.text().strip(),"Settings")
        with patch.object(Ajustes,"exec",lambda d:(d.modo.setChecked(True),1)[1]):
            w.configurar()
        self.assertTrue(w.sim.isChecked())
        self.assertTrue(w.fila_sim.isVisible())
        self.assertTrue(json.loads(w.prefs.read_text())["simulate"])
        w.sim.click()
        self.assertFalse(w.fila_sim.isVisible())

    def test_spanish(self):
        self.w.prefs.write_text('{"language":"es"}')
        otra=Ventana(self.r,False)
        self.assertEqual(otra.ajustes.text().strip(),"Ajustes")
        otra.close()

    def test_dropdown(self):
        w=self.w
        w.encontrados({"TEST1":"device","TEST2":"device"})
        w.sel.showPopup()
        app.processEvents()
        popup=w.sel.view().window()
        self.assertEqual(popup.width(),w.sel.width())
        self.assertGreater(popup.y(),w.sel.mapToGlobal(w.sel.rect().bottomLeft()).y())
        w.sel.hidePopup()

    def test_clones(self):
        registrar(self.r,"QA","org.custom.game",True)
        self.assertFalse(clones(self.r,"QA2"))
        self.w.vis=Visor(self.r,"QA")
        self.w.inventario(([("org.custom.game",None),("org.any.clone",None)],None,""),False)
        self.assertTrue(self.w.lista.datos.apps["org.custom.game"].clon)
        self.assertFalse(self.w.lista.datos.apps["org.any.clone"].clon)
        registrar(self.r,"QA","org.custom.game",False)
        self.assertFalse(clones(self.r,"QA"))
