"""Shared lightweight workspace chrome. No scientific imports."""
from PyQt6.QtCore import Qt, QPointF, QRectF, QSize
from PyQt6.QtGui import QColor, QPainter, QPen, QKeySequence, QShortcut
from PyQt6.QtWidgets import (QWidget,QHBoxLayout,QLabel,QPushButton,QButtonGroup,
    QStackedWidget,QScrollArea,QComboBox,QSizePolicy,QFrame,QApplication)
from .lang import LanguageManager

# Each language has the same navigation, workspace labels and launcher descriptions.
TEXT = {
'ES': ('Datos|Cosmología|Análisis|Resultados|Laboratorio|Planes por lotes|Campañas|P(k) · CAMB',
       'Experimentos|Espacio de trabajo|Apariencia|Idioma|Abrir AXON|Abriendo…|Ajuste|Investigación|Anterior|Siguiente',
       'Explora modelos y ajusta datos en este equipo con CAMB o CLASS.|Ejecuta ajustes conjuntos con Planck 2018, Pantheon+ y DESI. Requiere clipy y los datos locales.|Revisa ejecuciones guardadas, compara modelos y comprueba la convergencia.'),
'EN': ('Data|Cosmology|Analysis|Results|Laboratory|Batch plans|Campaigns|P(k) · CAMB',
       'Experiments|Workspace|Appearance|Language|Open AXON|Opening…|Fit|Research|Previous|Next',
       'Explore models and fit local data with CAMB or CLASS.|Fit Planck 2018, Pantheon+ and DESI together. Requires clipy and local data.|Review saved runs, compare models and check convergence.'),
'FR': ('Données|Cosmologie|Analyse|Résultats|Laboratoire|Plans par lots|Campagnes|P(k) · CAMB',
       'Expériences|Espace de travail|Apparence|Langue|Ouvrir AXON|Ouverture…|Ajustement|Recherche|Précédent|Suivant',
       'Explorez les modèles et ajustez les données avec CAMB ou CLASS.|Ajustement conjoint de Planck 2018, Pantheon+ et DESI. Nécessite clipy et les données locales.|Consultez les calculs, comparez les modèles et vérifiez la convergence.'),
'PT': ('Dados|Cosmologia|Análise|Resultados|Laboratório|Planos em lote|Campanhas|P(k) · CAMB',
       'Experimentos|Espaço de trabalho|Aparência|Idioma|Abrir AXON|A abrir…|Ajuste|Investigação|Anterior|Seguinte',
       'Explore modelos e ajuste dados com CAMB ou CLASS.|Ajuste conjunto de Planck 2018, Pantheon+ e DESI. Requer clipy e dados locais.|Consulte resultados guardados, compare modelos e verifique a convergência.'),
'RU': ('Данные|Космология|Анализ|Результаты|Лаборатория|Планы расчётов|Кампании|P(k) · CAMB',
       'Эксперименты|Рабочая область|Оформление|Язык|Открыть AXON|Загрузка…|Подбор|Исследования|Назад|Далее',
       'Исследуйте модели и анализируйте данные с CAMB или CLASS.|Совместный анализ Planck 2018, Pantheon+ и DESI. Нужны clipy и локальные данные.|Сравнивайте модели, просматривайте результаты и проверяйте сходимость.'),
'ZH': ('数据|宇宙学|分析|结果|实验室|批处理计划|研究任务|P(k) · CAMB',
       '实验|工作区|外观|语言|打开 AXON|正在打开…|拟合|研究|上一步|下一步',
       '使用 CAMB 或 CLASS 探索模型并拟合本地数据。|联合拟合 Planck 2018、Pantheon+ 和 DESI。需要 clipy 和本地数据。|查看已保存的运行结果、比较模型并检查收敛性。'),
'AR': ('البيانات|علم الكون|التحليل|النتائج|المختبر|خطط الدفعات|الحملات|P(k) · CAMB',
       'التجارب|مساحة العمل|المظهر|اللغة|فتح AXON|جارٍ الفتح…|الملاءمة|البحث|السابق|التالي',
       'استكشف النماذج وطابق البيانات المحلية باستخدام CAMB أو CLASS.|ملاءمة مشتركة لبيانات Planck 2018 وPantheon+ وDESI. يتطلب clipy والبيانات المحلية.|راجع النتائج المحفوظة وقارن النماذج وتحقق من التقارب.')
}


