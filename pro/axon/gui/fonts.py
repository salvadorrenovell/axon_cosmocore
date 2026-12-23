"""Prefer native typography, with an application-local fallback."""
import os
from pathlib import Path
from .lang import LanguageManager

def chinese_font():
    root=os.environ.get('WINDIR')
    if root:
        path=Path(root)/'Fonts'/'msyh.ttc'
        if path.is_file():
            return path
    return None

from PyQt6.QtGui import QFontDatabase


def family(preferred):
    if LanguageManager.current()=='ZH' and chinese_font():
        if 'Microsoft YaHei' not in QFontDatabase.families():
            QFontDatabase.addApplicationFont(str(chinese_font()))
        if 'Microsoft YaHei' in QFontDatabase.families():
            return 'Microsoft YaHei'
    if preferred in QFontDatabase.families():
        return preferred
    # Locate bundled typefaces without importing the plotting stack.
    from importlib.util import find_spec
    spec=find_spec('matplotlib')
    if not spec or not spec.origin:
        return preferred
    base=Path(spec.origin).parent/'mpl-data'/'fonts'/'ttf'
    name='DejaVu Sans Mono' if preferred=='Consolas' else 'DejaVu Sans'
    if name not in QFontDatabase.families():
        for suffix in ('','-Bold'):
            QFontDatabase.addApplicationFont(str(base/(name.replace(' ','')+suffix+'.ttf')))
    return name if name in QFontDatabase.families() else preferred