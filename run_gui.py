#!/usr/bin/env python
# =============================================================================
# run_gui.py
#
# Launcher for Axon Cosmocore (Multi-Interface Edition)
# =============================================================================

import sys
import os

# Add current directory to python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from axon.gui.launcher import launch

if __name__ == "__main__":
    launch()
