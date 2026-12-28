# AXON CosmoCore Pro · 2.7.0.dev1

[Home](../README.md) · [User guide](docs/guide.md) · [Español](README.es.md) · [Validation](VALIDATION.md) · [Release notes](CHANGELOG.md) · [GPL-3.0-only](LICENSE)

Fit distance measurements and inspect posterior distributions in a Windows desktop workspace. **Start without a catalogue** by computing a theoretical CMB spectrum. You can then import observations and decide which parameters the data can constrain.

| Workspace | First action | Output |
|---|---|---|
| Lite | Choose a model, CAMB or CLASS, and a data selection | H(z), samples, diagnostics and reports |
| Precision | Configure the external Planck products and the joint design | Blockwise HDF5 chain, run metadata and restart state |
| Experiments | Open a directory of completed runs | Comparisons and replica diagnostics |

## Windows x64 online installer (preview)

[Download the online installer candidate](installers/AXON_Pro_2.7.0.dev1_Windows_x64_Online_candidate.zip) (8.3 MiB). Extract every file into a new short path and run `Install-AXON.cmd`. Downloads 36 version-pinned wheels from PyPI, checks SHA-256, builds the local graphical AXON setup with the original build scripts and runs the original desktop self-test before opening setup. No prebundled third-party Python/Qt runtime is distributed. Internet access is required on first installation (~256 MiB of wheels, plus Python 3.13 x64 if needed). The application and CLASS sources and the corresponding CLASS binary are included under their respective licences. **Independent Windows Server 2022 runner check (28 December 2026): passed.** The exact ZIP hash, installation of pinned wheels, local native setup build, installer UI checks and isolated installation/uninstallation succeeded in [GitHub Actions run 52362713201](https://github.com/salvadorrenovell/axon_cosmocore/actions/runs/52362713201). This is not an end-to-end test of the `Install-AXON.cmd` Python-bootstrap branch on a consumer PC, a digital signature, or a full Planck convergence test. [Installer notes and integrity](installers/README.md).

<a id="install"></a>
## Run from source on Windows x64

Use **Python 3.13 x64** and the **x64 Native Tools Command Prompt for Visual Studio** with the C++ workload and Windows SDK. Keep this environment separate from the prototype at repository root.

From the repository root, run `cd pro` first.

~~~bat
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.lock
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe prepare_class.py
call engines\class\build.bat
.venv\Scripts\python.exe run_gui.py
~~~

Stop if a command fails. The preparation step downloads the [classy 3.3.4.0 source archive](https://pypi.org/project/classy/3.3.4.0/#files), verifies its SHA-256 and restores 98 unchanged files. To use a local archive, pass its path to `prepare_class.py`. AXON's [CLASS modifications](engines/class/AXON.md) are already here. The executable is built locally.

**First exercise.** Open Lite → 08 P(k) · CAMB, reset the parameters and calculate the CMB spectra. Export to an empty folder. Inspect the resulting `run.json` and `cmb.csv`. A prediction needs no observational data.

**For observations**, open Lite → Data → Import observations. Supply each measured vector alongside its matching covariance. [File names and source links](axon/data/sources.json) are version-specific. The preview can display an unselected block. Check the inclusion indicator before starting a fit.

**For Precision**, install the optional dependencies with `.venv\Scripts\python.exe -m pip install -r requirements-precision-windows.txt`. Import Pantheon+ and DESI DR1 and configure a directory containing science.json, controls and licensed Planck products. The desktop requests a pause after 15 minutes by default and waits for a saved block. Set zero for no limit. See [Precision and recovery](docs/guide.md#precision).

## Scope and attribution

This development release contains source code and an online Windows installer candidate. The original offline installer remains private. No observation bundle or Planck chains are included; the online candidate includes the CLASS binary with its corresponding source. The [validation record](VALIDATION.md) distinguishes reproducibility, simulated coverage and convergence.

AXON Pro code © 2026 Salvador Renovell, [GPL-3.0-only](LICENSE). The [prototype licence](../LICENSE) applies separately to the original code at repository root. [CLASS](engines/class/COPYING.LESSER) and other third-party components retain their own terms. Check CAMB's LICENCE.txt for its publication, bug reporting and notice requirements. Cite the exact commit, engine versions, observations and configuration.
