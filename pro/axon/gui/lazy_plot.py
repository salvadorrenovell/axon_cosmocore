"""Create Qt's scientific canvas only on first plot access."""
from PyQt6.QtWidgets import QVBoxLayout, QWidget, QSizePolicy


class Plot(QWidget):
    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(0,0,0,0)
        self.canvas = None
        self.connections = []

    def ensure(self):
        if self.canvas is None:
            from matplotlib.figure import Figure
            from .canvas import FigureCanvasQTAgg
            self.canvas = FigureCanvasQTAgg(Figure(layout='constrained'))
            self.box.addWidget(self.canvas)
            for args in self.connections:
                self.canvas.mpl_connect(*args)
            self.connections.clear()
        return self.canvas

    @property
    def figure(self):
        return self.ensure().figure

    def draw(self):
        return self.ensure().draw()

    def draw_idle(self):
        return self.ensure().draw_idle()

    def mpl_connect(self,*args):
        if self.canvas is None:
            self.connections.append(args)
        else:
            return self.canvas.mpl_connect(*args)
