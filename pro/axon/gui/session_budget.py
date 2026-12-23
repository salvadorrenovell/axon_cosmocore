# SPDX-License-Identifier: GPL-3.0-only
"""Wall-clock budget and sampling-only forecast for Precision desktop sessions."""

from collections import deque
from statistics import median
from time import monotonic

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QSpinBox
from .workload_text import LANGS, LanguageManager
from .resources import duration

TEXT = {
    "budget": "Pausa tras|Pause after|Pause après|Pausa após|Пауза через|暂停时间|إيقاف بعد",
    "none": "Sin límite|Unlimited|Sans limite|Sem limite|Без лимита|无限制|بلا حد",
    "help": "Se guarda el bloque en curso antes de pausar. El tiempo puede superarse.|Pause after the current block is saved. The time limit may be exceeded.|Pause après sauvegarde du bloc en cours. Le délai peut être dépassé.|Pausa após guardar o bloco atual. O prazo pode ser excedido.|Пауза после записи блока. Время может быть превышено.|保存当前块后暂停，可能超时。|يتوقف بعد حفظ الكتلة الحالية وقد يتجاوز المهلة.",
    "pending": "Pausa solicitada. Esperando al guardado.|Pause requested. Waiting for checkpoint.|Pause demandée. En attente de sauvegarde.|Pausa solicitada. A guardar.|Запрошена пауза. Ожидание записи.|已请求暂停，等待保存。|طُلب الإيقاف، بانتظار الحفظ.",
    "paused": "Pausa automática por tiempo|Timed pause|Pause programmée|Pausa por tempo|Пауза по времени|定时暂停|إيقاف مؤقت تلقائي",
    "remaining": "Tiempo restante|Time left|Temps restant|Tempo restante|Осталось|预计剩余|الوقت المتبقي",
    "changed": "La cadena ha cambiado. Vuelve a abrirla.|Chain changed. Reopen it.|Chaîne modifiée. Rouvrez-la.|Cadeia alterada. Reabra-a.|Цепь изменена. Откройте снова.|链已更改，请重新打开。|تغيّرت السلسلة. أعد فتحها.",
}


def text(key):
    return TEXT[key].split("|")[LANGS.index(LanguageManager.current())]


class Pace:
    """Exclude startup, source verification and the first checkpoint from the rate."""

    def __init__(self, completed, total):
        self.last = completed
        self.total = total
        self.stamp = None
        self.rates = deque(maxlen=5)

    def update(self, end, total, now):
        if total != self.total or not self.last < end <= total:
            return None
        if self.stamp is not None and now > self.stamp:
            self.rates.append((now - self.stamp) / (end - self.last))
        self.last, self.stamp = end, now
        if end == total:
            return 0
        if len(self.rates) >= 2:
            return median(self.rates) * (total - end)
        return None


class SessionBudget:
    def __init__(self, panel, form):
        self.panel = panel
        self.minutes = QSpinBox()
        self.minutes.setRange(0, 1440)
        self.minutes.setSpecialValueText(text("none"))
        self.minutes.setSuffix(" min")
        self.minutes.setValue(15)
        self.minutes.setAccessibleName(text("budget"))
        self.minutes.setToolTip(text("help"))
        self.minutes.setStyleSheet("padding:4px 8px")
        form.addRow(text("budget"), self.minutes)
        form.labelForField(self.minutes).setBuddy(self.minutes)
        self.timer = QTimer(panel)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.tick)
        self.automatic = False
        self.pace = None

    def begin(self, completed, total):
        self.automatic = False
        self.pace = Pace(completed, total)
        self.started = monotonic()
        self.limit = self.minutes.value() * 60
        self.timer.start()
        self.tick()

    def tick(self):
        if not self.panel.active or not self.timer.isActive():
            return
        elapsed = monotonic() - self.started
        clock = duration(elapsed)
        if self.limit:
            clock += " / " + duration(self.limit)
        self.panel.progress.setFormat("%p%   ·   " + clock)
        if self.limit and elapsed >= self.limit:
            self.automatic = True
            self.panel.request_pause()

    def forecast(self, end, total):
        seconds = self.pace.update(end, total, monotonic())
        return (
            "   ·   " + text("remaining") + " ≈ " + duration(seconds) if seconds else ""
        )

    def finish(self):
        self.timer.stop()
        self.panel.progress.setFormat("%p%")
