import unittest
from unittest.mock import Mock
from questcloner.adb import *


class PruebasADB(unittest.TestCase):
    def test_inventario(self):
        self.assertEqual(list(paquetes("""package:/data/a==/base.apk=org.demo
package:/system/b.apk=com.test
package:/product/b.apk=com.test
package:/data/a.apk=com.oculus.demo
package:/data/a.apk=com.meta.demo
package:/data/a.apk=com.facebook.demo""")), [("org.demo", "/data/a==/base.apk")])
        r = Mock()
        r.ejecutar.return_value = (0, "List of devices attached\nabc\tdevice\nxyz\tunauthorized", "")
        self.assertEqual(dispositivos(r), {"abc":"device", "xyz":"unauthorized"})
        self.assertTrue(ADB.is_absolute())

    def test_deteccion(self):
        for split in (False, True):
            for obb in (False, True):
                for datos in (False, True):
                    r = Mock()
                    no = (1, "", "No such file or directory")
                    file = (0, "total 4\n-rw-rw---- 1 u g 4294967299 2025-01-01 01:23 main.1.org.demo.obb", "")
                    r.ejecutar.side_effect = [(0, "package:/data/base.apk" + "\npackage:/data/sp.apk"*split, ""),
                                               file if obb else no, file if datos else no, (0, "versionCode=77 minSdk=28", "")]
                    p = Visor(r, "QA").detectar("org.demo")
                    self.assertIn("CON_OBB" if obb else "SOLO_APK", p.casos)
                    self.assertEqual("DIVIDIDO" in p.casos, split)
                    self.assertEqual("DATOS_EXTERNOS" in p.casos, datos)
                    if obb:
                        self.assertEqual(p.obb[0][1], 4294967299)
                    for call in r.ejecutar.call_args_list:
                        self.assertEqual(call.args[0][:3], [ADB, "-s", "QA"])

    def test_sin_expansiones(self):
        for listado in ("total 0", "", "-rw-rw---- 1 u g 4 2026-01-01 03:00 info.txt"):
            with self.subTest(listado=listado):
                r = Mock()
                r.ejecutar.side_effect = [(0,"package:/data/base.apk",""),(0,listado,""),
                                          (0,"total 0",""),(0,"versionCode=77","")]
                plan = Visor(r,"QA").detectar("org.demo")
                self.assertIsNone(plan.obb)
                self.assertEqual(plan.casos,"SOLO_APK")

    def test_expansiones(self):
        v = Visor(Mock(),"QA")
        v.shell = Mock(return_value=(0,"package:/data/base.apk",""))
        v.version = Mock(return_value=("77","1"))
        archivos = (("main.77.org.demo.OBB",123),("update/data",45))
        v.directorio = Mock(side_effect=[archivos,False])
        self.assertEqual(v.detectar("org.demo").obb,archivos)
        v.directorio = Mock(side_effect=[(("patch.77.org.demo.obb",6),)])
        with self.assertRaises(Error):
            v.detectar("org.demo")

    def test_acceso(self):
        r = Mock()
        r.ejecutar.return_value = 1, "", "Permission denied"
        with self.assertRaises(Error):
            Visor(r,"QA").directorio("/sdcard/Android/obb/org.demo")

    def test_subcarpetas(self):
        r = Mock()
        r.ejecutar.side_effect = [(0,"drwxrws--- 2 u g 4096 2026-01-01 03:00 update",""),
                                  (0,"-rw-rw---- 1 u g 32 2026-01-01 03:00 datos uno","")]
        self.assertEqual(Visor(r,"QA").directorio("/obb"),(("update/datos uno",32),))

    def test_id(self):
        for bad in ["org", "a.3b", "org.demo", "A.b", "a. b", "a.b;ls", "a..b"]:
            with self.assertRaises(Error):
                validar(bad,"org.demo")
        self.assertEqual(validar("org.demo.clone","org.demo"), "org.demo.clone")
