# -*- coding: utf-8 -*-
import os
import sys

# --- REPORTLAB SETUP ---
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False
    print("ReportLab not found.")

def register_fonts():
    if not HAS_REPORTLAB: return 'Helvetica'
    
    font_name = 'Helvetica' # Default fallback
    
    try:
        if sys.platform.startswith('win'):
            # Standard Windows Font Paths
            arial_path = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'arial.ttf')
            msyh_path = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'msyh.ttc')
            simsun_path = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'simsun.ttc')

            # Register Arial (covers Latin, Cyrillic, Arabic basic)
            if os.path.exists(arial_path):
                pdfmetrics.registerFont(TTFont('Arial', arial_path))
                font_name = 'Arial'
            
            # Register Chinese Fonts (Microsoft YaHei or SimSun)
            if os.path.exists(msyh_path):
                try: pdfmetrics.registerFont(TTFont('MicrosoftYaHei', msyh_path))
                except: pass
            elif os.path.exists(simsun_path):
                try: pdfmetrics.registerFont(TTFont('SimSun', simsun_path))
                except: pass
                
    except Exception as e:
        print(f"Font registration warning: {e}")
        
    return font_name

def create_pdf(filename, text_content, lang_code):
    if not HAS_REPORTLAB:
        return

    doc = SimpleDocTemplate(filename, pagesize=letter,
                            rightMargin=72, leftMargin=72,
                            topMargin=72, bottomMargin=72)
    
    Story = []
    default_font = register_fonts()
    
    # Select specific font for language if available
    font_name = default_font
    registered_fonts = pdfmetrics.getRegisteredFontNames()
    
    if lang_code == 'ZH':
        if 'MicrosoftYaHei' in registered_fonts: font_name = 'MicrosoftYaHei'
        elif 'SimSun' in registered_fonts: font_name = 'SimSun'
    
    styles = getSampleStyleSheet()
    
    # Custom Styles
    styles.add(ParagraphStyle(name='CustomTitle', parent=styles['Title'], fontName=font_name, fontSize=24, leading=28, spaceAfter=20, alignment=TA_CENTER))
    styles.add(ParagraphStyle(name='CustomH1', parent=styles['Heading1'], fontName=font_name, fontSize=18, leading=22, spaceBefore=20, spaceAfter=10, textColor='#0053a1'))
    styles.add(ParagraphStyle(name='CustomH2', parent=styles['Heading2'], fontName=font_name, fontSize=14, leading=18, spaceBefore=12, spaceAfter=6))
    styles.add(ParagraphStyle(name='CustomBody', parent=styles['BodyText'], fontName=font_name, fontSize=11, leading=14, alignment=TA_JUSTIFY, spaceAfter=6))
    styles.add(ParagraphStyle(name='CustomBullet', parent=styles['BodyText'], fontName=font_name, fontSize=11, leading=14, leftIndent=20))

    lines = text_content.split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            Story.append(Spacer(1, 6))
            continue
            
        if line.startswith('# '):
            p = Paragraph(line[2:], styles['CustomTitle'])
            Story.append(p)
            Story.append(Spacer(1, 12))
        elif line.startswith('## '):
            p = Paragraph(line[3:], styles['CustomH1'])
            Story.append(p)
        elif line.startswith('### '):
            p = Paragraph(line[4:], styles['CustomH2'])
            Story.append(p)
        elif line.startswith('* ') or line.startswith('- '):
            p = Paragraph(f'&bull; {line[2:]}', styles['CustomBullet'])
            Story.append(p)
        elif line.startswith('1. ') or line.startswith('2. ') or line.startswith('3. ') or line.startswith('4. '):
             p = Paragraph(f'{line}', styles['CustomBullet'])
             Story.append(p)
        else:
            p = Paragraph(line, styles['CustomBody'])
            Story.append(p)

    try:
        doc.build(Story)
    except Exception as e:
        print(f"Error building PDF for {lang_code}: {e}")

# --- CONTENT GENERATION (FULL PROFESSIONAL VERSIONS) ---

ES_MANUAL = """# MANUAL DE USUARIO AXON COSMOCORE v1.0.0

## 1. Introducción y Visión General
Bienvenido a **Axon Cosmocore v1.0.0**, la plataforma de análisis cosmológico y estimación de parámetros diseñada para cerrar la brecha entre la investigación académica de alto nivel y la accesibilidad educativa. Este software no es un simple juguete educativo; integra el mismo motor físico (CAMB) y algoritmos estadísticos (MCMC/Nested Sampling) utilizados por colaboraciones internacionales como Planck, DES y SDSS.

La cosmología moderna se enfrenta a desafíos sin precedentes, como la tensión en la constante de Hubble (H0) y la naturaleza de la Energía Oscura. Axon Cosmocore permite a los usuarios confrontar modelos teóricos con datos reales de Supernovas y BAO para explorar estas cuestiones fundamentales.

Este manual le guiará a través de la instalación, configuración, ejecución de análisis y la interpretación científica de sus resultados.

## 2. Primeros Pasos: El Lanzador
Al ejecutar el programa, se encontrará con el **Axon Launcher**, su centro de control inicial. Aquí puede personalizar su experiencia antes de cargar el núcleo científico.

### Selección de Interfaz
Axon ofrece dos modos visuales distintos para adaptarse a su flujo de trabajo:
*   **Estándar CERN (Profesional):** Una interfaz limpia, minimalista y de alto contraste, inspirada en el software de control de aceleradores de partículas. Ideal para largas sesiones de trabajo, redacción de artículos y presentaciones académicas.
*   **Modelo Pip-Boy (Legado):** Una interfaz retro-futurista con estética de terminal de fósforo verde (CRT). Perfecta para demostraciones públicas, docencia y entusiastas de la ciencia ficción.

### Selección de Idioma
El software está completamente localizado. Seleccione su idioma preferido (Español, Inglés, Francés, Portugués, Ruso, Chino o Árabe) y toda la interfaz, incluidos los mensajes de error y los gráficos, se adaptará automáticamente.

## 3. Flujo de Trabajo Científico Detallado

### Paso 1: Gestión de Datos (Pestaña DATOS)
La base de cualquier análisis son los datos observacionales. Axon permite seleccionar qué conjuntos de datos ("Likelihoods") se utilizarán para restringir los parámetros del modelo.

*   **Pantheon+ (SNIa):** El conjunto más moderno de Supernovas Tipo Ia. Mide la distancia de luminosidad y es crucial para restringir la expansión tardía del universo y la Energía Oscura.
*   **SDSS/DESI (BAO):** Datos de Oscilaciones Acústicas de Bariones. Proporcionan una "regla estándar" calibrada en el universo temprano, rompiendo degeneraciones geométricas.
*   **Datos Personalizados:** Puede cargar sus propios archivos `.csv` con columnas de redshift (z) y medición (distancia/magnitud) para probar nuevos catálogos.

### Paso 2: Definición del Modelo (Pestaña COSMOLOGÍA)
Aquí se define el universo teórico que se comparará con los datos.
*   **H0 (Constante de Hubble):** Tasa de expansión actual en km/s/Mpc.
*   **Omega_m:** Densidad de materia total (oscura + bariónica).
*   **w0 & wa:** Ecuación de estado de la Energía Oscura (parametrización CPL). Para Lambda-CDM, fije w0=-1 y wa=0.
*   **Priors (A priori):** En la configuración avanzada, puede definir si usar priors planos (uniformes) o gaussianos (informativos) para cada parámetro, lo cual es fundamental en la inferencia bayesiana.

### Paso 3: Ejecución del Análisis (Pestaña ANÁLISIS)
Axon implementa dos métodos de muestreo avanzados:
*   **MCMC (emcee):** El método "Markov Chain Monte Carlo" es el estándar para estimación de parámetros. Utiliza múltiples "walkers" (caminantes) que exploran el espacio de parámetros. Es rápido y robusto para obtener contornos de confianza.
*   **Nested Sampling (dynesty):** Un método más avanzado que calcula la **Evidencia Bayesiana (Z)**. Esto es crucial para la Comparación de Modelos (Model Selection). Úselo si quiere responder preguntas como "¿Favorecen los datos un modelo con Energía Oscura dinámica frente a una Constante Cosmológica?".

### Paso 4: Resultados e Interpretación (Pestaña RESULTADOS)
Una vez finalizado el muestreo, Axon procesa las cadenas y genera productos científicos:
*   **Tabla de Restricciones:** Muestra la media y la desviación estándar (1-sigma) para cada parámetro libre.
*   **Triangle Plot:** La herramienta visual más importante. Muestra las distribuciones posteriores 1D y 2D, revelando las correlaciones (degeneraciones) entre parámetros.
*   **Exportación:** Puede generar un informe PDF completo con todos los gráficos y tablas, o exportar las cadenas en formato CSV para análisis externo en Python/Matplotlib.

## 4. Solución de Problemas Comunes
*   **Error "Singular Matrix":** Ocurre si los datos tienen errores muy pequeños o correlacionados incorrectamente. Verifique su archivo CSV.
*   **Cadenas no convergen:** Aumente el número de pasos (Steps) o el periodo de "Burn-in" en la configuración avanzada.
*   **Gráficos vacíos:** Asegúrese de haber seleccionado al menos un conjunto de datos antes de ejecutar.
"""

