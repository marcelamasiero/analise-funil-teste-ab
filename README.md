# Funil e teste A/B de contratação de cartão em app

> Projeto de portfólio com **dados fictícios**, gerados pelo próprio código. Nenhum número aqui vem de empresa real.

## A pergunta de negócio

Um app oferece um cartão de crédito. Muita gente vê a oferta, pouca gente sai com o cartão. O time quer saber:

1. **Em que etapa o cliente desiste?**
2. **Algum canal de origem traz clientes melhores?**
3. **A nova tela de cadastro, mais curta, aumenta o envio de documentos?** E vale para todo mundo ou só para parte dos clientes?

## Os dados

`src/gerar_dados.py` cria 60 mil usuários fictícios em 4 semanas, com canal de origem (orgânico, push, e-mail, mídia paga), plataforma (Android, iOS), grupo do teste (A = cadastro atual, B = cadastro simplificado) e as etapas do funil:

`viu a oferta → iniciou cadastro → enviou documentos → aprovado no crédito → contratou o cartão`

## O que a análise encontrou

### 1. A maior perda está logo no começo

![Funil](figuras/funil.png)

De cada 100 pessoas que veem a oferta, só 23 começam o cadastro, e 6,4 terminam com o cartão. **A primeira etapa concentra a perda**, então é ali que vale testar mensagem, posição da oferta e benefício comunicado. A segunda maior perda é no envio de documentos (42% de quem começa não envia), que é a etapa do teste A/B.

### 2. O canal muda muito a conversão

![Conversão por canal](figuras/conversao_por_canal.png)

Quem chega pelo orgânico converte **4 vezes mais** do que quem vem de mídia paga (10,4% contra 2,4%), e perde menos em todas as etapas. Antes de aumentar a verba de mídia, vale olhar o custo por cartão contratado de cada canal, e não só o custo por clique.

### 3. O teste A/B: o cadastro simplificado funciona, mas não igual para todos

Antes de ler o resultado, conferi se a divisão entre A e B ficou equilibrada (teste de *Sample Ratio Mismatch*: p = 0,41, sem problema).

![Teste A/B](figuras/teste_ab.png)

| Público | A (atual) | B (simplificado) | Diferença | IC 95% | p-valor |
|---|---|---|---|---|---|
| Todos | 55,4% | 60,8% | **+5,4 p.p.** | +3,8 a +7,0 | < 0,001 |
| Android | 55,0% | 62,4% | **+7,4 p.p.** | +5,4 a +9,4 | < 0,001 |
| iOS | 56,2% | 57,4% | +1,3 p.p. | −1,6 a +4,2 | 0,39 |

**Leitura para o negócio:**

- O cadastro simplificado aumenta o envio de documentos em cerca de 10% (relativo). Levando para 100% da base, são **cerca de 360 cartões a mais por mês** em relação a manter só a versão atual.
- O ganho vem quase todo do **Android**. No iOS não dá para afirmar que houve efeito, então a recomendação é lançar no Android e investigar a jornada do iOS antes de novos testes.

### 4. Planejando o próximo teste

Quantos usuários por grupo são necessários para enxergar um efeito, com 95% de confiança e 80% de poder:

| Efeito que se quer detectar (lift relativo) | Usuários por grupo |
|---|---|
| 3% | 12.534 |
| 5% | 4.492 |
| 10% | 1.109 |

Isso evita encerrar um teste cedo demais ou deixar rodando um teste que nunca vai ter amostra suficiente.

## Métodos

- Funil etapa a etapa e por segmento (pandas)
- Teste de *Sample Ratio Mismatch* (qui-quadrado)
- Teste z para diferença de proporções, com intervalo de confiança de 95%
- Leitura por segmento (plataforma)
- Cálculo de tamanho de amostra

## Como rodar

```bash
pip install -r requirements.txt
python src/gerar_dados.py   # cria dados/funil_usuarios.csv
python src/analise.py       # imprime os resultados e salva os gráficos em figuras/
```

## Estrutura

```
├── dados/funil_usuarios.csv   # base fictícia gerada
├── figuras/                   # gráficos usados neste README
└── src/
    ├── gerar_dados.py         # simulação dos dados
    └── analise.py             # funil, teste A/B e tamanho de amostra
```

---
Feito por [Marcela Masiero](https://github.com/marcelamasiero) · [LinkedIn](https://www.linkedin.com/in/marcelacmasiero)
