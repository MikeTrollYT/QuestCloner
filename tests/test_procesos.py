import sys
import threading
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from questcloner.procesos import Ejecutor, Error, Cancelado


class Procesos(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.r = Ejecutor(carpeta=Path(t.name))
        self.args = [sys.executable,"-c","import time; time.sleep(20)"]

    def test_timeout(self):
        with self.assertRaisesRegex(Error,"timeout"):
            self.r.ejecutar(self.args, segundos=0.25)
        self.assertIsNone(self.r.proceso)

    def test_cancelar_proceso(self):
        timer = threading.Timer(0.3,self.r.cancelar)
        timer.start()
        self.addCleanup(timer.cancel)
        with self.assertRaises(Cancelado):
            self.r.ejecutar(self.args,segundos=5)
        self.assertIsNone(self.r.proceso)

    def test_log(self):
        self.r.ejecutar([sys.executable,"-c","import sys; print('completo');print('detalle',file=sys.stderr)"])
        log = self.r.log.read_text(encoding="utf-8")
        self.assertIn("completo",log)
        self.assertIn("detalle",log)
        self.assertIn(sys.executable,log)
