# =============================================================================
# axon/core/boltzmann.py
#
# Wrapper para Boltzmann Solvers (CAMB).
# Permite cálculos de alta precisión para H(z), DA(z), CMB Cls y P(k).
#
# REQUISITOS:
#   - camb (pip install camb)
# =============================================================================

from __future__ import annotations
import numpy as np
import warnings

try:
    import camb
    from camb import model, initialpower
    CAMB_AVAILABLE = True
except ImportError:
    CAMB_AVAILABLE = False


class BoltzmannSolver:
    """
    Motor de alta precisión usando CAMB.
    Maneja la configuración interna de CAMBparams.
    """
    
    def __init__(self):
        if not CAMB_AVAILABLE:
            raise ImportError(
                "CAMB no está instalado. Instala camb para continuar:\n"
                "   pip install camb"
            )
        self.pars = camb.CAMBparams()
        
    def setup_model(self, params: dict, model_type: str = 'lcdm'):
        """
        Configura los parámetros de CAMB basados en el diccionario de Axon.
        """
        # 1. Parámetros base
        H0 = float(params.get('H0', 67.4))
        h = H0 / 100.0
        
        # Densidades físicas
        ombh2 = float(params.get('Obh2', 0.0224))
        omch2 = float(params.get('Och2', 0.120))
        
        # Física de Neutrinos y Radiación (Valores profesionales)
        mnu = float(params.get('mnu', 0.06))
        nnu = float(params.get('Neff', 3.046))
        
        # Curvatura
        omk = float(params.get('Ok', 0.0))
        
        # Energía Oscura
        w = float(params.get('w', -1.0))
        wa = float(params.get('wa', 0.0))
        
        # Si el usuario pasa Om en lugar de och2
        if 'Om' in params and 'Och2' not in params:
            om_tot = float(params['Om'])
            # Asumimos ombh2 fijo si no se da, y neutrinos mínimos
            omnuh2 = 0.00064 # Aproximación burda, mejor calcular: mnu/93.14 * h^2
            # Cálculo preciso de omnuh2
            omnuh2 = mnu / 93.14 # Standard scaling
            omch2 = (om_tot - omk) * h**2 - ombh2 - omnuh2
            
        # Configurar CAMB
        self.pars.set_cosmology(
            H0=H0,
            ombh2=ombh2,
            omch2=omch2,
            omk=omk,
            mnu=mnu,
            nnu=nnu,
            neutrino_hierarchy='degenerate'
        )
        
        # Energía Oscura
        if model_type in ['wcdm', 'cpl', 'w0wacdm']:
            self.pars.set_dark_energy(w=w, wa=wa, dark_energy_model='ppf')
        else:
            self.pars.set_dark_energy(w=-1.0, wa=0.0)
            
        # Configuración de precisión inicial
        self.pars.InitPower.set_params(
            ns=float(params.get('ns', 0.965)),
            As=float(params.get('As', 2.1e-9))
        )
        
    def get_results(self):
        """Devuelve el objeto results de CAMB calculado."""
        return camb.get_results(self.pars)


class BoltzmannCode:
    """
    Wrapper unificado para CAMB que implementa la interfaz necesaria para Likelihoods.
    Esta es la clase que usa el Runner.
    """
    def __init__(self, model_type: str = 'LCDM'):
        self.solver = BoltzmannSolver()
        self.model_type = model_type
        self.results = None
        self.current_params = {}

    def set_params(self, params: dict):
        """Actualiza los parámetros y recalcula."""
        self.current_params = params
        self.solver.setup_model(params, self.model_type.lower())
        self.results = self.solver.get_results()

    def get_background(self, z_array):
        """Devuelve diccionario con H(z) y DA(z)."""
        if self.results is None:
            self.set_params({'H0': 67.4, 'Om': 0.315, 'Obh2': 0.0224, 'Och2': 0.120})
            
        DA = self.results.angular_diameter_distance(z_array)
        H = self.results.hubble_parameter(z_array)
        
        return {'H': H, 'DA': DA}

    def get_rs_drag(self):
        """Devuelve el horizonte sonoro en la época de arrastre (drag epoch)."""
        if self.results is None: raise RuntimeError("Modelo no inicializado.")
        return self.results.get_derived_params()['rdrag']

    def get_cmb_power_spectra(self, lmax=2500):
        """Devuelve Cls calculados (TT, EE, BB, TE)."""
        if self.results is None: raise RuntimeError("Modelo no inicializado.")
        
        powers = self.results.get_cmb_power_spectra(self.solver.pars, CMB_unit='muK')
        totCL = powers['total']
        ls = np.arange(totCL.shape[0])
        
        return {
            'l': ls,
            'tt': totCL[:, 0],
            'ee': totCL[:, 1],
            'bb': totCL[:, 2],
            'te': totCL[:, 3]
        }
    
    def get_sigma8(self):
        if self.results is None: raise RuntimeError("Modelo no inicializado.")
        return self.results.get_sigma8()[0]