def words():
    return [s.split('|') for s in TEXT[LanguageManager.current()]]


class Orbit(QWidget):
    """Vector artwork shared by both windows."""
    def __init__(self,hero=False):
        super().__init__()
        self.hero=hero
        self.accent='#68e1cf'
        if hero:
            self.setMinimumHeight(124)
            self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
        else:
            self.setFixedSize(44,44)

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r=self.height()*.48
        p.translate(self.width()*.5,self.height()*.5)
        if self.hero:
            p.setPen(QPen(QColor('#344964'),1))
            for i in range(-12,13):
                for j in range(-4,5):
                    p.drawPoint(QPointF(18*i,18*j))
        for n in range(3):
            p.save()
            p.rotate(-30+n*60)
            p.setPen(QPen(QColor([self.accent,'#89aaff',self.accent][n]),1.45))
            p.drawEllipse(QRectF(-r,-.37*r,2*r,.74*r))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor('#edba7c' if n==1 else self.accent))
            d=max(2,r*.05)
            p.drawEllipse(QPointF(r,0),d,d)
            p.restore()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.accent))
        p.drawEllipse(QPointF(),r*.135,r*.135)


class FitStack(QStackedWidget):
    def heightForWidth(self,width):
        # Qt normally takes the maximum across *all* pages, including hidden tools.
        tabs=getattr(self,'lite_pages',None)
        if tabs is not None and self.currentIndex()==0 and 0<=tabs.currentIndex()<4:
            layout=tabs.currentWidget().layout()
            available=max(1,width-(tabs.pos().x() if not tabs.isRightToLeft() else 0))
            return max(self.minimumSizeHint().height(),layout.minimumHeightForWidth(available))
        page=self.currentWidget()
        if page is not None and self.currentIndex()!=0:
            return max(page.minimumSizeHint().height(),page.layout().minimumHeightForWidth(width))
        return super().heightForWidth(width)

    def minimumSizeHint(self):
        item=self.currentWidget()
        return item.minimumSizeHint() if item else QSize(0,0)

    def sizeHint(self):
        return self.minimumSizeHint()


