"""
Gera uma base FICTÍCIA de eventos de um funil de contratação de cartão em um app.

Nenhum dado real é usado. Os parâmetros abaixo foram escolhidos apenas para
simular um cenário realista de produto digital (taxas de conversão, canais,
plataformas e um teste A/B na etapa de cadastro).

Uso:
    python src/gerar_dados.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEMENTE = 42
N_USUARIOS = 60_000
INICIO = pd.Timestamp("2025-03-03")
DIAS = 28

PASTA_DADOS = Path(__file__).resolve().parents[1] / "dados"

# Probabilidade de avançar de uma etapa para a próxima, por canal de origem
CANAIS = {
    #               peso  viu->iniciou  iniciou->docs  docs->aprovado  aprovado->contratou
    "orgânico":    (0.35, 0.34,         0.58,          0.62,           0.80),
    "push":        (0.25, 0.22,         0.55,          0.60,           0.78),
    "e-mail":      (0.15, 0.18,         0.52,          0.61,           0.76),
    "mídia paga":  (0.25, 0.12,         0.47,          0.55,           0.70),
}
PLATAFORMAS = {"Android": 0.68, "iOS": 0.32}

# Efeito da variante B (cadastro simplificado) na etapa iniciou -> enviou documentos.
# O efeito é maior no Android, onde o formulário antigo era mais longo.
EFEITO_B = {"Android": 1.12, "iOS": 1.03}


def gerar(semente: int = SEMENTE) -> pd.DataFrame:
    rng = np.random.default_rng(semente)

    canais = list(CANAIS)
    pesos_canal = np.array([CANAIS[c][0] for c in canais])
    canal = rng.choice(canais, size=N_USUARIOS, p=pesos_canal / pesos_canal.sum())
    plataforma = rng.choice(list(PLATAFORMAS), size=N_USUARIOS, p=list(PLATAFORMAS.values()))
    grupo = rng.choice(["A", "B"], size=N_USUARIOS, p=[0.5, 0.5])
    data = INICIO + pd.to_timedelta(rng.integers(0, DIAS, size=N_USUARIOS), unit="D")

    p = np.array([CANAIS[c][1:] for c in canal])  # matriz n x 4
    efeito = np.where(grupo == "B", [EFEITO_B[x] for x in plataforma], 1.0)
    p[:, 1] = np.clip(p[:, 1] * efeito, 0, 0.99)

    # Cada etapa só acontece se a anterior aconteceu
    avancos = rng.random((N_USUARIOS, 4)) < p
    alcancou = np.cumprod(avancos, axis=1).astype(bool)

    df = pd.DataFrame(
        {
            "id_usuario": np.arange(1, N_USUARIOS + 1),
            "data_primeira_visita": data.date,
            "canal": canal,
            "plataforma": plataforma,
            "grupo_teste": grupo,
            "viu_oferta": True,
            "iniciou_cadastro": alcancou[:, 0],
            "enviou_documentos": alcancou[:, 1],
            "aprovado_credito": alcancou[:, 2],
            "contratou_cartao": alcancou[:, 3],
        }
    )
    return df


if __name__ == "__main__":
    PASTA_DADOS.mkdir(exist_ok=True)
    base = gerar()
    caminho = PASTA_DADOS / "funil_usuarios.csv"
    base.to_csv(caminho, index=False)
    print(f"{len(base):,} usuários fictícios salvos em {caminho}")
