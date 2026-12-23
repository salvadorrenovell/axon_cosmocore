"""Shared analysis workspace, with two visual profiles."""
from pathlib import Path
import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (QMainWindow,QWidget,QLabel,QPushButton,QCheckBox,QComboBox,
    QDoubleSpinBox,QSpinBox,QFormLayout,QVBoxLayout,QHBoxLayout,QTableWidget,
    QTableWidgetItem,QFileDialog,QProgressBar,QMessageBox,QPlainTextEdit,QAbstractItemView)
from .lazy_plot import Plot
from axon.config import AxonConfig, SamplerConfig, PhysicsConfig
from axon.data.probes import Probe,pantheon
from axon.pipeline.runner import names_for
from axon.pipeline.runner import AxonRunner, MODELS, BOUNDS, background
from axon.data.observations import load
from axon.gui.lang import LanguageManager
def generate_latex_table(*args,**kwargs):
    from axon.io.export import generate_latex_table as export
    return export(*args,**kwargs)


def generate_pdf_report(*args,**kwargs):
    from axon.io.export import generate_pdf_report as export
    return export(*args,**kwargs)

t = LanguageManager.get


class Worker(QThread):
    progress = pyqtSignal(float,str)

    def __init__(self,runner):
        super().__init__()
        self.runner = runner
        self.error = None

    def run(self):
        try:
            self.result = self.runner.run(self.progress.emit)
        except Exception as e:
            self.error = str(e) or type(e).__name__


from .desk import Desk,Pages
from axon.core.lab import free_bounds,apply_table
from axon.pipeline.batch import fingerprint
from . import resources,data_access,workflow
from .workload_text import msg

