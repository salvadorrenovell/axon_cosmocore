"""Interactive paired predictions. The desktop model remains unchanged."""
from pathlib import Path
from PyQt6.QtCore import QThread,pyqtSignal,QUrl,Qt
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (QWidget,QHBoxLayout,QVBoxLayout,QLabel,QPushButton,QDoubleSpinBox,
                             QComboBox,QFileDialog,QProgressBar)
from .lazy_plot import Plot
from .lang import LanguageManager
from axon.pipeline import pk_desktop as api

LABELS={
'ES':'Espectro primordial|Amplitud|Centro|Anchura|Restablecer|Calcular CMB|Cancelar|Exportar|Abrir carpeta|Referencia|Con rasgo|Predicción teórica sin datos observacionales. Usa la cosmología de la sección 02.|Vista previa|Cancelado|Guardado|Esperando a CAMB|Listo',
'EN':'Primordial spectrum|Amplitude|Centre|Width|Reset|Compute CMB|Cancel|Export|Open folder|Baseline|With feature|Theoretical prediction without observations. Uses the cosmology from section 02.|Preview|Cancelled|Saved|Waiting for CAMB|Ready',
'FR':'Spectre primordial|Amplitude|Centre|Largeur|Réinitialiser|Calculer le CMB|Annuler|Exporter|Ouvrir le dossier|Référence|Avec motif|Prédiction théorique sans observations. Cosmologie de la section 02.|Aperçu|Annulé|Enregistré|En attente de CAMB|Prêt',
'PT':'Espectro primordial|Amplitude|Centro|Largura|Repor|Calcular CMB|Cancelar|Exportar|Abrir pasta|Referência|Com sinal|Previsão teórica sem observações. Usa a cosmologia da secção 02.|Prévia|Cancelado|Guardado|A aguardar CAMB|Pronto',
'RU':'Первичный спектр|Амплитуда|Центр|Ширина|Сброс|Расчёт CMB|Отмена|Экспорт|Открыть папку|Исходный|С особенностью|Теоретический прогноз без наблюдений. Космология из раздела 02.|Просмотр|Отменено|Сохранено|Ожидание CAMB|Готово',
'ZH':'原初功率谱|振幅|中心|宽度|重置|计算 CMB|取消|导出|打开文件夹|基准|含特征|理论预测，不含观测数据。使用第 02 节的宇宙学参数。|预览|已取消|已保存|等待 CAMB|已完成',
'AR':'الطيف البدائي|السعة|المركز|العرض|إعادة ضبط|حساب CMB|إلغاء|تصدير|فتح المجلد|المرجع|مع السمة|تنبؤ نظري دون بيانات رصدية. تُستخدم معلمات القسم 02.|معاينة|أُلغي|حُفظ|في انتظار CAMB|جاهز'}


class Calculation(QThread):
    stage=pyqtSignal(int)
    def __init__(self,job):
        super().__init__()
        self.job=job
        self.result=None
        self.error=None

    def run(self):
        try:
            self.result=api.compute(self.job,self.isInterruptionRequested,self.stage.emit)
        except InterruptedError:
            pass
        except Exception as exc:
            self.error=str(exc) or type(exc).__name__


