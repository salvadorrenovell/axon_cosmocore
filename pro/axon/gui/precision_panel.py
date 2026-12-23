"""Planck workspace with a non-blocking local process and persistent runs."""
import csv
import json
import re
from datetime import datetime
from pathlib import Path
from .workload_text import msg
from .session_text import ui,caption,problem
from PyQt6.QtCore import QProcess, QProcessEnvironment, QUrl, Qt, QSettings
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QPushButton,QLabel,
    QComboBox,QSpinBox,QProgressBar,QPlainTextEdit,QFileDialog,QTableWidget,QTableWidgetItem,
    QHeaderView,QAbstractItemView,QTabWidget,QScrollArea)
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from .canvas import FigureCanvasQTAgg
from . import precision_jobs as jobs
from . import resources
from .session_budget import SessionBudget, text as budget_text


class PrecisionPanel(QWidget):
    def __init__(self,studio):
        super().__init__()
        self.studio = studio
        self.home = Path.home()/'AXON'/'precision'
        self.settings = QSettings('AXON','Cosmocore')
        self.data = Path(self.settings.value('precision/data',str(jobs.ROOT/'.local-data')))
        self.active = self.selected = self.result = None
        self.pending = ''
        self.proc = QProcess(self)
        self.proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.proc.readyReadStandardOutput.connect(self.output)
        self.proc.finished.connect(self.finished)
        self.proc.errorOccurred.connect(self.process_error)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0,12,0,0)
        outer.setSpacing(12)
        top = QHBoxLayout()
        outer.addLayout(top)
        title = QLabel('Precision   /   Planck 2018')
        title.setStyleSheet('font-size:18pt;font-weight:600')
        top.addWidget(title)
        top.addStretch()
        self.status = QLabel()
        top.addWidget(self.status)
        self.source = QPushButton('Carpeta de datos…')
        self.source.clicked.connect(self.choose_data)
        top.addWidget(self.source)
        outer.addWidget(QLabel('CAMB    ·    Plik Lite TTTEEE    /    Commander TT    /    SimAll EE    /    Pantheon+    /    DESI'))
        body = QHBoxLayout()
        body.setSpacing(22)
        outer.addLayout(body,1)
        self.config = QWidget()
        form = QVBoxLayout(self.config)
        form.setContentsMargins(0,4,10,4)
        form.setSpacing(10)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidget(self.config)
        scroll.setMinimumWidth(310)
        body.addWidget(scroll,1)
        self.profile = QComboBox()
        self.profile.addItems(msg('mode').split(';'))
        self.model = QComboBox()
        self.model.addItems(list(jobs.MODELS))
        self.engine = QComboBox()
        self.engine.addItems([msg('serial'),'2 '+msg('process'),'4 '+msg('process'),msg('profiles').split(';')[2]])
        self.engine.currentIndexChanged.connect(self.describe)
        form.addWidget(QLabel('NUEVO EXPERIMENTO'))
        form.addWidget(self.profile)
        fields = QFormLayout()
        fields.setVerticalSpacing(8)
        form.addLayout(fields)
        fields.addRow('Modelo',self.model)
        fields.addRow('Ejecución',self.engine)
        self.fields = {}
        for name,label,low,high in [('walkers','Caminantes',2,512),('steps','Pasos',1,1000000),
                ('burn','Descarte',0,999999),('block','Bloque',1,100000),('seed','Semilla',0,2147483647)]:
            v = QSpinBox()
            v.setRange(low,high)
            fields.addRow(label,v)
            self.fields[name] = v
            v.valueChanged.connect(self.describe)
        self.budget = SessionBudget(self, fields)
        self.note = QLabel()
        self.note.setWordWrap(True)
        form.addWidget(self.note)
        self.details = QPushButton('Ver parámetros y límites')
        self.details.clicked.connect(self.show_design)
        form.addWidget(self.details)
        self.start = QPushButton('Ejecutar')
        self.start.setObjectName('primary')
        self.start.clicked.connect(lambda:self.begin(False))
        form.addWidget(self.start)
        form.addStretch()
        right = QVBoxLayout()
        body.addLayout(right,2)
        row = QHBoxLayout()
        right.addLayout(row)
        self.history = QComboBox()
        self.history.setMinimumContentsLength(18)
        self.history.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.history.currentIndexChanged.connect(self.select)
        row.addWidget(self.history,1)
        self.open = QPushButton('Abrir cadena…')
        self.open.clicked.connect(self.browse)
        row.addWidget(self.open)
        self.folder = QPushButton('Carpeta')
        self.folder.clicked.connect(lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.selected))))
        row.addWidget(self.folder)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        right.addWidget(self.summary)
        self.pages = QTabWidget()
        right.addWidget(self.pages,1)
        overview = QWidget()
        box = QVBoxLayout(overview)
        self.table = QTableWidget(0,4)
        self.table.setHorizontalHeaderLabels(['Parámetro','P16','Mediana','P84'])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.currentCellChanged.connect(self.plot)
        box.addWidget(self.table,1)
        self.canvas = FigureCanvasQTAgg(Figure(figsize=(5,2),layout='constrained'))
        self.canvas.setMinimumHeight(145)
        box.addWidget(self.canvas,2)
        self.pages.addTab(overview,ui('results'))
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(1200)
        self.pages.addTab(self.log,ui('log'))
        self.design_page = QWidget()
        params_box = QVBoxLayout(self.design_page)
        self.design_label = QLabel()
        params_box.addWidget(self.design_label)
        self.ranges = QTableWidget(0,4)
        self.ranges.setHorizontalHeaderLabels(['Parámetro','Inicio','Mínimo','Máximo'])
        self.ranges.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.ranges.verticalHeader().hide()
        self.ranges.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        params_box.addWidget(self.ranges)
        self.pages.addTab(self.design_page,ui('params'))
        self.params = QPlainTextEdit()
        self.params.setReadOnly(True)
        self.pages.addTab(self.params,'JSON')
        actions = QHBoxLayout()
        right.addLayout(actions)
        self.progress = QProgressBar()
        actions.addWidget(self.progress,1)
        self.pause = QPushButton('Pausar al guardar')
        self.pause.clicked.connect(self.request_pause)
        actions.addWidget(self.pause)
        self.resume = QPushButton('Reanudar')
        self.resume.clicked.connect(lambda:self.begin(True))
        actions.addWidget(self.resume)
        self.export = QPushButton('Exportar CSV')
        self.export.clicked.connect(self.save)
        actions.addWidget(self.export)
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        outer.addWidget(self.message)
        self.profile.currentIndexChanged.connect(self.defaults)
        self.model.currentIndexChanged.connect(self.describe)
        self.defaults()
        self.refresh()
        self.availability()

    def defaults(self):
        values = (24,100,20,5,13) if self.profile.currentIndex() else (4,2,0,1,13)
        for field,value in zip(self.fields.values(),values):
            field.setValue(value)
        self.describe()

    def workers(self):
        if self.engine.currentIndex()!=3:
            return [0,2,4][self.engine.currentIndex()]
        n = resources.recommended(*resources.hardware())
        return 0 if n==1 else n

    def design(self):
        return jobs.design(self.model.currentText(),self.profile.currentIndex(),
                           {k:v.value() for k,v in self.fields.items()})

    def describe(self,*_):
        if not hasattr(self,'note'):
            return
        try:
            job = self.design()
            count = len(job['bounds'])
            label = f"{msg('free')} · {count}"
            self.note.setText(f"{label} · {job['walkers']*job['steps']:,} {msg('samples')}. "+
                              msg('diagnose' if self.profile.currentIndex() else 'quick'))
            plan = resources.precision_plan(job,self.model.currentText(),self.workers(),self.home)
            self.note.setText(self.note.text()+'\n\n'+plan.text+'\n'+' '.join(plan.warnings))
            self.start.setEnabled(True)
            if hasattr(self,'ranges'):
                self.update_ranges(job)
        except Exception as exc:
            if hasattr(self,'ranges'):
                self.ranges.setRowCount(0)
                self.design_label.setText(msg('check'))
            self.note.setText(str(exc))
            self.start.setEnabled(False)

    def update_ranges(self,job):
        self.design_label.setText(self.model.currentText()+'   ·   '+msg('bounds'))
        values = {**job['params'],**job['nuisance']}
        self.ranges.setRowCount(len(values))
        ordered = [*job['bounds'],*(key for key in values if key not in job['bounds'])]
        for row,key in enumerate(ordered):
            limits = job['bounds'].get(key,('Fijo','—'))
            for col,value in enumerate((key,values[key],*limits)):
                item = QTableWidgetItem(str(value))
                if key in job['bounds'] and not col:
                    from PyQt6.QtGui import QColor
                    item.setForeground(QColor(self.studio.accent))
                self.ranges.setItem(row,col,item)

    def show_design(self):
        try:
            self.update_ranges(self.design())
            self.pages.setCurrentIndex(2)
        except Exception as exc:
            self.message.setText(problem(exc))

    @staticmethod
    def check_observations(job):
        from axon.data import observations,observatory
        from .data_access import text
        required=job['datasets']
        pairs=observatory.groups(observations.ROOT)
        for key in ('snia','bao'):
            if not required.get(key):
                continue
            group='plus' if key=='snia' and required[key] in ('plus','shoes') else key
            for name in pairs[group]:
                try:
                    observations.bundled(name)
                except (OSError,ValueError) as exc:
                    raise ValueError(f"{text(4)} · {name} · Lite → 01 → {text(0)}") from exc

    def availability(self):
        try:
            jobs.components(self.data)
            self.check_observations(self.design())
            self.status.setText(caption('Datos disponibles   ·   clipy'))
            self.status.setToolTip(str(self.data))
        except Exception as exc:
            self.status.setText(caption('Revisar datos'))
            self.message.setText(problem(exc))

    def choose_data(self):
        value = QFileDialog.getExistingDirectory(self,ui('data'),str(self.data))
        if value:
            self.data = Path(value)
            self.settings.setValue('precision/data',value)
            self.message.clear()
            self.availability()

    def browse(self):
        value,_ = QFileDialog.getOpenFileName(self,ui('chain'),str(self.home),'AXON (chain.h5)')
        if value:
            self.refresh(Path(value).parent)

    def refresh(self,preferred=None):
        self.history.blockSignals(True)
        self.history.clear()
        paths = sorted(self.home.glob('job-*/precision-*/run.json'),key=lambda p:p.stat().st_mtime,reverse=True)
        folders = [p.parent for p in paths]
        if preferred:
            folders = [preferred]+[p for p in folders if p!=preferred]
        for folder in folders:
            try:
                meta = folder/'run.json'
                record = json.loads(jobs.read(meta))
                model = record['identity']['model']
                state = {'complete':ui('complete'),'interrupted':ui('paused'),'failed':ui('failed')}.get(record['status'],caption('Revisión'))
                stamp = datetime.fromtimestamp(meta.stat().st_mtime).strftime('%d/%m/%Y  %H:%M:%S')
                self.history.addItem(f'{model}   ·   {stamp}   ·   {state}',folder)
            except (OSError,ValueError,TypeError,KeyError):
                if preferred==folder:
                    self.message.setText(ui('metadata'))
        self.history.blockSignals(False)
        self.select()

    def clear_view(self):
        self.result = None
        self.table.setRowCount(0)
        self.canvas.figure.clear()
        self.canvas.draw_idle()
        self.resume.setEnabled(False)
        self.export.setEnabled(False)
        self.pause.setEnabled(False)
        self.progress.setRange(0,1)
        self.progress.setValue(0)
        self.params.clear()
        self.log.clear()

    def select(self,*_):
        self.clear_view()
        self.selected = self.history.currentData()
        self.folder.setEnabled(bool(self.selected))
        self.message.clear()
        if not self.selected:
            self.summary.setText(caption('Sin cadenas guardadas. Ejecuta un control o abre una cadena existente.'))
            self.params.setPlainText('El registro JSON estará disponible al ejecutar o abrir una cadena.')
            self.show_design()
            return
        try:
            self.result = jobs.inspect_run(self.selected)
            meta,end,_,_,q = self.result
            job = meta['identity']['job']
            self.params.setPlainText(json.dumps(meta,indent=2,ensure_ascii=False))
            self.progress.setRange(0,job['steps'])
            self.progress.setValue(end)
            self.resume.setEnabled(end<job['steps'])
            self.export.setEnabled(q is not None)
            state = ui('complete') if q is not None else (ui('recover') if end<job['steps'] else ui('missingSummary'))
            self.summary.setText(f"{state}   ·   {meta['identity']['model']}   ·   {end}/{job['steps']} {caption('Pasos')}   ·   {job['walkers']} {caption('Caminantes')}   ·   {caption('Descarte')} {job['burn']}")
            warning = (ui('h0') if list(job['bounds'])==['H0']
                       else ui('uncertain'))
            self.message.setText(warning if q is not None
                                 else ui('resume'))
            self.table.setRowCount(len(job['bounds']))
            for i,name in enumerate(job['bounds']):
                for j,v in enumerate([name]+(['—']*3 if q is None else [f'{x:.7g}' for x in q[:,i]])):
                    self.table.setItem(i,j,QTableWidgetItem(v))
            self.table.selectRow(0)
            self.plot()
            self.pages.setCurrentIndex(0)
            log = self.selected.parent/'process.log'
            if log.is_file():
                with log.open('rb') as f:
                    f.seek(max(0,log.stat().st_size-64000))
                    self.log.setPlainText(f.read().decode('utf8','replace'))
        except Exception as exc:
            self.clear_view()
            self.summary.setText(ui('invalid'))
            self.message.setText(problem(exc))

    def plot(self,*_):
        i = self.table.currentRow()
        if self.result is None or i<0:
            return
        meta,end,x,stride,_ = self.result
        job = meta['identity']['job']
        fig = self.canvas.figure
        fig.clear()
        fig.set_facecolor(self.studio.card)
        ax = fig.add_subplot(facecolor=self.studio.card)
        palette = [self.studio.accent,'#7cbaff','#f8bd73','#c9a0ff','#fe9aac','#80d7fe','#c2d763','#dda796']
        for k in range(x.shape[1]):
            ax.plot(range(1,end+1,stride),x[:,k,i],color=palette[k],lw=1.2,
                    marker='.' if end<50 else None,alpha=.87)
        ax.xaxis.set_major_locator(MaxNLocator(integer=True,nbins=7))
        ax.ticklabel_format(axis='y',useOffset=False)
        ax.set_xlim(.8,max(1.2,end+.2))
        if job['burn']:
            ax.axvspan(.5,min(end,job['burn'])+.5,color='#da9859',alpha=.2)
        ax.set_title(f"{list(job['bounds'])[i]}   /   Caminantes 1–{x.shape[1]}   ·   intervalo {stride}",color=self.studio.fg,fontsize=10,loc='left')
        ax.tick_params(colors=self.studio.fg,labelsize=8)
        ax.yaxis.offsetText.set_color(self.studio.fg)
        ax.grid(alpha=.12)
        for spine in ax.spines.values():
            spine.set_visible(False)
        self.canvas.draw_idle()

    def save(self):
        name,_ = QFileDialog.getSaveFileName(self,ui('csv'),'axon_precision.csv','CSV (*.csv)')
        if name:
            try:
                meta,_,_,_,q = self.result
                with open(name,'w',encoding='utf-8-sig',newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow(['model','parameter','p16','median','p84','fingerprint','convergence'])
                    for i,key in enumerate(meta['identity']['job']['bounds']):
                        writer.writerow([meta['identity']['model'],key,*q[:,i],meta['fingerprint'],'not assessed'])
                self.message.setText('CSV · '+ui('saved')+' · '+name)
            except OSError as exc:
                self.message.setText(problem(exc))

    def lock(self,running):
        for widget in (self.config,self.history,self.open,self.source,self.studio.lite_button):
            widget.setEnabled(not running)
        self.pause.setEnabled(running)
        self.pages.setTabEnabled(2,not running)

    def begin(self,resume):
        if self.active:
            return
        try:
            completed = 0
            if resume:
                meta = self.result[0]
                fresh,completed,*_ = jobs.inspect_run(self.selected)
                if (fresh['fingerprint'] != meta['fingerprint'] or completed != self.result[1]
                        or completed >= fresh['identity']['job']['steps']):
                    raise ValueError(budget_text('changed'))
                model,job = meta['identity']['model'],meta['identity']['job']
                src = self.selected/'chain.h5'
            else:
                job,model,src = self.design(),self.model.currentText(),None
            workers = self.workers()
            forecast = resources.precision_plan(job,model,workers,self.home,completed)
            if not resources.confirm(self,forecast):
                return
            self.check_observations(job)
            folder,exe,args = jobs.launch_spec(self.data,self.home,job,model,workers,src)
        except Exception as exc:
            self.message.setText(problem(exc))
            return
        self.clear_view()
        self.pending = ''
        self.active = folder
        self.selected = folder
        self.folder.setEnabled(True)
        self.lock(True)
        self.summary.setText(f"{model}   ·   {ui('validating')}")
        self.params.setPlainText(json.dumps(job,indent=2))
        self.message.setText(budget_text('help') if self.budget.minutes.value() else ui('pause'))
        self.progress.setRange(0,job['steps'])
        self.progress.setValue(completed)
        self.pages.setCurrentIndex(1)
        env = QProcessEnvironment.systemEnvironment()
        for key in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','CLIPY_NOJAX'):
            env.insert(key,'1')
        env.insert('PYTHONIOENCODING','utf8')
        env.remove('PYTHONPATH')
        self.proc.setProcessEnvironment(env)
        self.proc.setWorkingDirectory(str(jobs.ROOT))
        self.budget.begin(completed,job['steps'])
        self.proc.start(exe,args)

    def request_pause(self):
        if self.active:
            try:
                (self.active/'pause').touch()
                self.pause.setEnabled(False)
                self.budget.timer.stop()
                self.message.setText(budget_text('pending'))
            except OSError as exc:
                self.message.setText(problem(exc))

    def output(self):
        data = bytes(self.proc.readAllStandardOutput())
        if not data or not self.active:
            return
        try:
            with (self.active/'process.log').open('ab') as f:
                f.write(data)
        except OSError as exc:
            self.message.setText(problem(exc))
        lines = (self.pending+data.decode('utf8','replace')).split('\n')
        self.pending = lines.pop()
        for line in lines:
            self.log.appendPlainText(line.rstrip())
            match = re.fullmatch(r'(\d+)/(\d+)',line.strip())
            if match:
                end,n = map(int,match.groups())
                self.progress.setRange(0,n)
                self.progress.setValue(end)
                eta = self.budget.forecast(end,n)
                self.summary.setText(f'{ui("saved")} · {end}/{n} · {caption("Pasos")}' + eta)

    def process_error(self,error):
        if error==QProcess.ProcessError.FailedToStart:
            self.log.appendPlainText(self.proc.errorString())
            self.finished(-1)

    def finished(self,code,*_):
        if not self.active:
            return
        self.output()
        self.budget.finish()
        folder,self.active = self.active,None
        self.lock(False)
        paths = list(folder.glob('precision-*/chain.h5'))
        if paths:
            self.refresh(paths[0].parent)
            if code==75 and self.budget.automatic and self.result and self.resume.isEnabled():
                self.message.setText(budget_text('paused')+' · '+ui('resume'))
        if code not in (0,75) or not paths:
            self.progress.setRange(0,1)
            self.pages.setCurrentIndex(1)
            self.summary.setText(ui('interrupted') if paths else ui('first'))
            self.message.setText(ui('paths')+' '+str(folder))