class Studio(QMainWindow,Desk):
    def __init__(self,retro=False):
        super().__init__()
        self.resize(1280,820)
        self.setWindowTitle('AXON COSMOCORE  ·  2.7 dev')
        self.worker = None
        self.results = None
        self.blocks = dict(snia=None,bao=None)
        self.paths = dict(snia=None,bao=None)
        self.accent = '#86f995' if retro else '#6adecb'
        bg,card,fg,font = ('#051008','#0b2512','#abfdaa','Consolas') if retro else ('#101824','#19283b','#e6effc','Segoe UI')
        from .fonts import family
        font=family(font)
        self.card,self.fg=card,fg
        self.setStyleSheet(f"""
            QWidget {{font: 10pt '{font}'; background:{bg};color:{fg}}}
            QLabel#title {{font-size:19pt;font-weight:bold;color:{self.accent}}}
            QPushButton#nav {{text-align:left;padding:10px 10px;border:0;background:{bg};color:{fg};font-size:10pt}}
            QPushButton#nav:checked {{background:{card};color:{self.accent};border-left:3px solid {self.accent}}}
            QPushButton#nav:disabled {{color:#657488}}
            QLineEdit {{padding:8px;background:{card};border:1px solid #405068}}
            QTableWidget::item:selected {{background:#205967;color:white}}
            QTabWidget::pane {{border:0}}
            QPushButton,QTabBar::tab,QComboBox,QSpinBox,QDoubleSpinBox,QHeaderView::section {{
              background:{card}; padding:8px 12px; border:1px solid #405068;border-radius:4px}}
            QPushButton:hover,QTabBar::tab:selected {{color:{self.accent};border-bottom:2px solid {self.accent}}}
            QPushButton#primary {{background:{self.accent};color:{bg};font-weight:bold}}
            QWidget:disabled {{color:#788597}}
            QTableWidget,QPlainTextEdit {{background:{card};gridline-color:#374659;border:0;padding:6px}}
            QProgressBar {{border:1px solid #374659;text-align:center}}
            QProgressBar::chunk {{background:#217d76}}
        """)
        root=QWidget()
        self.setCentralWidget(root)
        main=QVBoxLayout(root)
        main.setContentsMargins(18,12,18,14)
        from .shell import install_header
        install_header(self,main,retro)
        lite = QWidget()
        self.workspace.addWidget(lite)
        self.modes.idClicked.connect(self.switch_workspace)
        self.precision_panel = None
        body=QHBoxLayout()
        lite.setLayout(body)
        body.setContentsMargins(0,0,0,0)
        sidebar=self.sidebar=QWidget()
        sidebar.setFixedWidth(198)
        rail=QVBoxLayout(sidebar)
        rail.setContentsMargins(0,8,10,0)
        rail.setSpacing(3)
        body.addWidget(sidebar)
        self.tabs=Pages(rail)
        body.addWidget(self.tabs,1)
        self.panels=[]
        for i,key in enumerate(['data','cosmo','run','stats']):
            page=QWidget()
            title=t('pro_tab_'+key).capitalize()
            if LanguageManager.current()=='ES':
                title=['Datos','Cosmología','Análisis','Resultados'][i]
            self.tabs.addTab(page,f'0{i+1}    '+title)
            layout=QHBoxLayout(page)
            layout.setContentsMargins(0,20,0,0)
            a,b=QVBoxLayout(),QVBoxLayout()
            layout.addLayout(a,2)
            layout.addSpacing(20)
            layout.addLayout(b,4)
            self.panels.append((a,b))
        left,right=self.panels[0]
        self.check={}
        left.addWidget(QLabel(t('lbl_available_data')))
        self.sample=QComboBox()
        self.sample.addItems(['Pantheon · 40 bins','Pantheon+ · zHD > 0.01','Pantheon+ & SH0ES · Cepheids','CSV'])
        self.sample.model().item(3).setEnabled(False)
        self.sample.currentIndexChanged.connect(self.choose_sample)
        left.addWidget(self.sample)
        self.blocks.update(cmb=Probe('cmb','LCDM'),growth=Probe('growth','LCDM'))
        for k in self.blocks:
            self.check[k]=QCheckBox()
            left.addWidget(self.check[k])
            if k not in ('snia','bao'): continue
            self.button(left,k.upper()+'   ·   '+t('btn_load_custom'),lambda _,key=k:self.import_csv(key))
        data_access.controls(self,left)
        self.button(left,'↺   Pantheon + DESI DR1',self.reset)
        left.addStretch()
        left.addWidget(QLabel('SNIa   z, mb, dmb\nBAO    z, observable, value, sigma\nDV/rd   ·   DH/rd   ·   DM/rd   ·   DV_Mpc'))
        self.preview=QComboBox()
        self.preview.addItems(['SNIa','BAO','CMB','Growth'])
        self.preview.currentIndexChanged.connect(self.refresh)
        right.addWidget(self.preview)
        self.table=QTableWidget()
        right.addWidget(self.table)
        data_access.reload_data(self)
        left,right=self.panels[1]
        self.engine=QComboBox()
        self.engine.addItems(['CAMB','CLASS'])
        left.addWidget(self.engine)
        self.cross=QCheckBox('CAMB ↔ CLASS  ·  2×')
        self.cross.setChecked(True)
        left.addWidget(self.cross)
        self.model=QComboBox()
        self.model.addItems(list(MODELS))
        left.addWidget(self.model)
        form=QFormLayout()
        left.addLayout(form)
        self.inputs={}
        for k,lo,hi in [('H0',50,90),('Om',.1,.5),('w0',-2,0),('wa',-2,2),('Ok',-.15,.15),
                        ('Obh2',.01,.035),('mnu',0,1),('Neff',1.02,5),('lnAs',2.4,3.7),('ns',.8,1.2)]:
            v=QDoubleSpinBox()
            v.setDecimals(5)
            v.setRange(lo,hi)
            v.setSingleStep(.0001 if k=='Obh2' else .001 if hi<=5 else .1)
            v.setStyleSheet('padding: 3px 8px;')
            v.setValue(getattr(AxonConfig(),k))
            self.inputs[k]=v
            form.addRow(k,v)
        self.button(left,t('btn_apply')+'   ·   H(z)',self.draw_h)
        left.addStretch()
        self.hplot=Plot()
        right.addWidget(self.hplot)
        self.model.currentTextChanged.connect(self.draw_h)
        self.engine.currentTextChanged.connect(self.draw_h)
        self.button(left,'CMB    TT  /  EE  /  TE   ·   CAMB',self.spectra)
        left,right=self.panels[2]
        self.info=QLabel()
        self.info.setWordWrap(True)
        left.addWidget(self.info)
        self.method=QComboBox()
        self.method.addItems(['emcee   /   MCMC','dynesty   /   Nested'])
        left.addWidget(self.method)
        form=QFormLayout()
        left.addLayout(form)
        self.option_form=form
        self.options={}
        for k,label,lo,hi,val in [('n_walkers',t('lbl_walkers'),8,1024,32),('n_steps',t('lbl_steps'),2,1000000,1000),
                ('n_burn',t('lbl_burnin'),0,999999,200),('n_live','N live',50,5000,400),('seed','Seed',0,2147483647,42),('n_threads','Procesos',1,8,1)]:
            w=QSpinBox()
            w.setRange(lo,hi)
            w.setValue(val)
            form.addRow(label,w)
            self.options[k]=w
        self.method.currentIndexChanged.connect(self.mode)
        self.mode()
        left.addStretch()
        self.cost=QLabel()
        self.cost.setWordWrap(True)
        left.addWidget(self.cost)
        self.add_plan=self.button(left,'+   Añadir a experimentos',self.enqueue)
        self.start=self.button(left,t('btn_initiate'),self.run_analysis)
        self.start.setObjectName('primary')
        self.cancel=self.button(left,'■   STOP',self.stop)
        self.cancel.setEnabled(False)
        profile_row=QHBoxLayout()
        right.addLayout(profile_row)
        cpu,ram=resources.hardware()
        self.resource_profile=QComboBox()
        self.resource_profile.addItems(msg('profiles').split(';'))
        profile_row.addWidget(QLabel('Recursos'))
        profile_row.addWidget(self.resource_profile)
        profile_row.addStretch()
        hardware_label=QLabel(f'{cpu} {msg("cpu")}   ·   '+(f'{ram/1024:.1f} {msg("ram")}' if ram else msg('unknown')))
        hardware_label.setWordWrap(True)
        profile_row.addWidget(hardware_label,1)
        self.budget=QLabel()
        self.budget.setWordWrap(True)
        self.budget.setStyleSheet('padding:10px;background:'+self.card+';border-radius:5px')
        right.addWidget(self.budget)
        self.resource_profile.currentIndexChanged.connect(self.apply_profile)
        for option in self.options.values():
            option.valueChanged.connect(self.refresh_budget)
        self.method.currentIndexChanged.connect(self.refresh_budget)
        self.cross.toggled.connect(self.refresh_budget)
        self.log=QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(300)
        right.addWidget(self.log)
        self.bar=QProgressBar()
        right.addWidget(self.bar)
        actions=QHBoxLayout()
        for button in (self.start,self.cancel):
            left.removeWidget(button)
            actions.addWidget(button,2 if button is self.start else 1)
        right.addLayout(actions)
        left,right=self.panels[3]
        self.summary=QLabel()
        self.summary.setWordWrap(True)
        left.addWidget(self.summary)
        self.review=QPlainTextEdit()
        self.review.setReadOnly(True)
        self.review.setMaximumHeight(160)
        left.addWidget(self.review)
        self.stats=QTableWidget()
        left.addWidget(self.stats)
        self.button(left,'CSV   /   JSON   /   HDF5   /   NPZ',self.folder)
        for ext in ['PDF','TeX']:
            self.button(left,t('btn_export_'+ext.lower()),lambda _,e=ext:self.export(e))
        self.explore_result=self.button(right,'Explorar resultados   /   Diagnóstico y figuras',
                                        lambda:self.inspect_folder(self.worker.runner.path))
        self.explore_result.setObjectName('primary')
        self.posterior=Plot()
        right.addWidget(self.posterior)
        self.setup_desk()
        from .campaign import CampaignPage
        self.campaign=CampaignPage(self)
        self.tabs.addTab(self.campaign,'07    Campañas')
        from .pk_panel import Primordial
        self.primordial=Primordial(self)
        self.tabs.addTab(self.primordial,'08    P(k)   ·   CAMB')
        self.tabs.currentChanged.connect(self.refresh_pk)
        self.tabs.rail.addStretch()
        self.tabs.setTabEnabled(3,False)
        self.tabs.currentChanged.connect(self.describe)
        self.tabs.currentChanged.connect(self.first_plot)
        self.plot_ready=False
        self.describe()
        from .shell import finish_shell
        finish_shell(self)
        workflow.install(self)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        from .shell import responsive
        responsive(self)

    def reveal_focus(self,old,new):
        if new and self.workspace.isAncestorOf(new) and new.hasFocus():
            self.viewport_area.ensureWidgetVisible(new,12,12)

    def first_plot(self,index):
        if index==5 and self.comparison.canvas is None:
            self.compare_plot()
        if index==4 and self.lab_plot.canvas is None:
            self.preview_lab()
        if index==1 and not self.plot_ready:
            self.draw_h()

    def inspect_folder(self,folder):
        from .posterior_view import Explorer
        dialog=Explorer(folder,self)
        dialog.exec()

    def open_precision_run(self,folder):
        self.precision_button.click()
        if self.workspace.currentWidget() is self.precision_panel:
            self.precision_panel.refresh(folder)

    def switch_workspace(self,index):
        if self.precision_panel and self.precision_panel.active and index!=1:
            self.precision_button.setChecked(True)
            return
        if index:
            if (self.primordial.worker is not None or self.campaign.running() or
                any(w and w.isRunning() for w in (self.worker,self.study_worker,self.batch_worker))):
                self.lite_button.setChecked(True)
                QMessageBox.information(self,"AXON","Finaliza el trabajo de Lite antes de cambiar de modo.")
                return
            if index==2:
                if self.experiments is None:
                    from .experiments import Experiments
                    self.experiments = Experiments(self)
                    workflow.experiment_controls(self.experiments)
                    self.experiments.open_precision.connect(self.open_precision_run)
                    self.workspace.addWidget(self.experiments)
                self.workspace.setCurrentWidget(self.experiments)
                self.experiments.reload(self.experiments.root)
                return
            if self.precision_panel is None:
                from .precision_panel import PrecisionPanel
                self.precision_panel = PrecisionPanel(self)
                workflow.precision_controls(self.precision_panel)
                self.workspace.insertWidget(1,self.precision_panel)
            elif not self.precision_panel.active and not self.precision_panel.result:
                self.precision_panel.message.clear()
                self.precision_panel.availability()
        self.workspace.setCurrentIndex(index)

    def refresh_pk(self,index):
        if self.tabs.widget(index) is self.primordial:
            self.primordial.refresh()

    def button(self,layout,title,callback):
        b=QPushButton(title)
        layout.addWidget(b)
        b.clicked.connect(callback)
        return b

    def apply_profile(self,index):
        if index:
            self.options['n_threads'].setValue(1 if index==1 else resources.recommended(*resources.hardware()))
        self.mode()
        self.refresh_budget()

    def refresh_budget(self,*_):
        if not hasattr(self,'budget') or not hasattr(self,'lab_nodes'):
            return
        if not self.method.isEnabled():
            return
        try:
            cfg,dim=workflow.validate(self,self.run_config,names_for)
            plan=resources.lite_plan(cfg,dim)
            workflow.preflight(self)
            self.budget.setText((plan.text+'\n'+' '.join(plan.warnings)).strip() if plan else
                                'Dynesty · duración adaptativa, un proceso. El número de evaluaciones depende del ajuste.')
        except (ValueError,TypeError) as exc:
            workflow.preflight(self,str(exc))

    def mode(self):
        nested=self.method.currentIndex()==1
        for k,v in self.options.items():
            applicable=k=='seed' or (k=='n_live')==nested
            v.setEnabled(applicable)
            self.option_form.setRowVisible(v,applicable)

        if hasattr(self,'resource_profile'):
            self.resource_profile.setEnabled(not nested)
            self.options['n_threads'].setEnabled(not nested and self.resource_profile.currentIndex()==0)

    def choose_sample(self,index):
        if index<0 or index==3:
            return
        try:
            block=load('snia') if index==0 else pantheon(index==2)
        except (ValueError,OSError) as exc:
            self.sample.blockSignals(True)
            self.sample.setCurrentIndex(self.sn_index)
            self.sample.blockSignals(False)
            QMessageBox.warning(self,data_access.text(4),str(exc))
            return
        self.sn_index=index
        self.blocks['snia']=block
        self.paths['snia']=None
        self.file_hash.pop('snia_path',None)
        self.sample.model().item(3).setEnabled(False)
        self.check['snia'].setChecked(True)
        self.preview.setCurrentIndex(0)
        self.refresh()

    def reset(self):
        data_access.reload_data(self)
        self.describe()

    def spectra(self):
        from axon.core.boltzmann import BoltzmannSolver
        import camb
        c=self.config()
        p={k:getattr(c,k) for k in ('H0','Om','Obh2','ns','mnu','Neff',*MODELS[c.model])}
        p['As']=np.exp(c.lnAs)*1.e-10
        try:
            solver=BoltzmannSolver()
            solver.setup_model(p,c.model.lower())
            if c.model=='Lab':apply_table(solver.pars,c.lab_nodes,{})
            solver.pars.set_for_lmax(2000,lens_potential_accuracy=0)
            cls=camb.get_results(solver.pars).get_total_cls(lmax=2000,CMB_unit='muK')
            fig=self.hplot.figure
            fig.clear()
            for ax,i,title in zip(fig.subplots(3,1,sharex=True),[0,1,3],['TT','EE','TE']):
                ax.plot(np.arange(2,2001),cls[2:,i],color='#14786e')
                ax.set_ylabel(title+'  [μK²]')
                ax.grid(alpha=.2)
            fig.axes[0].set_title('CAMB   ·   Dℓ   ·   '+c.model)
            fig.axes[-1].set_xlabel('ℓ')
            self.plot_style(fig)
            self.hplot.draw_idle()
        except Exception as e:
            QMessageBox.warning(self,'CAMB',str(e))

    def import_csv(self,k):
        f,_=QFileDialog.getOpenFileName(self,k,'','CSV (*.csv)')
        if not f:
            return
        try:
            block=load(k,f)
            self.file_hash[k+'_path']=fingerprint(f)
            self.blocks[k]=block
            self.paths[k]=f
            if k=='snia':
                self.sample.model().item(3).setEnabled(True)
                self.sn_index=3
                self.sample.setCurrentIndex(3)
            self.check[k].setChecked(True)
            self.preview.setCurrentIndex(int(k=='bao'))
            self.refresh()
        except Exception as e:
            QMessageBox.warning(self,'CSV',str(e))

    @staticmethod
    def fill(table,headers,rows):
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(list(headers))
        table.setRowCount(len(rows))
        for i,row in enumerate(rows):
            for j,x in enumerate(row):
                table.setItem(i,j,QTableWidgetItem(str(x)))
        table.resizeColumnsToContents()
        table.horizontalHeader().setStretchLastSection(True)

    def refresh(self):
        missing=[]
        for i,(k,b) in enumerate(self.blocks.items()):
            self.check[k].setEnabled(b is not None)
            self.preview.model().item(i).setEnabled(b is not None)
            if b is None:
                self.check[k].setChecked(False)
                missing.append({'snia':'Pantheon','bao':'DESI DR1'}[k])
                self.check[k].setText(k.upper()+' · '+data_access.text(1))
            else:
                self.check[k].setText(f'{b.label}   ·   {len(b.frame)}')
        if not self.sample.model().item(1).isEnabled():
            missing.append('Pantheon+')
        self.data_hint.setText(data_access.text(1)+' · '+', '.join(missing) if missing else '')
        self.data_hint.setVisible(bool(missing))
        block=self.blocks.get(self.preview.currentText().lower())
        if block is None:
            self.table.clear()
            self.table.setRowCount(0)
            self.table.setColumnCount(0)
        else:
            f=block.frame
            self.fill(self.table,f.columns,f.head(200).values)
        if hasattr(self,'selection'):
            workflow.update_preview(self)
            self.refresh_budget()

    def config(self):
        vals={k:v.value() for k,v in self.inputs.items()}
        vals['As']=np.exp(vals['lnAs'])*1.e-10
        return AxonConfig(model=self.model.currentText(),**vals,
            lab_nodes=self.lab_nodes if self.model.currentText()=='Lab' else (),lab_title=self.lab_title,
            sn_sample=['binned','plus','shoes','binned'][max(0,self.sample.currentIndex())],
            physics=PhysicsConfig(theory_engine=self.engine.currentText().lower()),cross_check=self.cross.isChecked(),
            datasets=[k for k,v in self.check.items() if v.isChecked() and self.blocks[k] is not None],
            snia_path=self.paths['snia'],bao_path=self.paths['bao'],
            output_dir=str(Path.home()/'AXON'/'runs'))

    def describe(self,*_):
        c=self.config()
        self.refresh_budget()
        self.cost.setText('fσ₈ · cálculo de perturbaciones en cada muestra. Las cadenas largas pueden tardar horas.' if 'growth' in c.datasets else '')
        limits=BOUNDS.copy()
        if c.model=='Lab':
            limits.update(free_bounds(c.lab_nodes))
        self.info.setText(self.engine.currentText()+'   /   '+(c.lab_title if c.model=='Lab' else c.model)+('   [w0 + wa < 0]' if 'wa' in MODELS[c.model] else '')+'    ·    '+', '.join(self.blocks[k].label for k in c.datasets)
             +'\n\nUniform   ·   '+'   '.join(f'{k} {limits[k]}' for k in names_for(c)))

    def draw_h(self,*_):
        self.plot_ready=True
        custom=self.model.currentText()=='Lab'
        self.engine.setEnabled(not custom)
        self.cross.setEnabled(not custom)
        if custom and self.last_model!='Lab':
            self.previous=(self.engine.currentIndex(),self.cross.isChecked())
            self.engine.blockSignals(True)
            self.engine.setCurrentIndex(0)
            self.engine.blockSignals(False)
            self.cross.setChecked(False)
        elif not custom and self.last_model=='Lab':
            self.engine.blockSignals(True)
            self.engine.setCurrentIndex(self.previous[0])
            self.engine.blockSignals(False)
            self.cross.setChecked(self.previous[1])
        self.last_model=self.model.currentText()
        c=self.config()
        self.blocks['cmb']=Probe('cmb',c.model)
        self.refresh()
        names=('H0','Om',*MODELS[c.model])
        for k in ('w0','wa','Ok'):
            self.inputs[k].setEnabled(k in names)
        self.hplot.figure.clear()
        ax=self.hplot.figure.subplots()
        try:
            z=np.linspace(0,2.5,120)
            b=background(c,{k:getattr(c,k) for k in names},z)
            ax.plot(z,b.get_background(z)['H'],color='#11786e',lw=2.4)
            ax.set(xlabel='z',ylabel='H(z)  [km/s/Mpc]',title=f'{c.model}    ·    H₀ = {c.H0:g}')
            ax.grid(alpha=.2)
        except Exception as e:
            ax.set_title(str(e)[:80])
        self.plot_style(self.hplot.figure)
        self.hplot.draw_idle()

    def busy(self,flag):
        self.resource_profile.setEnabled(not flag)
        self.add_plan.setEnabled(not flag)
        for i in (0,1,4,5,6,7):
            self.tabs.setTabEnabled(i,not flag)
        self.method.setEnabled(not flag)
        self.start.setEnabled(not flag)
        self.cancel.setEnabled(flag)
        for v in self.options.values():
            v.setEnabled(not flag)
        if not flag:
            self.mode()
            self.refresh_budget()
        else:
            self.log_title.setText(workflow.tr('running'))

    def run_config(self):
        from dataclasses import replace
        o={k:w.value() for k,w in self.options.items() if w.isEnabled()}
        if self.method.currentIndex()==0:
            o['n_threads']=self.options['n_threads'].value()
        seed=o.pop('seed')
        return replace(self.config(),random_seed=seed,sampler=SamplerConfig(**o),
                       sampler_type=['emcee','dynesty'][self.method.currentIndex()])

    def run_analysis(self):
        try:
            if not self.method.isEnabled():
                return
            cfg,dim=workflow.validate(self,self.run_config,names_for)
            if not resources.confirm(self,resources.lite_plan(cfg,dim)):
                return
            self.worker=Worker(AxonRunner(cfg,self.blocks.copy()))
            self.worker.progress.connect(self.progress)
            self.worker.finished.connect(self.done)
            self.export_note.hide()
            self.results=None
            self.tabs.setTabEnabled(3,False)
            self.busy(True)
            self.log.setPlainText(self.info.text())
            self.bar.setRange(0,0)
            self.worker.start()
        except Exception as e:
            self.busy(False)
            self.log.appendPlainText(str(e))

    def stop(self):
        self.log_title.setText(workflow.tr('stop'))
        self.worker.runner.stop.set()
        self.cancel.setEnabled(False)

    def closeEvent(self,event):
        if self.experiments and self.experiments.indexer is not None:
            self.experiments.indexer.requestInterruption()
            self.experiments.indexer.wait()
        if self.precision_panel and self.precision_panel.active:
            self.precision_panel.request_pause()
            event.ignore()
            return
        if self.primordial.worker is not None:
            self.primordial.stop()
            event.ignore()
        elif self.study_worker and self.study_worker.isRunning():
            self.stop_batch()
            event.ignore()
        elif self.campaign.running():
            self.campaign.stop()
            event.ignore()
        elif self.batch_worker and self.batch_worker.isRunning():
            self.stop_batch()
            event.ignore()
        elif self.worker and self.worker.isRunning():
            self.stop()
            event.ignore()
        else:
            super().closeEvent(event)

    def progress(self,p,msg):
        if p:
            self.bar.setRange(0,100)
            self.bar.setValue(int(p))
        self.log.appendPlainText(msg)

    def done(self):
        self.busy(False)
        self.bar.setRange(0,100)
        self.log_title.setText(workflow.tr('failed' if self.worker.error else 'log'))
        if self.worker.error:
            self.bar.setValue(0)
            self.log.appendPlainText(self.worker.error)
            return
        self.bar.setValue(100)
        samples,names,*z=self.worker.result
        r=self.worker.runner
        m=r.summary
        self.results=dict(samples=samples,param_names=names,lnZ=m.get('lnZ'),meta=m)
        detail=(f"ln Z* = {z[0]:.3f} ± {m['lnZerr']:.3f}" if z else
                f"Acceptance = {m['acceptance']:.3f}   ·   τ "+('≈ '+str(np.round(m['tau_steps'],2)) if m['tau_steps'] else '⚠ N < 50τ / N/A'))
        short=not z and not m['tau_steps']
        report=list(m['warnings']) or [workflow.tr('review')]
        if short:
            report.insert(0,workflow.tr('short'))
        report.append(f"{m['elapsed_s']:.1f} s   ·   {m['processes']} proceso(s)")
        for point,test in m['cross'].items():
            report.append(point+' · Δ CAMB/CLASS')
            report.append('   '.join(f'{k} {v:.2e}' for k,v in test['relative'].items()))
            if 'cmb_control' in test:
                from axon.core.cmb_control import describe
                report.extend(describe(test['cmb_control']))
            report.append('Δχ²   '+'   '.join(f'{k} {v:.4g}' for k,v in test['chi2']['delta'].items()))
        if 'growth_quantiles' in m:
            for k,q in zip(['σ₈','S₈','fσ₈(0.067)'],np.array(m['growth_quantiles']).T):
                report.append(f'{k}  {q[1]:.4f}  [{q[0]:.4f}, {q[2]:.4f}]')
        self.review.setPlainText('\n'.join(report))
        self.review.setStyleSheet('color: #ffcb75;' if short or m['warnings'] else '')
        self.summary.setText(r.cfg.physics.theory_engine.upper()+' · '+(r.cfg.lab_title if r.cfg.model=='Lab' else r.cfg.model)+'   ·   '+', '.join(x.label for x in r.likelihoods)+'\n'+detail)
        self.fill(self.stats,['θ','P16','P50','P84'],[[n,*[f'{x:.5g}' for x in col]] for n,col in zip(names,np.array(m['quantiles_16_50_84']).T)])
        fig=self.posterior.figure
        fig.clear()
        d=len(names)
        for i,row in enumerate(fig.subplots(d,d,squeeze=False)):
            for j,ax in enumerate(row):
                if i<j:
                    ax.set_visible(False)
                    continue
                if i==j:
                    ax.hist(samples[:,i],bins=35,color='#197e79')
                else:
                    ax.hexbin(samples[:,j],samples[:,i],gridsize=35,cmap='viridis',mincnt=1)
                if i==d-1:
                    ax.set_xlabel(names[j])
                if j==0 and i:
                    ax.set_ylabel(names[i])
                ax.tick_params(labelsize=7)
        self.plot_style(fig)
        self.posterior.draw_idle()
        self.tabs.setTabEnabled(3,True)
        self.tabs.setCurrentIndex(3)

    def folder(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.worker.runner.path.resolve())))

    def export(self,ext):
        f,_=QFileDialog.getSaveFileName(self,ext,'AXON.'+ext.lower(),f'{ext} (*.{ext.lower()})')
        if f:
            self.export_note.hide()
            try:
                (generate_pdf_report if ext=='PDF' else generate_latex_table)(self.results,f)
                self.export_note.setText(workflow.tr('saved')+'   ·   '+Path(f).name)
                self.export_note.setToolTip(f)
                self.export_note.show()
            except Exception as e:
                QMessageBox.warning(self,ext,str(e))


class ProfessionalMainWindow(Studio):
    pass


class PipBoyWindow(Studio):
    def __init__(self):
        super().__init__(retro=True)
