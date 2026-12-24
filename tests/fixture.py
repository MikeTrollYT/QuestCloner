"""Crea APK originales de prueba, sin acceso a un visor."""
import os
import subprocess as sp
from pathlib import Path
from questcloner.procesos import AAPT, JAVA


def crear(d, sdk):
    d.mkdir(exist_ok=True, parents=True)
    lib = sdk / "platforms/android-37.0/android.jar"
    xml = d / "AndroidManifest.xml"
    res = d / "res/values"
    res.mkdir(exist_ok=True, parents=True)
    (res / "strings.xml").write_text('<resources><string name="app_name">org.demo</string></resources>')
    sp.run([AAPT,"compile","--dir",d/"res","-o",d/"res.zip"],check=True)
    for name in ("App.apk","split.es.apk"):
        base = name == "App.apk"
        split = '' if base else 'split="config.es"'
        app = 'android:label="@string/app_name"' if base else 'android:hasCode="false"'
        xml.write_text(f'<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="org.demo" android:versionCode="42" android:versionName="2.1" {split}><uses-sdk android:minSdkVersion="26" android:targetSdkVersion="34"/><application {app}/></manifest>')
        sp.run([AAPT,"link","-I",lib,"--manifest",xml,"-o",d/name,*([d/"res.zip"] if base else [])],check=True)
    java = d / "Demo.java"
    java.write_text('package org.demo; public class Demo { public static String path(){return "/sdcard/Android/obb/org.demo";} }')
    javac = Path(os.environ["JAVA_HOME"]) / "bin/javac.exe"
    sp.run([javac,"--release","8",java],check=True)
    sp.run([JAVA,"-cp",sdk/"build-tools/36.0.0/lib/d8.jar","com.android.tools.r8.D8","--min-api","26","--output",d,d/"Demo.class"],check=True)
    from zipfile import ZipFile
    with ZipFile(d/"App.apk","a") as z:
        z.write(d/"classes.dex","classes.dex")


if __name__ == "__main__":
    crear(Path("fixture"),Path(os.environ["ANDROID_SDK_ROOT"]))