ES_INSTALL = """# GUÍA DE INSTALACIÓN AXON COSMOCORE

## 1. Requisitos del Sistema
Para garantizar un funcionamiento fluido de Axon Cosmocore, su equipo debe cumplir con las siguientes especificaciones mínimas:
*   **Sistema Operativo:** Windows 10/11 (x64), macOS 12+ (M1/M2/Intel), o distribución Linux moderna (Ubuntu 20.04+, Fedora 36+).
*   **Procesador:** CPU de 4 núcleos o superior (Intel Core i5, AMD Ryzen 5). El cálculo de modelos cosmológicos es intensivo en CPU.
*   **Memoria RAM:** Mínimo 8 GB recomendados. 4 GB pueden ser suficientes para cadenas cortas, pero MCMC requiere almacenar grandes arrays en memoria.
*   **Espacio en Disco:** 500 MB libres para la instalación y dependencias.

## 2. Instalación en Windows (Método Recomendado)
Hemos simplificado el proceso de instalación en Windows mediante un script automatizado que gestiona todas las dependencias.

1.  **Descomprimir:** Extraiga la carpeta `axon_cosmocore_v1.0.0.zip` en su Escritorio o Documentos. Evite rutas con caracteres especiales o espacios muy largos.
2.  **Ejecutar Instalador:** Localice el archivo `setup_windows.bat` dentro de la carpeta y haga doble clic.
3.  **Proceso Automático:** Se abrirá una ventana de terminal. El script realizará lo siguiente:
    *   Verificará si Python 3.10+ está instalado. Si no, le pedirá que lo instale desde python.org o la Microsoft Store.
    *   Creará un Entorno Virtual (`.venv`) para aislar las librerías del proyecto y no afectar a su sistema.
    *   Descargará e instalará las librerías científicas: `numpy`, `scipy`, `pandas`, `matplotlib`, `camb`, `emcee`, `dynesty`, `PyQt6`.
4.  **Finalización:** Una vez termine, verá el mensaje "Instalación Completada". Puede cerrar la ventana.

## 3. Instalación Manual (Linux / macOS)
Para usuarios de sistemas basados en Unix, recomendamos el uso de la terminal.

1.  Abra una terminal y navegue al directorio del proyecto:
    `cd ~/Downloads/axon_cosmocore_v1.0.0`
2.  Cree un entorno virtual de Python:
    `python3 -m venv venv`
3.  Active el entorno:
    `source venv/bin/activate`
4.  Instale las dependencias desde el archivo requirements:
    `pip install -r requirements.txt`

## 4. Ejecución del Software
Una vez instalado, puede iniciar Axon Cosmocore de dos formas:

*   **Launcher (Windows):** Haga doble clic en el archivo `start_axon.bat`. Esto activará el entorno virtual y lanzará la interfaz gráfica automáticamente.
*   **Línea de Comandos:** Desde la terminal (con el entorno activado), ejecute:
    `python run_gui.py`

Si encuentra problemas de permisos en macOS, asegúrese de dar permisos de ejecución a los scripts con `chmod +x *.sh` o ejecute directamente con Python.
"""

ES_ABOUT = """# ACERCA DE AXON COSMOCORE

## Misión y Visión
Axon Cosmocore nace de la necesidad de democratizar el acceso a herramientas de investigación cosmológica de alto nivel. Tradicionalmente, códigos como CAMB o CosmoMC requieren conocimientos avanzados de programación en Fortran/C y operación por línea de comandos, lo que crea una barrera de entrada para estudiantes y educadores.

Axon elimina esa barrera proporcionando una interfaz gráfica moderna (GUI) sin sacrificar el rigor científico. El "backend" utiliza exactamente las mismas librerías que los investigadores profesionales, garantizando que los resultados obtenidos en Axon sean publicables y verificables.

## Arquitectura Técnica
Axon está construido sobre un stack tecnológico robusto y de código abierto:

*   **Física (CAMB):** "Code for Anisotropies in the Microwave Background". Resuelve las ecuaciones de Einstein-Boltzmann para calcular la evolución del universo y las distancias cosmológicas.
*   **Inferencia (Emcee & Dynesty):** Implementaciones en Python puro de algoritmos de MCMC (Affine Invariant Ensemble Sampler) y Nested Sampling Dinámico.
*   **Interfaz (PyQt6):** Framework gráfico de alto rendimiento que permite visualización fluida y respuesta en tiempo real.
*   **Visualización (Matplotlib & GetDist):** Generación de gráficos de calidad de publicación.

## Créditos y Licencia
**Desarrollador Principal:** Salvador Renovell Jimenez
**Versión:** 1.0.0 (Release 2026)

Este software se distribuye bajo la **Licencia MIT**, lo que significa que es libre de usar, modificar y distribuir, siempre que se mantenga la atribución al autor original. Fomentamos su uso en aulas, laboratorios y proyectos de investigación.

---
© 2026 Axon Cosmocore - Salvador Renovell Jimenez.
"""

# --- ENGLISH TRANSLATIONS (FULL) ---

EN_MANUAL = """# AXON COSMOCORE USER MANUAL v1.0.0

## 1. Introduction and Overview
Welcome to **Axon Cosmocore v1.0.0**, the advanced cosmological analysis and parameter estimation platform designed to bridge the gap between high-level academic research and educational accessibility. This software is not a simple educational toy; it integrates the same physics engine (CAMB) and statistical algorithms (MCMC/Nested Sampling) used by international collaborations like Planck, DES, and SDSS.

Modern cosmology faces unprecedented challenges, such as the Hubble constant (H0) tension and the nature of Dark Energy. Axon Cosmocore allows users to confront theoretical models with real Supernova and BAO data to explore these fundamental questions.

This manual will guide you through installation, configuration, running analyses, and the scientific interpretation of your results.

## 2. Getting Started: The Launcher
Upon running the program, you will encounter the **Axon Launcher**, your initial control center. Here you can customize your experience before loading the scientific core.

### Interface Selection
Axon offers two distinct visual modes to suit your workflow:
*   **CERN Standard (Professional):** A clean, minimalist, high-contrast interface inspired by particle accelerator control software. Ideal for long work sessions, paper writing, and academic presentations.
*   **Pip-Boy Model (Legacy):** A retro-futuristic interface with green phosphor (CRT) aesthetics. Perfect for public demonstrations, teaching, and sci-fi enthusiasts.

### Language Selection
The software is fully localized. Select your preferred language (Spanish, English, French, Portuguese, Russian, Chinese, or Arabic) and the entire interface, including error messages and plots, will adapt automatically.

## 3. Detailed Scientific Workflow

### Step 1: Data Management (DATA Tab)
The foundation of any analysis is observational data. Axon allows you to select which datasets ("Likelihoods") will be used to constrain model parameters.

*   **Pantheon+ (SNIa):** The most modern Type Ia Supernovae dataset. It measures luminosity distance and is crucial for constraining late-universe expansion and Dark Energy.
*   **SDSS/DESI (BAO):** Baryon Acoustic Oscillation data. Provides a "standard ruler" calibrated in the early universe, breaking geometric degeneracies.
*   **Custom Data:** You can load your own `.csv` files with redshift (z) and measurement (distance/magnitude) columns to test new catalogs.

### Step 2: Model Definition (COSMOLOGY Tab)
Here you define the theoretical universe to be compared with the data.
*   **H0 (Hubble Constant):** Current expansion rate in km/s/Mpc.
*   **Omega_m:** Total matter density (dark + baryonic).
*   **w0 & wa:** Dark Energy equation of state (CPL parameterization). For Lambda-CDM, set w0=-1 and wa=0.
*   **Priors:** In advanced settings, you can define whether to use flat (uniform) or Gaussian (informative) priors for each parameter, which is fundamental in Bayesian inference.

### Step 3: Analysis Execution (ANALYSIS Tab)
Axon implements two advanced sampling methods:
*   **MCMC (emcee):** The "Markov Chain Monte Carlo" method is the standard for parameter estimation. It uses multiple "walkers" to explore parameter space. It is fast and robust for obtaining confidence contours.
*   **Nested Sampling (dynesty):** A more advanced method that calculates the **Bayesian Evidence (Z)**. This is crucial for Model Selection. Use it if you want to answer questions like "Do the data favor a model with dynamic Dark Energy over a Cosmological Constant?".

### Step 4: Results and Interpretation (RESULTS Tab)
Once sampling is complete, Axon processes the chains and generates scientific products:
*   **Constraints Table:** Shows the mean and standard deviation (1-sigma) for each free parameter.
*   **Triangle Plot:** The most important visual tool. Shows 1D and 2D posterior distributions, revealing correlations (degeneracies) between parameters.
*   **Export:** You can generate a full PDF report with all plots and tables, or export chains in CSV format for external analysis in Python/Matplotlib.

## 4. Common Troubleshooting
*   **"Singular Matrix" Error:** Occurs if data errors are too small or incorrectly correlated. Check your CSV file.
*   **Chains do not converge:** Increase the number of Steps or the "Burn-in" period in advanced settings.
*   **Empty plots:** Ensure you have selected at least one dataset before running.
"""

