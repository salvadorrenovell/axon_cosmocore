"""Keep the owning Qt window alive until Matplotlib finishes repainting."""
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as QtCanvas


class FigureCanvasQTAgg(QtCanvas):
    def draw(self):
        owner=self.window()
        try:
            return super().draw()
        finally:
            del owner