def install_header(w,main,retro):
    labels=words()[1]
    row=QHBoxLayout()
    row.setSpacing(6)
    mark=Orbit()
    mark.accent=w.accent
    row.addWidget(mark)
    w.brand=QLabel('AXON  /  COSMOCORE')
    w.brand.setObjectName('title')
    row.addWidget(w.brand)
    w.build=QLabel('   2.7 dev   ·   '+('RETRO' if retro else 'PRO'))
    row.addWidget(w.build)
    row.addStretch()
    w.modes=QButtonGroup(w)
    w.lite_button,w.precision_button,w.experiments_button=[QPushButton(v) for v in ('Lite','Precision',labels[0])]
    for i,b in enumerate((w.lite_button,w.precision_button,w.experiments_button)):
        b.setObjectName('workspace')
        b.setCheckable(True)
        b.setAccessibleName(labels[1]+' '+b.text())
        b.setToolTip(b.text()+f'   Ctrl+{i+1}')
        b.setShortcut(QKeySequence(f'Ctrl+{i+1}'))
        w.modes.addButton(b,i)
        row.addWidget(b)
    w.lite_button.setChecked(True)
    w.experiments=None
    main.addLayout(row)
    line=QFrame()
    line.setFixedHeight(1)
    line.setStyleSheet('background:#344a61')
    main.addWidget(line)
    w.compact_nav=QComboBox()
    w.compact_nav.setAccessibleName(labels[1]+' Lite')
    w.compact_nav.hide()
    main.addWidget(w.compact_nav)
    w.viewport_area=QScrollArea()
    w.viewport_area.setWidgetResizable(True)
    w.viewport_area.setFrameShape(QFrame.Shape.NoFrame)
    w.viewport_area.setMinimumSize(300,220)
    w.workspace=FitStack()
    w.viewport_area.setWidget(w.workspace)
    main.addWidget(w.viewport_area,1)
    w.setMinimumSize(680,440)
    w.setStyleSheet(w.styleSheet()+f"""
        QPushButton#workspace {{border:1px solid #40536a;padding:9px 16px;font-weight:600}}
        QPushButton#workspace:checked {{color:#081922;background:{w.accent};border:1px solid {w.accent}}}
        QPushButton:focus,QComboBox:focus,QSpinBox:focus,QDoubleSpinBox:focus,QLineEdit:focus,QTableWidget:focus,QPlainTextEdit:focus
        {{border:2px solid #ecb974}}
        QPushButton#nav:focus,QPushButton#workspace:focus,QPushButton#primary:focus {{border:2px solid #ecb974}}
        QTableWidget::item {{padding:2px 6px}}
        QHeaderView::section {{background:{w.card};font-weight:600;padding:7px;border:0;border-bottom:1px solid #52647a}}
        QScrollBar:vertical {{width:13px;background:{w.card}}}
        QScrollBar::handle:vertical {{background:#536a84;min-height:26px;border-radius:4px}}
        QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{height:0}}
    """)


def responsive(w):
    if not hasattr(w,'sidebar'):
        return
    small=w.width()<1140 or w.height()<680
    w.sidebar.setVisible(not small)
    w.compact_nav.setVisible(small and w.workspace.currentIndex()==0)
    w.brand.setText('AXON' if w.width()<940 else 'AXON  /  COSMOCORE')
    w.build.setVisible(w.width()>=1030)
    w.workspace.updateGeometry()


def finish_shell(w):
    titles,labels,_=words()
    for i,b in enumerate(w.tabs.nav):
        caption=f'{i+1:02}    '+titles[i]
        b.setText(caption)
        w.tabs.setTabText(i,caption)
        b.setAccessibleName(titles[i])
        b.setToolTip(titles[i]+f'   Alt+{i+1}')
        w.compact_nav.addItem(caption)
        w.compact_nav.model().item(i).setEnabled(w.tabs.isTabEnabled(i))
        key=QShortcut(QKeySequence(f'Alt+{i+1}'),w)
        key.activated.connect(lambda idx=i:go(idx))
    def go(idx):
        if w.workspace.currentIndex()==0 and w.tabs.isTabEnabled(idx):
            w.tabs.setCurrentIndex(idx)
    def switched(*_):
        responsive(w)
        w.viewport_area.verticalScrollBar().setValue(0)
        w.viewport_area.horizontalScrollBar().setValue(0)
    w.compact_nav.activated.connect(go)
    w.workspace.lite_pages=w.tabs
    w.tabs.compact=w.compact_nav
    w.tabs.currentChanged.connect(w.compact_nav.setCurrentIndex)
    w.tabs.currentChanged.connect(switched)
    w.workspace.currentChanged.connect(switched)
    for i,label in ((4,labels[7]),(0,labels[6])):
        section=QLabel(label.upper())
        section.setStyleSheet(f'color:{w.accent};font-weight:600;font-size:9pt;padding:6px 9px')
        w.tabs.rail.insertWidget(i,section)
    for k,item in w.inputs.items():
        item.setAccessibleName(k)
    for k,item in w.options.items():
        item.setAccessibleName(k)
    QApplication.instance().focusChanged.connect(w.reveal_focus)
    responsive(w)

    from .panel_text import install
    install(w)