EN_INSTALL = """# AXON COSMOCORE INSTALLATION GUIDE

## 1. System Requirements
To ensure smooth operation of Axon Cosmocore, your system must meet the following minimum specifications:
*   **Operating System:** Windows 10/11 (x64), macOS 12+ (M1/M2/Intel), or modern Linux distribution (Ubuntu 20.04+, Fedora 36+).
*   **Processor:** 4-core CPU or higher (Intel Core i5, AMD Ryzen 5). Cosmological model calculation is CPU-intensive.
*   **RAM:** Minimum 8 GB recommended. 4 GB may suffice for short chains, but MCMC requires storing large arrays in memory.
*   **Disk Space:** 500 MB free for installation and dependencies.

## 2. Installation on Windows (Recommended Method)
We have simplified the installation process on Windows via an automated script that manages all dependencies.

1.  **Unzip:** Extract the `axon_cosmocore_v1.0.0.zip` folder to your Desktop or Documents. Avoid paths with special characters or very long spaces.
2.  **Run Installer:** Locate the `setup_windows.bat` file inside the folder and double-click it.
3.  **Automatic Process:** A terminal window will open. The script will perform the following:
    *   Check if Python 3.10+ is installed. If not, it will prompt you to install it from python.org or the Microsoft Store.
    *   Create a Virtual Environment (`.venv`) to isolate project libraries and not affect your system.
    *   Download and install scientific libraries: `numpy`, `scipy`, `pandas`, `matplotlib`, `camb`, `emcee`, `dynesty`, `PyQt6`.
4.  **Completion:** Once finished, you will see the message "Installation Completed". You can close the window.

## 3. Manual Installation (Linux / macOS)
For Unix-based system users, we recommend using the terminal.

1.  Open a terminal and navigate to the project directory:
    `cd ~/Downloads/axon_cosmocore_v1.0.0`
2.  Create a Python virtual environment:
    `python3 -m venv venv`
3.  Activate the environment:
    `source venv/bin/activate`
4.  Install dependencies from the requirements file:
    `pip install -r requirements.txt`

## 4. Running the Software
Once installed, you can launch Axon Cosmocore in two ways:

*   **Launcher (Windows):** Double-click the `start_axon.bat` file. This will activate the virtual environment and launch the GUI automatically.
*   **Command Line:** From the terminal (with the environment activated), run:
    `python run_gui.py`
"""

EN_ABOUT = """# ABOUT AXON COSMOCORE

## Mission and Vision
Axon Cosmocore was born from the need to democratize access to high-level cosmological research tools. Traditionally, codes like CAMB or CosmoMC require advanced programming knowledge in Fortran/C and command-line operation, creating an entry barrier for students and educators.

Axon eliminates that barrier by providing a modern graphical interface (GUI) without sacrificing scientific rigor. The "backend" uses exactly the same libraries as professional researchers, ensuring that results obtained in Axon are publishable and verifiable.

## Technical Architecture
Axon is built on a robust, open-source technology stack:

*   **Physics (CAMB):** "Code for Anisotropies in the Microwave Background". Solves Einstein-Boltzmann equations to calculate universe evolution and cosmological distances.
*   **Inference (Emcee & Dynesty):** Pure Python implementations of MCMC (Affine Invariant Ensemble Sampler) and Dynamic Nested Sampling algorithms.
*   **Interface (PyQt6):** High-performance graphical framework enabling fluid visualization and real-time response.
*   **Visualization (Matplotlib & GetDist):** Generation of publication-quality plots.

## Credits and License
**Lead Developer:** Salvador Renovell Jimenez
**Version:** 1.0.0 (Release 2026)

This software is distributed under the **MIT License**, meaning it is free to use, modify, and distribute, provided attribution to the original author is maintained. We encourage its use in classrooms, labs, and research projects.

---
© 2026 Axon Cosmocore - Salvador Renovell Jimenez.
"""

# --- FRENCH TRANSLATIONS (FULL) ---

FR_MANUAL = """# MANUEL D'UTILISATION AXON COSMOCORE v1.0.0

## 1. Introduction et Vue d'Ensemble
Bienvenue dans **Axon Cosmocore v1.0.0**, la plateforme avancée d'analyse cosmologique et d'estimation de paramètres conçue pour combler le fossé entre la recherche académique de haut niveau et l'accessibilité éducative. Ce logiciel n'est pas un simple jouet éducatif ; il intègre le même moteur physique (CAMB) et les mêmes algorithmes statistiques (MCMC/Nested Sampling) utilisés par des collaborations internationales comme Planck, DES et SDSS.

La cosmologie moderne fait face à des défis sans précédent, tels que la tension sur la constante de Hubble (H0) et la nature de l'Énergie Noire. Axon Cosmocore permet aux utilisateurs de confronter des modèles théoriques à des données réelles de Supernovae et de BAO pour explorer ces questions fondamentales.

Ce manuel vous guidera à travers l'installation, la configuration, l'exécution des analyses et l'interprétation scientifique de vos résultats.

## 2. Premiers Pas : Le Lanceur
Au lancement du programme, vous rencontrerez le **Axon Launcher**, votre centre de contrôle initial. Ici, vous pouvez personnaliser votre expérience avant de charger le noyau scientifique.

### Sélection de l'Interface
Axon propose deux modes visuels distincts pour s'adapter à votre flux de travail :
*   **Standard CERN (Professionnel) :** Une interface propre, minimaliste et à fort contraste, inspirée des logiciels de contrôle des accélérateurs de particules. Idéal pour les longues sessions de travail, la rédaction d'articles et les présentations académiques.
*   **Modèle Pip-Boy (Héritage) :** Une interface rétro-futuriste avec une esthétique de terminal à phosphore vert (CRT). Parfait pour les démonstrations publiques, l'enseignement et les passionnés de science-fiction.

### Sélection de la Langue
Le logiciel est entièrement localisé. Sélectionnez votre langue préférée (Espagnol, Anglais, Français, Portugais, Russe, Chinois ou Arabe) et toute l'interface, y compris les messages d'erreur et les graphiques, s'adaptera automatiquement.

## 3. Flux de Travail Scientifique Détaillé

### Étape 1 : Gestion des Données (Onglet DONNÉES)
La base de toute analyse sont les données d'observation. Axon permet de sélectionner quels jeux de données ("Vraisemblances") seront utilisés pour contraindre les paramètres du modèle.

*   **Pantheon+ (SNIa) :** Le jeu de données de Supernovae de Type Ia le plus moderne. Il mesure la distance de luminosité et est crucial pour contraindre l'expansion tardive de l'univers et l'Énergie Noire.
*   **SDSS/DESI (BAO) :** Données d'Oscillations Acoustiques Baryoniques. Fournissent une "règle standard" calibrée dans l'univers primordial, brisant les dégénérescences géométriques.
*   **Données Personnalisées :** Vous pouvez charger vos propres fichiers `.csv` avec des colonnes de redshift (z) et de mesure (distance/magnitude) pour tester de nouveaux catalogues.

### Étape 2 : Définition du Modèle (Onglet COSMOLOGIE)
Ici, vous définissez l'univers théorique qui sera comparé aux données.
*   **H0 (Constante de Hubble) :** Taux d'expansion actuel en km/s/Mpc.
*   **Omega_m :** Densité de matière totale (noire + baryonique).
*   **w0 & wa :** Équation d'état de l'Énergie Noire (paramétrisation CPL). Pour Lambda-CDM, fixez w0=-1 et wa=0.
*   **Priors (A priori) :** Dans les paramètres avancés, vous pouvez définir si vous utilisez des priors plats (uniformes) ou gaussiens (informatifs) pour chaque paramètre, ce qui est fondamental dans l'inférence bayésienne.

### Étape 3 : Exécution de l'Analyse (Onglet ANALYSE)
Axon implémente deux méthodes d'échantillonnage avancées :
*   **MCMC (emcee) :** La méthode "Markov Chain Monte Carlo" est le standard pour l'estimation de paramètres. Elle utilise plusieurs "marcheurs" pour explorer l'espace des paramètres. Elle est rapide et robuste pour obtenir des contours de confiance.
*   **Nested Sampling (dynesty) :** Une méthode plus avancée qui calcule l'**Évidence Bayésienne (Z)**. C'est crucial pour la Comparaison de Modèles. Utilisez-la si vous voulez répondre à des questions comme "Les données favorisent-elles un modèle avec Énergie Noire dynamique par rapport à une Constante Cosmologique ?".

### Étape 4 : Résultats et Interprétation (Onglet RÉSULTATS)
Une fois l'échantillonnage terminé, Axon traite les chaînes et génère des produits scientifiques :
*   **Tableau des Contraintes :** Affiche la moyenne et l'écart type (1-sigma) pour chaque paramètre libre.
*   **Triangle Plot :** L'outil visuel le plus important. Affiche les distributions postérieures 1D et 2D, révélant les corrélations (dégénérescences) entre paramètres.
*   **Exportation :** Vous pouvez générer un rapport PDF complet avec tous les graphiques et tableaux, ou exporter les chaînes au format CSV pour une analyse externe en Python/Matplotlib.

## 4. Dépannage Courant
*   **Erreur "Singular Matrix" :** Se produit si les erreurs de données sont trop petites ou incorrectement corrélées. Vérifiez votre fichier CSV.
*   **Les chaînes ne convergent pas :** Augmentez le nombre de Pas (Steps) ou la période de "Burn-in" dans les paramètres avancés.
*   **Graphiques vides :** Assurez-vous d'avoir sélectionné au moins un jeu de données avant d'exécuter.
"""

