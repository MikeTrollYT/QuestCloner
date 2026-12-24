from tempfile import TemporaryDirectory
import unittest
from pathlib import Path
from unittest.mock import Mock
from PyQt6.QtGui import QImage,QColor
from questcloner.iconos import ficha,imagenes,mapa_recursos,recurso,raster,Error,cargar_ficha,leer_local


class Iconos(unittest.TestCase):
    def test_recursos(self):
        data="""  resource 0x7f000001 mipmap/icon
       (mdpi) (file) res/lo.png type=PNG
       (xxxhdpi) (file) res/hi.webp type=WEBP
       (anydpi) (file) res/ic.xml type=XML
  resource 0x7f000002 color/fondo
       () #ffffff"""
        tabla=mapa_recursos(data)
        self.assertEqual(imagenes(tabla["0x7f000001"]),["res/hi.webp","res/lo.png"])

    def test_seguridad(self):
        v=Mock()
        for ruta,nombre in (("/data/base.apk","../classes.dex"),("/a; echo.apk","res/i.png")):
            with self.assertRaises(Error):
                recurso(v,ruta,nombre)
        v.adb.assert_not_called()
        self.assertIsNone(raster(b"unzip: could not read"))

    def test_cache(self):
        with TemporaryDirectory() as t:
            d=Path(t)
            v=Mock(serial="QA")
            v.r.home=d
            img=QImage(10,10,QImage.Format.Format_RGB32)
            img.fill(QColor("#fdac12"))
            img.save(str(d/"i.png"))
            v.adb.side_effect=[(0,b"xml",""),(0,b"arsc",""),(0,(d/"i.png").read_bytes(),"")]
            v.r.ejecutar.return_value=(0,"application-label:'Demo'\napplication-label-es:'Prueba'\napplication-icon-160:'res/i.png'","")
            for _ in range(2):
                titulo,icono=ficha(v,"org.demo","/data/base.apk","1",200)
                self.assertEqual(titulo,"Prueba")
                self.assertFalse(icono.isNull())
            self.assertEqual(v.adb.call_count,3)
            self.assertEqual(len(list((d/"Iconos").glob("*.png"))),1)
            self.assertFalse(list((d/"Iconos").rglob("*.apk")))
            v.metadatos.return_value=("1",200)
            cargar_ficha(v,"org.demo","/data/base.apk")
            self.assertEqual(v.adb.call_count,3)
            self.assertEqual(leer_local(d,"QA","org.demo","/data/base.apk")[:3],("1",200,"Prueba"))
            self.assertIsNone(leer_local(d,"QA","org.demo","/data/otro/base.apk"))
            self.assertIsNone(leer_local(d,"OTRO","org.demo","/data/base.apk"))
            next((d/"Iconos").glob("*.png")).write_bytes(b"corrupto")
            self.assertIsNone(leer_local(d,"QA","org.demo","/data/base.apk"))
