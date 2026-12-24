from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock
from questcloner.extraccion import *
from questcloner.adb import Plan


class Extraccion(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.v = Mock()
        self.v.shell.return_value = (0, hashlib.md5(b"ok").hexdigest()+"  base.apk", "")
        self.f = self.root / "App.apk"
        self.f.write_bytes(b"mal")

    def test_abort(self):
        with self.assertRaisesRegex(Error, "3 retries"):
            verificar(self.v, "/data/base.apk", self.f)
        self.assertEqual(self.v.adb.call_count, 3)

    def test_recupera(self):
        self.v.adb.side_effect = lambda *a, **k: self.f.write_bytes(b"ok")
        verificar(self.v, "/data/base.apk", self.f)
        self.assertEqual(self.v.adb.call_count, 1)

    def test_fallback(self):
        self.v.shell.return_value = (127, "", "md5sum: not found")
        self.v.tamano.return_value = 3
        verificar(self.v, "/data/base.apk", self.f)
        self.v.shell.return_value = (1, "", "Permission denied")
        with self.assertRaises(Error):
            verificar(self.v, "/data/base.apk", self.f)

    def test_directorios(self):
        d = preparar("org.demo", self.root)
        self.assertEqual(d.name, "orgdemo")
        otro = preparar("org.demo", self.root)
        self.assertEqual(otro.parent, d)
        with self.assertRaises(Error):
            limpiar(d, "org.demo", self.root)
        limpiar(otro, "org.demo", self.root)
        limpiar(d, "org.demo", self.root)
        d.mkdir()
        with self.assertRaises(Error):
            preparar("org.demo", self.root)

    def test_omitir_obb_vacio(self):
        from questcloner.reconstruccion import copiar_obb
        for obb in (None, ()):
            with self.subTest(obb=obb):
                p = Plan("QA","org.demo","1",("/base.apk",),obb,False)
                self.v.serial = p.serial
                self.v.detectar.return_value = p
                self.v.adb.reset_mock()
                self.v.adb.side_effect = lambda _, remoto, local, **kw: local.write_bytes(b"ok")
                extraer(self.v,p,self.root,Mock())
                self.assertEqual(self.v.adb.call_count,1)
                self.assertEqual(copiar_obb(self.v.r,p,"org.demo.clone",self.root),[])
                self.assertFalse((self.root/p.pkg).exists())
                self.assertFalse((self.root/"org.demo.clone").exists())

    def test_split_obb(self):
        p = Plan("QA","org.demo","1",("/base.apk","/split.en.apk"),(("main.1.org.demo.obb",2),),False)
        self.v.serial = p.serial
        self.v.detectar.return_value = p
        def pull(_, remoto, local, **kwargs):
            if not remoto.endswith("apk"):
                local.mkdir()
                local = local / p.obb[0][0]
            local.write_bytes(b"ok")
        self.v.adb.side_effect = pull
        extraer(self.v,p,self.root,Mock())
        self.assertTrue((self.root/"split.en.apk").exists())
        self.assertEqual(self.v.shell.call_count,3)