FR_INSTALL = """# GUIDE D'INSTALLATION AXON COSMOCORE

## 1. Configuration Requise
Pour assurer un fonctionnement fluide d'Axon Cosmocore, votre système doit répondre aux spécifications minimales suivantes :
*   **Système d'Exploitation :** Windows 10/11 (x64), macOS 12+ (M1/M2/Intel), ou distribution Linux moderne (Ubuntu 20.04+, Fedora 36+).
*   **Processeur :** CPU 4 cœurs ou supérieur (Intel Core i5, AMD Ryzen 5). Le calcul des modèles cosmologiques est intensif en CPU.
*   **Mémoire RAM :** Minimum 8 Go recommandés. 4 Go peuvent suffire pour des chaînes courtes, mais MCMC nécessite de stocker de grands tableaux en mémoire.
*   **Espace Disque :** 500 Mo libres pour l'installation et les dépendances.

## 2. Installation sous Windows (Méthode Recommandée)
Nous avons simplifié le processus d'installation sous Windows via un script automatisé qui gère toutes les dépendances.

1.  **Décompresser :** Extrayez le dossier `axon_cosmocore_v1.0.0.zip` sur votre Bureau ou dans Documents. Évitez les chemins avec des caractères spéciaux ou des espaces très longs.
2.  **Exécuter l'Installateur :** Localisez le fichier `setup_windows.bat` dans le dossier et double-cliquez dessus.
3.  **Processus Automatique :** Une fenêtre de terminal s'ouvrira. Le script effectuera les opérations suivantes :
    *   Vérifiera si Python 3.10+ est installé. Sinon, il vous demandera de l'installer depuis python.org ou le Microsoft Store.
    *   Créera un Environnement Virtuel (`.venv`) pour isoler les bibliothèques du projet et ne pas affecter votre système.
    *   Téléchargera et installera les bibliothèques scientifiques : `numpy`, `scipy`, `pandas`, `matplotlib`, `camb`, `emcee`, `dynesty`, `PyQt6`.
4.  **Finalisation :** Une fois terminé, vous verrez le message "Installation Complétée". Vous pouvez fermer la fenêtre.

## 3. Installation Manuelle (Linux / macOS)
Pour les utilisateurs de systèmes basés sur Unix, nous recommandons l'utilisation du terminal.

1.  Ouvrez un terminal et naviguez vers le répertoire du projet :
    `cd ~/Downloads/axon_cosmocore_v1.0.0`
2.  Créez un environnement virtuel Python :
    `python3 -m venv venv`
3.  Activez l'environnement :
    `source venv/bin/activate`
4.  Installez les dépendances depuis le fichier requirements :
    `pip install -r requirements.txt`

## 4. Exécution du Logiciel
Une fois installé, vous pouvez lancer Axon Cosmocore de deux manières :

*   **Launcher (Windows) :** Double-cliquez sur le fichier `start_axon.bat`. Cela activera l'environnement virtuel et lancera l'interface graphique automatiquement.
*   **Ligne de Commande :** Depuis le terminal (avec l'environnement activé), exécutez :
    `python run_gui.py`
"""

FR_ABOUT = """# À PROPOS D'AXON COSMOCORE

## Mission et Vision
Axon Cosmocore est né de la nécessité de démocratiser l'accès aux outils de recherche cosmologique de haut niveau. Traditionnellement, des codes comme CAMB ou CosmoMC nécessitent des connaissances avancées en programmation Fortran/C et une utilisation en ligne de commande, créant une barrière à l'entrée pour les étudiants et les éducateurs.

Axon élimine cette barrière en fournissant une interface graphique moderne (GUI) sans sacrifier la rigueur scientifique. Le "backend" utilise exactement les mêmes bibliothèques que les chercheurs professionnels, garantissant que les résultats obtenus dans Axon sont publiables et vérifiables.

## Architecture Technique
Axon est construit sur une pile technologique robuste et open-source :

*   **Physique (CAMB) :** "Code for Anisotropies in the Microwave Background". Résout les équations d'Einstein-Boltzmann pour calculer l'évolution de l'univers et les distances cosmologiques.
*   **Inférence (Emcee & Dynesty) :** Implémentations en pur Python des algorithmes MCMC (Affine Invariant Ensemble Sampler) et Nested Sampling Dynamique.
*   **Interface (PyQt6) :** Framework graphique haute performance permettant une visualisation fluide et une réponse en temps réel.
*   **Visualisation (Matplotlib & GetDist) :** Génération de graphiques de qualité publication.

## Crédits et Licence
**Développeur Principal :** Salvador Renovell Jimenez
**Version :** 1.0.0 (Release 2026)

Ce logiciel est distribué sous la **Licence MIT**, ce qui signifie qu'il est libre d'utilisation, de modification et de distribution, à condition de maintenir l'attribution à l'auteur original. Nous encourageons son utilisation dans les salles de classe, les laboratoires et les projets de recherche.

---
© 2026 Axon Cosmocore - Salvador Renovell Jimenez.
"""

# --- PORTUGUESE TRANSLATIONS (FULL) ---

PT_MANUAL = """# MANUAL DO USUÁRIO AXON COSMOCORE v1.0.0

## 1. Introdução e Visão Geral
Bem-vindo ao **Axon Cosmocore v1.0.0**, a plataforma avançada de análise cosmológica e estimativa de parâmetros projetada para fechar a lacuna entre a pesquisa acadêmica de alto nível e a acessibilidade educacional. Este software não é um simples brinquedo educativo; ele integra o mesmo motor físico (CAMB) e algoritmos estatísticos (MCMC/Nested Sampling) usados por colaborações internacionais como Planck, DES e SDSS.

A cosmologia moderna enfrenta desafios sem precedentes, como a tensão na constante de Hubble (H0) e a natureza da Energia Escura. Axon Cosmocore permite aos usuários confrontar modelos teóricos com dados reais de Supernovas e BAO para explorar essas questões fundamentais.

Este manual irá guiá-lo através da instalação, configuração, execução de análises e interpretação científica de seus resultados.

## 2. Primeiros Passos: O Iniciador
Ao executar o programa, você encontrará o **Axon Launcher**, seu centro de controle inicial. Aqui você pode personalizar sua experiência antes de carregar o núcleo científico.

### Seleção de Interface
Axon oferece dois modos visuais distintos para se adaptar ao seu fluxo de trabalho:
*   **Padrão CERN (Profissional):** Uma interface limpa, minimalista e de alto contraste, inspirada no software de controle de aceleradores de partículas. Ideal para longas sessões de trabalho, redação de artigos e apresentações acadêmicas.
*   **Modelo Pip-Boy (Legado):** Uma interface retro-futurista com estética de terminal de fósforo verde (CRT). Perfeita para demonstrações públicas, ensino e entusiastas de ficção científica.

### Seleção de Idioma
O software está totalmente localizado. Selecione seu idioma preferido (Espanhol, Inglês, Francês, Português, Russo, Chinês ou Árabe) e toda a interface, incluindo mensagens de erro e gráficos, se adaptará automaticamente.

## 3. Fluxo de Trabalho Científico Detalhado

### Passo 1: Gestão de Dados (Aba DADOS)
A base de qualquer análise são os dados observacionais. Axon permite selecionar quais conjuntos de dados ("Likelihoods") serão usados para restringir os parâmetros do modelo.

*   **Pantheon+ (SNIa):** O conjunto de dados de Supernovas Tipo Ia mais moderno. Mede a distância de luminosidade e é crucial para restringir a expansão tardia do universo e a Energia Escura.
*   **SDSS/DESI (BAO):** Dados de Oscilações Acústicas de Bárions. Fornecem uma "régua padrão" calibrada no universo primordial, quebrando degenerescências geométricas.
*   **Dados Personalizados:** Você pode carregar seus próprios arquivos `.csv` com colunas de redshift (z) e medição (distância/magnitude) para testar novos catálogos.

### Passo 2: Definição do Modelo (Aba COSMOLOGIA)
Aqui você define o universo teórico que será comparado com os dados.
*   **H0 (Constante de Hubble):** Taxa de expansão atual em km/s/Mpc.
*   **Omega_m:** Densidade de matéria total (escura + bariônica).
*   **w0 & wa:** Equação de estado da Energia Escura (parametrização CPL). Para Lambda-CDM, defina w0=-1 e wa=0.
*   **Priors (A priori):** Nas configurações avançadas, você pode definir se usa priors planos (uniformes) ou gaussianos (informativos) para cada parâmetro, o que é fundamental na inferência bayesiana.

### Passo 3: Execução da Análise (Aba ANÁLISE)
Axon implementa dois métodos de amostragem avançados:
*   **MCMC (emcee):** O método "Markov Chain Monte Carlo" é o padrão para estimativa de parâmetros. Usa múltiplos "walkers" (caminhantes) para explorar o espaço de parâmetros. É rápido e robusto para obter contornos de confiança.
*   **Nested Sampling (dynesty):** Um método mais avançado que calcula a **Evidência Bayesiana (Z)**. Isso é crucial para a Comparação de Modelos. Use-o se quiser responder a perguntas como "Os dados favorecem um modelo com Energia Escura dinâmica em vez de uma Constante Cosmológica?".

### Passo 4: Resultados e Interpretação (Aba RESULTADOS)
Uma vez finalizada a amostragem, Axon processa as cadeias e gera produtos científicos:
*   **Tabela de Restrições:** Mostra a média e o desvio padrão (1-sigma) para cada parâmetro livre.
*   **Triangle Plot:** A ferramenta visual mais importante. Mostra as distribuições posteriores 1D e 2D, revelando as correlações (degenerescências) entre parâmetros.
*   **Exportação:** Você pode gerar um relatório PDF completo com todos os gráficos e tabelas, ou exportar as cadeias em formato CSV para análise externa em Python/Matplotlib.

## 4. Solução de Problemas Comuns
*   **Erro "Singular Matrix":** Ocorre se os erros de dados forem muito pequenos ou incorretamente correlacionados. Verifique seu arquivo CSV.
*   **Cadeias não convergem:** Aumente o número de Passos (Steps) ou o período de "Burn-in" nas configurações avançadas.
*   **Gráficos vazios:** Certifique-se de ter selecionado pelo menos um conjunto de dados antes de executar.
"""

