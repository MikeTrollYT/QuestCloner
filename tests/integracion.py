import os
import shutil
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from questcloner.adb import Plan
from questcloner.procesos import Ejecutor
from questcloner.reconstruccion import *


class PruebaReal(unittest.TestCase):
    def test_build(self):
        with TemporaryDirectory() as t:
            d = Path(t) / "ruta con espacios"
            d.mkdir()
            r = Ejecutor(print,d / "perfil")
            p = Plan("QA","org.demo","42",("/base.apk","/split.es.apk"),(("main.4.org.demo.obb",5),),True)
            nuevo = "org.personal.demo"
            for apk in originales(p,d):
                shutil.copy(Path("herramientas/prueba")/apk.name,apk)
            try:
                firmados = reconstruir(r,p,nuevo,d,print)
                self.assertEqual(len(firmados),2)
                self.assertIn(nuevo,(d/"decoded/res/values/strings.xml").read_text())
                self.assertIn(nuevo,(d/"decoded/smali/org/demo/Demo.smali").read_text())
                ks, _ = clave(r,nuevo)
                before = hash_local(r,ks)
                self.assertEqual(before,hash_local(r,clave(r,nuevo)[0]))
                (d/p.pkg).mkdir()
                (d/p.pkg/p.obb[0][0]).write_bytes(b"datos")
                self.assertEqual(copiar_obb(r,p,nuevo,d)[0].name,"main.42.org.personal.demo.obb")
                self.assertNotIn("QC_CLAVE=",r.log.read_text(encoding="utf-8"))
            except Exception:
                print(r.log.read_text(encoding="utf-8")[-2200:])
                raise
