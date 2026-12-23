# SPDX-License-Identifier: GPL-3.0-only
"""Presentation and preflight checks for the four Lite steps."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel, QHBoxLayout, QPushButton, QAbstractItemView
from .lang import LanguageManager
from .shell import words
from . import data_access

CAPTIONS = {
    'preview': 'Vista previa|Preview|Aperçu|Prévia|Просмотр|预览|معاينة',
    'on': 'En el ajuste|Included|Inclus|Incluído|Включено|已选|مُدرج',
    'off': 'Solo vista previa|Preview only|Aperçu seul|Só prévia|Только просмотр|仅预览|معاينة فقط',
    'selected': 'Selección|Selected|Sélection|Seleção|Выбрано|已选择|المحدد',
    'model': 'Modelo|Model|Modèle|Modelo|Модель|模型|النموذج',
    'engine': 'Motor|Engine|Moteur|Motor|Движок|引擎|المحرك',
    'sampler': 'Muestreador|Sampler|Échantillonneur|Amostrador|Алгоритм|采样器|أخذ العينات',
    'log': 'Registro de ejecución|Run log|Journal|Registo|Журнал|运行日志|سجل التشغيل',
    'empty': 'Aquí aparecerán el progreso y los avisos del ajuste.|Progress and warnings will appear here.|La progression et les alertes apparaîtront ici.|O progresso e os avisos aparecerão aqui.|Здесь появятся ход работы и предупреждения.|这里将显示进度和警告。|سيظهر التقدم والتنبيهات هنا.',
    'burn': 'Los pasos deben superar el descarte inicial.|Steps must exceed burn-in.|Le nombre de pas doit dépasser le rodage.|Os passos devem exceder o descarte inicial.|Шагов должно быть больше, чем прогрев.|步数必须大于预热步数。|يجب أن تتجاوز الخطوات فترة التهيئة.',
    'review': 'Revisar diagnósticos|Review diagnostics|Vérifier les diagnostics|Rever diagnósticos|Проверить диагностику|检查诊断|راجع التشخيص',
    'short': 'Cadena corta o τ sin estimar. Convergencia sin confirmar.|Short chain or unknown τ. Convergence unconfirmed.|Chaîne courte ou τ inconnu. Convergence non confirmée.|Cadeia curta ou τ desconhecido. Convergência por confirmar.|Короткая цепь или неизвестное τ. Сходимость не подтверждена.|链太短或 τ 未知，尚未确认收敛。|سلسلة قصيرة أو τ غير معروف. لم يُؤكَّد التقارب.',
    'saved': 'Archivo guardado|File saved|Fichier enregistré|Ficheiro guardado|Файл сохранён|已保存|تم الحفظ',
    'running': 'En ejecución|Running|En cours|Em execução|Выполняется|运行中|قيد التشغيل',
    'stop': 'Deteniendo…|Stopping…|Arrêt…|A parar…|Остановка…|正在停止…|جارٍ الإيقاف…',
    'failed': 'Ejecución interrumpida|Run interrupted|Calcul interrompu|Execução interrompida|Запуск прерван|运行中断|توقّف التشغيل',
}


def tr(key):
    return CAPTIONS[key].split('|')['ES EN FR PT RU ZH AR'.split().index(LanguageManager.current())]


def update_preview(w):
    key = w.preview.currentText().lower()
    block = w.blocks.get(key)
    active = [k for k, box in w.check.items() if box.isChecked() and w.blocks[k] is not None]
    total = len(block.frame) if block is not None else 0
    status = tr('on' if key in active else 'off') if total else data_access.text(1)
    w.selection.setText(f"{tr('selected')}  {len(active)}    ·    {status}    {w.table.rowCount()} / {total}")
    w.selection.setStyleSheet('font-weight:600;color:' + (w.accent if key in active else '#ffcb75'))
    w.selection.setAccessibleName(w.selection.text())
    w.selection.setToolTip(', '.join(w.blocks[k].label for k in active) or data_access.text(2))


def validate(w, build, names):
    if not any(box.isChecked() and w.blocks[k] is not None for k, box in w.check.items()):
        raise ValueError(data_access.text(2))
    if w.method.currentIndex() == 0 and w.options['n_steps'].value() <= w.options['n_burn'].value():
        raise ValueError(tr('burn'))
    cfg = build()
    dim = len(names(cfg))
    if cfg.sampler_type == 'emcee' and cfg.sampler.n_walkers < 2 * dim:
        raise ValueError(f'Walkers ≥ {2 * dim}   (2 × {dim})')
    return cfg, dim


def preflight(w, problem=''):
    w.start.setEnabled(not problem)
    w.add_plan.setEnabled(not problem)
    w.start.setToolTip(problem)
    w.add_plan.setToolTip(problem)
    w.budget.setStyleSheet(f"padding:10px;background:{w.card};border-radius:5px;" +
                          ('color:#ffd090;border-left:3px solid #ffc373' if problem else ''))
    if problem:
        method = 'Dynesty' if w.method.currentIndex() else 'emcee'
        w.budget.setText(method + ' · ' + problem)


def install(w):
    titles, labels, _ = words()
    w.setStyleSheet(w.styleSheet() + """
        QCheckBox {spacing:8px; padding:2px 0}
        QCheckBox:focus {color:#ffd090; text-decoration:underline}
        QCheckBox::indicator {width:16px; height:16px}
        QTableWidget {alternate-background-color:#22364b}
        QScrollBar:horizontal {height:13px; background:#142231}
        QScrollBar::handle:horizontal {background:#607891; min-width:26px; border-radius:4px}
        QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal {width:0}
        QPushButton:disabled,QPushButton#primary:disabled {background:#233044;color:#a6b5c8;border:1px solid #35495e}
    """.replace('#22364b', '#10331b' if w.card == '#0b2512' else '#22364b'))
    w.panels[0][0].setSpacing(4)
    w.selection = QLabel()
    w.selection.setWordWrap(True)
    w.panels[0][1].insertWidget(1, w.selection)
    w.next_buttons = []
    for i in range(2):
        row = QHBoxLayout()
        title = QLabel(tr('preview') if i == 0 else 'H(z)   ·   km/s/Mpc')
        title.setStyleSheet('font-size:12pt;font-weight:600')
        row.addWidget(title)
        row.addStretch()
        button = QPushButton(labels[9] + '   ·   ' + titles[i+1])
        button.setToolTip(f'Alt+{i+2}')
        button.clicked.connect(lambda checked=False, idx=i+1:
                               w.tabs.setCurrentIndex(idx) if w.tabs.isTabEnabled(idx) else None)
        row.addWidget(button)
        w.next_buttons.append(button)
        w.panels[i][1].insertLayout(0, row)
    for table in (w.table, w.stats):
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setShowGrid(False)
        table.verticalHeader().setDefaultSectionSize(29)
    for control, name in [(w.sample, 'SNIa'), (w.preview, tr('preview')), (w.table, tr('preview')),
                          (w.method, tr('sampler')), (w.engine, tr('engine')), (w.model, tr('model')),
                          (w.resource_profile, 'CPU / RAM'), (w.bar, tr('running')), (w.log, tr('log')),
                          (w.review, tr('review')), (w.stats, titles[3])]:
        control.setAccessibleName(name)
    for control in w.options.values():
        label = w.option_form.labelForField(control)
        label.setBuddy(control)
        control.setAccessibleName(label.text())
        control.setStyleSheet('padding:4px 8px')
    if LanguageManager.current() == 'ES':
        w.option_form.labelForField(w.options['n_walkers']).setText('Caminantes')
        w.option_form.labelForField(w.options['n_burn']).setText('Descarte inicial')
        w.option_form.labelForField(w.options['seed']).setText('Semilla')
        w.option_form.labelForField(w.options['n_live']).setText('Puntos vivos')
        for control in w.options.values():
            control.setAccessibleName(w.option_form.labelForField(control).text())
        w.start.setText('Iniciar ajuste')
        w.cancel.setText('Detener')
        w.add_plan.setText('+   Añadir al plan por lotes')
        w.panels[0][0].itemAt(0).widget().setText('Datos disponibles')
    w.log.setPlaceholderText(tr('empty'))
    w.log_title = QLabel(tr('log'))
    w.log_title.setStyleSheet('font-weight:600;color:' + w.accent)
    w.panels[2][1].insertWidget(2, w.log_title)
    w.export_note = QLabel()
    w.export_note.setWordWrap(True)
    w.export_note.setTextFormat(Qt.TextFormat.PlainText)
    w.export_note.hide()
    w.panels[3][1].insertWidget(1, w.export_note)
    for box in w.check.values():
        box.toggled.connect(lambda _: update_preview(w))
        box.toggled.connect(w.refresh_budget)
    update_preview(w)
    w.mode()
    w.refresh_budget()


def experiment_controls(panel):
    panel.query.setAccessibleName(panel.query.placeholderText())
    for item in (panel.mode, panel.state):
        item.setAccessibleName(item.itemText(0))
    panel.param.setAccessibleName('θ · P16 / P50 / P84')
    panel.table.setAccessibleName(words()[1][0])
    panel.table.setAlternatingRowColors(True)
    panel.table.setShowGrid(False)


def precision_controls(panel):
    from PyQt6.QtWidgets import QFormLayout
    panel.layout().setSpacing(6)
    panel.layout().setContentsMargins(0, 4, 0, 0)
    panel.config.layout().setSpacing(6)
    panel.history.setAccessibleName('Precision · ' + words()[0][3])
    panel.profile.setAccessibleName('Precision · ' + tr('sampler'))
    panel.progress.setAccessibleName(tr('running'))
    panel.ranges.setAccessibleName(panel.pages.tabText(2))
    panel.table.setAccessibleName(panel.pages.tabText(0))
    panel.log.setAccessibleName(panel.pages.tabText(1))
    for table in (panel.ranges, panel.table):
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
    for form in panel.config.findChildren(QFormLayout):
        for control in (panel.model, panel.engine, *panel.fields.values()):
            label = form.labelForField(control)
            if label:
                label.setBuddy(control)
                control.setAccessibleName(label.text())
        form.setVerticalSpacing(5)
    for control in panel.fields.values():
        control.setStyleSheet('padding:4px 8px')
    panel.note.setStyleSheet('background:' + panel.studio.card + ';padding:8px;border-radius:4px')