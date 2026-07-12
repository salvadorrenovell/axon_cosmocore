# 🌌 AXON COSMOCORE v1.0.0
### Advanced Cosmological Analysis & Parameter Estimation Platform

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Status: Stable](https://img.shields.io/badge/Status-Stable-green.svg)]()
[![Science: CAMB](https://img.shields.io/badge/Powered%20by-CAMB-orange.svg)](https://camb.info/)

---

## Mission: Science for Everyone
**Axon Cosmocore** is designed to democratize access to high-level cosmological research tools. 

Traditionally, professional cosmology software (like CosmoMC or Cobaya) requires advanced programming skills and runs on command-line interfaces, creating a barrier for students and researchers in developing regions. **Axon bridges this gap.** It wraps the **exact same physical engines** used by international collaborations (Planck, DES, SDSS) in a modern, user-friendly Graphical User Interface (GUI).

It is built to be **Offline-First**, ensuring that researchers with limited or unstable internet access can perform full Bayesian analysis and parameter estimation without dependencies on cloud services.

## About this project

Axon Cosmocore is a research software prototype developed through AI-augmented orchestration methodology. I designed the architecture, validated the physical implementations against published literature, and produced the user interfaces via multi-model AI comparison with empirical validation. The codebase (~2000 lines Python) integrates CAMB, emcee, and dynesty into a dual-interface GUI with multi-language support.

It is a working prototype, not a production-grade tool. I open-sourced it to make my methodology public and to invite collaboration from researchers interested in AI-augmented scientific software development.

Methodology

Architecture and design: by the author
Implementation: AI-orchestrated (Claude, codex, trae.ia...) with empirical validation against primary literature
Validation: against published CAMB examples and Planck/DES data formats
Status: prototype. Issues and limitations are documented in the Issues tab.

## Key Features

### 1. Research-Grade Physics Engine
*   **CAMB (Code for Anisotropies in the Microwave Background):** The gold standard for Boltzmann solvers.
*   **MCMC Sampling (emcee):** Affine Invariant Ensemble Sampler for robust parameter estimation.
*   **Nested Sampling (dynesty):** Calculates **Bayesian Evidence (Z)** for rigorous model comparison (e.g., $\Lambda$CDM vs. Dynamic Dark Energy).

### 2. Dual Interface System
Choose the workflow that fits your needs:
*   **🟦 NORMAL (PROFESSIONAL):** A clean, high-contrast interface inspired by particle accelerator control software. Ideal for academic work and paper writing.
*   **🟩 RETRO (LEGACY):** A "Fallout-style" retro-futuristic interface with green phosphor aesthetics. Perfect for teaching, demonstrations, and sci-fi enthusiasts.

### 3. Fully Offline & Portable
*   **Zero-Internet Installation:** The "Offline Bundle" includes all dependencies (wheels) locally.
*   **Self-Contained:** Runs in an isolated virtual environment (`venv`) to avoid conflicts with your system.

### 4. Global Accessibility
Fully localized interface and documentation in **7 Languages**:
*   🇺🇸 English
*   🇪🇸 Español
*   🇫🇷 Français
*   🇵🇹 Português
*   🇷🇺 Русский
*   🇨🇳 中文 (Chinese)
*   🇸🇦 العربية (Arabic)

##  Installation

### Windows (Recommended)
We provide a "One-Click" installer for Windows users:
1.  Download the latest release zip.
2.  Run `setup_windows.bat`.
    *   *It will automatically detect if you are offline and install from the local `dependencies/` folder.*
3.  Launch with `start_axon.bat`.

### Linux / macOS (Manual)
1.  Clone the repository:
    ```bash
    git clone https://github.com/your-username/axon-cosmocore.git
    cd axon-cosmocore
    ```
2.  Create a virtual environment:
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```
3.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
4.  Run the GUI:
    ```bash
    python run_gui.py
    ```

##  Data & Models
Axon comes pre-loaded with modern datasets:
*   **Supernovae Ia:** Pantheon+ Analysis.
*   **BAO (Baryon Acoustic Oscillations):** SDSS / DESI / BOSS.
*   **Models:** $\Lambda$CDM, wCDM (CPL parametrization for Dark Energy).

##  Documentation
Comprehensive PDF manuals are generated in the `docs/` folder for all supported languages, covering:
*   Theoretical background.
*   Step-by-step analysis guide.
*   Interpretation of Triangle Plots and Constraints.

##  Contributing
This project is open-source under the **MIT License**. We welcome contributions from students, educators, and researchers worldwide.

---
*"The universe is not only stranger than we suppose, but stranger than we can suppose."* - J.B.S. Haldane

**Developed by Salvador Renovell Jimenez**
