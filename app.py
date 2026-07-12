#!/usr/bin/env python
# =============================================================================
# app.py — AXON COSMOCORE Interactive App
#
# Aplicación Streamlit de punto de entrada para AXON COSMOCORE.
# Permite cargar datos propios (CSV), configurar el análisis, ejecutarlo
# y visualizar los resultados sin necesidad de programar.
#
# INICIO:
#   streamlit run app.py
#
# REQUISITOS:
#   pip install streamlit matplotlib pandas numpy scipy
#   (emcee/dynesty para análisis completo)
# =============================================================================

import os
import io
import time
import warnings
import traceback

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import streamlit as st
from axon.i18n import get_text

warnings.filterwarnings("ignore")

# ── Configuración de página ───────────────────────────────────────────────────

st.set_page_config(
    page_title  = "AXON COSMOCORE",
    page_icon   = "🌌",
    layout      = "wide",
    initial_sidebar_state = "expanded",
)

# ── I18n Setup ────────────────────────────────────────────────────────────────

st.sidebar.markdown("### 🌐 Language / Idioma")
lang_options = {
    "Español": "es",
    "English": "en",
    "Français": "fr",
    "Português": "pt",
    "العربية (Arabic)": "ar",
    "Русский": "ru",
    "中文 (Chinese)": "zh"
}
selected_lang_label = st.sidebar.selectbox(
    "Seleccionar / Select",
    list(lang_options.keys()),
    index=0
)
current_lang = lang_options[selected_lang_label]

def t(key):
    """Helper para traducir usando el idioma actual."""
    return get_text(current_lang, key)

# ── CSS personalizado ─────────────────────────────────────────────────────────

st.markdown("""
<style>
    .main-title {
        font-size: 2.4rem; font-weight: 700;
        background: linear-gradient(135deg, #1B4F72, #2E86C1);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }
    .subtitle { color: #5D6D7E; font-size: 1.05rem; margin-bottom: 1.5rem; }
    .metric-card {
        background: #F8F9FA; border-left: 4px solid #2E86C1;
        padding: 0.8rem 1rem; border-radius: 4px; margin-bottom: 0.5rem;
    }
    .warning-box {
        background: #FEF9E7; border-left: 4px solid #F39C12;
        padding: 0.6rem 1rem; border-radius: 4px;
    }
    .success-box {
        background: #EAFAF1; border-left: 4px solid #27AE60;
        padding: 0.6rem 1rem; border-radius: 4px;
    }
    .stTabs [data-baseweb="tab-list"] { gap: 10px; }
    .stTabs [data-baseweb="tab"] { padding: 8px 20px; border-radius: 6px 6px 0 0; }
</style>
""", unsafe_allow_html=True)


# ── Importaciones AXON (con manejo de errores) ────────────────────────────────

