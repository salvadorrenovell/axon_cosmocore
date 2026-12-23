"""Laboratory, experiment plans and comparison workspace."""
from dataclasses import replace
from pathlib import Path
import json
import numpy as np
from PyQt6.QtCore import QThread,pyqtSignal,QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (QWidget,QHBoxLayout,QVBoxLayout,QTableWidget,QTableWidgetItem,
    QTabWidget,QPushButton,QCheckBox,QLabel,QLineEdit,QComboBox,QSpinBox,QFileDialog,
    QAbstractItemView,QMessageBox,QHeaderView,QProgressBar)
from .lazy_plot import Plot
from axon.core.lab import DEFAULT,validate,curve
from axon.pipeline.batch import Batch,job,load_plan,save_plan

class Pages(QTabWidget):
    def __init__(self,rail):
        super().__init__()
        self.rail=rail
        self.nav=[]
        self.tabBar().hide()
        self.currentChanged.connect(self.sync)

    def addTab(self,page,name):
        i=len(self.nav)
        b=QPushButton(name)
        b.setObjectName('nav')
        b.setCheckable(True)
        b.clicked.connect(lambda:self.setCurrentIndex(i))
        b.setAutoExclusive(True)
        self.nav.append(b)
        self.rail.addWidget(b)
        return super().addTab(page,name)

    def minimumSizeHint(self):
        # Hidden tools must not dictate the size of the active page.
        page=self.currentWidget()
        if page is None:
            return super().minimumSizeHint()
        return page.minimumSizeHint()

    def sync(self,i):
        self.updateGeometry()
        if i>=0:
            self.nav[i].setChecked(True)

    def setTabEnabled(self,i,on):
        self.nav[i].setEnabled(on)
        if hasattr(self,'compact'):
            self.compact.model().item(i).setEnabled(on)
        super().setTabEnabled(i,on)


class BatchWorker(QThread):
    change=pyqtSignal(int,str,float,str)
    def __init__(self,batch):
        super().__init__()
        self.batch=batch
        self.error=''
    def run(self):
        try:
            self.batch.run(self.change.emit)
        except Exception as e:
            self.error=str(e)


