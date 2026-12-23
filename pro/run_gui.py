#!/usr/bin/env python
# =============================================================================
# run_gui.py
#
# Launcher for Axon Cosmocore (Multi-Interface Edition)
# =============================================================================

import sys
import os
os.environ.setdefault("OMP_NUM_THREADS","1")
os.environ.setdefault("OPENBLAS_NUM_THREADS","1")

# Add current directory to python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    from axon.gui.launcher import launch
    launch()
