"""Shared Lite and Precision run browser."""
from datetime import datetime
from pathlib import Path
import math
from PyQt6.QtCore import Qt, QThread, QUrl, QRectF, pyqtSignal
from PyQt6.QtGui import QColor, QDesktopServices, QPainter, QPen
from PyQt6.QtWidgets import (QWidget,QHBoxLayout,QVBoxLayout,QLabel,QLineEdit,QComboBox,
    QPushButton,QFileDialog,QTableWidget,QTableWidgetItem,QAbstractItemView,QHeaderView,
    QPlainTextEdit,QSplitter)
from .catalog import scan,common

from .session_text import ui
STATUS={'complete','running','interrupted','failed','cancelled'}


class Indexer(QThread):
    def __init__(self,root):
        super().__init__()
        self.root = root
        self.result = ([],[])

    def run(self):
        try:
            self.result = scan(self.root,self.isInterruptionRequested)
        except OSError as exc:
            self.result = ([],[str(exc)])


class Intervals(QWidget):
    def __init__(self,studio):
        super().__init__()
        self.studio = studio
        self.rows = []
        self.setMinimumHeight(138)

    def paintEvent(self,event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(),QColor(self.studio.card))
        p.setPen(QColor(self.studio.fg))
        if not self.rows:
            p.drawText(self.rect(),Qt.AlignmentFlag.AlignCenter,ui('common'))
            return
        lo = min(v[0] for _,v in self.rows)
        hi = max(v[2] for _,v in self.rows)
        span = hi-lo
        left,right = 166,self.width()-285
        def pos(x):
            return left+(right-left)*((x-lo)/span if span and math.isfinite(span) else .5)
        height = (self.height()-32)/len(self.rows)
        for i in range(5):
            x = left+(right-left)*i/4
            p.setPen(QPen(QColor('#70839a'),.45,Qt.PenStyle.DotLine))
            p.drawLine(int(x),8,int(x),self.height()-30)
            p.setPen(QColor(self.studio.fg))
            p.drawText(QRectF(x-44,self.height()-27,88,22),Qt.AlignmentFlag.AlignCenter,
                       f'{lo+span*i/4:.5g}' if span or i==2 else '')
        for i,(name,(a,b,c)) in enumerate(self.rows):
            y = int(height*(i+.5))
            color = QColor([self.studio.accent,'#89bfff','#ffbc78','#c5a5ff','#f08da7','#8ad8fa'][i])
            p.setPen(QPen(color,3))
            p.drawLine(int(pos(a)),y,int(pos(c)),y)
            for x in (a,c):
                p.drawLine(int(pos(x)),y-4,int(pos(x)),y+4)
            p.setBrush(color)
            p.drawEllipse(int(pos(b))-4,y-4,8,8)
            p.setPen(QColor(self.studio.fg))
            p.drawText(16,y+5,p.fontMetrics().elidedText(name,Qt.TextElideMode.ElideRight,132))
            p.drawText(right+30,y+5,f'{b:.6g}   [{a:.6g}, {c:.6g}]')