class Desk:
    def plot_style(self,fig):
        fig.set_facecolor(self.card)
        for ax in fig.axes:
            ax.set_facecolor(self.card)
            ax.tick_params(colors=self.fg)
            for item in [ax.title,ax.xaxis.label,ax.yaxis.label]:
                item.set_color(self.fg)
            for sp in ax.spines.values():
                sp.set_color('#485c70')
            for line in ax.lines:
                line.set_color(self.accent)

    def setup_desk(self):
        self.jobs=[]
        self.batch_worker=None
        self.lab_nodes=DEFAULT
        self.lab_title='Modelo 1'
        self.last_model=''
        self.file_hash={}
        self.lab=QWidget()
        self.tabs.addTab(self.lab,'05    Laboratorio')
        area=QVBoxLayout(self.lab)
        head=QHBoxLayout()
        area.addLayout(head)
        head.addWidget(QLabel('Energía oscura   /   w(a)'))
        self.lab_name=QLineEdit(self.lab_title)
        self.lab_name.setMaxLength(48)
        head.addWidget(self.lab_name)
        self.button(head,'Abrir',self.load_lab)
        self.button(head,'Guardar',self.save_lab)
        desc=QLabel('Edita de 3 a 8 nodos. El último debe estar en a = 1. Activa Libre para inferir w entre los límites de esa fila. Los demás valores quedan fijos. Solo CAMB, sin contraste CLASS.')
        desc.setWordWrap(True)
        area.addWidget(desc)
        self.nodes=QTableWidget(0,5)
        self.nodes.setHorizontalHeaderLabels(['a','w(a)','Mínimo','Máximo','Libre'])
        self.nodes.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.nodes.setMinimumHeight(145)
        area.addWidget(self.nodes,2)
        actions=QHBoxLayout()
        area.addLayout(actions)
        self.button(actions,'+ Nodo',self.add_node)
        self.button(actions,'Quitar fila',self.drop_node)
        self.button(actions,'Vista previa',self.preview_lab)
        self.button(actions,'Aplicar al análisis',self.apply_lab).setObjectName('primary')
        self.lab_plot=Plot()
        self.lab_plot.setMinimumHeight(145)
        area.addWidget(self.lab_plot,3)
        self.set_nodes(DEFAULT)
        page=QWidget()
        self.tabs.addTab(page,'06    Experimentos')
        body=QVBoxLayout(page)
        bar=QHBoxLayout()
        body.addLayout(bar)
        self.replicas=QSpinBox()
        self.replicas.setRange(1,50)
        bar.addWidget(QLabel('Semillas consecutivas'))
        bar.addWidget(self.replicas)
        self.editors=[self.replicas]
        for label,cb in [('+ Añadir ajuste',self.enqueue),('Quitar',self.remove_job),('Abrir plan',self.import_plan),('Guardar plan',self.export_plan)]:
            self.editors.append(self.button(bar,label,cb))
        self.job_table=QTableWidget(0,6)
        self.job_table.setHorizontalHeaderLabels(['Modelo','Motor','Método','Semilla','Datos','Estado'])
        self.job_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.job_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.job_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        body.addWidget(self.job_table,2)
        controls=QHBoxLayout()
        body.addLayout(controls)
        self.batch_start=self.button(controls,'Ejecutar plan',self.start_batch)
        self.batch_start.setObjectName('primary')
        self.batch_stop=self.button(controls,'Detener',self.stop_batch)
        self.batch_stop.setEnabled(False)
        self.batch_bar=QProgressBar()
        controls.addWidget(self.batch_bar)
        self.button(controls,'Carpeta',self.batch_folder)
        self.study_worker=None
        self.study_btn=self.button(controls,'Investigar',self.start_study)
        self.study_btn.setEnabled(False)
        self.report_button=self.button(controls,'Fiabilidad',self.show_reliability)
        self.report_button.setEnabled(False)
        self.metric=QComboBox()
        self.metric.currentTextChanged.connect(self.compare_plot)
        controls.addWidget(self.metric)
        self.batch_status=QLabel('Añade la configuración actual o abre un plan guardado.')
        self.batch_status.setWordWrap(True)
        body.addWidget(self.batch_status)
        self.comparison=Plot()
        self.comparison.setMinimumHeight(150)
        body.addWidget(self.comparison,3)


    def set_nodes(self,rows):
        self.nodes.setRowCount(len(rows))
        for i,row in enumerate(rows):
            for j,x in enumerate(row[:4]):
                self.nodes.setItem(i,j,QTableWidgetItem(str(x)))
            box=QCheckBox()
            box.setChecked(bool(row[4]))
            self.nodes.setCellWidget(i,4,box)

    def read_nodes(self):
        return validate([tuple(float(self.nodes.item(i,j).text().replace(',','.')) for j in range(4))+
                         (self.nodes.cellWidget(i,4).isChecked(),) for i in range(self.nodes.rowCount())])

    def add_node(self):
        try:
            rows=list(self.read_nodes())
            if len(rows)>=8:
                raise ValueError('Máximo de ocho nodos')
            i=int(np.argmax(np.diff([r[0] for r in rows])))
            rows.insert(i+1,((rows[i][0]+rows[i+1][0])/2,(rows[i][1]+rows[i+1][1])/2,-2.5,-.05,True))
            self.set_nodes(validate(rows))
            self.preview_lab()
        except Exception as e:
            QMessageBox.warning(self,'Lab',str(e))

    def drop_node(self):
        i=self.nodes.currentRow()
        if self.nodes.rowCount()>3 and 0<=i<self.nodes.rowCount()-1:
            self.nodes.removeRow(i)
            self.preview_lab()

    def preview_lab(self):
        try:
            rows=self.read_nodes()
            x,y=curve(rows,{})
            f=self.lab_plot.figure
            f.clear()
            ax=f.subplots()
            ax.axhline(-1,ls='--',alpha=.4)
            ax.plot(x,y,lw=2)
            ax.scatter([r[0] for r in rows],[r[1] for r in rows],color=self.accent)
            ax.set(xlabel='a = 1 / (1 + z)',ylabel='w(a)',xlim=(0,1.02))
            ax.grid(alpha=.12)
            self.plot_style(f)
            self.lab_plot.draw_idle()
            return rows
        except Exception as e:
            QMessageBox.warning(self,'Lab',str(e))

    def apply_lab(self):
        rows=self.preview_lab()
        if rows:
            self.lab_nodes=rows
            self.lab_title=self.lab_name.text().strip() or 'Modelo 1'
            self.model.setCurrentText('Lab')
            self.draw_h()
            self.tabs.setCurrentIndex(1)

    def save_lab(self):
        rows=self.preview_lab()
        if rows:
            name,_=QFileDialog.getSaveFileName(self,'Guardar','modelo.json','JSON (*.json)')
            if name:
                try:
                    Path(name).write_text(json.dumps(dict(title=self.lab_name.text(),nodes=rows),indent=2),'utf8')
                except OSError as e:
                    QMessageBox.warning(self,'Lab',str(e))

    def load_lab(self):
        name,_=QFileDialog.getOpenFileName(self,'Modelo','','JSON (*.json)')
        if name:
            try:
                obj=json.loads(Path(name).read_text('utf8'))
                self.set_nodes(validate(obj['nodes']))
                self.lab_name.setText(str(obj['title']))
                self.preview_lab()
            except Exception as e:
                QMessageBox.warning(self,'Lab',str(e))

    def show_reliability(self):
        from PyQt6.QtWidgets import QDialog,QPlainTextEdit
        report=self.batch_worker.batch.path/'reliability.txt'
        try:
            content=report.read_text('utf8')
        except OSError as exc:
            QMessageBox.warning(self,'Fiabilidad',str(exc))
            return
        dialog=QDialog(self)
        dialog.setWindowTitle('Fiabilidad estadística')
        layout=QVBoxLayout(dialog)
        view=QPlainTextEdit()
        view.setReadOnly(True)
        view.setPlainText(content)
        layout.addWidget(view)
        dialog.resize(780,480)
        dialog.exec()

    def start_study(self):
        from .research import StudyWorker,references
        refs=references(self)
        if refs is None:
            return
        self.lock_plan(True)
        self.study_btn.setEnabled(False)
        self.study_worker=StudyWorker(self.batch_worker.batch.path,refs)
        self.study_worker.message.connect(self.batch_status.setText)
        self.study_worker.finished.connect(self.study_done)
        self.batch_bar.setRange(0,0)
        self.study_worker.start()

    def study_done(self):
        self.lock_plan(False)
        self.batch_bar.setRange(0,100)
        t=self.study_worker
        self.batch_bar.setValue(0 if t.error else 100)
        self.study_btn.setEnabled(True)
        self.batch_status.setText(t.error or 'Informe PDF y tablas H(z) en Carpeta / '+t.path.name)

    def refresh_jobs(self):
        self.study_btn.setEnabled(False)
        self.report_button.setEnabled(False)
        self.job_table.setRowCount(len(self.jobs))
        for i,item in enumerate(self.jobs):
            c=item['config']
            label=c['lab_title'] if c['model']=='Lab' else c['model']
            for j,x in enumerate([label,c['physics']['theory_engine'],c['sampler_type'],c['random_seed'],', '.join(c['datasets']),'Pendiente']):
                cell=QTableWidgetItem(str(x))
                cell.setToolTip(str(x))
                self.job_table.setItem(i,j,cell)
        self.metric.clear()
        self.batch_bar.setValue(0)
        self.compare_plot()

    def enqueue(self):
        try:
            c=self.run_config()
            count=self.replicas.value()
            if len(self.jobs)+count>200:
                raise ValueError('Máximo de 200 ejecuciones por plan.')
            self.jobs.extend([job(replace(c,random_seed=c.random_seed+i),self.file_hash) for i in range(count)])
            self.refresh_jobs()
            self.tabs.setCurrentIndex(5)
            self.batch_status.setText(f'{len(self.jobs)} ejecuciones. Cada fila conserva los ajustes del momento en que se añadió.')
        except Exception as e:
            QMessageBox.warning(self,'Plan',str(e))

    def remove_job(self):
        for i in sorted({i.row() for i in self.job_table.selectedIndexes()},reverse=True):
            self.jobs.pop(i)
        self.refresh_jobs()

    def export_plan(self):
        if self.jobs:
            name,_=QFileDialog.getSaveFileName(self,'Plan','plan.json','JSON (*.json)')
            if name:
                try:
                    save_plan(name,self.jobs)
                except OSError as e:
                    QMessageBox.warning(self,'Plan',str(e))

    def import_plan(self):
        name,_=QFileDialog.getOpenFileName(self,'Plan','','JSON (*.json)')
        if name:
            try:
                self.jobs=load_plan(name,Path.home()/'AXON'/'runs')
                self.refresh_jobs()
                self.batch_status.setText('Plan cargado. Revisa las filas antes de ejecutar.')
            except Exception as e:
                QMessageBox.warning(self,'Plan',str(e))

    def lock_plan(self,on):
        for i in (0,1,2,3,4,6,7):
            self.tabs.setTabEnabled(i,not on and (i!=3 or bool(self.results)))
        for b in self.editors+[self.batch_start]:
            b.setEnabled(not on)
        self.batch_stop.setEnabled(on)

    def start_batch(self):
        if not self.jobs:
            self.batch_status.setText('Añade una configuración primero.')
            return
        self.refresh_jobs()
        self.lock_plan(True)
        self.batch_worker=BatchWorker(Batch(self.jobs.copy(),Path.home()/'AXON'/'runs'))
        self.batch_worker.change.connect(self.job_changed)
        self.batch_worker.finished.connect(self.batch_finished)
        self.batch_worker.start()

    def job_changed(self,i,state,p,msg):
        label={'running':'En curso','complete':'Listo','cancelled':'Detenido','failed':'Error'}[state]
        self.job_table.item(i,5).setText(label)
        self.job_table.item(i,5).setToolTip(msg or label)
        self.batch_status.setText(f'{i+1}/{len(self.jobs)}   {label}   {msg[:170]}')
        self.batch_bar.setValue(int((100*i+p)/len(self.jobs)))

    def stop_batch(self):
        if self.study_worker and self.study_worker.isRunning():
            self.study_worker.stop.set()
        else:
            self.batch_worker.batch.cancel()
        self.batch_stop.setEnabled(False)

    def batch_finished(self):
        self.lock_plan(False)
        b=self.batch_worker.batch
        self.report_button.setEnabled(bool(b.path and (b.path/'reliability.txt').is_file()))
        count=sum(r['state']=='complete' for r in b.rows)
        self.study_btn.setEnabled(count>0)
        self.batch_status.setText(self.batch_worker.error or f'{count}/{len(self.jobs)} completados. Intervalos marginales 16–84 %. Revisa los avisos antes de comparar.')
        for i,r in enumerate(b.rows):
            if r.get('warnings'):
                self.job_table.item(i,5).setText('Revisar')
                self.job_table.item(i,5).setToolTip('\n'.join(r['warnings']))
        self.metric.addItems(list(dict.fromkeys(k for r in b.rows for k in r.get('intervals',{}))))
        self.compare_plot()

    def batch_folder(self):
        if self.batch_worker and self.batch_worker.batch.path:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.batch_worker.batch.path.resolve())))

    def compare_plot(self,*_):
        f=self.comparison.figure
        f.clear()
        ax=f.subplots()
        self.plot_style(f)
        k=self.metric.currentText()
        if not k or not self.batch_worker:
            ax.axis('off')
            ax.text(.5,.5,'Comparación de intervalos al finalizar el plan',ha='center',color=self.fg)
        else:
            labels=[]
            for i,r in enumerate(self.batch_worker.batch.rows):
                if k not in r.get('intervals',{}):
                    continue
                a,m,b=r['intervals'][k]
                j=len(labels)
                labels.append(str(i+1)+' · '+self.job_table.item(i,0).text()[:18])
                ax.errorbar(m,j,xerr=[[m-a],[b-m]],fmt='o',capsize=4,color='#ffc077' if r['warnings'] else self.accent)
            step=max(1,len(labels)//8)
            ax.set_yticks(range(0,len(labels),step),labels[::step])
            ax.invert_yaxis()
            ax.set_xlabel(k)
            ax.grid(axis='x',alpha=.15)
        self.comparison.draw_idle()
