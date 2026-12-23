"""
Análise do funil de contratação de cartão e do teste A/B de cadastro simplificado.

Etapas:
  1. Conversão etapa a etapa e onde está a maior perda
  2. Conversão por canal de origem
  3. Checagem de qualidade do teste (Sample Ratio Mismatch)
  4. Resultado do teste A/B com intervalo de confiança e por plataforma
  5. Tamanho de amostra necessário para o próximo teste

Uso:
    python src/analise.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

RAIZ = Path(__file__).resolve().parents[1]
ETAPAS = ["viu_oferta", "iniciou_cadastro", "enviou_documentos", "aprovado_credito", "contratou_cartao"]
NOMES = {
    "viu_oferta": "Viu a oferta",
    "iniciou_cadastro": "Iniciou cadastro",
    "enviou_documentos": "Enviou documentos",
    "aprovado_credito": "Aprovado no crédito",
    "contratou_cartao": "Contratou o cartão",
}
COR_A, COR_B, COR_NEUTRA = "#9aa5b1", "#2a6f97", "#2a6f97"


# ---------------------------------------------------------------- funil
def funil(df: pd.DataFrame) -> pd.DataFrame:
    total = df[ETAPAS].sum()
    tabela = pd.DataFrame({"usuarios": total})
    tabela["conv_etapa_anterior"] = tabela["usuarios"] / tabela["usuarios"].shift(1)
    tabela["conv_acumulada"] = tabela["usuarios"] / tabela["usuarios"].iloc[0]
    tabela.index = [NOMES[e] for e in tabela.index]
    return tabela


def funil_por(df: pd.DataFrame, coluna: str) -> pd.DataFrame:
    g = df.groupby(coluna)[ETAPAS].sum()
    conv = g[ETAPAS[1:]].div(g[ETAPAS[:-1]].values)
    conv.columns = [f"{NOMES[a]} → {NOMES[b]}" for a, b in zip(ETAPAS[:-1], ETAPAS[1:])]
    conv["conversao_total"] = g["contratou_cartao"] / g["viu_oferta"]
    conv["usuarios"] = g["viu_oferta"]
    return conv.sort_values("conversao_total", ascending=False)


# ---------------------------------------------------------------- teste A/B
def checar_srm(df: pd.DataFrame) -> float:
    """Teste qui-quadrado: a divisão entre A e B ficou perto de 50/50?"""
    contagem = df["grupo_teste"].value_counts().reindex(["A", "B"])
    esperado = [contagem.sum() / 2] * 2
    return stats.chisquare(contagem, esperado).pvalue


def teste_proporcoes(x_a, n_a, x_b, n_b, alfa=0.05) -> dict:
    """Teste z para diferença de proporções + IC da diferença."""
    p_a, p_b = x_a / n_a, x_b / n_b
    p_pool = (x_a + x_b) / (n_a + n_b)
    erro_pool = np.sqrt(p_pool * (1 - p_pool) * (1 / n_a + 1 / n_b))
    z = (p_b - p_a) / erro_pool
    p_valor = 2 * (1 - stats.norm.cdf(abs(z)))
    erro = np.sqrt(p_a * (1 - p_a) / n_a + p_b * (1 - p_b) / n_b)
    z_crit = stats.norm.ppf(1 - alfa / 2)
    dif = p_b - p_a
    return {
        "conv_A": p_a,
        "conv_B": p_b,
        "diferenca_pp": dif * 100,
        "ic_inf_pp": (dif - z_crit * erro) * 100,
        "ic_sup_pp": (dif + z_crit * erro) * 100,
        "lift_relativo": dif / p_a,
        "p_valor": p_valor,
        "n_A": n_a,
        "n_B": n_b,
    }


def resultado_ab(df: pd.DataFrame, filtro=None) -> dict:
    base = df[df["iniciou_cadastro"]]  # o teste muda a tela de cadastro
    if filtro is not None:
        base = base[filtro(base)]
    a = base[base["grupo_teste"] == "A"]["enviou_documentos"]
    b = base[base["grupo_teste"] == "B"]["enviou_documentos"]
    return teste_proporcoes(a.sum(), len(a), b.sum(), len(b))


def tamanho_amostra(p_base, mde_relativo, alfa=0.05, poder=0.8) -> int:
    """Usuários por grupo para detectar um lift relativo de `mde_relativo`."""
    p_novo = p_base * (1 + mde_relativo)
    z_a = stats.norm.ppf(1 - alfa / 2)
    z_b = stats.norm.ppf(poder)
    p_medio = (p_base + p_novo) / 2
    n = (z_a * np.sqrt(2 * p_medio * (1 - p_medio)) + z_b * np.sqrt(p_base * (1 - p_base) + p_novo * (1 - p_novo))) ** 2 / (p_novo - p_base) ** 2
    return int(np.ceil(n))


# ---------------------------------------------------------------- gráficos
def grafico_funil(tabela: pd.DataFrame, caminho: Path):
    fig, ax = plt.subplots(figsize=(8, 4.2))
    y = np.arange(len(tabela))[::-1]
    ax.barh(y, tabela["usuarios"], color=COR_NEUTRA)
    for yi, (nome, linha) in zip(y, tabela.iterrows()):
        texto = f"{linha['usuarios']:,.0f}".replace(",", ".")
        if not np.isnan(linha["conv_etapa_anterior"]):
            texto += f"  ({linha['conv_etapa_anterior']:.0%} da etapa anterior)"
        ax.text(linha["usuarios"] + 600, yi, texto, va="center", fontsize=9)
    ax.set_yticks(y, tabela.index)
    ax.set_xlim(0, tabela["usuarios"].max() * 1.55)
    ax.set_xlabel("Usuários")
    ax.set_title("Funil de contratação do cartão (dados fictícios)", loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(caminho, dpi=150)
    plt.close(fig)


def grafico_canais(conv: pd.DataFrame, caminho: Path):
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.bar(conv.index, conv["conversao_total"] * 100, color=COR_NEUTRA)
    for i, v in enumerate(conv["conversao_total"] * 100):
        ax.text(i, v + 0.15, f"{v:.1f}%".replace(".", ","), ha="center", fontsize=9)
    ax.set_ylabel("Conversão total (%)")
    ax.set_title("Conversão de visita em cartão contratado, por canal", loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(caminho, dpi=150)
    plt.close(fig)


def grafico_ab(resultados: dict, caminho: Path):
    fig, ax = plt.subplots(figsize=(7, 3.2))
    nomes = list(resultados)
    y = np.arange(len(nomes))[::-1]
    for yi, nome in zip(y, nomes):
        r = resultados[nome]
        cor = COR_B if r["p_valor"] < 0.05 else COR_A
        ax.plot([r["ic_inf_pp"], r["ic_sup_pp"]], [yi, yi], color=cor, lw=3)
        ax.plot(r["diferenca_pp"], yi, "o", color=cor, ms=8)
        p_txt = "p < 0,001" if r["p_valor"] < 0.001 else f"p = {r['p_valor']:.3f}".replace(".", ",")
        dif_txt = f"{r['diferenca_pp']:+.1f}".replace(".", ",")
        ax.text(r["ic_sup_pp"] + 0.2, yi, f"{dif_txt} p.p.  ({p_txt})", va="center", fontsize=9)
    ax.axvline(0, color="#444", lw=1, ls="--")
    ax.set_yticks(y, nomes)
    ax.set_xlabel("Diferença B − A no envio de documentos (pontos percentuais, IC 95%)")
    ax.set_title("Teste A/B: cadastro simplificado", loc="left")
    ax.set_xlim(min(r["ic_inf_pp"] for r in resultados.values()) - 1, max(r["ic_sup_pp"] for r in resultados.values()) + 5)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(caminho, dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- execução
def main():
    df = pd.read_csv(RAIZ / "dados" / "funil_usuarios.csv")
    figuras = RAIZ / "figuras"
    figuras.mkdir(exist_ok=True)

    print("\n=== 1. Funil geral ===")
    tab = funil(df)
    print(tab.to_string(formatters={"usuarios": "{:,.0f}".format, "conv_etapa_anterior": "{:.1%}".format, "conv_acumulada": "{:.2%}".format}))
    grafico_funil(tab, figuras / "funil.png")

    print("\n=== 2. Conversão por canal ===")
    conv_canal = funil_por(df, "canal")
    print(conv_canal.round(3).to_string())
    grafico_canais(conv_canal, figuras / "conversao_por_canal.png")

    print("\n=== 3. Qualidade do teste (SRM) ===")
    p_srm = checar_srm(df)
    print(f"p-valor do teste de divisão 50/50: {p_srm:.3f} -> {'OK' if p_srm > 0.01 else 'ATENÇÃO: divisão desbalanceada'}")

    print("\n=== 4. Resultado do teste A/B (iniciou cadastro -> enviou documentos) ===")
    resultados = {
        "Todos": resultado_ab(df),
        "Android": resultado_ab(df, lambda d: d["plataforma"] == "Android"),
        "iOS": resultado_ab(df, lambda d: d["plataforma"] == "iOS"),
    }
    print(pd.DataFrame(resultados).T.round(4).to_string())
    grafico_ab(resultados, figuras / "teste_ab.png")

    # Impacto estimado no fim do funil
    geral = resultados["Todos"]
    iniciaram_mes = df["iniciou_cadastro"].sum()
    docs_extra = iniciaram_mes * (geral["conv_B"] - geral["conv_A"])
    taxa_pos_docs = df[df["enviou_documentos"]]["contratou_cartao"].mean()
    print(f"\nCartões extras por mês se B for para 100% da base: ~{docs_extra * taxa_pos_docs:,.0f}")

    print("\n=== 5. Tamanho de amostra para o próximo teste ===")
    p_base = df[df["iniciou_cadastro"]]["enviou_documentos"].mean()
    for mde in (0.03, 0.05, 0.10):
        print(f"Lift relativo de {mde:.0%}: {tamanho_amostra(p_base, mde):,} usuários por grupo")


if __name__ == "__main__":
    main()
