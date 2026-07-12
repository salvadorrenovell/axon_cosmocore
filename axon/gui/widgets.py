# =============================================================================
# axon/gui/widgets.py
#
# Componentes personalizados para el estilo Pip-Boy.
# =============================================================================

from PyQt6.QtWidgets import (
    QWidget, QLabel, QPushButton, QFrame, QVBoxLayout, QHBoxLayout, 
    QGraphicsDropShadowEffect, QDoubleSpinBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QTextEdit, QComboBox, QSpinBox
)
from PyQt6.QtGui import QColor, QFont
from PyQt6.QtCore import Qt, QSize, pyqtSignal

# Matplotlib integration
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt

# Estilo global de Matplotlib para Pip-Boy
plt.style.use('dark_background')
plt.rcParams.update({
    'axes.facecolor': 'black',
    'figure.facecolor': 'black',
    'axes.edgecolor': '#1eff00',
    'axes.labelcolor': '#1eff00',
    'xtick.color': '#1eff00',
    'ytick.color': '#1eff00',
    'text.color': '#1eff00',
    'lines.color': '#1eff00',
    'grid.color': '#1a331a',
    'grid.linestyle': '--',
    'font.family': 'monospace'
})

class PipPlotCanvas(FigureCanvas):
    """Canvas de Matplotlib integrado con estilo Pip-Boy."""
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        self.axes.grid(True)

    def plot_hz(self, z, hz):
        """Dibuja H(z)."""
        self.axes.clear()
        self.axes.plot(z, hz, color='#1eff00', linewidth=2, label='H(z) Model')
        self.axes.set_xlabel('Redshift z')
        self.axes.set_ylabel('H(z) [km/s/Mpc]')
        self.axes.set_title('EXPANSION HISTORY')
        self.axes.legend()
        self.axes.grid(True)
        self.draw()

    def plot_triangle(self, samples, labels):
        """Dibuja un triangle plot básico (2D contours)."""
        self.axes.clear()
        
        try:
            import corner
            # Corner plot crea su propia figura, pero podemos pasarle nuestros ejes si es 1D/2D simple
            # O mejor, crear una figura separada y renderizarla en el canvas.
            # Matplotlib integration con corner es tricky en canvas embebido.
            
            # Opción A: Scatter simple (rápido)
            if samples.shape[1] >= 2:
                x = samples[:, 0]
                y = samples[:, 1]
                
                # Scatter con densidad (kde)
                self.axes.scatter(x, y, s=1, color='#1eff00', alpha=0.3)
                
                # Contornos (niveles de confianza)
                # corner.hist2d(x, y, ax=self.axes, color='#1eff00', plot_datapoints=False)
                
                self.axes.set_xlabel(labels[0])
                self.axes.set_ylabel(labels[1])
                self.axes.set_title(f'POSTERIOR: {labels[0]} vs {labels[1]}')
            else:
                # 1D Hist
                self.axes.hist(samples[:, 0], bins=30, color='#1eff00', alpha=0.7)
                self.axes.set_xlabel(labels[0])
        except ImportError:
            # Fallback sin corner
            x = samples[:, 0]
            y = samples[:, 1]
            self.axes.scatter(x, y, s=1, color='#1eff00', alpha=0.5)
            
        self.axes.grid(True)
        self.draw()

class PipTable(QTableWidget):
    """Tabla de datos estilo Pip-Boy."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.verticalHeader().setVisible(False)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        
    def load_dataframe(self, df):
        """Carga un pandas DataFrame en la tabla."""
        self.setRowCount(df.shape[0])
        self.setColumnCount(df.shape[1])
        self.setHorizontalHeaderLabels(df.columns.astype(str))
        
        for i in range(df.shape[0]):
            for j in range(df.shape[1]):
                item = QTableWidgetItem(str(df.iat[i, j]))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.setItem(i, j, item)

class PipTerminal(QTextEdit):
    """Terminal de salida con estilo retro."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setStyleSheet("""
            background-color: #000000;
            color: #33ff00;
            font-family: 'Courier New';
            font-size: 13px;
            border: 2px inset #33ff00;
        """)
    
    def append_log(self, text):
        """Añade texto al log con timestamp."""
        from datetime import datetime
        now = datetime.now().strftime("[%H:%M:%S]")
        self.append(f"{now} {text}")
        # Auto-scroll al final
        sb = self.verticalScrollBar()
        sb.setValue(sb.maximum())

    def clear_log(self):
        """Limpia el contenido del terminal."""
        self.clear()

class PipHeader(QLabel):
    """Encabezado de sección estilo Pip-Boy."""
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setObjectName("HeaderLabel")
        
        # Efecto de brillo (Glow)
        glow = QGraphicsDropShadowEffect(self)
        glow.setBlurRadius(15)
        glow.setColor(QColor("#1eff00"))
        glow.setOffset(0, 0)
        self.setGraphicsEffect(glow)

class PipFrame(QFrame):
    """Contenedor con borde y esquinas redondeadas."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("PipFrame")

class PipButton(QPushButton):
    """Botón táctico con sonido (simulado visualmente por ahora)."""
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

class PipDoubleSpinBox(QDoubleSpinBox):
    """Input numérico de precisión científica."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDecimals(4)  # 4 decimales para precisión cosmológica (e.g. 0.0224)
        self.setRange(-100.0, 200.0) # Rango amplio por defecto
        self.setSingleStep(0.01)
        self.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons) # Sin flechitas, input directo
        self.setAlignment(Qt.AlignmentFlag.AlignRight)

class StatBar(QWidget):
    """Barra de estado inferior (HP/AP style)."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(30)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 0, 5, 0)
        
        self.status_label = QLabel("SYSTEM: ONLINE", self)
        self.status_label.setObjectName("StatusLabel")
        
        self.version_label = QLabel("AXON v2.0", self)
        self.version_label.setObjectName("StatusLabel")
        self.version_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        
        layout.addWidget(self.status_label)
        layout.addStretch()
        layout.addWidget(self.version_label)
        
    def set_status(self, text):
        self.status_label.setText(f"SYSTEM: {text}")