class Experiments(QWidget):
    open_precision = pyqtSignal(object)

    def __init__(self,studio):
        super().__init__()
        self.studio = studio
        self.root = Path.home()/'AXON'
        self.indexer = None
        self.rows = []
        self.visible = []
        self.selected = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0,12,0,0)
        layout.setSpacing(10)
        def row():
            r = QHBoxLayout()
            layout.addLayout(r)
            return r
        def button(bar,title,callback):
            b = QPushButton(title)
            b.clicked.connect(callback)
            bar.addWidget(b)
            return b
        header = row()
        title = QLabel('Experimentos')
        title.setStyleSheet('font-size:18pt;font-weight:600')
        header.addWidget(title)
        self.total = QLabel()
        header.addWidget(self.total)
        header.addStretch()
        self.review_btn = button(header,'Diagnóstico conjunto',self.review_runs)
        self.review_btn.setObjectName('primary')
        self.review_btn.setToolTip(ui('tip'))
        self.home = button(header,'Mis trabajos',lambda:self.reload(Path.home()/'AXON'))
        self.choose = button(header,'Elegir carpeta…',self.browse)
        self.update_btn = button(header,'Actualizar',lambda:self.reload(self.root))
        filters = row()
        self.query = QLineEdit()
        self.query.setPlaceholderText(ui('find'))
        filters.addWidget(self.query,1)
        self.mode = QComboBox()
        self.mode.addItems([ui('modes'),'Lite','Precision'])
        filters.addWidget(self.mode)
        self.state = QComboBox()
        self.state.addItems(ui('filters').split(';'))
        filters.addWidget(self.state)
        self.query.textChanged.connect(self.filter)
        self.mode.currentIndexChanged.connect(self.filter)
        self.state.currentIndexChanged.connect(self.filter)
        self.open = button(filters,'Abrir carpeta',self.folder)
        self.recover = button(filters,'Ver en Precision',lambda:self.open_precision.emit(self.selected[0].folder))
        splitter = QSplitter(Qt.Orientation.Vertical)
        layout.addWidget(splitter,1)
        self.table = QTableWidget(0,7)
        self.table.setHorizontalHeaderLabels(['Fecha','Modelo','Modo','Datos','Método','Estado','Revisión'])
        self.table.verticalHeader().hide()
        self.table.setStyleSheet("QTableWidget::item {padding: 0 8px} QTableWidget::item:selected {background:#214658}")
        self.table.verticalHeader().setDefaultSectionSize(35)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        for column,width in enumerate((158,116,110,220,168,122,110)):
            self.table.setColumnWidth(column,width)
        self.table.horizontalHeader().setSectionResizeMode(3,QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self.selection)
        splitter.addWidget(self.table)
        bottom = QWidget()
        box = QVBoxLayout(bottom)
        box.setContentsMargins(0,6,0,0)
        toolbar = QHBoxLayout()
        box.addLayout(toolbar)
        toolbar.addWidget(QLabel('Comparar   /   Mediana e intervalo P16–P84'))
        self.param = QComboBox()
        self.param.setMinimumWidth(118)
        self.param.currentTextChanged.connect(self.chart)
        toolbar.addWidget(self.param)
        toolbar.addStretch()
        self.inspect = button(toolbar,'Explorar resultado',lambda:self.studio.inspect_folder(self.selected[0].folder))
        self.inspect.setObjectName('primary')
        self.compare = button(toolbar,'Seleccionar hasta 6',self.choose_first)
        box.addWidget(QLabel('Usa Ctrl o Mayús para seleccionar varias filas. La gráfica compara resúmenes guardados.'))
        self.plot = Intervals(studio)
        box.addWidget(self.plot,2)
        self.info = QPlainTextEdit()
        self.info.setReadOnly(True)
        self.info.setMinimumHeight(62)
        box.addWidget(self.info,1)
        splitter.addWidget(bottom)
        splitter.setSizes([280,340])
        self.footer = QLabel()
        self.footer.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.footer)
        self.selection()

    def review_runs(self):
        from .run_review import ReviewDialog
        ReviewDialog([r.folder for r in self.selected],self).exec()

    def browse(self):
        name = QFileDialog.getExistingDirectory(self,ui('browse'),str(self.root))
        if name:
            self.reload(Path(name))

    def reload(self,root):
        if self.indexer is not None:
            return
        self.root = root
        self.rows = []
        self.filter()
        self.total.setText(ui('reading'))
        for b in (self.choose,self.home,self.update_btn):
            b.setEnabled(False)
        self.indexer = Indexer(root)
        self.indexer.finished.connect(self.loaded)
        self.indexer.start()

    def loaded(self):
        self.rows,errors = self.indexer.result
        for widget in (self.query,self.mode,self.state):
            widget.blockSignals(True)
            if widget is self.query:
                widget.clear()
            else:
                widget.setCurrentIndex(0)
            widget.blockSignals(False)
        self.indexer.deleteLater()
        self.indexer = None
        for b in (self.choose,self.home,self.update_btn):
            b.setEnabled(True)
        omitted = f'{ui("skip")} · {len(errors)}' if errors else ui('read')
        self.footer.setText(f'{omitted}    ·    {self.root.name}    /    {ui("light")}')
        self.footer.setToolTip('\n'.join([str(self.root),*errors[:20]]))
        self.filter()

    def filter(self,*_):
        text = self.query.text().casefold().strip()
        mode = self.mode.currentText()
        state = self.state.currentIndex()
        self.visible = [r for r in self.rows if
            (not self.mode.currentIndex() or r.mode==mode) and
            (not state or (state==1 and r.intervals) or (state==2 and r.warnings) or
             (state==3 and not r.intervals)) and
            text in ' '.join((r.model,r.data,r.folder.name,r.method)).casefold()]
        self.total.setText(f'   {ui("jobs")} · {len(self.visible)} / {len(self.rows)}')
        self.table.blockSignals(True)
        self.table.clearSelection()
        self.table.setRowCount(len(self.visible))
        for i,r in enumerate(self.visible):
            stamp = datetime.fromtimestamp(r.modified).strftime('%d/%m/%y  %H:%M')
            for j,label in enumerate((stamp,r.model,r.mode,r.data,r.method,ui(r.state) if r.state in STATUS else r.state,
                                      f'{ui("warn")} · {len(r.warnings)}' if r.warnings else ui('ok'))):
                item = QTableWidgetItem(label)
                item.setToolTip(label+'\n'+str(r.folder))
                if j==6 and r.warnings:
                    item.setForeground(QColor('#ffbc78'))
                self.table.setItem(i,j,item)
        if self.visible:
            self.table.selectRow(0)
        self.table.blockSignals(False)
        self.selection()

    def choose_first(self):
        from PyQt6.QtCore import QItemSelectionModel
        flags = QItemSelectionModel.SelectionFlag
        self.table.blockSignals(True)
        self.table.clearSelection()
        count = 0
        for i,r in enumerate(self.visible):
            if r.intervals:
                self.table.selectionModel().select(self.table.model().index(i,0),flags.Select|flags.Rows)
                count += 1
                if count==6:
                    break
        self.table.blockSignals(False)
        self.selection()

    def folder(self):
        if len(self.selected)==1:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.selected[0].folder)))

    def selection(self):
        rows = sorted(i.row() for i in self.table.selectionModel().selectedRows())
        self.selected = entries = [self.visible[i] for i in rows]
        self.review_btn.setEnabled(2<=len(entries)<=6 and all(r.intervals for r in entries))
        self.inspect.setEnabled(len(entries)==1 and bool(entries[0].intervals))
        self.open.setEnabled(len(entries)==1)
        self.recover.setEnabled(len(entries)==1 and entries[0].mode=='Precision')
        self.compare.setEnabled(any(r.intervals for r in self.visible))
        keys = common(entries) if len(entries)<=6 else []
        previous = self.param.currentText()
        self.param.blockSignals(True)
        self.param.clear()
        self.param.addItems(keys)
        if previous in keys:
            self.param.setCurrentText(previous)
        self.param.blockSignals(False)
        notes = []
        if not entries:
            notes.append(ui('empty'))
        elif len(entries)>6:
            notes.append(ui('six'))
        elif not keys:
            notes.append(ui('compare'))
        elif len({r.signature for r in entries})>1:
            notes.append(ui('different'))
        for i,r in enumerate(entries[:6]):
            notes.append(f"{i+1}   {r.model}   ·   "+('   /   '.join(r.warnings) or ui('ok')))
        self.info.setPlainText('\n'.join(notes))
        self.chart()

    def chart(self,*_):
        key = self.param.currentText()
        self.plot.rows = [(f'{i+1}   {r.model}',r.intervals[key]) for i,r in enumerate(self.selected)] if key else []
        self.plot.update()
