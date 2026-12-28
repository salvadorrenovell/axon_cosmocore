# AXON CosmoCore Pro · Windows x64 online installer

[Download AXON_Pro_2.7.0.dev1_Windows_x64_Online_candidate.zip](AXON_Pro_2.7.0.dev1_Windows_x64_Online_candidate.zip)

**SHA-256:** `da1d938503a181d2508c042bd47371f287c4002bdc152287859f10b9b3978c7d` · 8,731,262 bytes.

This is the online-installation candidate for 2.7.0.dev1, not the original private offline bundle. Extract the entire ZIP into a new directory and run `Install-AXON.cmd`. Internet access is required to fetch the 36 pinned Python packages (about 256 MiB) and Python 3.13 x64 if absent. The local build runs the original application self-test before opening the graphical setup. The package carries 111 original AXON Python modules and the CLASS executable with corresponding CLASS source and notices. No Python/Qt wheel files, observation catalogues or Planck chains are shipped. Do not redistribute the resulting local installer without reviewing runtime redistribution terms. AXON sources are GPL-3.0-only; CLASS retains LGPL and its upstream notices. No signature or independent Windows run is claimed. The 36 compatible wheels and their SHA-256 hashes were checked against PyPI metadata; archive integrity and byte equality of the 111 modules and CLASS tree were verified. This is a preview, not a fully certified distribution.

## Español

Descomprime todo en una carpeta nueva y ejecuta `Install-AXON.cmd`. El propio equipo descarga las dependencias de sus distribuidores originales, verifica las huellas y genera el instalador gráfico local de AXON. La autoprueba se ejecuta antes de abrir el instalador. Conserva la carpeta Local-Setup para desinstalar. No modifica una instalación previa. Consulta [validación científica](../VALIDATION.md#es) y [manual](../docs/guide.es.md). No se ha certificado aún su ejecución en Windows independiente ni la convergencia de Planck. La instalación inicial necesita internet; el instalador autónomo anterior sigue privado.
