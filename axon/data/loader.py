
import pandas as pd
from typing import Dict, Optional, List, Tuple

def normalize_snia_data(df: pd.DataFrame, column_mapping: Dict[str, str]) -> pd.DataFrame:
    """
    Traduce un DataFrame de SNIa arbitrario al formato estándar de AXON.
    
    Parameters
    ----------
    df : pd.DataFrame
        DataFrame original con columnas del usuario.
    column_mapping : dict
        Mapeo { 'nombre_columna_usuario': 'nombre_columna_axon' }.
        Las columnas objetivo AXON requeridas son: 'zHD', 'MU_SH0ES', 'MU_ERR'.
        
    Returns
    -------
    pd.DataFrame normalizado con las columnas requeridas y filtrado (z > 0.01).
    """
    # Renombrar columnas según el mapeo proporcionado
    df_new = df.rename(columns=column_mapping)
    
    required = {'zHD', 'MU_SH0ES', 'MU_ERR'}
    
    # Verificar que tras el renombrado existan las columnas requeridas
    missing = required - set(df_new.columns)
    if missing:
        raise ValueError(
            f"El mapeo de columnas es incompleto o incorrecto. "
            f"Faltan las siguientes columnas objetivo: {missing}\n"
            f"Columnas disponibles tras renombrar: {list(df_new.columns)}"
        )
        
    # Seleccionar solo las columnas necesarias y crear copia
    df_out = df_new[list(required)].copy()
    
    # Limpieza y conversión de tipos
    for col in required:
        df_out[col] = pd.to_numeric(df_out[col], errors='coerce')
        
    df_out = df_out.dropna()
    
    # Filtro estándar z > 0.01 para evitar problemas con logs o distancias muy pequeñas
    df_out = df_out[df_out['zHD'] > 0.01].sort_values('zHD').reset_index(drop=True)
    
    return df_out


def normalize_bao_data(df: pd.DataFrame, column_mapping: Dict[str, str]) -> pd.DataFrame:
    """
    Traduce un DataFrame de BAO arbitrario al formato estándar de AXON.
    
    Parameters
    ----------
    df : pd.DataFrame
        DataFrame original.
    column_mapping : dict
        Mapeo { 'nombre_columna_usuario': 'nombre_columna_axon' }.
        Las columnas objetivo AXON requeridas son: 'z', 'DV_rd', 'DV_rd_err'.
        
    Returns
    -------
    pd.DataFrame normalizado y ordenado por z.
    """
    # Renombrar columnas
    df_new = df.rename(columns=column_mapping)
    
    required = {'z', 'DV_rd', 'DV_rd_err'}
    
    # Verificar existencia
    missing = required - set(df_new.columns)
    if missing:
        raise ValueError(
            f"El mapeo de columnas es incompleto. "
            f"Faltan las columnas objetivo: {missing}"
        )
        
    # Seleccionar y limpiar
    df_out = df_new[list(required)].copy()
    
    for col in required:
        df_out[col] = pd.to_numeric(df_out[col], errors='coerce')
        
    df_out = df_out.dropna().sort_values('z').reset_index(drop=True)
    
    return df_out