@st.cache_resource
def load_axon():
    """Importa los módulos de AXON una vez y los cachea."""
    try:
        from axon.core.cosmology import CosmologyEngine
        from axon.priors import log_prior, PRIORS_FLAT
        from axon.data.mock_generator import MockCosmology, MockSNIaGenerator, FIDUCIAL_LCDM
        from axon.utils.param_tools import age_universe_Gyr, deceleration_parameter, sigma8_to_S8
        from axon.stats.diagnostics import gelman_rubin, convergence_summary, print_summary
        from axon.analysis.posterior import posterior_stats
        from axon.config_presets import get_preset, list_presets, PRESET_CATALOG
        from axon.likelihoods.h0 import H0Likelihood, H0_MEASUREMENTS
        from axon.data.loader import normalize_snia_data, normalize_bao_data
        
        # Importar módulos Pro (fallan silenciosamente si no existen o no se usan)
        try:
            from axon.core.boltzmann import BoltzmannSolver
            from axon.plots.pro_plots import make_triangle_plot
            pro_modules = {"BoltzmannSolver": BoltzmannSolver, "make_triangle_plot": make_triangle_plot}
        except ImportError:
            pro_modules = {}
            
        return {
            "CosmologyEngine": CosmologyEngine,
            "log_prior": log_prior,
            "PRIORS_FLAT": PRIORS_FLAT,
            "MockCosmology": MockCosmology,
            "MockSNIaGenerator": MockSNIaGenerator,
            "FIDUCIAL_LCDM": FIDUCIAL_LCDM,
            "age_universe_Gyr": age_universe_Gyr,
            "deceleration_parameter": deceleration_parameter,
            "sigma8_to_S8": sigma8_to_S8,
            "gelman_rubin": gelman_rubin,
            "convergence_summary": convergence_summary,
            "posterior_stats": posterior_stats,
            "get_preset": get_preset,
            "PRESET_CATALOG": PRESET_CATALOG,
            "H0Likelihood": H0Likelihood,
            "H0_MEASUREMENTS": H0_MEASUREMENTS,
            "normalize_snia_data": normalize_snia_data,
            "normalize_bao_data": normalize_bao_data,
            "pro": pro_modules,
            "ok": True,
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ── Header ────────────────────────────────────────────────────────────────────

st.markdown(f'<div class="main-title">🌌 {t("title")}</div>', unsafe_allow_html=True)
st.markdown(
    f'<div class="subtitle">{t("subtitle")}</div>',
    unsafe_allow_html=True
)

axon = load_axon()
if not axon["ok"]:
    st.error(t("error_import_axon").format(axon['error']))
    st.info(t("info_run_from_root"))
    st.stop()


# ── Sidebar: Configuración ────────────────────────────────────────────────────

with st.sidebar:
    st.header(f"⚙️ {t('sidebar_config')}")

    st.subheader(t("model_select"))
    
    # ── Modo Pro Toggle ──────────────────────────────────────────────────────
    use_pro_mode = st.checkbox("🔥 Modo Pro (CAMB + GetDist)", value=False, help="Activa funciones avanzadas: CMB Power Spectrum, Matter Power Spectrum P(k) y Plots de publicación con GetDist. Requiere 'camb' y 'getdist'.")
    
    if use_pro_mode:
        try:
            import camb
            import getdist
            st.success("✅ Motores Pro activos")
        except ImportError as e:
            st.error(f"❌ Falta librería: {e.name}")
            st.info("Instala con: pip install camb getdist")
            use_pro_mode = False
    # ─────────────────────────────────────────────────────────────────────────

    model = st.selectbox(
        t("model_select"),
        ["LCDM", "oLCDM", "wCDM", "CPL", "EDE"],
        help=t("help_models")
    )

    st.subheader(t("datasets_header"))
    use_snia = st.checkbox(t("use_snia"), value=True)
    use_bao  = st.checkbox(t("use_bao"), value=True)
    use_h0   = st.checkbox(t("use_h0"), value=False)

    datasets = []
    if use_snia: datasets.append("snia")
    if use_bao:  datasets.append("bao")

    if use_h0:
        h0_choice = st.selectbox(
            t("h0_measurement"),
            list(axon["H0_MEASUREMENTS"].keys()),
            format_func=lambda k: f"{k}: {axon['H0_MEASUREMENTS'][k]['H0']:.2f} km/s/Mpc"
        )

    st.subheader(t("sampler_header"))
    sampler_type = st.radio(t("sampler_type"), ["emcee (MCMC)", "dynesty (Nested)"],
                             horizontal=True)
    sampler_key = "emcee" if "emcee" in sampler_type else "dynesty"

    if sampler_key == "emcee":
        n_walkers = st.slider(t("walkers_label"), 16, 128, 32, step=8)
        n_steps   = st.slider(t("steps_label"), 200, 10000, 1000, step=200)
        n_burn    = st.slider(t("burnin_label"), 50, n_steps//2, min(500, n_steps//5), step=50)
    else:
        n_live = st.slider(t("live_points_label"), 100, 1000, 300, step=50)

    n_threads = st.slider(t("cpu_threads"), 1, os.cpu_count() or 4, 2)
    seed      = st.number_input(t("seed_label"), value=42, min_value=0)

    st.markdown("---")
    st.markdown(t("footer_version"))


# ── Tabs principales ──────────────────────────────────────────────────────────

tab_data, tab_cosmo, tab_run, tab_results, tab_compare = st.tabs([
    f"📂 {t('tab_data')}",
    f"🔭 {t('tab_cosmo')}",
    f"▶️ {t('tab_run')}",
    f"📊 {t('tab_results')}",
    f"⚖️ {t('tab_compare')}",
])


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1: DATOS
# ═══════════════════════════════════════════════════════════════════════════════

with tab_data:
    st.header(f"📂 {t('data_load_header')}")

    col1, col2 = st.columns([1, 1])

    # ── SNIa ──────────────────────────────────────────────────────────────────
    with col1:
        st.subheader(f"🌟 {t('snia_header')}")
        st.markdown(t("snia_desc"))

        # Descargar template
        template_snia_path = "data/template_snia.csv"
        if os.path.exists(template_snia_path):
            with open(template_snia_path, "r") as f:
                template_content = f.read()
            st.download_button(
                t("download_template_snia"),
                data=template_content,
                file_name="template_snia.csv",
                mime="text/csv",
                use_container_width=True,
            )

        uploaded_snia = st.file_uploader(
            t("upload_snia"),
            type=["csv"],
            key="snia_upload",
            help=t("snia_upload_help")
        )

        if uploaded_snia is not None:
            try:
                df_raw = pd.read_csv(uploaded_snia)
                st.write(t("mapping_title"))
                c1, c2, c3 = st.columns(3)
                
                cols = list(df_raw.columns)
                # Heurística simple para preseleccionar columnas
                def find_col(candidates):
                    for c in candidates:
                        if c in cols: return cols.index(c)
                    return 0

                idx_z = find_col(["zHD", "z_helio", "z", "redshift", "Z"])
                idx_mu = find_col(["MU_SH0ES", "mu", "dist_mod", "mag", "MU"])
                idx_err = find_col(["MU_ERR", "mu_err", "dmu", "error", "ERR", "e_mu"])

                col_z = c1.selectbox(t("z_col"), cols, index=idx_z, key="sn_z")
                col_mu = c2.selectbox(t("mu_col"), cols, index=idx_mu, key="sn_mu")
                col_err = c3.selectbox(t("err_col"), cols, index=idx_err, key="sn_err")
                
                # Botón para confirmar mapeo
                if st.button(t("proc_snia_btn"), key="proc_sn"):
                    mapping = {col_z: "zHD", col_mu: "MU_SH0ES", col_err: "MU_ERR"}
                    try:
                        df_snia = axon["normalize_snia_data"](df_raw, mapping)
                        st.session_state["snia_data"] = df_snia
                        st.success(t("snia_success").format(len(df_snia)))
                        
                        st.dataframe(df_snia.head(8), use_container_width=True)

                        # Preview plot
                        fig, ax = plt.subplots(figsize=(6, 3.5))
                        ax.errorbar(df_snia["zHD"], df_snia["MU_SH0ES"],
                                    yerr=df_snia["MU_ERR"], fmt=".k", ms=2,
                                    elinewidth=0.5, alpha=0.5)
                        ax.set_xlabel("z"); ax.set_ylabel("μ [mag]")
                        ax.set_title(t("snia_plot_title").format(len(df_snia)))
                        fig.tight_layout()
                        st.pyplot(fig, use_container_width=True)
                        plt.close(fig)
                    except ValueError as ve:
                        st.error(f"Error: {ve}")

            except Exception as e:
                st.error(t("error_load") + f": {e}")
            
            # Mostrar datos ya cargados si existen en sesión (persistencia tras rerun)
            if "snia_data" in st.session_state:
                 st.info(t("snia_active_info"))

        elif "snia_data" not in st.session_state:
            st.info(t("snia_no_data"))

    # ── BAO ───────────────────────────────────────────────────────────────────
    with col2:
        st.subheader(f"🎯 {t('bao_header')}")
        st.markdown(t("bao_desc"))

        template_bao_path = "data/template_bao.csv"
        if os.path.exists(template_bao_path):
            with open(template_bao_path, "r") as f:
                template_bao = f.read()
            st.download_button(
                t("download_template_bao"),
                data=template_bao,
                file_name="template_bao.csv",
                mime="text/csv",
                use_container_width=True,
            )

        uploaded_bao = st.file_uploader(
            t("upload_bao"),
            type=["csv"],
            key="bao_upload",
            help=t("bao_upload_help")
        )

        if uploaded_bao is not None:
            try:
                df_raw = pd.read_csv(uploaded_bao)
                st.write(t("mapping_title"))
                c1, c2, c3 = st.columns(3)
                
                cols = list(df_raw.columns)
                def find_col(candidates):
                    for c in candidates:
                        if c in cols: return cols.index(c)
                    return 0

                idx_z = find_col(["z", "redshift", "Z_eff", "Z"])
                idx_dv = find_col(["DV_rd", "dv_rd", "DV", "D_V", "alpha", "dist"])
                idx_err = find_col(["DV_rd_err", "err", "error", "sigma", "d_DV"])

                col_z = c1.selectbox(t("z_col"), cols, index=idx_z, key="bao_z")
                col_dv = c2.selectbox(t("dv_col"), cols, index=idx_dv, key="bao_dv")
                col_err = c3.selectbox(t("err_col"), cols, index=idx_err, key="bao_err")

                if st.button(t("proc_bao_btn"), key="proc_bao"):
                    mapping = {col_z: "z", col_dv: "DV_rd", col_err: "DV_rd_err"}
                    try:
                        df_bao = axon["normalize_bao_data"](df_raw, mapping)
                        st.session_state["bao_data"] = df_bao
                        st.success(t("bao_success").format(len(df_bao)))
                        st.dataframe(df_bao, use_container_width=True)

                        fig, ax = plt.subplots(figsize=(6, 3.5))
                        ax.errorbar(df_bao["z"], df_bao["DV_rd"], yerr=df_bao["DV_rd_err"],
                                    fmt="sk", ms=6, elinewidth=1.2, capsize=3)
                        ax.set_xlabel("z"); ax.set_ylabel(r"$D_V/r_d$")
                        ax.set_title(t("bao_plot_title"))
                        fig.tight_layout()
                        st.pyplot(fig, use_container_width=True)
                        plt.close(fig)
                    except ValueError as ve:
                        st.error(f"Error: {ve}")

            except Exception as e:
                st.error(t("error_load") + f": {e}")
            
            if "bao_data" in st.session_state:
                 st.info(t("bao_active_info"))

        elif "bao_data" not in st.session_state:
            st.info(t("bao_no_data"))



# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2: EXPLORADOR COSMOLÓGICO
# ═══════════════════════════════════════════════════════════════════════════════

with tab_cosmo:
    st.header(t("cosmo_explorer_title"))
    st.markdown(t("cosmo_explorer_desc"))

    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader(t("params_header"))
        H0_val  = st.slider("H₀ [km/s/Mpc]", 50.0, 90.0, 67.66, 0.01)
        Om_val  = st.slider("Ωm", 0.10, 0.70, 0.3111, 0.001)
        Ok_val  = st.slider("Ωk", -0.30, 0.30, 0.0, 0.001)
        Obh2_val = st.slider("Ωb h²", 0.018, 0.026, 0.0224, 0.0001, format="%.4f")

        model_cosmo = st.selectbox(t("model_label"), ["LCDM", "wCDM", "CPL"], key="cosmo_model")
        if model_cosmo in ("wCDM", "CPL"):
            w0_val = st.slider("w₀", -3.0, 0.0, -1.0, 0.01)
        if model_cosmo == "CPL":
            wa_val = st.slider("wₐ", -3.0, 3.0, 0.0, 0.01)

        z_query = st.slider(t("z_query_label"), 0.01, 3.0, 1.0, 0.01)

    with col2:
        st.subheader(t("props_header"))

        params_cosmo = {
            "H0": H0_val, "Om": Om_val, "Ok": Ok_val, "Obh2": Obh2_val,
        }
        if model_cosmo in ("wCDM", "CPL"):
            params_cosmo["w"] = w0_val
            params_cosmo["w0"] = w0_val
        if model_cosmo == "CPL":
            params_cosmo["wa"] = wa_val

        CosmologyEngine = axon["CosmologyEngine"]
        age_universe_Gyr = axon["age_universe_Gyr"]
        deceleration_parameter = axon["deceleration_parameter"]

        try:
            engine = CosmologyEngine(params_cosmo, model=model_cosmo)

            D_C = engine.comoving_distance(z_query)
            D_L = engine.luminosity_distance(z_query)
            D_A = engine.angular_diameter_distance(z_query)
            mu  = engine.mu(z_query)
            r_s = engine.sound_horizon_approx()
            t0  = age_universe_Gyr(H0_val, Om_val, Ok_val,
                                    params_cosmo.get("w0",-1.), params_cosmo.get("wa",0.))
            q0  = deceleration_parameter(Om_val, Ok_val, params_cosmo.get("w0",-1.))

            Ode = 1.0 - Om_val - Ok_val
            h   = H0_val / 100.0

            st.metric(t("age_universe_label"), f"{t0:.3f} Gyr")
            st.metric(t("decel_param_label"), f"{q0:.4f}",
                       delta="acelerado" if q0 < 0 else "desacelerado",
                       delta_color="normal")
            st.metric(t("sound_horizon_label"), f"{r_s:.2f} Mpc")
            st.metric(f"D_C(z={z_query})", f"{D_C:.1f} Mpc")
            st.metric(f"D_L(z={z_query})", f"{D_L:.1f} Mpc")
            st.metric(f"D_A(z={z_query})", f"{D_A:.1f} Mpc")
            st.metric(f"μ(z={z_query})", f"{mu:.4f} mag")
            st.metric("Ωde", f"{Ode:.4f}")

            # ── Pro Mode: Boltzmann Physics ──────────────────────────────────
            if use_pro_mode and "BoltzmannSolver" in axon["pro"]:
                st.markdown("---")
                st.subheader("🔥 Pro Physics (CAMB)")
                
                bs = axon["pro"]["BoltzmannSolver"]()
                try:
                    # Configurar modelo en CAMB
                    # Mapear parámetros de Axon a CAMB
                    camb_params = params_cosmo.copy()
                    # Asegurar nombres compatibles
                    if "Obh2" not in camb_params: camb_params["Obh2"] = 0.0224
                    if "Och2" not in camb_params: camb_params["Och2"] = (Om_val - Ok_val - 0.0224 - 0.00064) * (H0_val/100)**2
                    
                    bs.setup_model(camb_params, model_type=model_cosmo.lower())
                    
                    # 1. Matter Power Spectrum P(k)
                    st.markdown("**Matter Power Spectrum P(k)**")
                    kh, pk = bs.get_matter_power_spectrum(z=0.0)
                    sigma8 = bs.get_sigma8()
                    
                    st.metric("σ₈ (CAMB)", f"{sigma8:.4f}")
                    
                    fig_pk, ax_pk = plt.subplots(figsize=(6, 4))
                    ax_pk.loglog(kh, pk, color='darkgreen', lw=2)
                    ax_pk.set_xlabel(r'$k/h \ [\rm{Mpc}^{-1}]$')
                    ax_pk.set_ylabel(r'$P(k/h) \ [\rm{Mpc}/h]^3$')
                    ax_pk.set_title('Matter Power Spectrum (z=0)')
                    ax_pk.grid(True, which="both", alpha=0.3)
                    st.pyplot(fig_pk, use_container_width=True)
                    plt.close(fig_pk)
                    
                    # 2. CMB Power Spectra
                    st.markdown("**CMB Power Spectra (TT, TE, EE)**")
                    cls = bs.get_cmb_power_spectra()
                    
                    fig_cmb, ax_cmb = plt.subplots(figsize=(6, 4))
                    ax_cmb.plot(cls['l'], cls['tt'], label='TT', color='red')
                    ax_cmb.plot(cls['l'], cls['ee'], label='EE', color='blue')
                    ax_cmb.plot(cls['l'], cls['te'], label='TE', color='purple')
                    ax_cmb.set_xlabel(r'$\ell$')
                    ax_cmb.set_ylabel(r'$\mathcal{D}_\ell \ [\mu K^2]$')
                    ax_cmb.set_title('CMB Power Spectra')
                    ax_cmb.legend()
                    ax_cmb.set_xlim(2, 2500)
                    ax_cmb.grid(alpha=0.3)
                    st.pyplot(fig_cmb, use_container_width=True)
                    plt.close(fig_cmb)
                    
                except Exception as e:
                    st.error(f"Error CAMB: {e}")

            # Diagrama de Hubble
            z_arr = np.linspace(0.01, 2.5, 300)
            mu_arr = np.array([engine.mu(z) for z in z_arr])

            fig, ax = plt.subplots(figsize=(6, 4))
            ax.plot(z_arr, mu_arr, color="#1B4F72", lw=1.8, label=f"{model_cosmo}")
            ax.axvline(z_query, color="red", ls="--", lw=0.8, alpha=0.7)
            ax.set_xlabel("z"); ax.set_ylabel("μ [mag]")
            ax.set_title(t("hubble_plot_title"))
            ax.legend(fontsize=9)
            fig.tight_layout()
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)

        except Exception as e:
            st.error(t("error_cosmo_engine").format(e))


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 3: ANÁLISIS BAYESIANO
# ═══════════════════════════════════════════════════════════════════════════════

with tab_run:
    st.header(f"▶️ {t('analysis_header')}")

    # Verificar dependencias del sampler
    try:
        import emcee
        emcee_available = True
    except ImportError:
        emcee_available = False

    try:
        import dynesty
        dynesty_available = True
    except ImportError:
        dynesty_available = False

    if not emcee_available and not dynesty_available:
        st.error(t("error_no_samplers"))
    else:
        col1, col2 = st.columns([1, 1])

        with col1:
            st.subheader(t("run_config_header"))

            run_label = st.text_input(t("run_label_input"), value=f"{model}_{sampler_key}",
                                       help=t("run_label_help"))
            output_dir = st.text_input(t("output_dir_input"), value=f"outputs/{run_label}")

            if sampler_key == "emcee" and not emcee_available:
                st.warning(t("warning_no_emcee"))
            if sampler_key == "dynesty" and not dynesty_available:
                st.warning(t("warning_no_dynesty"))

            use_mock = st.checkbox(
                t("use_mock_check"),
                value="snia_data" not in st.session_state and "bao_data" not in st.session_state,
            )

            st.markdown(t("active_priors_header"))
            free_rd = st.checkbox(t("free_rd_check"), value=False)
            use_gauss = st.checkbox(t("gauss_prior_check"), value=False)

        with col2:
            st.subheader(t("run_info_header"))
            n_params = {"LCDM": 3, "oLCDM": 4, "wCDM": 4, "CPL": 5, "EDE": 6}.get(model, 3)
            if free_rd:
                n_params += 1

            st.info(f"""
            {t("run_info_model").format(model, n_params)}
            {t("run_info_sampler").format(sampler_type)}
            {t("run_info_datasets").format(', '.join(datasets) if datasets else 'ninguno')}
            """)

            if sampler_key == "emcee":
                n_w = n_walkers if "n_walkers" in dir() else 32
                n_s = n_steps if "n_steps" in dir() else 1000
                n_b = n_burn if "n_burn" in dir() else 200
                st.metric(t("total_evals"), f"{n_w * n_s:,}")
                st.metric(t("post_burnin_samples"), f"{n_w * (n_s - n_b):,}")

            if n_walkers < 2 * n_params:
                st.warning(t("warning_walkers").format(n_walkers, 2*n_params, 2*n_params))

        st.markdown("---")
        run_btn = st.button(f"🚀 {t('start_analysis')}", type="primary", use_container_width=True)

        if run_btn:
            if not datasets and not use_mock:
                st.error(t("error_no_dataset"))
            else:
                progress_bar = st.progress(0)
                status_text  = st.empty()

                try:
                    from axon.config import AxonConfig, SamplerConfig
                    from axon.pipeline.runner import AxonRunner

                    status_text.text(t("status_loading"))
                    progress_bar.progress(10)

                    if use_mock:
                        from axon.data.mock_generator import generate_all_mocks
                        mock_dir = os.path.join(output_dir, "mock_data")
                        generate_all_mocks(output_dir=mock_dir, seed=int(seed))
                        data_dir = mock_dir
                    else:
                        data_dir = "data"

                    # Guardar CSVs del usuario si están cargados
                    if not use_mock:
                        os.makedirs(data_dir, exist_ok=True)
                        if "snia_data" in st.session_state:
                            st.session_state["snia_data"].to_csv(
                                os.path.join(data_dir, "pantheon_plus.csv"), index=False
                            )
                        if "bao_data" in st.session_state:
                            st.session_state["bao_data"].to_csv(
                                os.path.join(data_dir, "bao_user.csv"), index=False
                            )

                    progress_bar.progress(25)
                    status_text.text(t("status_config_sampler"))

                    sampler_kwargs = {
                        "moves": "de", "n_threads": n_threads,
                    }
                    if sampler_key == "emcee":
                        sampler_kwargs.update({
                            "n_walkers": n_walkers, "n_steps": n_steps, "n_burn": n_burn,
                        })
                    else:
                        sampler_kwargs.update({
                            "n_live": n_live if "n_live" in dir() else 300,
                            "dlogz_target": 0.01,
                        })

                    cfg = AxonConfig(
                        model             = model,
                        sampler_type      = sampler_key,
                        datasets          = datasets,
                        sampler           = SamplerConfig(**{
                            k: v for k, v in sampler_kwargs.items()
                            if k in SamplerConfig.__dataclass_fields__
                        }),
                        output_dir        = output_dir,
                        data_dir          = data_dir,
                        random_seed       = int(seed),
                        free_rd           = free_rd,
                        use_gaussian_priors = use_gauss,
                    )

                    progress_bar.progress(35)
                    status_text.text(t("status_loading_likelihood"))

                    runner = AxonRunner(cfg)
                    runner.load_data()

                    progress_bar.progress(45)
                    status_text.text(f"{t('status_running')} {sampler_key}...")

                    results = runner.run_all(progress=False)

                    progress_bar.progress(95)
                    status_text.text(t("status_saving"))

                    st.session_state["axon_results"]  = results
                    st.session_state["axon_runner"]   = runner
                    st.session_state["axon_model"]    = model

                    progress_bar.progress(100)
                    status_text.text(f"✅ {t('status_done')}")

                    st.success(
                        f"✅ **{t('status_done')}** ({results['elapsed_min']:.1f} min). "
                        f"{t('check_results_tab')}"
                    )

                except Exception as e:
                    st.error(f"{t('error_during_run')}:\n```\n{traceback.format_exc()}\n```")
                    progress_bar.progress(0)


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 4: RESULTADOS
# ═══════════════════════════════════════════════════════════════════════════════

with tab_results:
    st.header(f"📊 {t('results_header')}")

    if "axon_results" not in st.session_state:
        st.info(t("run_analysis_first"))

        # Demo con mock cosmología
        st.subheader(t("preview_header"))
        col1, col2, col3 = st.columns(3)
        with col1:
            h0_demo = st.slider("H₀ demo", 60.0, 80.0, 67.66, 0.1, key="demo_h0")
        with col2:
            om_demo = st.slider("Ωm demo", 0.1, 0.6, 0.31, 0.01, key="demo_om")
        with col3:
            s8_demo = st.slider("σ₈ demo", 0.5, 1.2, 0.81, 0.01, key="demo_s8")

        params_demo = {"H0": h0_demo, "Om": om_demo, "Obh2": 0.0224, "Ok": 0.0}
        try:
            engine_demo = axon["CosmologyEngine"](params_demo, model="LCDM")
            t0_demo = axon["age_universe_Gyr"](h0_demo, om_demo)
            S8_demo = axon["sigma8_to_S8"](s8_demo, om_demo)
            q0_demo = axon["deceleration_parameter"](om_demo)
            r_s_demo = engine_demo.sound_horizon_approx()

            cols = st.columns(5)
            cols[0].metric("t₀", f"{t0_demo:.2f} Gyr")
            cols[1].metric("S₈", f"{S8_demo:.4f}")
            cols[2].metric("q₀", f"{q0_demo:.4f}")
            cols[3].metric("r_s", f"{r_s_demo:.1f} Mpc")
            cols[4].metric("Ωde", f"{1-om_demo:.4f}")
        except Exception as e:
            st.error(str(e))

    else:
        results  = st.session_state["axon_results"]
        runner   = st.session_state["axon_runner"]
        model_r  = st.session_state.get("axon_model", "LCDM")

        flat_samples = results["results"]["flat_samples"]
        log_prob     = results["results"].get("log_prob", np.zeros(len(flat_samples)))
        param_names  = runner._param_names
        analysis     = results["analysis"]

        st.success(t("model_success_msg").format(
            model_r, len(flat_samples), results['elapsed_min']
        ))

        # Resumen de parámetros
        st.subheader(t("stats_header"))
        param_summary = analysis.get("params", {})
        if param_summary:
            summary_df = pd.DataFrame([
                {
                    "Parámetro": k,
                    "Media":     f"{v['mean']:.4f}",
                    "σ":         f"{v['std']:.4f}",
                    "HDI 3%":    f"{v['hdi_3%']:.4f}",
                    "HDI 97%":   f"{v['hdi_97%']:.4f}",
                    "Mediana":   f"{v['median']:.4f}",
                }
                for k, v in param_summary.items()
            ])
            st.dataframe(summary_df, use_container_width=True)

        # MAP
        map_info = analysis.get("map", {})
        if map_info:
            theta_map = map_info.get("theta", [])
            logp_map  = map_info.get("logp", None)
            if len(theta_map) > 0:
                st.subheader(t("map_estimate_header"))
                map_cols = st.columns(len(param_names))
                for j, (name, val) in enumerate(zip(param_names, theta_map)):
                    map_cols[j].metric(name, f"{val:.4f}")
                if logp_map:
                    st.caption(f"ln P(θ_MAP) = {logp_map:.3f}")

        # Convergencia
        conv = analysis.get("convergence")
        if conv:
            st.subheader(t("convergence_header"))
            meta = conv.get("meta", {})
            converged = meta.get("converged", False)
            col1, col2, col3 = st.columns(3)
            col1.metric(t("conv_status"), t("conv_converged") if converged else t("conv_not_converged"))
            col2.metric(t("conv_rhat"), f"{meta.get('max_r_hat', np.nan):.4f}")
            col3.metric(t("conv_ess"), f"{meta.get('min_ess_bulk', 0):,}")

            if not converged:
                st.warning(t("warning_conv"))

        # Plots
        st.subheader(t("viz_header"))
        plot_tab1, plot_tab2, plot_tab3 = st.tabs([t("tab_corner"), t("tab_trace"), t("tab_1d")])

        with plot_tab1:
            if len(param_names) >= 2:
                # Pro Mode: GetDist Triangle Plot
                if use_pro_mode and "make_triangle_plot" in axon["pro"]:
                    try:
                        st.markdown("### 🔥 GetDist Triangle Plot")
                        make_triangle_plot = axon["pro"]["make_triangle_plot"]
                        
                        # Generar plot
                        # Usamos samples planos, asumiendo equal weights para MCMC simple
                        # Para Dynesty real, deberíamos usar weights, pero aquí flat_samples ya es resampled
                        g = make_triangle_plot(
                            flat_samples, 
                            param_names, 
                            output_path="current_triangle.png"
                        )
                        
                        # GetDist devuelve un plotter, extraemos la figura
                        # Nota: g.export ya guardó el archivo, podemos mostrarlo
                        st.image("current_triangle.png", caption="GetDist Triangle Plot")
                        
                        with open("current_triangle.png", "rb") as file:
                            st.download_button(
                                label="Download High-Res PNG",
                                data=file,
                                file_name="triangle_plot.png",
                                mime="image/png"
                            )
                    except Exception as e:
                        st.error(f"Error GetDist: {e}")
                        # Fallback
                        from axon.plots.visualizer import corner_plot
                        fig = corner_plot(flat_samples, param_names, title=t("corner_title").format(model_r))
                        st.pyplot(fig, use_container_width=True)
                else:
                    try:
                        from axon.plots.visualizer import corner_plot
                        fig = corner_plot(
                            flat_samples, param_names,
                            title=t("corner_title").format(model_r)
                        )
                        st.pyplot(fig, use_container_width=True)
                        plt.close(fig)
                    except Exception as e:
                        st.error(t("error_corner").format(e))

        with plot_tab2:
            chain = results["results"].get("chain")
            if chain is not None:
                try:
                    from axon.plots.visualizer import trace_plot
                    fig = trace_plot(chain, param_names,
                                     n_burn=runner.cfg.sampler.n_burn)
                    st.pyplot(fig, use_container_width=True)
                    plt.close(fig)
                except Exception as e:
                    st.error(t("error_trace").format(e))
            else:
                st.info(t("info_trace_mcmc"))

        with plot_tab3:
            n_p = len(param_names)
            ncols = min(3, n_p)
            nrows = (n_p + ncols - 1) // ncols
            fig, axes = plt.subplots(nrows, ncols, figsize=(5*ncols, 3.5*nrows))
            axes = np.array(axes).flatten() if n_p > 1 else [axes]
            for j, (name, ax) in enumerate(zip(param_names, axes)):
                ax.hist(flat_samples[:, j], bins=50, density=True,
                        color="#1B4F72", alpha=0.7)
                ax.set_xlabel(name); ax.set_ylabel("Densidad")
                if name in param_summary:
                    m = param_summary[name]["mean"]
                    s = param_summary[name]["std"]
                    ax.axvline(m, color="red", lw=1.5, label=f"μ={m:.3f}")
                    ax.legend(fontsize=7)
            for j in range(n_p, len(axes)):
                axes[j].set_visible(False)
            fig.tight_layout()
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)

        # Descargar resultados
        st.subheader(t("download_header"))
        col1, col2 = st.columns(2)

        with col1:
            # CSV de muestras
            samples_df = pd.DataFrame(flat_samples, columns=param_names)
            samples_df["log_prob"] = log_prob
            csv_buffer = io.StringIO()
            samples_df.to_csv(csv_buffer, index=False)
            st.download_button(
                t("download_samples_btn"),
                data=csv_buffer.getvalue(),
                file_name=f"{model_r}_posterior_samples.csv",
                mime="text/csv",
                use_container_width=True,
            )

        with col2:
            # JSON de resumen
            import json
            def to_json_safe(obj):
                if isinstance(obj, np.ndarray): return obj.tolist()
                if isinstance(obj, (np.integer, np.floating)): return float(obj)
                if isinstance(obj, dict): return {k: to_json_safe(v) for k,v in obj.items()}
                if isinstance(obj, (list, tuple)): return [to_json_safe(v) for v in obj]
                return obj

            summary_json = json.dumps(to_json_safe(analysis.get("params", {})), indent=2)
            st.download_button(
                t("download_summary_btn"),
                data=summary_json,
                file_name=f"{model_r}_summary.json",
                mime="application/json",
                use_container_width=True,
            )


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 5: COMPARACIÓN DE MODELOS
# ═══════════════════════════════════════════════════════════════════════════════

