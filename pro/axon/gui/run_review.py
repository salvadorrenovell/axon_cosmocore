"""Read-only cross-run review with explicit scientific limits."""
import json
from PyQt6.QtCore import QThread,Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QDialog,QLabel,QHBoxLayout,QVBoxLayout,QTableWidget,
    QTableWidgetItem,QAbstractItemView,QHeaderView,QPushButton,QFileDialog,QMessageBox,
    QPlainTextEdit)
from pathlib import Path


class ReviewWorker(QThread):
    def __init__(self,paths,parent):
        super().__init__(parent)
        self.paths = paths
        self.error = self.result = None

    def run(self):
        try:
            from axon.stats.run_review import review
            self.result = review(self.paths)
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__


def fill(table,headers,rows):
    table.clear()
    table.setColumnCount(len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setRowCount(len(rows))
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.verticalHeader().hide()
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    for i,values in enumerate(rows):
        for j,value in enumerate(values):
            cell = QTableWidgetItem(str(value))
            cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if value=='Revisar':
                cell.setForeground(QColor('#ffc375'))
            table.setItem(i,j,cell)


def metric_row(key,rhat,bulk,tail):
    ok = rhat is not None and rhat<1.01 and min(bulk,tail)>=400
    return [key,'Indeterminado' if rhat is None else f'{rhat:.5f}',
            f'{bulk:.1f}',f'{tail:.1f}','Dentro de límites' if ok else 'Revisar']


class ReviewDialog(QDialog):
    def __init__(self,paths,parent):
        super().__init__(parent)
        self.setWindowTitle('AXON   /   Diagnóstico conjunto')
        self.resize(1000,760)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(22,18,22,18)
        self.box.setSpacing(10)
        head = QHBoxLayout()
        self.box.addLayout(head)
        self.title = QLabel('Verificando ejecuciones…')
        self.title.setObjectName('title')
        head.addWidget(self.title)
        head.addStretch()
        self.save = QPushButton('Exportar JSON')
        self.save.setEnabled(False)
        self.save.clicked.connect(self.write)
        head.addWidget(self.save)
        self.explain = QLabel('Comprobando datos, huellas y compatibilidad de las cadenas.')
        self.explain.setWordWrap(True)
        self.explain.setTextFormat(Qt.TextFormat.PlainText)
        self.box.addWidget(self.explain)
        self.worker = ReviewWorker(paths,self)
        self.worker.finished.connect(self.ready)
        self.worker.start()

    def reject(self):
        if not self.worker.isRunning():
            super().reject()

    def closeEvent(self,event):
        if self.worker.isRunning():
            event.ignore()
        else:
            super().closeEvent(event)

    def ready(self):
        if self.worker.error:
            self.title.setText('Selección incompatible')
            self.explain.setText(self.worker.error)
            self.box.addStretch()
            self.resize(790,220)
            return
        self.report = r = self.worker.result
        self.save.setEnabled(True)
        self.summary = QTableWidget()
        self.box.addWidget(self.summary,2)
        sources = r['sources']
        alerts = []
        if r['kind']=='replicas':
            self.title.setText(f"{r['mode']}   /   {r['model']}    ·    {len(sources)} réplicas")
            self.explain.setText(f"{r['retained']} pasos útiles por caminante. Se compara cada posición entre ejecuciones distintas. "
                                 "Los extremos de cada columna pueden proceder de caminantes diferentes.")
            rows = [metric_row(k,v['max_rhat'],v['min_bulk'],v['min_tail']) for k,v in r['parameters'].items()]
            fill(self.summary,['Parámetro','R̂ máximo','ESS central mín.','ESS colas mín.','Criterio'],rows)
            self.summary.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            self.sub = QLabel()
            self.box.addWidget(self.sub)
            self.detail = QTableWidget()
            self.box.addWidget(self.detail,4)
            self.summary.currentCellChanged.connect(self.walkers)
            self.summary.selectRow(0)
            self.walkers()
            if any(not v['within_limits'] for v in r['parameters'].values()):
                alerts.append('Revisar el ajuste. Amplía las réplicas y comprueba la mezcla antes de interpretar los intervalos.')
            alerts.append('R̂ debe ser inferior a 1,01 y ambos ESS al menos 400. Cumplir estos criterios no garantiza convergencia.')
        else:
            self.title.setText('Lite   /   Comparación de hipótesis')
            self.explain.setText('AIC aproximado a partir del mejor punto muestreado tras el descarte. Un Δ menor indica una puntuación más baja en esta selección.')
            fill(self.summary,['Modelo','k','−2 log L','AIC muestral','Δ AIC'],
                 [[v['model'],v['k'],f"{v['chi2_sample']:.4f}",f"{v['AIC_sample']:.4f}",f"{v['delta']:.4f}"] for v in r['table']])
            alerts.append('La calidad de la exploración afecta al orden. No se optimizó la verosimilitud ni se calcularon probabilidades de modelo.')
        for s in sources:
            label = f"{s['id']}  ·  semilla {s['seed']}"
            flags = list(s['warnings'])
            flags.extend(f"{p['x']} / {p['y']}   r = {p['r']:.4f}   ·   posible degeneración lineal" for p in s['strong_pairs'])
            flags.extend('Sin variación en '+k for k in s['constant'])
            alerts.append(label+'   ·   '+('   /   '.join(flags) or 'Sin avisos individuales'))
        memo = QPlainTextEdit()
        memo.setReadOnly(True)
        memo.setPlainText('\n'.join(alerts))
        memo.setStyleSheet('color:#ffcb80')
        self.box.addWidget(memo,3)

    def walkers(self,*_):
        i = self.summary.currentRow()
        if i<0:
            return
        key = list(self.report['parameters'])[i]
        self.sub.setText(key+'    /    Diagnóstico por posición de caminante')
        fill(self.detail,['Caminante','R̂','ESS central','ESS de colas','Criterio'],
             [metric_row(k+1,v['rhat'],v['bulk'],v['tail']) for k,v in
              enumerate(self.report['parameters'][key]['walkers'])])

    def write(self):
        name,_ = QFileDialog.getSaveFileName(self,'Guardar diagnóstico','AXON_diagnostico.json','JSON (*.json)')
        if name:
            try:
                Path(name).write_text(json.dumps(self.report,indent=2,allow_nan=False,ensure_ascii=False),encoding='utf8')
            except (OSError,ValueError) as exc:
                QMessageBox.warning(self,'AXON',str(exc))
