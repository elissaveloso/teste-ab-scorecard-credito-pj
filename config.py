"""
Parâmetros do projeto Teste A/B de Scorecard — Crédito PJ.

Tudo o que é "regra de negócio" fica aqui, num lugar só, para que o restante
do código não tenha números soltos. Todos os valores são FICTÍCIOS e servem
apenas para simular um cenário de estudo.
"""
from datetime import date
from pathlib import Path

# ---------------------------------------------------------------------------
# Caminhos
# ---------------------------------------------------------------------------
RAIZ = Path(__file__).resolve().parent
PASTA_DADOS = RAIZ / "dados"
CAMINHO_BANCO = PASTA_DADOS / "credito_ab.db"
PASTA_SQL = RAIZ / "sql"
PASTA_IMAGENS = RAIZ / "imagens"
PASTA_RELATORIOS = RAIZ / "relatorios"

# ---------------------------------------------------------------------------
# Reprodutibilidade
# ---------------------------------------------------------------------------
SEMENTE = 2026  # mesma semente = mesma base sempre

# ---------------------------------------------------------------------------
# Linha do tempo do estudo
# ---------------------------------------------------------------------------
# Amostra histórica usada para desenvolver os dois scorecards
DEV_INICIO = date(2023, 9, 1)
DEV_FIM = date(2024, 8, 31)
QTD_DEV = 40_000

# Mês de calibração: propostas pontuadas em "modo sombra" (sem decidir nada)
# para achar o corte do v2 que aprova a mesma proporção que o v1
CALIBRACAO_INICIO = date(2025, 8, 1)
CALIBRACAO_FIM = date(2025, 8, 31)
QTD_CALIBRACAO = 5_000

# Período em que o teste A/B ficou no ar (12 safras)
TESTE_INICIO = date(2025, 9, 1)
TESTE_FIM = date(2026, 8, 31)
PROPOSTAS_POR_MES = 5_600
PCT_RECORRENTES = 0.05  # empresas que pedem crédito de novo dentro do teste

# Data-base: "hoje" na história do projeto (último fechamento de desempenho)
DATA_BASE = date(2026, 11, 30)

# ---------------------------------------------------------------------------
# Desenho do experimento
# ---------------------------------------------------------------------------
NOME_EXPERIMENTO = "AB-SCORE-PJ-01"
PCT_DESAFIANTE = 20          # % das empresas que vão para o scorecard v2
SAL_RANDOMIZACAO = "AB-SCORE-PJ-01"  # "sal" do hash: muda a cada experimento
BRACO_CAMPEAO = "CAMPEAO"
BRACO_DESAFIANTE = "DESAFIANTE"

# Métrica primária: Ever 90 MOB 6 = atingiu 90+ dias de atraso em algum
# momento dos 6 primeiros meses do contrato
MOB_MATURACAO = 6
DIAS_ATRASO_MAU = 90

# Leitura antecipada (sai antes de a safra maturar)
DIAS_ATRASO_FPD = 30  # FPD30: primeira parcela com 30+ dias de atraso

# Testes estatísticos
ALFA = 0.05
PODER = 0.80
MDE_PP = 1.0                 # menor efeito que vale detectar (pontos percentuais)
TAXA_MAU_REFERENCIA = 0.056  # taxa de maus do v1 aprovado na validação do desenvolvimento
LIMIAR_SRM_P = 0.001         # p-valor abaixo disso = alarme de divisão desbalanceada
LIMIAR_SMD = 0.10            # diferença padronizada máxima aceitável nas covariáveis

# Guardrails (limites que o desafiante não pode romper)
GUARDRAIL_APROVACAO_PP = 2.0     # diferença máxima de aprovação (p.p.)
GUARDRAIL_TICKET_PCT = 10.0      # diferença máxima de ticket médio (%)
GUARDRAIL_MIX_PORTE_PP = 5.0     # mudança máxima na participação de cada porte (p.p.)
LIMIAR_PSI_ATENCAO = 0.10
LIMIAR_PSI_CRITICO = 0.25

# ---------------------------------------------------------------------------
# Scorecard (escala de pontos)
# ---------------------------------------------------------------------------
PDO = 50                 # pontos para dobrar a chance (odds) de ser bom pagador
SCORE_REFERENCIA = 600   # pontuação que corresponde à odds de referência
ODDS_REFERENCIA = 30     # 30 bons para cada 1 mau
SCORE_MIN, SCORE_MAX = 0, 1000
QTD_FAIXAS_WOE = 5       # número de faixas por variável numérica

VARIAVEIS_V1 = [
    "idade_empresa_meses", "porte", "setor", "faturamento_mensal",
    "restricoes_bureau", "consultas_90d", "endividamento_pct", "socio_com_restricao",
]
# v2 = tudo do v1 + dados transacionais (recebimentos via Pix/cartão)
VARIAVEIS_V2 = VARIAVEIS_V1 + ["regularidade_recebimentos", "tendencia_faturamento_6m"]

# ---------------------------------------------------------------------------
# Política de crédito (IGUAL nos dois braços — só o score muda)
# ---------------------------------------------------------------------------
IDADE_MINIMA_MESES = 6
MAX_RESTRICOES_BUREAU = 3
CORTE_V1 = 510   # corte da política vigente (campeão)
# O corte do v2 é calculado na calibração e salvo na tabela "experimento"

# Faixas de risco pelo score do braço: (nome, score mínimo, multiplicador de
# limite sobre o faturamento mensal, taxa de juros ao mês, % que contrata)
FAIXAS = [
    ("A", 600, 1.5, 0.019, 0.93),
    ("B", 570, 1.2, 0.024, 0.91),
    ("C", 540, 1.0, 0.029, 0.89),
    ("D", 0,   0.7, 0.035, 0.85),  # do corte até 539
]

# ---------------------------------------------------------------------------
# Premissas financeiras (para o resultado projetado)
# ---------------------------------------------------------------------------
CUSTO_FUNDING_AM = 0.011  # custo de captação ao mês
LGD = 0.70                # perda dado o default (sem garantia)
