from language import tr
import language as idioma
import hashlib
from dataclasses import dataclass
from PyQt6.QtCore import (QAbstractListModel,QModelIndex,Qt,QSize,QRectF,QPointF,QTimer,
                          QSortFilterProxyModel,pyqtSignal,QItemSelectionModel)
from PyQt6.QtGui import (QPainter,QBrush,QPen,QColor,QPixmap,QPainterPath,
                         QFontMetrics,QLinearGradient,QRadialGradient)
from PyQt6.QtWidgets import QListView,QStyledItemDelegate,QStyle,QAbstractItemView
from theme import ACC,SUB,MUTE,FG,CENTRO,GUI,PTR,fuente,vector
from icons import nombre_corto

ROL=Qt.ItemDataRole
IZQ=GUI.AlignLeft|GUI.AlignVCenter
DER=GUI.AlignRight|GUI.AlignVCenter


def peso(n):
    if n is None:return "…"
    if n<1024**2: return f"{n/1024:.0f} KB"
    if n>=1024**3: return f"{n/1024**3:.2f} GB".replace(".","," if idioma.actual=="es" else ".")
    return f"{n/1024**2:.1f} MB".replace(".","," if idioma.actual=="es" else ".")


def recortar(texto,font,ancho):
    return QFontMetrics(font).elidedText(texto,Qt.TextElideMode.ElideRight,int(max(0,ancho)))


def pintar_imagen(p,app,r):
    p.save()
    path=QPainterPath()
    path.addRoundedRect(r,r.width()*.22,r.height()*.22)
    p.setClipPath(path)
    if app.imagen is not None:
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        img=app.imagen
        lado=min(img.width(),img.height())
        p.drawImage(r,img,QRectF((img.width()-lado)/2,(img.height()-lado)/2,lado,lado))
    else:
        grad=QLinearGradient(r.topLeft(),r.bottomRight())
        grad.setColorAt(0,app.color.lighter(145))
        grad.setColorAt(1,app.color.darker(165))
        p.fillPath(path,grad)
        p.setPen(QColor("#ffffff"))
        p.setFont(fuente(int(r.width()*.37),True))
        p.drawText(r,CENTRO,"".join(w[0] for w in app.nombre.split()[:2]).upper())
    p.setClipping(False)
    p.setPen(QPen(QColor(255,255,255,30),1))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(path)
    p.restore()
    if app.clon:
        p.save()
        lado=29 if r.width()>64 else 21
        x,y=int(r.right()-lado*.73),int(r.top()-lado*.24)
        if r.left()<5:x,y=int(r.right()-lado),int(r.top())
        p.setPen(QPen(QColor("#161826"),2))
        p.setBrush(QColor("#8060f1"))
        p.drawRoundedRect(QRectF(x,y,lado,lado),lado*.36,lado*.36)
        p.drawPixmap(x+3,y+3,vector("clone","#ffffff",lado-6))
        p.restore()


def miniatura(app,n):
    pix=QPixmap(2*n,2*n)
    pix.fill(Qt.GlobalColor.transparent)
    p=QPainter(pix)
    p.scale(2,2)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    pintar_imagen(p,app,QRectF(1,1,n-2,n-2))
    p.end()
    pix.setDevicePixelRatio(2)
    return pix


@dataclass
class Aplicacion:
    pkg:str
    nombre:str=""
    version:str=""
    tam:int|None=None
    imagen:object=None
    clon:bool=False

    def __post_init__(self):
        if not self.nombre:self.nombre=nombre_corto(self.pkg)
        self.color=QColor.fromHsv(int(hashlib.sha256(self.pkg.encode()).hexdigest()[:4],16)%360,128,165)
        if self.imagen is not None:self.definir_icono(self.imagen)

    def definir_icono(self,img):
        if img is None or img.isNull():return
        self.imagen=img
        c=img.scaled(1,1,Qt.AspectRatioMode.IgnoreAspectRatio,Qt.TransformationMode.SmoothTransformation).pixelColor(0,0)
        if c.saturation()>35:self.color=QColor.fromHsv(c.hue(),145,195)


class Modelo(QAbstractListModel):
    def __init__(self,parent):
        super().__init__(parent)
        self.apps={}
        self.claves=[]
        self.indices={}

    def cargar(self,apps):
        self.beginResetModel()
        self.apps={a.pkg:a for a in apps}
        self.claves=list(self.apps)
        self.indices={p:i for i,p in enumerate(self.claves)}
        self.endResetModel()

    def cambio(self,pkg):
        idx=self.index(self.indices[pkg])
        self.dataChanged.emit(idx,idx)

    def rowCount(self,parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.claves)

    def data(self,index,role=ROL.DisplayRole):
        if not index.isValid() or index.row()>=len(self.claves):return None
        a=self.apps[self.claves[index.row()]]
        if role==ROL.UserRole:return a
        if role in (ROL.DisplayRole,ROL.AccessibleTextRole):return a.nombre+" "+a.pkg
        if role==ROL.ToolTipRole:
            return tr('{}\n{}\nVersión {}   ·   {}').format(f'{a.nombre}', f'{a.pkg}', f'{a.version or '…'}', f'{peso(a.tam)}')


class Filtro(QSortFilterProxyModel):
    orden="Paquete"

    def lessThan(self,a,b):
        def clave(indice):
            app=indice.data(ROL.UserRole)
            if self.orden=="Tamaño": return (-(app.tam or 0),app.pkg)
            return (app.nombre if self.orden=="Nombre" else app.pkg).casefold()
        return clave(a)<clave(b)


