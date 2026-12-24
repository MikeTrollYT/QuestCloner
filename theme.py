from language import tr
"""Paleta, tipografía e iconos vectoriales de los controles de escritorio."""
from PyQt6.QtCore import Qt, QSize, QRectF, QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt6.QtGui import (QColor, QFont, QIcon, QPainter, QPixmap, QLinearGradient,
                         QRadialGradient, QPainterPath, QPen, QPalette)
from PyQt6.QtSvg import QSvgRenderer
from processes import TOOLS
from PyQt6.QtWidgets import (QApplication, QLabel, QPushButton, QHBoxLayout, QVBoxLayout,
                             QFrame, QAbstractButton, QWidget, QSizePolicy)

FG, SUB, MUTE, ACC, GREEN = "#f4f4fa","#adb0c5","#8b90aa","#b7a4ff","#51dfb1"
BG, PANEL, FIELD, LINE = "#0e1018","#151722","#1b1e2c","#2a2d3e"
GUI = Qt.AlignmentFlag
CENTRO = GUI.AlignCenter
PTR = Qt.CursorShape.PointingHandCursor

DIBUJOS = {
"ajustes":'<path d="M3 6h4m4 0h10M3 12h10m4 0h4M3 18h4m4 0h10"/><circle cx="9" cy="6" r="2"/><circle cx="15" cy="12" r="2"/><circle cx="9" cy="18" r="2"/>',
"grid":'<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
"list":'<path d="M8 5h13M8 12h13M8 19h13M3 5h.3M3 12h.3M3 19h.3"/>',
"search":'<circle cx="10.5" cy="10.5" r="7"/><path d="m16 16 5 5"/>',
"folder":'<path d="M2 7V5a1 1 0 0 1 1-1h6l2 2h10a1 1 0 0 1 1 1v11a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V7zm0 2h20"/>',
"refresh":'<path d="M20 10a8 8 0 0 0-14-4L3 9m0-5v5h5m-4 5a8 8 0 0 0 14 4l3-3m0 5v-5h-5"/>',
"down":'<path d="m6 9 6 6 6-6"/>',
"up":'<path d="m6 15 6-6 6 6"/>',
"right":'<path d="m9 6 6 6-6 6"/>',
"check":'<path d="m4 12 5 5 11-11"/>',
"vr":'<path d="M2 15 3 8a3 3 0 0 1 3-3h12a3 3 0 0 1 3 3l1 7c.5 4-4.5 5-6.5 2L14 15.5q-2-2-4 0L8.5 17C6 20 1.5 19 2 15Z"/><path d="M7 10v2m10-2v2"/>',
"clone":'<rect x="3" y="3" width="13" height="13" rx="3"/><path d="M9 19a3 3 0 0 0 3 2h6a3 3 0 0 0 3-3v-6a3 3 0 0 0-2-3"/>',
"undo":'<path d="M4 4v6h6M4 10a8.5 8.5 0 1 1 2 8"/>',
"sort":'<path d="M4 5h16M4 12h11M4 19h6"/>',
"bin":'<path d="M3 6h18M9 6V3h6v3m-10 0 1 14h12l1-14m-9 4v6m4-6v6"/>',
"log":'<path d="m3 5 7 7-7 7m10-1h8"/>',
"play":'<path d="m6 4 14 8-14 8Z"/>',
"shield":'<path d="M12 2 3.5 6v5Q4 18 12 22q8-4 8.5-11V6Z"/><path d="m8 12 2.5 2.5 5.5-6"/>',
"box":'<path d="m12 2 9 5v10l-9 5-9-5V7ZM3 7l9 5 9-5m-9 5v10M7.5 4.5l9 5"/>',
"x":'<path d="m6 6 12 12M6 18 18 6"/>',
"info":'<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-9v.4"/>',
"file":'<path d="M5 3h10l4 4v14H5zM14 3v5h5M9 12h6m-6 4h6"/>',
"link":'<path d="M13 3h8v8m0-8L10 14m0-10H4v16h16v-6"/>',
}

def fuente(px=13,bold=False):
    f=QFont("Segoe UI")
    f.setPixelSize(px)
    f.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
    return f


def vector(dibujo, color=SUB, size=20):
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round">{DIBUJOS[dibujo]}</svg>'
    pix=QPixmap(size*2,size*2)
    pix.fill(Qt.GlobalColor.transparent)
    p=QPainter(pix)
    QSvgRenderer(svg.encode()).render(p)
    p.end()
    pix.setDevicePixelRatio(2)
    return pix


