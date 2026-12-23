"""On-demand posterior inspection and vector figures for both workspaces."""
import textwrap
import numpy as np
from PyQt6.QtCore import QThread,Qt
from PyQt6.QtWidgets import (QDialog,QLabel,QHBoxLayout,QVBoxLayout,QComboBox,
    QPushButton,QFileDialog,QMessageBox,QPlainTextEdit)
from .posterior_data import read_posterior,correlations
from .lazy_plot import Plot


class Reader(QThread):
    def __init__(self,folder,parent):
        super().__init__(parent)
        self.folder = folder
        self.result = self.error = None

    def run(self):
        try:
            self.result = read_posterior(self.folder)
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__


def diagnostic_lines(p,i):
    q = p.quantiles[:,i]
    lines = [f'{p.names[i]}   ·   P16 {q[0]:.7g}     Mediana {q[1]:.7g}     P84 {q[2]:.7g}']
    d = p.diagnostics
    for key,label in (('ess_approx','ESS aproximado'),('steps_per_tau','Pasos por τ'),
                      ('split_drift_sd','Deriva entre mitades en σ'),('edge_fraction','Fracción cerca del límite')):
        if key in d:
            lines.append(f'{label}   {d[key][i]:.4g}')
    if 'weight_ess' in d:
        lines.append(f"ESS ponderado   {d['weight_ess']:.4g}")
    return lines