PT_INSTALL = """# GUIA DE INSTALAÇÃO AXON COSMOCORE

## 1. Requisitos do Sistema
Para garantir um funcionamento fluido do Axon Cosmocore, seu computador deve atender às seguintes especificações mínimas:
*   **Sistema Operacional:** Windows 10/11 (x64), macOS 12+ (M1/M2/Intel), ou distribuição Linux moderna (Ubuntu 20.04+, Fedora 36+).
*   **Processador:** CPU de 4 núcleos ou superior (Intel Core i5, AMD Ryzen 5). O cálculo de modelos cosmológicos é intensivo em CPU.
*   **Memória RAM:** Mínimo 8 GB recomendados. 4 GB podem ser suficientes para cadeias curtas, mas MCMC requer armazenar grandes arrays na memória.
*   **Espaço em Disco:** 500 MB livres para instalação e dependências.

## 2. Instalação no Windows (Método Recomendado)
Simplificamos o processo de instalação no Windows através de um script automatizado que gerencia todas as dependências.

1.  **Descompactar:** Extraia a pasta `axon_cosmocore_v1.0.0.zip` em sua Área de Trabalho ou Documentos. Evite caminhos com caracteres especiais ou espaços muito longos.
2.  **Executar Instalador:** Localize o arquivo `setup_windows.bat` dentro da pasta e clique duas vezes.
3.  **Processo Automático:** Uma janela de terminal será aberta. O script realizará o seguinte:
    *   Verificará se o Python 3.10+ está instalado. Se não, solicitará que você o instale do python.org ou da Microsoft Store.
    *   Criará um Ambiente Virtual (`.venv`) para isolar as bibliotecas do projeto e não afetar seu sistema.
    *   Baixará e instalará as bibliotecas científicas: `numpy`, `scipy`, `pandas`, `matplotlib`, `camb`, `emcee`, `dynesty`, `PyQt6`.
4.  **Finalização:** Uma vez terminado, você verá a mensagem "Instalação Concluída". Você pode fechar a janela.

## 3. Instalação Manual (Linux / macOS)
Para usuários de sistemas baseados em Unix, recomendamos o uso do terminal.

1.  Abra um terminal e navegue até o diretório do projeto:
    `cd ~/Downloads/axon_cosmocore_v1.0.0`
2.  Crie um ambiente virtual Python:
    `python3 -m venv venv`
3.  Ative o ambiente:
    `source venv/bin/activate`
4.  Instale as dependências do arquivo requirements:
    `pip install -r requirements.txt`

## 4. Execução do Software
Uma vez instalado, você pode iniciar o Axon Cosmocore de duas maneiras:

*   **Launcher (Windows):** Clique duas vezes no arquivo `start_axon.bat`. Isso ativará o ambiente virtual e iniciará a interface gráfica automaticamente.
*   **Linha de Comando:** Do terminal (com o ambiente ativado), execute:
    `python run_gui.py`
"""

PT_ABOUT = """# SOBRE AXON COSMOCORE

## Missão e Visão
Axon Cosmocore nasceu da necessidade de democratizar o acesso a ferramentas de pesquisa cosmológica de alto nível. Tradicionalmente, códigos como CAMB ou CosmoMC requerem conhecimentos avançados de programação em Fortran/C e operação por linha de comando, criando uma barreira de entrada para estudantes e educadores.

Axon elimina essa barreira fornecendo uma interface gráfica moderna (GUI) sem sacrificar o rigor científico. O "backend" usa exatamente as mesmas bibliotecas que os pesquisadores profissionais, garantindo que os resultados obtidos no Axon sejam publicáveis e verificáveis.

## Arquitetura Técnica
Axon é construído sobre uma pilha tecnológica robusta e de código aberto:

*   **Física (CAMB):** "Code for Anisotropies in the Microwave Background". Resolve as equações de Einstein-Boltzmann para calcular a evolução do universo e as distâncias cosmológicas.
*   **Inferência (Emcee & Dynesty):** Implementações em Python puro de algoritmos de MCMC (Affine Invariant Ensemble Sampler) e Nested Sampling Dinâmico.
*   **Interface (PyQt6):** Framework gráfico de alto desempenho que permite visualização fluida e resposta em tempo real.
*   **Visualização (Matplotlib & GetDist):** Geração de gráficos de qualidade de publicação.

## Créditos e Licença
**Desenvolvedor Principal:** Salvador Renovell Jimenez
**Versão:** 1.0.0 (Release 2026)

Este software é distribuído sob a **Licença MIT**, o que significa que é livre para usar, modificar e distribuir, desde que mantida a atribuição ao autor original. Encorajamos seu uso em salas de aula, laboratórios e projetos de pesquisa.

---
© 2026 Axon Cosmocore - Salvador Renovell Jimenez.
"""

