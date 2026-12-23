from pathlib import Path
from dataclasses import replace
from PyQt6.QtCore import QThread,pyqtSignal,QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QProgressBar,QSpinBox,
                             QCheckBox,QFileDialog,QPlainTextEdit)


class Task(QThread):
    progress=pyqtSignal(float,str)
    def __init__(self,runner,estimate):
        super().__init__()
        self.runner=runner
        self.estimate=estimate
        self.error=''
    def run(self):
        try:
            self.result=self.runner.estimate() if self.estimate else self.runner.run(self.progress.emit)
        except Exception as e:
            self.error=str(e) or type(e).__name__


class CampaignPage(QWidget):
    def __init__(self,studio):
        super().__init__()
        self.studio=studio
        self.task=None
        self.folder=None
        box=QVBoxLayout(self)
        heading=QLabel('Muestreo adaptativo    /    Metropolis · 6 cadenas independientes')
        heading.setStyleSheet('font-size:16pt;font-weight:bold')
        box.addWidget(heading)
        desc=QLabel('Usa los datos y la cosmología actuales. Ejecución en serie con propuesta fija. '
          'Termina después de dos controles consecutivos con R̂ < 1,01 y ESS central y de colas ≥ 400, '
          'desde 1.000 pasos útiles, o al alcanzar el máximo. Revisa los avisos antes de interpretar.')
        desc.setWordWrap(True)
        box.addWidget(desc)
        self.model=QLabel()
        self.model.setWordWrap(True)
        box.addWidget(self.model)
        options=QHBoxLayout()
        box.addLayout(options)
        self.controls=[]
        for k,title,lo,hi,value in [('steps','Máximo',100,1000000,12000),('burn','Descarte',0,999999,2000),
                                    ('block','Bloque',10,5000,500),('seed','Semilla',0,2147483640,42)]:
            v=QSpinBox()
            v.setRange(lo,hi)
            v.setValue(value)
            options.addWidget(QLabel(title))
            options.addWidget(v)
            setattr(self,k,v)
            self.controls.append(v)
        self.fast=QCheckBox('Acelerar LCDM, wCDM, oLCDM o CPL · CAMB / Pantheon agrupado + DESI')
        box.addWidget(self.fast)
        self.controls.append(self.fast)
        bar=QHBoxLayout()
        box.addLayout(bar)
        for label,cb in [('Estimar coste',lambda:self.launch(True)),('Iniciar',lambda:self.launch(False)),
                         ('Reanudar…',self.resume)]:
            self.controls.append(studio.button(bar,label,cb))
        self.cancel=studio.button(bar,'Detener',self.stop)
        self.cancel.setEnabled(False)
        self.open=studio.button(bar,'Carpeta',self.open_folder)
        self.open.setEnabled(False)
        self.bar=QProgressBar()
        box.addWidget(self.bar)
        self.log=QPlainTextEdit()
        self.log.setReadOnly(True)
        box.addWidget(self.log)
        self.log.setPlainText('Al reanudar, elige checkpoint.npz. Se recupera la configuración guardada y se crea otra carpeta.')

    def showEvent(self,event):
        super().showEvent(event)
        c=self.studio.config()
        self.model.setText(f"{c.model} · {c.physics.theory_engine.upper()} · {', '.join(c.datasets)} · SNIa {c.sn_sample}")

    def open_folder(self):
        if self.folder:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.folder.resolve())))

    def running(self):
        return bool(self.task and self.task.isRunning())

    def stop(self):
        if self.running():
            self.task.runner.stop.set()
            self.cancel.setEnabled(False)

    def resume(self):
        path,_=QFileDialog.getOpenFileName(self,'Reanudar campaña',str(Path.home()/'AXON'/'runs'),'checkpoint.npz (*.npz)')
        if path:
            self.launch(False,path)

    def lock(self,on):
        for i in (0,1,2,3,4,5,7):
            self.studio.tabs.setTabEnabled(i,not on and (i!=3 or bool(self.studio.results)))
        for v in self.controls:
            v.setEnabled(not on)
        self.cancel.setEnabled(on)

    def launch(self,estimate,resume=None):
        try:
            c=self.studio.config()
            if not resume:
                c=replace(c,random_seed=self.seed.value(),sampler=replace(c.sampler,n_steps=self.steps.value(),
                          n_burn=self.burn.value()))
            from axon.pipeline.campaign import Campaign
            self.task=Task(Campaign(c,self.fast.isChecked(),self.block.value(),resume),estimate)
            self.task.progress.connect(self.progress)
            self.task.finished.connect(self.finished)
            self.lock(True)
            self.bar.setFormat('%p%')
            self.bar.setValue(0)
            self.log.setPlainText('Calculando…')
            self.task.start()
        except Exception as e:
            self.lock(False)
            self.log.setPlainText(str(e))

    def progress(self,p,msg):
        self.bar.setValue(int(p))
        self.bar.setFormat(msg+'   %p%')

    def finished(self):
        self.lock(False)
        t=self.task
        if t.runner.path:
            self.folder=t.runner.path
            self.open.setEnabled(True)
        if t.error:
            self.bar.setFormat('Interrumpido')
            self.log.setPlainText(t.error)
            if t.runner.path:
                self.log.appendPlainText(str(self.folder))
            return
        m=t.result
        if t.estimate:
            lines=[f"Máximo de {m['proposals']} propuestas · {m['direct_seconds']:.1f} s de evaluaciones directas"]
            if m['grid_seconds'] is not None:
                lines.append(f"Malla y control inicial · {m['grid_seconds']:.1f} s")
            lines.append('Estimación con ocho evaluaciones. Excluye escritura, diagnóstico, muestreo sobre malla y contraste final.')
        else:
            labels={'limit':'Límite alcanzado','criteria_met':'Criterios cumplidos','invalid_grid':'Malla rechazada'}
            lines=[labels[m['state']]+f" · {m['steps']} pasos · "+('Aceptación en dos etapas' if 'screen' in m else 'Malla' if m['fast'] else 'Directo'),
                   'Filas con percentiles 16 / 50 / 84']
            for k,q in m['intervals'].items():
                lines.append(k+'    '+'   '.join(f'{v:.6g}' for v in q))
                if m['history']:
                    d=m['history'][-1]['stats'][k]
                    lines.append(f"R̂ {d['rhat']}   ESS central {d['bulk']:.1f}   colas {d['tail']:.1f}")
            lines.extend('Aviso · '+w for w in m['warnings'])
            lines.append(str(self.folder))
        self.log.setPlainText('\n'.join(lines))
