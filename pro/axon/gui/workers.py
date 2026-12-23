# =============================================================================
# axon/gui/workers.py
#
# Workers para ejecución asíncrona en GUI.
# Encapsulan tareas pesadas para ser ejecutadas por QThread o threading estándar.
# =============================================================================

import threading
import traceback

class WorkerThread(threading.Thread):
    """
    Worker genérico basado en threading estándar.
    En una implementación PyQt real, esto heredaría de QThread.
    """
    
    def __init__(self, target, args=(), kwargs=None, callback_success=None, callback_error=None):
        super().__init__()
        self.target = target
        self.args = args
        self.kwargs = kwargs or {}
        self.callback_success = callback_success
        self.callback_error = callback_error
        self.daemon = True  # Morir si la app principal muere

    def run(self):
        try:
            result = self.target(*self.args, **self.kwargs)
            if self.callback_success:
                self.callback_success(result)
        except Exception as e:
            print(f"Worker Error: {e}")
            traceback.print_exc()
            if self.callback_error:
                self.callback_error(e)