# --- RUSSIAN TRANSLATIONS (FULL) ---
RU_MANUAL = """# РУКОВОДСТВО ПОЛЬЗОВАТЕЛЯ AXON COSMOCORE v1.0.0

## 1. Введение и Обзор
Добро пожаловать в **Axon Cosmocore v1.0.0**, передовую платформу для космологического анализа и оценки параметров, разработанную для преодоления разрыва между научными исследованиями высокого уровня и образовательной доступностью. Это программное обеспечение — не просто обучающая игрушка; оно интегрирует тот же физический движок (CAMB) и статистические алгоритмы (MCMC/Nested Sampling), которые используются международными коллаборациями, такими как Planck, DES и SDSS.

Современная космология сталкивается с беспрецедентными вызовами, такими как напряженность постоянной Хаббла (H0) и природа Темной Энергии. Axon Cosmocore позволяет пользователям сопоставлять теоретические модели с реальными данными Сверхновых и BAO для исследования этих фундаментальных вопросов.

Это руководство проведет вас через установку, настройку, выполнение анализа и научную интерпретацию ваших результатов.

## 2. Начало работы: Лаунчер
При запуске программы вы встретите **Axon Launcher**, ваш начальный центр управления. Здесь вы можете настроить свой опыт перед загрузкой научного ядра.

### Выбор Интерфейса
Axon предлагает два различных визуальных режима:
*   **Стандарт CERN (Профессиональный):** Чистый, минималистичный и высококонтрастный интерфейс, вдохновленный ПО для управления ускорителями частиц. Идеален для длительной работы, написания статей и академических презентаций.
*   **Модель Pip-Boy (Наследие):** Ретро-футуристический интерфейс с эстетикой терминала с зеленым люминофором (CRT). Идеален для публичных демонстраций, обучения и любителей научной фантастики.

### Выбор Языка
Программное обеспечение полностью локализовано. Выберите предпочитаемый язык (Испанский, Английский, Французский, Португальский, Русский, Китайский или Арабский), и весь интерфейс, включая сообщения об ошибках и графики, адаптируется автоматически.

## 3. Подробный Научный Рабочий Процесс

### Шаг 1: Управление Данными (Вкладка ДАННЫЕ)
Основа любого анализа — наблюдательные данные. Axon позволяет выбрать, какие наборы данных ("Likelihoods") будут использоваться для ограничения параметров модели.

*   **Pantheon+ (SNIa):** Самый современный набор данных Сверхновых Типа Ia. Измеряет расстояние светимости и критически важен для ограничения позднего расширения Вселенной и Темной Энергии.
*   **SDSS/DESI (BAO):** Данные Барионных Акустических Осцилляций. Предоставляют "стандартную линейку", откалиброванную в ранней Вселенной, снимая геометрические вырождения.
*   **Пользовательские Данные:** Вы можете загружать собственные файлы `.csv` с колонками красного смещения (z) и измерения (расстояние/величина) для тестирования новых каталогов.

### Шаг 2: Определение Модели (Вкладка КОСМОЛОГИЯ)
Здесь определяется теоретическая вселенная, которая будет сравниваться с данными.
*   **H0 (Постоянная Хаббла):** Текущая скорость расширения в км/с/Мпк.
*   **Omega_m:** Общая плотность материи (темная + барионная).
*   **w0 & wa:** Уравнение состояния Темной Энергии (параметризация CPL). Для Lambda-CDM установите w0=-1 и wa=0.
*   **Priors (Априорные данные):** В расширенных настройках вы можете определить, использовать ли плоские (равномерные) или гауссовские (информативные) априорные данные для каждого параметра, что фундаментально в байесовском выводе.

### Шаг 3: Выполнение Анализа (Вкладка АНАЛИЗ)
Axon реализует два продвинутых метода сэмплирования:
*   **MCMC (emcee):** Метод "Монте-Карло Марковских Цепей" — стандарт для оценки параметров. Использует множество "ходоков" (walkers) для исследования пространства параметров. Быстр и надежен для получения доверительных контуров.
*   **Nested Sampling (dynesty):** Более продвинутый метод, вычисляющий **Байесовскую Доказательность (Z)**. Это критически важно для Сравнения Моделей. Используйте его, если хотите ответить на вопросы типа "Поддерживают ли данные модель с динамической Темной Энергией по сравнению с Космологической Постоянной?".

### Шаг 4: Результаты и Интерпретация (Вкладка РЕЗУЛЬТАТЫ)
После завершения сэмплирования Axon обрабатывает цепи и генерирует научные продукты:
*   **Таблица Ограничений:** Показывает среднее значение и стандартное отклонение (1-сигма) для каждого свободного параметра.
*   **Triangle Plot:** Самый важный визуальный инструмент. Показывает 1D и 2D апостериорные распределения, выявляя корреляции (вырождения) между параметрами.
*   **Экспорт:** Вы можете сгенерировать полный отчет PDF со всеми графиками и таблицами или экспортировать цепи в формате CSV для внешнего анализа в Python/Matplotlib.

## 4. Устранение Частых Неполадок
*   **Ошибка "Singular Matrix":** Возникает, если ошибки данных слишком малы или некорректно скоррелированы. Проверьте ваш CSV файл.
*   **Цепи не сходятся:** Увеличьте количество Шагов (Steps) или период "Burn-in" в расширенных настройках.
*   **Пустые графики:** Убедитесь, что вы выбрали хотя бы один набор данных перед запуском.
"""

RU_INSTALL = """# РУКОВОДСТВО ПО УСТАНОВКЕ AXON COSMOCORE

## 1. Системные Требования
Для обеспечения плавной работы Axon Cosmocore ваша система должна соответствовать следующим минимальным спецификациям:
*   **ОС:** Windows 10/11 (x64), macOS 12+ (M1/M2/Intel) или современный Linux (Ubuntu 20.04+, Fedora 36+).
*   **Процессор:** 4-ядерный CPU или выше (Intel Core i5, AMD Ryzen 5). Расчет космологических моделей интенсивно использует CPU.
*   **ОЗУ:** Рекомендуется минимум 8 ГБ. 4 ГБ может хватить для коротких цепей, но MCMC требует хранения больших массивов в памяти.
*   **Диск:** 500 МБ свободного места для установки и зависимостей.

## 2. Установка на Windows (Рекомендуемый Метод)
Мы упростили процесс установки на Windows с помощью автоматизированного скрипта, который управляет всеми зависимостями.

1.  **Распаковка:** Извлеките папку `axon_cosmocore_v1.0.0.zip` на Рабочий стол или в Документы. Избегайте путей со спецсимволами.
2.  **Запуск Установщика:** Найдите файл `setup_windows.bat` внутри папки и дважды кликните по нему.
3.  **Автоматический Процесс:** Откроется окно терминала. Скрипт выполнит следующее:
    *   Проверит наличие Python 3.10+. Если нет, предложит установить его.
    *   Создаст Виртуальное Окружение (`.venv`) для изоляции библиотек проекта.
    *   Скачает и установит научные библиотеки: `numpy`, `scipy`, `pandas`, `matplotlib`, `camb`, `emcee`, `dynesty`, `PyQt6`.
4.  **Завершение:** После завершения вы увидите сообщение "Установка Завершена". Можете закрыть окно.

## 3. Ручная Установка (Linux / macOS)
Для пользователей Unix-подобных систем мы рекомендуем использовать терминал.

1.  Откройте терминал и перейдите в директорию проекта:
    `cd ~/Downloads/axon_cosmocore_v1.0.0`
2.  Создайте виртуальное окружение Python:
    `python3 -m venv venv`
3.  Активируйте окружение:
    `source venv/bin/activate`
4.  Установите зависимости из файла requirements:
    `pip install -r requirements.txt`

## 4. Запуск ПО
После установки вы можете запустить Axon Cosmocore двумя способами:

*   **Лаунчер (Windows):** Дважды кликните файл `start_axon.bat`. Это активирует виртуальное окружение и запустит GUI автоматически.
*   **Командная Строка:** Из терминала (с активированным окружением) выполните:
    `python run_gui.py`
"""

RU_ABOUT = """# ОБ AXON COSMOCORE

## Миссия и Видение
Axon Cosmocore родился из необходимости демократизировать доступ к инструментам космологических исследований высокого уровня. Традиционно коды, такие как CAMB или CosmoMC, требуют продвинутых знаний программирования на Fortran/C и работы в командной строке, создавая барьер входа для студентов и преподавателей.

Axon устраняет этот барьер, предоставляя современный графический интерфейс (GUI) без ущерба для научной строгости. "Бэкенд" использует ровно те же библиотеки, что и профессиональные исследователи, гарантируя, что результаты, полученные в Axon, могут быть опубликованы и верифицированы.

## Техническая Архитектура
Axon построен на надежном стеке технологий с открытым исходным кодом:

*   **Физика (CAMB):** Решает уравнения Эйнштейна-Больцмана для расчета эволюции Вселенной и космологических расстояний.
*   **Вывод (Emcee & Dynesty):** Реализации на чистом Python алгоритмов MCMC и Динамического Вложенного Сэмплирования.
*   **Интерфейс (PyQt6):** Высокопроизводительный графический фреймворк.
*   **Визуализация (Matplotlib & GetDist):** Генерация графиков публикационного качества.

## Кредиты и Лицензия
**Главный Разработчик:** Salvador Renovell Jimenez
**Версия:** 1.0.0 (Release 2026)

Это ПО распространяется под **Лицензией MIT**, что означает свободу использования, модификации и распространения при условии сохранения авторства.

---
© 2026 Axon Cosmocore - Salvador Renovell Jimenez.
"""