def marca(size=36):
    pix=QPixmap(str(TOOLS/"headset.png")).scaled(size*2,size*2,Qt.AspectRatioMode.KeepAspectRatio,
                                               Qt.TransformationMode.SmoothTransformation)
    pix.setDevicePixelRatio(2)
    return pix


def tema(app):
    app.setStyle("Fusion")
    app.setFont(fuente(14))
    app.setWindowIcon(QIcon(str(TOOLS/"headset.png")))
    pal=app.palette()
    for role, color in [(QPalette.ColorRole.Window,BG),(QPalette.ColorRole.Base,FIELD),
                        (QPalette.ColorRole.Text,FG),(QPalette.ColorRole.Button,FIELD),
                        (QPalette.ColorRole.WindowText,FG),(QPalette.ColorRole.ButtonText,FG),
                        (QPalette.ColorRole.PlaceholderText,MUTE),(QPalette.ColorRole.Highlight,"#7353d8"),
                        (QPalette.ColorRole.HighlightedText,"#ffffff")]:
        pal.setColor(role,QColor(color))
    app.setPalette(pal)
    app.setStyleSheet("""
    QWidget { color:#f4f4fa; outline:0; }
    QFrame, QLabel { border:0; background:transparent; }
    QToolTip { color:#fafaff; background:#282c3a; padding:6px; border:1px solid #44475c; }
    QFrame#cab {background:#12141e; border-bottom:1px solid #282b3c;}
    QFrame#rail {background:#151722; border-left:1px solid #282b3a;}
    QFrame#pie {background:#13151f; border-top:1px solid #2b2e3e;}
    QFrame#borde {background:#1b1e2b; border:1px solid #2c3041; border-radius:11px;}
    QFrame#grupo {background:#191c28; border:1px solid #2b2f3f; border-radius:10px;}
    QPushButton {border:1px solid #303447; background:#1b1e2c; padding:0 12px; border-radius:9px; color:#d5d7e7;}
    QPushButton:hover {background:#282b3f; border-color:#4b4d69; color:white;}
    QPushButton:pressed {background:#31344b;}
    QPushButton:focus, QLineEdit:focus, QComboBox:focus {border:1px solid #9276f8;}
    QPushButton:disabled {color:#767c93;background:transparent;border-color:transparent;}
    QPushButton#plano, QPushButton#modo {background:transparent; border:1px solid transparent; padding:0 7px;}
    QPushButton#plano:hover, QPushButton#modo:hover {background:#292c40;}
    QPushButton#modo:checked {background:#393256; border-color:#544775; color:#e7dfff;}
    QPushButton#plano:focus, QPushButton#modo:focus {border:1px solid #7465b9;}
    QPushButton#principal {background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #9676fb,stop:1 #7052e6);
        color:white; border:1px solid #9a80ff; border-radius:11px;}
    QPushButton#principal:hover {background:#977aff;}
    QPushButton#principal:pressed {background:#6d52db;}
    QPushButton#principal:disabled {background:#312c4a; color:#a59bc7; border-color:#40395e;}
    QLineEdit, QComboBox {border:1px solid #303446; background:#1b1e2b; border-radius:10px; padding:0 11px;}
    QComboBox::drop-down {width:0px; border:0;}
    QComboBox QAbstractItemView, QMenu {background:#202334; color:#eeeef6; border:1px solid #3c4054; padding:5px; selection-background-color:#393255;}
    QMenu::item {padding:8px 18px; border-radius:6px;}
    QMenu::item:selected {background:#393255;}
    QMenu::item:disabled {color:#878ba1;}
    QScrollArea, QListView, QPlainTextEdit {border:0; background:transparent;}
    QScrollBar:vertical {width:7px; background:transparent; margin:0;}
    QScrollBar::handle:vertical {background:#393d52; min-height:32px; border-radius:3px;}
    QScrollBar::handle:vertical:hover {background:#666183;}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {height:0;}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {background:transparent;}
    QCheckBox {spacing:9px; color:#d1d2e3;}
    QCheckBox:disabled {color:#7c8097;}
    QCheckBox::indicator {width:17px; height:17px; border:1px solid #585e77; border-radius:5px; background:#191c29;}
    QCheckBox::indicator:checked {background:#8665f5; border-color:#997cff;}
    QCheckBox:focus {color:#c8b9ff;}
    QProgressBar {background:#2b2d42; border:0; border-radius:3px; }
    QProgressBar::chunk {background:#a18aff; border-radius:3px;}
    QMessageBox {background:#151722;}
    QMessageBox QPushButton {min-height:34px; min-width:78px;}
    """)


