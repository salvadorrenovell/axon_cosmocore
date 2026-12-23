# SPDX-License-Identifier: GPL-3.0-only
"""Desktop controls for optional local observations."""
from PyQt6.QtWidgets import QLabel,QFileDialog,QMessageBox
from pathlib import Path
from axon.data import observations,observatory
from axon.data.probes import pantheon
from .lang import LanguageManager

def text(i):
    rows=[
        'Importar observaciones…|Import observations…|Importer des observations…|Importar observações…|Импорт наблюдений…|导入观测数据…|استيراد المشاهدات…',
        'Sin datos|No data|Sans données|Sem dados|Нет данных|无数据|لا بيانات',
        'Selecciona datos antes del ajuste.|Select data before fitting.|Sélectionnez des données avant l’ajustement.|Selecione dados antes do ajuste.|Выберите данные для подбора.|拟合前请选择数据。|اختر البيانات قبل الملاءمة.',
        'Datos y covarianza en la misma carpeta|Data and covariance in the same folder|Données et covariance dans le même dossier|Dados e covariância na mesma pasta|Данные и ковариация в одной папке|数据及协方差应在同一文件夹|البيانات والتغاير في المجلد نفسه',
        'Fichero ausente o incompatible|Missing or incompatible file|Fichier absent ou incompatible|Ficheiro ausente ou incompatível|Файл отсутствует или несовместим|文件缺失或不兼容|ملف مفقود أو غير متوافق']
    return rows[i].split('|')['ES EN FR PT RU ZH AR'.split().index(LanguageManager.current())]

def controls(w,left):
    w.import_observations=w.button(left,text(0),lambda:choose(w))
    w.data_hint=QLabel()
    w.data_hint.setWordWrap(True)
    w.data_hint.setStyleSheet('color:#efbd81')
    left.addWidget(w.data_hint)

def choose(w):
    names=observatory.manifest(observations.ROOT)
    links={}
    for name,meta in names.items():
        links.setdefault(look(name),[]).append(f'<a href="{meta["display_url"]}">{Path(name).name}</a>')
    dialog=QMessageBox(w)
    dialog.setWindowTitle(text(0))
    dialog.setText('<b>'+text(3)+'</b><br><br>'+'<br><br>'.join(
        k+'<br>'+'<br>'.join(files) for k,files in links.items()))
    dialog.setStandardButtons(QMessageBox.StandardButton.Ok|QMessageBox.StandardButton.Cancel)
    if dialog.exec()!=QMessageBox.StandardButton.Ok:
        return
    folder=QFileDialog.getExistingDirectory(w,text(3))
    if not folder:
        return
    try:
        accept(w,Path(folder))
    except (OSError,ValueError) as exc:
        QMessageBox.warning(w,text(4),str(exc))

def look(name):
    return {'snia':'Pantheon','bao':'DESI DR1','plus':'Pantheon+'}[observatory.group(name)]

def accept(w,folder):
    ids=observatory.install(observations.ROOT,folder)
    if 'plus' in ids:
        pantheon.cache_clear()
    reload_data(w,ids)
    w.describe()

def reload_data(w,ids=None):
    reset=ids is None
    ids=ids or ('snia','bao','plus')
    if reset:
        for c in w.check.values():
            c.setChecked(False)
    for k in ('snia','bao'):
        if k not in ids or (not reset and w.paths[k]):
            continue
        if k=='snia' and not reset and w.sample.currentIndex() in (1,2):
            continue
        try:
            b=observations.load(k)
        except (ValueError,OSError) as exc:
            b=None
            w.check[k].setToolTip(str(exc))
        else:
            w.check[k].setToolTip('')
        w.blocks[k]=b
        w.paths[k]=None
        if hasattr(w,'file_hash'):
            w.file_hash.pop(k+'_path',None)
        w.check[k].setChecked(b is not None)
    if reset:
        w.sample.model().item(3).setEnabled(False)
    if 'plus' in ids:
        plus=all((observations.ROOT/n).is_file() or
                 (observatory.store()/meta['sha']/Path(n).name).is_file()
                 for n,meta in observatory.manifest(observations.ROOT).items() if observatory.group(n)=='plus')
        for i in (1,2):
            w.sample.model().item(i).setEnabled(plus)
    if reset or (not w.paths['snia'] and w.sample.currentIndex() not in (1,2)):
        w.sample.blockSignals(True)
        w.sample.setCurrentIndex(0 if w.blocks['snia'] is not None else -1)
        w.sample.blockSignals(False)
        w.sn_index=w.sample.currentIndex()
    if reset:
        w.preview.setCurrentIndex(0 if w.blocks['snia'] is not None else 1 if w.blocks['bao'] is not None else 2)
    w.refresh()