# --- CHINESE TRANSLATIONS (FULL) ---
ZH_MANUAL = """# AXON COSMOCORE 用户手册 v1.0.0

## 1. 简介与概述
欢迎使用 **Axon Cosmocore v1.0.0**，这是一个先进的宇宙学分析和参数估计平台，旨在弥合高水平学术研究与教育普及之间的鸿沟。这款软件不仅仅是一个简单的教育玩具；它集成了普朗克 (Planck)、DES 和 SDSS 等国际合作组织所使用的相同物理引擎 (CAMB) 和统计算法 (MCMC/嵌套采样)。

现代宇宙学面临着前所未有的挑战，例如哈勃常数 (H0) 紧张度以及暗能量的本质。Axon Cosmocore 允许用户将理论模型与真实的超新星 (SNIa) 和重子声学振荡 (BAO) 数据进行对比，从而探索这些基本问题。

本手册将指导您完成安装、配置、运行分析以及科学地解释您的结果。

## 2. 入门指南：启动器
运行程序后，您将看到 **Axon Launcher**，这是您的初始控制中心。在这里，您可以在加载科学核心之前自定义您的体验。

### 界面选择
Axon 提供两种独特的视觉模式以适应您的工作流程：
*   **CERN 标准 (专业版)：** 受粒子加速器控制软件启发的简洁、极简、高对比度界面。非常适合长时间工作、撰写论文和学术演示。
*   **哔哔小子型号 (经典版)：** 具有绿色磷光 (CRT) 美学的复古未来主义界面。非常适合公开演示、教学和科幻爱好者。

### 语言选择
该软件已完全本地化。选择您的首选语言（西班牙语、英语、法语、葡萄牙语、俄语、中文或阿拉伯语），整个界面（包括错误消息和图表）将自动调整。

## 3. 详细科学工作流程

### 步骤 1：数据管理 (数据选项卡)
任何分析的基础都是观测数据。Axon 允许您选择将使用哪些数据集 ("Likelihoods") 来约束模型参数。

*   **Pantheon+ (SNIa)：** 最现代的 Ia 型超新星数据集。它测量光度距离，对于约束晚期宇宙膨胀和暗能量至关重要。
*   **SDSS/DESI (BAO)：** 重子声学振荡数据。提供在早期宇宙中校准的“标准尺”，打破几何简并性。
*   **自定义数据：** 您可以加载包含红移 (z) 和测量值（距离/星等）列的自定义 `.csv` 文件，以测试新的目录。

### 步骤 2：模型定义 (宇宙学选项卡)
在这里，您定义将与数据进行比较的理论宇宙。
*   **H0 (哈勃常数)：** 当前膨胀率，单位 km/s/Mpc。
*   **Omega_m：** 总物质密度（暗物质 + 重子物质）。
*   **w0 & wa：** 暗能量状态方程 (CPL 参数化)。对于 Lambda-CDM 模型，设置 w0=-1 和 wa=0。
*   **先验 (Priors)：** 在高级设置中，您可以定义对每个参数使用平坦 (均匀) 还是高斯 (信息) 先验，这在贝叶斯推断中至关重要。

### 步骤 3：执行分析 (分析选项卡)
Axon 实现了两种先进的采样方法：
*   **MCMC (emcee)：** "马尔可夫链蒙特卡洛" 方法是参数估计的标准。它使用多个 "Walkers" (行走者) 来探索参数空间。它快速且稳健，适合获取置信区间。
*   **嵌套采样 (dynesty)：** 一种更先进的方法，可计算 **贝叶斯证据 (Z)**。这对于模型比较至关重要。如果您想回答诸如“数据是否更支持动态暗能量模型而不是宇宙学常数？”之类的问题，请使用此方法。

### 步骤 4：结果与解释 (结果选项卡)
采样完成后，Axon 会处理链并生成科学产品：
*   **约束表：** 显示每个自由参数的均值和标准差 (1-sigma)。
*   **三角图 (Triangle Plot)：** 最重要的可视化工具。显示 1D 和 2D 后验分布，揭示参数之间的相关性（简并性）。
*   **导出：** 您可以生成包含所有图表和表格的完整 PDF 报告，或以 CSV 格式导出链以便在 Python/Matplotlib 中进行外部分析。

## 4. 常见故障排除
*   **"Singular Matrix" (奇异矩阵) 错误：** 如果数据误差太小或相关性不正确，则会发生此错误。检查您的 CSV 文件。
*   **链不收敛：** 在高级设置中增加步数 (Steps) 或 "Burn-in" (老化) 周期。
*   **图表为空：** 确保在运行之前至少选择了一个数据集。
"""

ZH_INSTALL = """# AXON COSMOCORE 安装指南

## 1. 系统要求
为了确保 Axon Cosmocore 流畅运行，您的计算机必须满足以下最低规格：
*   **操作系统：** Windows 10/11 (x64), macOS 12+ (M1/M2/Intel), 或现代 Linux 发行版 (Ubuntu 20.04+, Fedora 36+)。
*   **处理器：** 4 核 CPU 或更高 (Intel Core i5, AMD Ryzen 5)。宇宙学模型计算是 CPU 密集型的。
*   **内存 (RAM)：** 建议至少 8 GB。4 GB 可能足以用于短链，但 MCMC 需要在内存中存储大型数组。
*   **磁盘空间：** 500 MB 可用空间用于安装和依赖项。

## 2. Windows 安装 (推荐方法)
我们通过一个管理所有依赖项的自动化脚本简化了 Windows 上的安装过程。

1.  **解压：** 将 `axon_cosmocore_v1.0.0.zip` 文件夹解压到您的桌面或文档。避免使用包含特殊字符或过长空格的路径。
2.  **运行安装程序：** 在文件夹中找到 `setup_windows.bat` 文件并双击它。
3.  **自动过程：** 将打开一个终端窗口。脚本将执行以下操作：
    *   检查是否安装了 Python 3.10+。如果没有，它将提示您从 python.org 或 Microsoft Store 安装。
    *   创建一个虚拟环境 (`.venv`) 以隔离项目库且不影响您的系统。
    *   下载并安装科学库：`numpy`, `scipy`, `pandas`, `matplotlib`, `camb`, `emcee`, `dynesty`, `PyQt6`。
4.  **完成：** 完成后，您将看到消息 "Installation Completed" (安装完成)。您可以关闭窗口。

## 3. 手动安装 (Linux / macOS)
对于基于 Unix 系统的用户，我们建议使用终端。

1.  打开终端并导航到项目目录：
    `cd ~/Downloads/axon_cosmocore_v1.0.0`
2.  创建 Python 虚拟环境：
    `python3 -m venv venv`
3.  激活环境：
    `source venv/bin/activate`
4.  从 requirements 文件安装依赖项：
    `pip install -r requirements.txt`

## 4. 运行软件
安装后，您可以通过两种方式启动 Axon Cosmocore：

*   **启动器 (Windows)：** 双击 `start_axon.bat` 文件。这将激活虚拟环境并自动启动图形界面。
*   **命令行：** 从终端（在已激活环境的情况下），运行：
    `python run_gui.py`
"""

ZH_ABOUT = """# 关于 AXON COSMOCORE

## 使命与愿景
Axon Cosmocore 诞生于使高水平宇宙学研究工具民主化的需求。传统上，像 CAMB 或 CosmoMC 这样的代码需要 Fortran/C 的高级编程知识和命令行操作，这为学生和教育工作者创造了进入壁垒。

Axon 通过提供现代图形界面 (GUI) 消除了这一障碍，同时不牺牲科学严谨性。“后端”使用与专业研究人员完全相同的库，确保在 Axon 中获得的结果是可发表和可验证的。

## 技术架构
Axon 建立在强大且开源的技术栈之上：

*   **物理 (CAMB)：** "Code for Anisotropies in the Microwave Background" (微波背景各向异性代码)。求解爱因斯坦-玻尔兹曼方程以计算宇宙演化和宇宙学距离。
*   **推断 (Emcee & Dynesty)：** MCMC (仿射不变系综采样器) 和动态嵌套采样算法的纯 Python 实现。
*   **界面 (PyQt6)：** 高性能图形框架，实现流畅的可视化和实时响应。
*   **可视化 (Matplotlib & GetDist)：** 生成出版级质量的图表。

## 信用与许可
**首席开发人员：** Salvador Renovell Jimenez
**版本：** 1.0.0 (Release 2026)

本软件根据 **MIT 许可证** 分发，这意味着只要保留对原始作者的署名，就可以自由使用、修改和分发。我们鼓励在课堂、实验室和研究项目中使用它。

---
© 2026 Axon Cosmocore - Salvador Renovell Jimenez.
"""