def caja(parent=None,vertical=False,m=0,gap=0):
    layout=(QVBoxLayout if vertical else QHBoxLayout)(parent)
    layout.setContentsMargins(*((m,)*4 if isinstance(m,int) else m))
    layout.setSpacing(gap)
    return layout


def marco(nombre):
    w=QFrame()
    w.setObjectName(nombre)
    return w


def label(text="",size=14,color=FG,bold=False,wrap=False):
    w=QLabel(text)
    w.setTextFormat(Qt.TextFormat.PlainText)
    w.setFont(fuente(size,bold))
    w.setStyleSheet(f"color:{color};")
    w.setWordWrap(wrap)
    return w


def simbolo(nombre,color=SUB,size=18):
    w=label()
    w.setPixmap(vector(nombre,color,size))
    w.setFixedSize(size,size)
    return w


def boton(texto="",icono=None,nombre="",tip="",h=38):
    b=QPushButton(texto)
    b.setObjectName(nombre)
    b.setFont(fuente(13,True))
    b.setFixedHeight(h)
    b.setCursor(PTR)
    if icono:
        b.setIcon(QIcon(vector(icono,SUB if nombre!="principal" else "#ffffff",18)))
        b.setIconSize(QSize(18,18))
        if not texto:
            b.setFixedWidth(h)
    if tip:
        b.setToolTip(tip)
        b.setAccessibleName(tip)
    return b


def borde():
    w=marco("")
    w.setFixedHeight(1)
    w.setStyleSheet("background:#2a2d3d;")
    return w


class Interruptor(QAbstractButton):
    def __init__(self):
        super().__init__()
        self.setCheckable(True)
        self.setCursor(PTR)
        self.setFixedSize(44,26)
        self.setAccessibleName(tr('Modo simulación'))
        self._pos=1.
        self.setChecked(True)
        self.anim=QPropertyAnimation(self,b"posicion")
        self.anim.setDuration(145)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toggled.connect(self.mover)

    def mover(self,valor):
        self.anim.stop()
        self.anim.setStartValue(self._pos)
        self.anim.setEndValue(float(valor))
        self.anim.start()

    @pyqtProperty(float)
    def posicion(self):
        return self._pos

    @posicion.setter
    def posicion(self,n):
        self._pos=n
        self.update()

    def paintEvent(self,e):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.isEnabled(): p.setOpacity(0.55)
        p.setPen(QPen(QColor("#dfd5ff"),1) if self.hasFocus() else Qt.PenStyle.NoPen)
        p.setBrush(QColor("#8d6afb" if self.isChecked() else "#50546d"))
        p.drawRoundedRect(QRectF(1,1,42,24),12,12)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("white"))
        p.drawEllipse(QRectF(4+18*self._pos,4,18,18))
        p.end()


class Ilustracion(QWidget):
    """Ilustración de capas para el estado sin selección."""
    def __init__(self,headset=False):
        super().__init__()
        self.headset=headset
        self.setFixedHeight(164 if headset else 148)

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(self.width()/2,self.height()/2)
        glow=QRadialGradient(0,0,73)
        glow.setColorAt(0,QColor(122,83,238,93))
        glow.setColorAt(1,QColor(94,59,201,0))
        p.fillRect(QRectF(-120,-78,240,156),glow)
        for radius in (68,92,118):
            p.setPen(QPen(QColor(160,139,255,42),1,Qt.PenStyle.DotLine))
            p.drawEllipse(QRectF(-radius,-radius*.46,radius*2,radius*.92))
        if self.headset:
            p.drawPixmap(-76,-76,marca(152))
        else:
            for i,y in enumerate([20,1,-18]):
                p.save()
                p.translate(0,y)
                p.scale(1,.58)
                p.rotate(45)
                grad=QLinearGradient(-34,-34,34,34)
                grad.setColorAt(0,QColor(["#37265e","#5934ac","#e1dcff"][i]))
                grad.setColorAt(1,QColor(["#261c48","#443181","#8261fc"][i]))
                p.setPen(QPen(QColor(["#7356b9","#a991ff","#e1dcff"][i]),1.8))
                p.setBrush(grad)
                p.drawRoundedRect(QRectF(-37,-37,74,74),13,13)
                p.restore()
            p.drawPixmap(-13,-31,vector("clone","#45309b",26))
        for x,y in [(-71,-34),(81,22),(55,-46),(-54,44)]:
            p.setPen(QPen(QColor("#aa94e7"),1.4))
            p.drawLine(x-3,y,x+3,y)
            p.drawLine(x,y-3,x,y+3)
        p.end()
