"""Indicadores calculados a partir das variáveis do IBGE.

Para criar um indicador, acrescente uma linha em PERCENTUAIS ou em VALORES.
O significado de cada código está no dicionário de dados do IBGE.
"""

import pandas as pd

from .tabelas import SETOR

# nome: (variáveis do numerador, variáveis do denominador)
PERCENTUAIS = {
    "pct_agua_rede": (["V00111"], ["V00001"]),
    # Rede geral ou pluvial (V00309) mais fossa ligada à rede (V00310).
    "pct_esgoto_rede": (["V00309", "V00310"], ["V00001"]),
    # Soma também a fossa séptica ou filtro não ligada à rede (V00311).
    "pct_esgoto_rede_ou_fossa": (["V00309", "V00310", "V00311"], ["V00001"]),
    "pct_lixo_coletado": (["V00397"], ["V00001"]),
    "pct_nao_alfabetizados": (["V00901"], ["V00900", "V00901"]),
    "pct_brancos": (["V01317"], ["V0001"]),
    "pct_pretos": (["V01318"], ["V0001"]),
    "pct_amarelos": (["V01319"], ["V0001"]),
    "pct_pardos": (["V01320"], ["V0001"]),
    "pct_indigenas": (["V01321"], ["V0001"]),
    "pct_arborizacao": (["V05031", "V05032", "V05033"], ["V05000"]),
}

# nome: variável copiada sem cálculo
VALORES = {
    "municipio": "NM_MUN",  # vem da malha
    "moradores": "V0001",
    "renda_media_responsavel": "V06004",
    "renda_mediana_responsavel": "V06006",
}


def calcular(df: pd.DataFrame) -> pd.DataFrame:
    """Calcula os indicadores cujas variáveis estão em `df`; pula os demais."""
    saida = df[[SETOR]].copy()
    for nome, variavel in VALORES.items():
        if variavel in df:
            saida[nome] = df[variavel]
    for nome, (num, den) in PERCENTUAIS.items():
        if set(num + den) <= set(df.columns):
            # O IBGE só omite contagens de 1 ou 2, então a parcela que falta quase não pesa.
            # Numerador: basta uma parcela divulgada. Denominador: todas são exigidas.
            numerador = df[num].sum(axis=1, min_count=1)
            denominador = df[den].sum(axis=1, min_count=len(den))
            saida[nome] = (100 * numerador / denominador.where(denominador > 0)).round(2)
    return saida