def render(fig,p,view,i,j,dark=True):
    from matplotlib.ticker import MaxNLocator
    fg,bg,ink = ('#dceafa','#17273b','#64dec9') if dark else ('#142338','#ffffff','#08776d')
    fig.clear()
    fig.set_facecolor(bg)
    ax = fig.subplots()
    ax.set_facecolor(bg)
    x = p.points[:,i]
    name = p.names[i]
    if view=='Distribución':
        lo,mid,hi = p.quantiles[:,i]
        ax.hist(x,bins=max(5,min(50, int(np.sqrt(len(x))))),color=ink,alpha=.72,rwidth=.94)
        ax.axvspan(lo,hi,color='#70a5ea',alpha=.18)
        ax.axvline(mid,color='#ef9a43',lw=2)
        ax.set(xlabel=name,ylabel='Muestras')
        caption = 'Banda P16–P84   ·   Línea naranja en la mediana'
    elif view=='Pares':
        y = p.points[:,j]
        if len(x)>1200:
            ax.hexbin(x,y,gridsize=38,mincnt=1,cmap='viridis')
        else:
            ax.scatter(x,y,s=19,color=ink,alpha=.52,edgecolors='none')
        ax.set(xlabel=name,ylabel=p.names[j])
        rho = correlations(p.points)[i,j]
        caption = f'Correlación de Pearson   r = {rho:.4f}' if np.isfinite(rho) else 'Correlación indefinida por falta de variación'
    elif view=='Correlaciones':
        matrix = correlations(p.points)
        size = len(matrix)
        ax.imshow(matrix,cmap='RdBu_r',vmin=-1,vmax=1)
        ax.set_xticks(range(size),p.names,rotation=35,ha='right')
        ax.set_yticks(range(size),p.names)
        for a,b in np.ndindex(matrix.shape):
            n = matrix[a,b]
            ax.text(b,a,f'{n:.2f}' if np.isfinite(n) else '—',ha='center',va='center',
                    fontsize=max(7,12-size//2),color='white' if abs(n)>.55 else ('#122033' if np.isfinite(n) else fg))
        caption = 'Pearson   ·   Azul negativo, rojo positivo   ·   Selecciona una celda para explorar el par'
        if not dark:
            caption = 'Pearson   ·   Azul negativo, rojo positivo'
    elif view=='Trayectorias':
        colors = [ink,'#f1a459','#779bd9','#bc81dc','#eb728e','#8fc74e','#64a4b8','#de994c']
        for k in range(p.traces.shape[1]):
            ax.plot(p.steps,p.traces[:,k,i],color=colors[k],lw=1,marker='.' if len(p.steps)<30 else None)
        if p.burn:
            ax.axvspan(.5,p.burn+.5,color='#ea9647',alpha=.2)
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set(xlabel='Paso',ylabel=name)
        caption = f'{p.traces.shape[1]} caminantes visibles   ·   Descarte de {p.burn} pasos'
    else:
        raise ValueError(view)
    ax.tick_params(colors=fg)
    for label in (ax.xaxis.label,ax.yaxis.label,ax.xaxis.offsetText,ax.yaxis.offsetText):
        label.set_color(fg)
    for spine in ax.spines.values():
        spine.set_color('#52667c')
    if view!='Correlaciones':
        ax.grid(alpha=.15)
        ax.ticklabel_format(useOffset=False)
    ax.set_title(caption,color=fg,loc='left',pad=12,fontsize=10)
    return ax


def export_report(path,p,view,i,j):
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.figure import Figure
    with PdfPages(path,metadata={'Title':f'AXON · {p.model} · {view}'}) as pdf:
        fig = Figure(figsize=(11.69,8.27))
        def page(title):
            fig.clear()
            fig.text(.06,.92,'AXON   /   COSMOCORE      ·      '+title,color='#126f6b',size=17,weight='bold')
            fig.text(.06,.86,f'{p.mode}    /    {p.model}    /    {p.method}    /    {p.data}',size=11)
            fig.text(.06,.048,'Referencia AXON    '+p.reference,size=8,color='#415469')
        page('Resumen del ajuste')
        fig.text(.06,.812,p.settings,size=11)
        fig.text(.06,.772,f'{p.count:,} muestras posteriores    ·    {len(p.points):,} en la vista    ·    Descarte de {p.burn} pasos')
        headings = ['Parámetro','P16','Mediana','P84','ESS aprox.','Deriva (σ)']
        body = []
        for k,name in enumerate(p.names):
            body.append([name,*[f'{v:.7g}' for v in p.quantiles[:,k]],
                         *[f'{p.diagnostics[key][k]:.4g}' if key in p.diagnostics else '—'
                           for key in ('ess_approx','split_drift_sd')]])
        ax = fig.add_axes([.055,.314,.89,.42])
        ax.axis('off')
        table = ax.table(cellText=body,colLabels=headings,cellLoc='center',loc='upper center')
        table.set_fontsize(10)
        table.scale(1,min(1.75,15/(len(body)+1)))
        for (row,col),cell in table.get_celld().items():
            cell.set_edgecolor('#c6d6df')
            cell.set_facecolor('#d5eee9' if not row else ('#f2f6fa' if row%2 else 'white'))
        if len(p.names)<=6:
            fig.text(.06,.385,'Cómo leer la tabla',size=12,weight='bold',color='#126f6b')
            fig.text(.06,.345,'P16 y P84 delimitan el 68 % central. ESS aproxima el tamaño efectivo. El guion indica un valor no disponible.',size=10)
        fig.text(.06,.27,'Diagnóstico y límites',size=13,weight='bold')
        notes = p.notes or ['Sin avisos automáticos registrados.']
        lines = [s for note in notes for s in textwrap.wrap(str(note),100)]
        fig.text(.06,.222,'Los intervalos resumen la cadena. La convergencia requiere una evaluación independiente.',size=11)
        for pos,line in enumerate(lines[:4]):
            fig.text(.06,.185-pos*.032,line,size=10,color='#934b11')
        pdf.savefig(fig)
        for idx in range(4,len(lines),20):
            page('Diagnóstico y advertencias')
            for pos,line in enumerate(lines[idx:idx+20]):
                fig.text(.06,.77-pos*.033,line,size=10)
            pdf.savefig(fig)
        views = [view,'Distribución']
        if len(p.names)>1:
            views.append('Correlaciones')
        if p.traces is not None:
            views.append('Trayectorias')
        for v in dict.fromkeys(views):
            fig = Figure(figsize=(11.69,8.27))
            render(fig,p,v,i,j,False)
            fig.subplots_adjust(left=.12,bottom=.18,right=.94,top=.78)
            fig.text(.06,.92,f'AXON   /   {p.model}     ·     {v}',size=17,color='#126f6b',weight='bold')
            fig.text(.06,.86,f'{len(p.points):,} de {p.count:,} muestras para distribuciones y correlaciones',size=10)
            if p.notes:
                fig.text(.94,.86,'Revisar advertencias del ajuste',ha='right',size=10,color='#934b11')
            fig.text(.06,.048,'Referencia AXON    '+p.reference,size=8)
            pdf.savefig(fig)


class Explorer(QDialog):
    def __init__(self,folder,parent):
        super().__init__(parent)
        self.setWindowTitle('AXON  /  Explorador de resultados')
        self.resize(1040,730)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.data = None
        self.layout_main = QVBoxLayout(self)
        self.layout_main.setContentsMargins(22,18,22,18)
        self.title = QLabel('Comprobando cadena y preparando gráficos…')
        self.title.setObjectName('title')
        self.title.setTextFormat(Qt.TextFormat.PlainText)
        self.layout_main.addWidget(self.title)
        self.reader = Reader(folder,self)
        self.reader.finished.connect(self.ready)
        self.reader.start()

    def reject(self):
        if not self.reader.isRunning():
            super().reject()

    def closeEvent(self,event):
        if self.reader.isRunning():
            self.title.setText('La lectura sigue en curso. Puedes minimizar esta ventana.')
            event.ignore()
        else:
            super().closeEvent(event)

    def ready(self):
        if self.reader.error:
            self.title.setWordWrap(True)
            self.title.setText('No se pudo verificar el resultado. '+self.reader.error)
            return
        self.data = p = self.reader.result
        self.title.setText(f'{p.mode}   /   {p.model}     ·     {p.method}')
        self.layout_main.addWidget(QLabel(f'{p.data}    ·    {len(p.points):,} de {p.count:,} muestras en la vista'))
        self.layout_main.addWidget(QLabel(p.settings))
        row = QHBoxLayout()
        self.layout_main.addLayout(row)
        self.view,self.x,self.y = QComboBox(),QComboBox(),QComboBox()
        self.view.addItem('Distribución')
        if len(p.names)>1:
            self.view.addItems(['Pares','Correlaciones'])
        if p.traces is not None:
            self.view.addItem('Trayectorias')
        for combo in (self.x,self.y):
            combo.addItems(p.names)
        self.y.setCurrentIndex(min(1,len(p.names)-1))
        for combo in (self.view,self.x,self.y):
            row.addWidget(combo)
            combo.currentIndexChanged.connect(self.draw)
        row.addStretch()
        for kind in ('SVG','PDF'):
            button = QPushButton('Figura SVG' if kind=='SVG' else 'Informe PDF')
            button.clicked.connect(lambda _,k=kind:self.save(k))
            row.addWidget(button)
        self.canvas = Plot()
        self.layout_main.addWidget(self.canvas,1)
        self.canvas.mpl_connect('button_press_event',self.clicked)
        self.canvas.mpl_connect('motion_notify_event',self.cursor)
        self.readout = QLabel()
        self.layout_main.addWidget(self.readout)
        self.metrics = QLabel()
        self.metrics.setWordWrap(True)
        self.layout_main.addWidget(self.metrics)
        self.warnings = QPlainTextEdit()
        self.warnings.setReadOnly(True)
        self.warnings.setMaximumHeight(84)
        self.warnings.setPlainText('\n'.join(p.notes or ['Sin avisos automáticos. Revisar convergencia.']))
        self.warnings.setStyleSheet('color:#ffcb75')
        self.layout_main.addWidget(self.warnings)
        self.draw()

    def draw(self,*_):
        v = self.view.currentText()
        i = self.x.currentIndex()
        self.y.setVisible(v=='Pares')
        if v=='Pares' and i==self.y.currentIndex():
            self.y.blockSignals(True)
            self.y.setCurrentIndex((i+1)%len(self.data.names))
            self.y.blockSignals(False)
        self.axis = render(self.canvas.figure,self.data,v,i,self.y.currentIndex())
        self.canvas.draw_idle()
        self.metrics.setText('     /     '.join(diagnostic_lines(self.data,i)))
        self.readout.setText('Mueve el cursor sobre la figura para leer los valores.')

    def cell(self,event):
        if event.inaxes!=self.axis or event.xdata is None or event.ydata is None:
            return None
        i,j = round(event.xdata),round(event.ydata)
        if min(i,j)>=0 and max(i,j)<len(self.data.names):
            return i,j
        return None

    def clicked(self,event):
        if self.view.currentText()=='Correlaciones' and self.cell(event):
            i,j = self.cell(event)
            self.x.setCurrentIndex(i)
            self.y.setCurrentIndex(j)
            self.view.setCurrentText('Distribución' if i==j else 'Pares')

    def cursor(self,event):
        if event.inaxes!=self.axis or event.xdata is None or event.ydata is None:
            return
        if self.view.currentText()=='Correlaciones':
            ij = self.cell(event)
            if ij:
                i,j = ij
                self.readout.setText(self.data.names[i]+'   /   '+self.data.names[j])
        else:
            self.readout.setText(f'{self.axis.get_xlabel()}   {event.xdata:.7g}     ·     {self.axis.get_ylabel()}   {event.ydata:.7g}')

    def save(self,kind):
        ext = kind.lower()
        name,_ = QFileDialog.getSaveFileName(self,'Guardar','AXON_resultado.'+ext,f'{kind} (*.{ext})')
        if not name:
            return
        args = (self.data,self.view.currentText(),self.x.currentIndex(),self.y.currentIndex())
        try:
            if kind=='PDF':
                export_report(name,*args)
            else:
                from matplotlib.figure import Figure
                fig = Figure(figsize=(10,6),layout='constrained')
                render(fig,*args,False)
                fig.savefig(name,format='svg')
            self.readout.setText('Guardado en '+name)
        except Exception as exc:
            QMessageBox.warning(self,kind,str(exc))