# --- ARABIC TRANSLATIONS (English Fallback with Arabic Title) ---
AR_MANUAL = """# AXON COSMOCORE USER MANUAL v1.0.0 (Arabic Version)
(Note: This PDF is in English due to technical limitations with RTL text rendering in PDF format. The software interface supports Arabic fully.)

## 1. Introduction and Overview
Welcome to **Axon Cosmocore v1.0.0**, the advanced cosmological analysis and parameter estimation platform designed to bridge the gap between high-level academic research and educational accessibility. This software is not a simple educational toy; it integrates the same physics engine (CAMB) and statistical algorithms (MCMC/Nested Sampling) used by international collaborations like Planck, DES, and SDSS.

Modern cosmology faces unprecedented challenges, such as the Hubble constant (H0) tension and the nature of Dark Energy. Axon Cosmocore allows users to confront theoretical models with real Supernova and BAO data to explore these fundamental questions.

This manual will guide you through installation, configuration, running analyses, and the scientific interpretation of your results.

## 2. Getting Started: The Launcher
Upon running the program, you will encounter the **Axon Launcher**, your initial control center. Here you can customize your experience before loading the scientific core.

### Interface Selection
Axon offers two distinct visual modes to suit your workflow:
*   **CERN Standard (Professional):** A clean, minimalist, high-contrast interface inspired by particle accelerator control software. Ideal for long work sessions, paper writing, and academic presentations.
*   **Pip-Boy Model (Legacy):** A retro-futuristic interface with green phosphor (CRT) aesthetics. Perfect for public demonstrations, teaching, and sci-fi enthusiasts.

### Language Selection
The software is fully localized. Select your preferred language (Spanish, English, French, Portuguese, Russian, Chinese, or Arabic) and the entire interface, including error messages and plots, will adapt automatically.

## 3. Detailed Scientific Workflow

### Step 1: Data Management (DATA Tab)
The foundation of any analysis is observational data. Axon allows you to select which datasets ("Likelihoods") will be used to constrain model parameters.

*   **Pantheon+ (SNIa):** The most modern Type Ia Supernovae dataset. It measures luminosity distance and is crucial for constraining late-universe expansion and Dark Energy.
*   **SDSS/DESI (BAO):** Baryon Acoustic Oscillation data. Provides a "standard ruler" calibrated in the early universe, breaking geometric degeneracies.
*   **Custom Data:** You can load your own `.csv` files with redshift (z) and measurement (distance/magnitude) columns to test new catalogs.

### Step 2: Model Definition (COSMOLOGY Tab)
Here you define the theoretical universe to be compared with the data.
*   **H0 (Hubble Constant):** Current expansion rate in km/s/Mpc.
*   **Omega_m:** Total matter density (dark + baryonic).
*   **w0 & wa:** Dark Energy equation of state (CPL parameterization). For Lambda-CDM, set w0=-1 and wa=0.
*   **Priors:** In advanced settings, you can define whether to use flat (uniform) or Gaussian (informative) priors for each parameter, which is fundamental in Bayesian inference.

### Step 3: Analysis Execution (ANALYSIS Tab)
Axon implements two advanced sampling methods:
*   **MCMC (emcee):** The "Markov Chain Monte Carlo" method is the standard for parameter estimation. It uses multiple "walkers" to explore parameter space. It is fast and robust for obtaining confidence contours.
*   **Nested Sampling (dynesty):** A more advanced method that calculates the **Bayesian Evidence (Z)**. This is crucial for Model Selection. Use it if you want to answer questions like "Do the data favor a model with dynamic Dark Energy over a Cosmological Constant?".

### Step 4: Results and Interpretation (RESULTS Tab)
Once sampling is complete, Axon processes the chains and generates scientific products:
*   **Constraints Table:** Shows the mean and standard deviation (1-sigma) for each free parameter.
*   **Triangle Plot:** The most important visual tool. Shows 1D and 2D posterior distributions, revealing correlations (degeneracies) between parameters.
*   **Export:** You can generate a full PDF report with all plots and tables, or export chains in CSV format for external analysis in Python/Matplotlib.

## 4. Common Troubleshooting
*   **"Singular Matrix" Error:** Occurs if data errors are too small or incorrectly correlated. Check your CSV file.
*   **Chains do not converge:** Increase the number of Steps or the "Burn-in" period in advanced settings.
*   **Empty plots:** Ensure you have selected at least one dataset before running.
"""

AR_INSTALL = """# AXON COSMOCORE INSTALLATION GUIDE (Arabic Version)

## 1. System Requirements
To ensure smooth operation of Axon Cosmocore, your system must meet the following minimum specifications:
*   **Operating System:** Windows 10/11 (x64), macOS 12+ (M1/M2/Intel), or modern Linux distribution (Ubuntu 20.04+, Fedora 36+).
*   **Processor:** 4-core CPU or higher (Intel Core i5, AMD Ryzen 5). Cosmological model calculation is CPU-intensive.
*   **RAM:** Minimum 8 GB recommended. 4 GB may suffice for short chains, but MCMC requires storing large arrays in memory.
*   **Disk Space:** 500 MB free for installation and dependencies.

## 2. Installation on Windows (Recommended Method)
We have simplified the installation process on Windows via an automated script that manages all dependencies.

1.  **Unzip:** Extract the `axon_cosmocore_v1.0.0.zip` folder to your Desktop or Documents. Avoid paths with special characters or very long spaces.
2.  **Run Installer:** Locate the `setup_windows.bat` file inside the folder and double-click it.
3.  **Automatic Process:** A terminal window will open. The script will perform the following:
    *   Check if Python 3.10+ is installed. If not, it will prompt you to install it from python.org or the Microsoft Store.
    *   Create a Virtual Environment (`.venv`) to isolate project libraries and not affect your system.
    *   Download and install scientific libraries: `numpy`, `scipy`, `pandas`, `matplotlib`, `camb`, `emcee`, `dynesty`, `PyQt6`.
4.  **Completion:** Once finished, you will see the message "Installation Completed". You can close the window.

## 3. Manual Installation (Linux / macOS)
For Unix-based system users, we recommend using the terminal.

1.  Open a terminal and navigate to the project directory:
    `cd ~/Downloads/axon_cosmocore_v1.0.0`
2.  Create a Python virtual environment:
    `python3 -m venv venv`
3.  Activate the environment:
    `source venv/bin/activate`
4.  Install dependencies from the requirements file:
    `pip install -r requirements.txt`

## 4. Running the Software
Once installed, you can launch Axon Cosmocore in two ways:

*   **Launcher (Windows):** Double-click the `start_axon.bat` file. This will activate the virtual environment and launch the GUI automatically.
*   **Command Line:** From the terminal (with the environment activated), run:
    `python run_gui.py`
"""

AR_ABOUT = """# ABOUT AXON COSMOCORE (Arabic Version)

## Mission and Vision
Axon Cosmocore was born from the need to democratize access to high-level cosmological research tools. Traditionally, codes like CAMB or CosmoMC require advanced programming knowledge in Fortran/C and command-line operation, creating an entry barrier for students and educators.

Axon eliminates that barrier by providing a modern graphical interface (GUI) without sacrificing scientific rigor. The "backend" uses exactly the same libraries as professional researchers, ensuring that results obtained in Axon are publishable and verifiable.

## Technical Architecture
Axon is built on a robust, open-source technology stack:

*   **Physics (CAMB):** "Code for Anisotropies in the Microwave Background". Solves Einstein-Boltzmann equations to calculate universe evolution and cosmological distances.
*   **Inference (Emcee & Dynesty):** Pure Python implementations of MCMC (Affine Invariant Ensemble Sampler) and Dynamic Nested Sampling algorithms.
*   **Interface (PyQt6):** High-performance graphical framework enabling fluid visualization and real-time response.
*   **Visualization (Matplotlib & GetDist):** Generation of publication-quality plots.

## Credits and License
**Lead Developer:** Salvador Renovell Jimenez
**Version:** 1.0.0 (Release 2026)

This software is distributed under the **MIT License**, meaning it is free to use, modify, and distribute, provided attribution to the original author is maintained. We encourage its use in classrooms, labs, and research projects.

---
© 2026 Axon Cosmocore - Salvador Renovell Jimenez.
"""

def generate_docs():
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    docs_dir = os.path.join(base_dir, "docs")
    os.makedirs(docs_dir, exist_ok=True)
    
    # 1. ES
    create_pdf(os.path.join(docs_dir, "MANUAL_ES.pdf"), ES_MANUAL, "ES")
    create_pdf(os.path.join(docs_dir, "INSTALL_ES.pdf"), ES_INSTALL, "ES")
    create_pdf(os.path.join(docs_dir, "ABOUT_ES.pdf"), ES_ABOUT, "ES")

    # 2. EN
    create_pdf(os.path.join(docs_dir, "MANUAL_EN.pdf"), EN_MANUAL, "EN")
    create_pdf(os.path.join(docs_dir, "INSTALL_EN.pdf"), EN_INSTALL, "EN")
    create_pdf(os.path.join(docs_dir, "ABOUT_EN.pdf"), EN_ABOUT, "EN")

    # 3. FR
    create_pdf(os.path.join(docs_dir, "MANUAL_FR.pdf"), FR_MANUAL, "FR")
    create_pdf(os.path.join(docs_dir, "INSTALL_FR.pdf"), FR_INSTALL, "FR")
    create_pdf(os.path.join(docs_dir, "ABOUT_FR.pdf"), FR_ABOUT, "FR")

    # 4. PT
    create_pdf(os.path.join(docs_dir, "MANUAL_PT.pdf"), PT_MANUAL, "PT")
    create_pdf(os.path.join(docs_dir, "INSTALL_PT.pdf"), PT_INSTALL, "PT")
    create_pdf(os.path.join(docs_dir, "ABOUT_PT.pdf"), PT_ABOUT, "PT")

    # 5. RU
    create_pdf(os.path.join(docs_dir, "MANUAL_RU.pdf"), RU_MANUAL, "RU")
    create_pdf(os.path.join(docs_dir, "INSTALL_RU.pdf"), RU_INSTALL, "RU")
    create_pdf(os.path.join(docs_dir, "ABOUT_RU.pdf"), RU_ABOUT, "RU")

    # 6. ZH
    create_pdf(os.path.join(docs_dir, "MANUAL_ZH.pdf"), ZH_MANUAL, "ZH")
    create_pdf(os.path.join(docs_dir, "INSTALL_ZH.pdf"), ZH_INSTALL, "ZH")
    create_pdf(os.path.join(docs_dir, "ABOUT_ZH.pdf"), ZH_ABOUT, "ZH")

    # 7. AR
    create_pdf(os.path.join(docs_dir, "MANUAL_AR.pdf"), AR_MANUAL, "AR")
    create_pdf(os.path.join(docs_dir, "INSTALL_AR.pdf"), AR_INSTALL, "AR")
    create_pdf(os.path.join(docs_dir, "ABOUT_AR.pdf"), AR_ABOUT, "AR")
        
    print("All translated PDF manuals generated successfully.")

if __name__ == "__main__":
    generate_docs()
