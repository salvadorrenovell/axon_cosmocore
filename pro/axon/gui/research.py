import threading
from PyQt6.QtCore import QThread,pyqtSignal
from PyQt6.QtWidgets import (QDialog,QDialogButtonBox,QGridLayout,QLabel,QLineEdit,
                              QCheckBox,QDoubleSpinBox,QMessageBox)


class StudyWorker(QThread):
    message=pyqtSignal(str)
    def __init__(self,root,refs):
        super().__init__()
        self.stop=threading.Event()
        self.root=root
        self.refs=refs
        self.error=''
    def run(self):
        try:
            from axon.pipeline.study import study
            self.path=study(self.root,self.refs,self.message.emit,self.stop)
        except Exception as exc:
            self.error=str(exc) or type(exc).__name__


def references(parent):
    dialog=QDialog(parent)
    dialog.setWindowTitle('Informe de investigación')
    layout=QGridLayout(dialog)
    layout.addWidget(QLabel('Optimizar, reconstruir H(z) y generar PDF. Puede tardar varios minutos por modelo.'),0,0,1,4)
    layout.addWidget(QLabel('Tensiones opcionales. Marca solo mediciones independientes de todos los ajustes.'),1,0,1,4)
    for i,k in enumerate(['Independiente','Media','Error 1 σ','Fuente']):
        layout.addWidget(QLabel(k),2,i)
    inputs={}
    for i,k in enumerate(['H0','S8']):
        fields=[QCheckBox(k),QDoubleSpinBox(),QDoubleSpinBox(),QLineEdit()]
        for v in fields[1:3]:
            v.setDecimals(6)
            v.setRange(0,1000)
        inputs[k]=fields
        for j,w in enumerate(fields):
            layout.addWidget(w,3+i,j)
    actions=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
    actions.accepted.connect(dialog.accept)
    actions.rejected.connect(dialog.reject)
    layout.addWidget(actions,5,0,1,4)
    while dialog.exec():
        refs={k:dict(independent=True,mean=m.value(),sd=s.value(),source=src.text().strip())
              for k,(b,m,s,src) in inputs.items() if b.isChecked()}
        if all(r['source'] and r['sd']>0 and r['mean']>0 for r in refs.values()):
            return refs
        QMessageBox.warning(parent,'Referencia','Indica fuente, media positiva e incertidumbre positiva.')
