import hashlib
import unittest
from unittest.mock import patch, Mock
from pathlib import Path
from tempfile import TemporaryDirectory
from questcloner.adb import Plan
from questcloner.extraccion import preparar,hash_local
from questcloner.procesos import Ejecutor,Error
from questcloner.instalacion import instalar,deshacer,recuperar,Resultado,simular
from questcloner.partidas import respaldar,transferir,carpeta_files,archivos_locales


class Partidas(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.r=Ejecutor(carpeta=Path(tmp.name))
        self.v=Mock(r=self.r,serial="QA")
        self.p=Plan("QA","com.demo","42",("/base.apk",),None,True)
        self.d=preparar(self.p.pkg,self.r.home)
        self.nuevo="com.personal.demo"
        self.origen=carpeta_files(self.p.pkg)
        self.destino=carpeta_files(self.nuevo)
        self.datos={self.origen+"/saves/día 1.sav":b"nivel-7",self.origen+"/.estado":b"estado"}
        self.instalados={self.p.pkg}
        self.v.directorio.side_effect=lambda ruta:tuple(sorted((k[len(ruta)+1:],len(b)) for k,b in self.datos.items() if k.startswith(ruta+"/")))
        self.v.detectar.return_value=self.p
        self.v.shell.side_effect=self.shell
        self.v.adb.side_effect=self.adb
        self.cambios=[]
        firma=patch("questcloner.instalacion.certificado",return_value="original")
        firma.start()
        self.addCleanup(firma.stop)

    def shell(self,*args,**kw):
        if args[0]=="pm":
            return (0,"package:/data/base.apk","") if args[2] in self.instalados else (1,"","")
        if args[0]=="md5sum":
            data=b"clon" if args[1]=="/data/base.apk" else self.datos[args[1]]
            return 0,hashlib.md5(data).hexdigest()+"  "+args[1],""
        if args[0]=="mkdir":return 0,"",""
        raise ValueError(args)

    def adb(self,cmd,*args,**kw):
        if cmd=="pull":
            data=b"clon" if args[0]=="/data/base.apk" else self.datos[args[0]]
            args[1].write_bytes(data)
            return 0,"",""
        self.cambios.append(cmd)
        if cmd=="uninstall":
            self.instalados.remove(args[0])
            self.datos={k:v for k,v in self.datos.items() if not k.startswith(carpeta_files(args[0])+"/")}
        elif cmd=="install":
            self.instalados.add(self.p.pkg if args[-1].name=="App.apk" else self.nuevo)
        elif cmd=="push":
            self.datos[args[1]]=args[0].read_bytes()
        else:raise ValueError(cmd)
        return 0,"Success",""

    def preparar(self,conservar):
        original,firmado=self.d/"App.apk",self.d/"firmado.apk"
        original.write_bytes(b"base")
        firmado.write_bytes(b"clon")
        rutas=respaldar(self.v,self.p,self.d,Mock())
        huellas={str(a):hash_local(self.r,a,"sha256") for a in [original,firmado,*archivos_locales(self.d,rutas)]}
        return Resultado(self.p,self.nuevo,self.d,[firmado],[],huellas,rutas,conservar)

    def test_instalar_y_deshacer(self):
        res=self.preparar(False)
        instalar(self.v,res,Mock())
        self.assertNotIn(self.p.pkg,self.instalados)
        self.assertEqual(self.datos[self.destino+"/saves/día 1.sav"],b"nivel-7")
        deshacer(self.v,recuperar(self.r,self.p.serial),Mock())
        self.assertIn(self.p.pkg,self.instalados)
        self.assertEqual(self.datos[self.origen+"/.estado"],b"estado")
        self.assertEqual(self.datos[self.origen+"/saves/día 1.sav"],b"nivel-7")

    def test_conservar(self):
        res=self.preparar(True)
        simular(self.v,res)
        self.assertEqual(self.cambios,[])
        instalar(self.v,res,Mock())
        self.assertEqual(self.instalados,{self.p.pkg,self.nuevo})
        self.assertNotIn("uninstall",self.cambios)
        self.datos[self.origen+"/.estado"]=b"progreso nuevo"
        deshacer(self.v,recuperar(self.r,self.p.serial),Mock())
        self.assertEqual(self.instalados,{self.p.pkg})
        self.assertEqual(self.datos[self.origen+"/.estado"],b"progreso nuevo")

    def test_no_sobrescribir(self):
        res=self.preparar(False)
        self.datos[self.destino+"/.estado"]=b"previo"
        with self.assertRaisesRegex(Error,"data differs"):instalar(self.v,res,Mock())
        self.assertFalse(self.cambios)

    def test_cambio_remoto(self):
        res=self.preparar(False)
        self.datos[self.origen+"/.estado"]=b"CAMBIO"
        with self.assertRaisesRegex(Error,"changed"):instalar(self.v,res,Mock())
        self.assertFalse(self.cambios)

    def test_cambio_local(self):
        res=self.preparar(False)
        (self.d/"Partidas"/".estado").write_bytes(b"modificado")
        with self.assertRaises(Error):instalar(self.v,res,Mock())
        self.assertFalse(self.cambios)

    def test_listado_cambia(self):
        with self.assertRaisesRegex(Error,"files changed"):
            respaldar(self.v,self.p,self.d,Mock(),(("faltante",1),))
        self.v.adb.assert_not_called()

    def test_vacio(self):
        self.datos.clear()
        with self.assertRaisesRegex(Error,"accessible"):respaldar(self.v,self.p,self.d,Mock())
        self.v.adb.assert_not_called()