class Primordial(QWidget):
    def __init__(self,studio):
        super().__init__()
        self.studio=studio
        self.worker=self.job=self.dl=self.folder=None
        self.txt=t=LABELS[LanguageManager.current()].split('|')
        root=QVBoxLayout(self)
        root.setContentsMargins(6,16,0,0)
        root.setSpacing(10)
        header=QHBoxLayout()
        title=QLabel(t[0])
        title.setStyleSheet('font-size:17pt;font-weight:bold')
        header.addWidget(title)
        header.addStretch()
        self.context=QLabel()
        header.addWidget(self.context)
        root.addLayout(header)
        helptext=QLabel(t[11])
        helptext.setWordWrap(True)
        root.addWidget(helptext)
        inputs=QHBoxLayout()
        root.addLayout(inputs)
        self.controls=[]
        for i,(lo,hi,step,digits,unit) in enumerate([(-80,80,1,2,' %'),(.001,.15,.001,5,' Mpc⁻¹'),(.05,.6,.01,3,'')]):
            column=QVBoxLayout()
            column.addWidget(QLabel(t[i+1]+['   A','   k₀','   σ (ln k)'][i]))
            spin=QDoubleSpinBox()
            spin.setDecimals(digits)
            spin.setRange(lo,hi)
            spin.setSingleStep(step)
            spin.setSuffix(unit)
            spin.setKeyboardTracking(False)
            spin.setAccessibleName(t[i+1])
            column.addWidget(spin)
            inputs.addLayout(column,1)
            self.controls.append(spin)
        self.reset=QPushButton(t[4])
        inputs.addWidget(self.reset,0,Qt.AlignmentFlag.AlignBottom)
        self.reset.clicked.connect(self.defaults)
        self.defaults()
        for spin in self.controls:
            spin.valueChanged.connect(self.refresh)
        tools=QHBoxLayout()
        root.addLayout(tools)
        self.view=QComboBox()
        self.view.addItems(['P(k)','TT','EE','TE'])
        self.view.setMinimumWidth(94)
        self.view.setAccessibleName(t[0]+' / TT / EE / TE')
        self.view.currentIndexChanged.connect(self.plot)
        tools.addWidget(self.view)
        self.run_button=QPushButton(t[5])
        self.run_button.setObjectName('primary')
        self.run_button.clicked.connect(self.start)
        tools.addWidget(self.run_button)
        self.cancel=QPushButton(t[6])
        self.cancel.clicked.connect(self.stop)
        self.cancel.hide()
        tools.addWidget(self.cancel)
        tools.addStretch()
        self.save=QPushButton(t[7])
        self.save.clicked.connect(self.choose)
        tools.addWidget(self.save)
        self.open_folder=QPushButton(t[8])
        self.open_folder.clicked.connect(lambda:QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.folder))))
        self.open_folder.hide()
        tools.addWidget(self.open_folder)
        self.canvas=Plot()
        self.canvas.setMinimumHeight(190)
        root.addWidget(self.canvas,1)
        self.canvas.mpl_connect('motion_notify_event',self.readout)
        self.canvas.mpl_connect('figure_leave_event',self.clear_readout)
        self.reading=QLabel()
        self.reading.setStyleSheet('color:'+studio.accent+';font-size:9pt')
        self.reading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.reading.setWordWrap(True)
        self.reading.setMinimumHeight(20)
        root.addWidget(self.reading)
        self.bar=QProgressBar()
        self.bar.setRange(0,0)
        self.bar.setMaximumHeight(5)
        self.bar.hide()
        root.addWidget(self.bar)
        self.status=QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        root.addWidget(self.status)
        self.save.setEnabled(False)
        self.views(False)

    def defaults(self):
        for spin,v in zip(self.controls,(12,.04,.16)):
            spin.blockSignals(True)
            spin.setValue(v)
            spin.blockSignals(False)
        if hasattr(self,'canvas'):
            self.refresh()

    def views(self,ready):
        for i in range(1,4):
            self.view.model().item(i).setEnabled(ready)
        if not ready:
            self.view.setCurrentIndex(0)
        self.save.setEnabled(ready)

    def current(self):
        amp,k,width=[s.value() for s in self.controls]
        return api.design(self.studio.config(),dict(pk_amp=amp/100,pk_k=k,pk_width=width))

    def refresh(self,*_):
        if self.worker is not None:
            return
        job=self.current()
        if job==self.job:
            return
        self.job=job
        self.dl=None
        self.pk=api.preview(job)
        self.folder=None
        self.open_folder.hide()
        self.views(False)
        self.context.setText(f"CAMB   /   {job['model']}    ·    H₀ {job['params']['H0']:g}    ·    τ {job['tau']}")
        self.status.setText(self.txt[12]+'   ·   P(k)     /     '+self.txt[5]+'   →   TT, EE, TE')
        self.plot()

    def clear_readout(self,*_):
        if self.job is not None:
            self.reading.setText(self.summary)

    def readout(self,event):
        if self.job is None:
            return
        if event.inaxes not in self.canvas.figure.axes or event.xdata is None:
            self.clear_readout()
            return
        x,y,z,delta=self.series
        idx=int(abs(x-event.xdata).argmin())
        self.reading.setText(self.format_at(idx))

    def format_at(self,idx):
        x,y,z,d=self.series
        i=self.view.currentIndex()
        key=f'ℓ = {x[idx]:.0f}' if i else f'k = {x[idx]:.5g} Mpc⁻¹'
        scale='μK²' if i else '10⁹ Pℛ'
        unit=' μK²' if i else ' %'
        return (f'{key}    ·    {scale}    {self.txt[9]}  {y[idx]:.5g}    /    '
                f'{self.txt[10]}  {z[idx]:.5g}    ·    Δ  {d[idx]:+.4g}{unit}')

    def plot(self,*_):
        if self.job is None:
            return
        i=self.view.currentIndex()
        if i and self.dl is None:
            return
        fig=self.canvas.figure
        if fig.axes:
            fig.axes[0].set_xscale('linear')
        fig.clear()
        a,b=fig.subplots(2,1,sharex=True,height_ratios=[2.6,1])
        if i:
            x,y,z=self.dl[:,0],self.dl[:,i],self.dl[:,i+3]
            a.set_ylabel(self.view.currentText()+'   Dℓ   [μK²]')
            b.set_ylabel('ΔDℓ   [μK²]')
            b.set_xlabel('ℓ')
            delta=z-y
        else:
            x,y,z=self.pk.T
            a.set_xscale('log')
            a.set_ylabel('10⁹  Pℛ(k)')
            b.set_ylabel('ΔP / P   [%]')
            b.set_xlabel('k   [Mpc⁻¹]')
            delta=100*(z/y-1)
            y,z=y*1e9,z*1e9
        self.series=(x,y,z,delta)
        self.summary='max |Δ|     '+self.format_at(int(abs(delta).argmax())) if abs(delta).max()>0 else 'Δ = 0'
        self.clear_readout()
        fg=self.studio.fg
        accent=self.studio.accent
        fig.set_facecolor(self.studio.card)
        for ax in (a,b):
            ax.set_facecolor(self.studio.card)
            ax.tick_params(colors=fg,labelsize=9)
            ax.grid(alpha=.14)
            ax.xaxis.label.set_color(fg)
            ax.yaxis.label.set_color(fg)
            ax.spines[:].set_color('#50667a')
            ax.margins(x=.012,y=.15)
        a.plot(x,z,color=accent,lw=2.1,label=self.txt[10])
        a.plot(x,y,color='#ffc47d',ls='--',lw=1.5,label=self.txt[9])
        from .fonts import chinese_font
        from matplotlib.font_manager import FontProperties
        language=LanguageManager.current()
        cjk=chinese_font() if language=='ZH' else None
        if language=='AR' or (language=='ZH' and not cjk):
            a.lines[0].set_label(f"A = {100*self.job['feature']['pk_amp']:+g} %")
            a.lines[1].set_label('A = 0')
        a.legend(loc='best',ncol=2,frameon=True,facecolor=self.studio.card,labelcolor=fg,
                 prop=FontProperties(fname=str(cjk) if cjk else None,size=9))
        b.axhline(0,color=fg,alpha=.4,lw=.8)
        b.plot(x,delta,color=accent,lw=1.5)
        b.fill_between(x,0,delta,color=accent,alpha=.2)
        self.canvas.draw_idle()

    def lock(self,on):
        for w in [*self.controls,self.reset,self.run_button,self.view]:
            w.setEnabled(not on)
        self.bar.setVisible(on)
        self.cancel.setVisible(on)
        self.cancel.setEnabled(on)
        if on:
            self.previous=[self.studio.tabs.isTabEnabled(i) for i in range(self.studio.tabs.count())]
        for i,enabled in enumerate(self.previous):
            if self.studio.tabs.widget(i)!=self:
                self.studio.tabs.setTabEnabled(i,False if on else enabled)

    def start(self):
        if self.worker is not None:
            return
        self.refresh()
        self.views(False)
        self.open_folder.hide()
        self.lock(True)
        self.worker=Calculation(self.job)
        self.worker.stage.connect(self.stage)
        self.worker.finished.connect(self.finish)
        self.stage(0)
        self.worker.start()

    def stage(self,i):
        if self.worker and not self.worker.isInterruptionRequested():
            self.status.setText(f'CAMB   ·   {i+1}/2    {self.txt[9+i]}')

    def stop(self):
        if self.worker:
            self.worker.requestInterruption()
            self.cancel.setEnabled(False)
            self.status.setText(self.txt[15])

    def finish(self):
        w=self.worker
        self.worker=None
        self.lock(False)
        self.dl=w.result
        self.views(self.dl is not None)
        if self.dl is not None:
            self.view.setCurrentIndex(1)
            self.status.setText(self.txt[16]+'   ·   TT, EE, TE    /    2 ≤ ℓ ≤ 2000    ·    μK²')
        else:
            self.status.setText(w.error or self.txt[13])
        w.deleteLater()

    def choose(self):
        dest=QFileDialog.getExistingDirectory(self,self.txt[7],str(Path.home()))
        if dest:
            try:
                self.write(dest)
            except Exception as exc:
                self.status.setText(str(exc))

    def write(self,dest):
        self.refresh()
        if self.dl is None or self.worker:
            raise ValueError(self.txt[5])
        self.folder=api.export(dest,self.job,self.pk,self.dl,self.canvas.figure,self.view.currentText())
        self.status.setText(self.txt[14]+'   ·   '+self.folder.name)
        self.open_folder.show()
        return self.folder