class Tarjeta(QStyledItemDelegate):
    def __init__(self,view):
        super().__init__(view)
        self.view=view
        self.check=vector("check","#ffffff",14)
        self.flecha=vector("right",MUTE,16)

    def sizeHint(self,op,idx):
        return self.view.celda

    def paint(self,p,op,idx):
        app=idx.data(ROL.UserRole)
        if not app:return
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        hover=bool(op.state & QStyle.StateFlag.State_MouseOver)
        sel=bool(op.state & QStyle.StateFlag.State_Selected)
        mosaico=self.view.mosaico
        r=QRectF(op.rect).adjusted(6,6,-6,-6) if mosaico else QRectF(op.rect).adjusted(6,4,-6,-4)
        w,h=r.width(),r.height()
        p.translate(r.topLeft())
        box=QPainterPath()
        box.addRoundedRect(QRectF(0,0,w,h),15 if mosaico else 12,15 if mosaico else 12)
        p.fillPath(box,QColor("#25223c" if sel else "#212433" if hover else "#181b27"))
        if mosaico:
            glow=QRadialGradient(QPointF(w/2,40),w*.74)
            color=QColor(app.color)
            color.setAlpha(96 if hover else 72)
            glow.setColorAt(0,color)
            color.setAlpha(0)
            glow.setColorAt(1,color)
            p.fillPath(box,glow)
        p.setPen(QPen(QColor("#a58aff" if sel else "#5a5777" if hover else "#2b2f3f"),2 if sel else 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(box)

        def linea(texto,x,y,l,alto,f,c,align=IZQ):
            p.setPen(QColor(c))
            p.setFont(f)
            p.drawText(QRectF(x,y,l,alto),align,recortar(texto,f,l))

        if mosaico:
            lado=min(h-96,w-48)
            imagen=QRectF((w-lado)/2,(h-70-lado)/2+1,lado,lado)
            pintar_imagen(p,app,imagen)
            linea(app.nombre,11,h-70,w-22,23,fuente(15,True),FG,CENTRO)
            linea(app.pkg,12,h-48,w-24,18,fuente(11),SUB,CENTRO)
            tam=peso(app.tam)
            version=f"v{app.version}" if app.version else "…"
            version=recortar(version,fuente(12),w-41-QFontMetrics(fuente(12)).horizontalAdvance(tam))
            linea(f"{version}   ·   {tam}",8,h-28,w-16,18,fuente(12),MUTE,CENTRO)
        else:
            pintar_imagen(p,app,QRectF(14,11,48,48))
            ancho=min(270,max(182,w*.36))
            linea(app.nombre,76,11,w-ancho-83,24,fuente(15,True),FG)
            linea(app.pkg,76,35,w-ancho-83,21,fuente(12),SUB)
            linea(("v"+app.version) if app.version else "…",w-ancho,0,ancho-138,h,fuente(13),SUB)
            linea(peso(app.tam),w-141,0,86,h,fuente(13,True),FG,DER)
            if not sel:p.drawPixmap(int(w-32),int(h/2-8),self.flecha)
        if sel:
            cx,cy=21 if mosaico and app.clon else int(w-(21 if mosaico else 25)),(21 if mosaico else int(h/2))
            p.setBrush(QColor("#8966ed"))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(QPointF(cx,cy),10,10)
            p.drawPixmap(cx-7,cy-7,self.check)
        p.restore()


class Galeria(QListView):
    seleccion=pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.mosaico=True
        self.celda=QSize(180,204)
        self.datos=Modelo(self)
        self.filtro=Filtro(self)
        self.filtro.setSourceModel(self.datos)
        self.filtro.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.setModel(self.filtro)
        self.setItemDelegate(Tarjeta(self))
        self.setMouseTracking(True)
        self.setCursor(PTR)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.setViewMode(QListView.ViewMode.IconMode)
        self.setMovement(QListView.Movement.Static)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setUniformItemSizes(True)
        self.setSpacing(0)
        self.setWrapping(True)
        self.setAccessibleName(tr('Aplicaciones instaladas'))
        self.clicked.connect(self.elegir)
        self.activated.connect(self.elegir)
        self.ordenar("Paquete")

    def elegir(self,idx):
        if idx.isValid():self.seleccion.emit(idx.data(ROL.UserRole).pkg)

    def ordenar(self,orden):
        self.filtro.orden=orden
        self.filtro.invalidate()
        self.filtro.sort(0)

    def buscar(self,texto):
        self.filtro.setFilterFixedString(texto.strip())

    def marcar(self,pkg,ver=False):
        if pkg not in self.datos.indices:return
        actual=self.filtro.mapFromSource(self.datos.index(self.datos.indices[pkg]))
        if actual.isValid():
            self.selectionModel().setCurrentIndex(actual,QItemSelectionModel.SelectionFlag.ClearAndSelect)
            if ver:self.scrollTo(actual)

    def vista(self,mosaico):
        self.mosaico=mosaico
        self.repartir()
        self.doItemsLayout()
        if self.currentIndex().isValid():self.scrollTo(self.currentIndex())

    def resizeEvent(self,event):
        super().resizeEvent(event)
        self.repartir()

    def repartir(self):
        if not hasattr(self,"mosaico"):return
        w=max(100,self.viewport().width()-1)
        cols=max(1,w//171) if self.mosaico else 1
        ancho=w//cols
        self.celda=QSize(ancho,min(222,max(198,ancho+11)) if self.mosaico else 78)
        self.setGridSize(self.celda)
        self.verticalScrollBar().setSingleStep(46)

