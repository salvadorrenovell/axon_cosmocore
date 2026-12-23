# AXON Pro · User guide

[Install](../README.md#install) · [Español](guide.es.md) · [Validation](../VALIDATION.md)

## 1. Open the desktop

From `pro`, run `.venv\Scripts\python.exe run_gui.py`. PRO and RETRO change the appearance. Lite, Precision and Experiments select the workspace. Use Ctrl+1 through Ctrl+3 to switch workspaces and Alt+1 through Alt+8 to open available Lite sections. On small screens the menu above the form replaces the sidebar.

## 2. Make a prediction without a catalogue

1. Open Lite → 02 Cosmology and keep the initial cosmology.
2. Open 08 P(k) · CAMB, reset the parameters and calculate the CMB spectra.
3. Switch between the reference and feature models. Export to an empty folder and check for `run.json` and `cmb.csv`.
4. Keep both files together. To interpret TT, EE and TE, follow the [scientific manual](../../docs/science.md).

<a id="data"></a>
## 3. Fit observations

Open Lite → 01 Data → Import observations. Place each measurement file and its matching covariance in the same folder. Keep the original file names and bytes. Use the raw files from the providers linked in the [data manifest](../axon/data/sources.json).

| Sample | Measurement and covariance |
|---|---|
| Binned Pantheon | `lcparam_DS17f.txt` and `sys_DS17f.txt` |
| DESI DR1 | `desi_2024_gaussian_bao_ALL_GCcomb_mean.txt` and `desi_2024_gaussian_bao_ALL_GCcomb_cov.txt` |
| Pantheon+ | `Pantheon+SH0ES.dat` and `Pantheon+SH0ES_STAT+SYS.cov` |

AXON checks the file contents and stores verified copies in `%USERPROFILE%\AXON\observations`. Choose one supernova selection. The two Pantheon+ selections overlap. Treating them as independent would count observations twice.

Check which blocks are selected for the fit. Review the model in 02 Cosmology and the sampling settings in 03 Analysis. The economy profile limits concurrency. The default step count is a starting point. Read the warnings in 04 Results before interpreting the intervals.

Lite runs are stored under `%USERPROFILE%\AXON\runs`. Open Experiments to compare up to six runs with a shared parameter. Use matching designs and independent seeds for replica diagnostics.

<a id="precision"></a>
## 4. Precision and recovery

Import Pantheon+ and DESI DR1, then choose the directory containing `science.json`, `controls` and the referenced Planck products. See [optional dependencies](../README.md#install). The quick H₀ check exercises the pipeline. Choose the joint design for inference.

**Pause after** defaults to 15 minutes. Zero disables the timer. AXON waits for the current block to finish, so elapsed time may exceed this setting. Keep the application open until it confirms the pause. The timer only applies to Precision desktop sessions.

Keep `chain.h5` and `run.json` together under `%USERPROFILE%\AXON\precision`. Select the saved run and choose Resume. AXON checks the state and writes the continuation to a separate folder. A run interrupted before its first confirmed block may be unrecoverable. The time estimate starts after three saved blocks. A full progress bar confirms the planned steps were completed. Assess convergence separately.

## 5. Troubleshooting

| Symptom | Check |
|---|---|
| Wrong application opens | Run the interpreter from the Pro environment in the `pro` directory. |
| Missing axon_class.exe | Repeat the [CLASS build](../README.md#install) in an x64 developer prompt. |
| A data file is rejected | Check the release, exact name and raw content. An HTML download page will fail verification. |
| No duration estimate | The current configuration has no matching local calibration. |
| No experiments listed | Open the parent folder of your saved runs and refresh. |

Review CAMB's LICENCE.txt and the [DESI acknowledgements](https://data.desi.lbl.gov/doc/acknowledgments/) before publishing results.