with tab_compare:
    st.header(t("compare_header"))
    st.markdown(t("compare_desc"))

    st.subheader(t("h0_comp_header"))
    st.markdown(t("h0_comp_desc"))

    H0_MEASUREMENTS = axon["H0_MEASUREMENTS"]

    # Crear gráfico de comparación H0
    try:
        from axon.plots.advanced import h0_comparison_plot
        measurements = {
            name: (data["H0"], data["sigma"])
            for name, data in H0_MEASUREMENTS.items()
        }
        fig = h0_comparison_plot(measurements)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)
    except Exception as e:
        st.error(t("error_h0_plot").format(e))

    st.subheader(t("tension_header"))
    col1, col2 = st.columns(2)
    with col1:
        h0_local = st.number_input(t("h0_local_label"), value=73.04, min_value=50.0, max_value=90.0)
        sigma_local = st.number_input(t("sigma_local_label"), value=1.04, min_value=0.1, max_value=10.0)
    with col2:
        h0_cmb = st.number_input(t("h0_cmb_label"), value=67.27, min_value=50.0, max_value=90.0)
        sigma_cmb = st.number_input(t("sigma_cmb_label"), value=0.60, min_value=0.01, max_value=5.0)

    if st.button(t("calc_tension_btn")):
        from axon.stats.ppc import gaussian_tension
        # Los nombres de mediciones en gaussian_tension son internos del reporte, 
        # podríamos traducirlos también, pero por ahora basta con los inputs.
        t_res = gaussian_tension(h0_local, sigma_local, h0_cmb, sigma_cmb,
                             "Medición local", "CMB Planck", "H₀")
        st.metric(t("tension_metric"), f"{t_res['tension_sigma']:.2f}σ")
        st.metric(t("p_value_metric"), f"{t_res['p_value_2tail']:.4f}")
        st.info(t("interpretation_info").format(t_res['interpretation'].upper()))

    if "axon_results" in st.session_state:
        st.subheader(t("evidence_header"))
        results = st.session_state["axon_results"]
        nested_res = results["results"]
        if "log_evidence" in nested_res:
            lz  = nested_res["log_evidence"]
            lze = nested_res["log_evidence_err"]
            st.metric("ln Z", f"{lz:.3f} ± {lze:.3f}")
            st.caption(t("evidence_caption"))
        else:
            st.info(t("info_evidence_req"))


# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    "<div style='text-align:center; color:#95A5A6; font-size:0.85rem'>"
    "AXON COSMOCORE v2.0.0 | Motor de Inferencia Bayesiana para Cosmología Observacional"
    "</div>",
    unsafe_allow_html=True
)
