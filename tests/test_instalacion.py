import unittest
from unittest.mock import Mock, patch
from tempfile import TemporaryDirectory
from questcloner.instalacion import *
from questcloner.procesos import Ejecutor, Cancelado
from questcloner.extraccion import preparar


class Instalacion(unittest.TestCase):
    def setUp(self):
        verificar_destino = patch("questcloner.instalacion.verificar")
        verificar_destino.start()
        self.addCleanup(verificar_destino.stop)
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.r = r = Ejecutor(carpeta=Path(t.name))
        self.v = v = Mock(serial="QA",r=r)
        p = Plan("QA","org.demo","42",("/base.apk","/split.es.apk"),(("main.42.org.demo.obb",2),),False)
        v.detectar.return_value = p
        d = preparar(p.pkg,r.home)
        (d/"org.demo.clone").mkdir()
        res = self.res = Resultado(p,"org.demo.clone",d,[d/"firmado.apk",d/"sp.apk"],[d/"org.demo.clone/main.42.org.demo.clone.obb"],{})
        (d/p.pkg).mkdir()
        for f in originales(p,d)+res.firmados+res.obb+res.originales_obb():
            f.write_bytes(b"ok")
            res.huellas[str(f)] = hash_local(r,f,"sha256")
        v.adb.return_value = 0,"Success",""
        v.directorio.side_effect = lambda path: [("main.42."+path.split("/")[-1]+".obb",2)]
        v.shell.return_value = (0,"package:/data/base.apk","")

    def test_simulacion(self):
        simular(self.v,self.res)
        self.assertFalse(self.v.method_calls)
        self.assertIn("install-multiple -r",self.r.log.read_text(encoding="utf-8"))

    @patch("questcloner.instalacion.certificado",return_value="abc")
    def test_instalacion_y_recuperacion(self, firma):
        instalar(self.v,self.res,Mock())
        copia = recuperar(self.r,"QA")
        self.assertEqual(self.res.carpeta,copia.carpeta)
        deshacer(self.v,copia,Mock())
        self.assertIsNone(recuperar(self.r,"QA"))
        self.assertEqual([x.args[0] for x in self.v.adb.call_args_list],
                         ["pull","uninstall","install-multiple","push"]*2)
        self.assertEqual(comando_install(["App.apk"]),["install","-r","App.apk"])

    def test_obb_fallido(self):
        self.v.directorio.side_effect = None
        self.v.directorio.return_value = [(self.res.obb[0].name,5)]
        with self.assertRaisesRegex(Error,"size"):
            enviar(self.v,self.res.nuevo,self.res.obb,self.res.carpeta/self.res.nuevo)

    def test_subcarpeta(self):
        base = self.res.carpeta/self.res.nuevo
        (base/"update").mkdir()
        f = base/"update/datos.bin"
        f.write_bytes(b"ok")
        self.v.directorio.side_effect = lambda _: [("update/datos.bin",2)]
        enviar(self.v,self.res.nuevo,[f],base)
        self.assertTrue(self.v.adb.call_args.args[-1].endswith("/update/"))

    def test_alterado(self):
        self.res.firmados[0].write_bytes(b"corrupto")
        with self.assertRaises(Error):
            instalar(self.v,self.res,Mock())
        self.v.adb.assert_not_called()

    def test_cancelacion(self):
        self.r.cancelar()
        with self.assertRaises(Cancelado):
            self.res.comprobar(self.r)

    @patch("questcloner.instalacion.certificado",side_effect=["abc","abc","xyz","abc"])
    def test_otra_firma(self, firma):
        with self.assertRaisesRegex(Error,"signature differs"):
            instalar(self.v,self.res,Mock())
        self.assertNotIn("uninstall",[x.args[0] for x in self.v.adb.call_args_list])
