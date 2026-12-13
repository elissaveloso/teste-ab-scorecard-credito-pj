-- =====================================================================
-- Teste A/B de Scorecard — Crédito PJ
-- Estrutura do banco (SQLite). Dados 100% fictícios.
--
-- Fluxo:  empresas -> propostas -> scores (v1 e v2 para todos)
--                                -> decisoes (só o score do braço decide)
--                                -> contratos -> desempenho_mensal
-- =====================================================================
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS desempenho_mensal;
DROP TABLE IF EXISTS contratos;
DROP TABLE IF EXISTS decisoes;
DROP TABLE IF EXISTS scores;
DROP TABLE IF EXISTS propostas;
DROP TABLE IF EXISTS atribuicao;
DROP TABLE IF EXISTS empresas;
DROP TABLE IF EXISTS scorecard_pontos;
DROP TABLE IF EXISTS base_desenvolvimento;
DROP TABLE IF EXISTS politica_faixas;
DROP TABLE IF EXISTS experimento;

-- Parâmetros do experimento (uma linha por teste)
CREATE TABLE experimento (
    id_experimento             TEXT PRIMARY KEY,
    data_inicio                TEXT NOT NULL,
    data_fim                   TEXT NOT NULL,
    data_base                  TEXT NOT NULL,   -- último fechamento de desempenho
    pct_desafiante             INTEGER NOT NULL,
    sal_randomizacao           TEXT NOT NULL,
    corte_v1                   INTEGER NOT NULL,
    corte_v2                   INTEGER NOT NULL,
    taxa_aprov_calibracao_v1   REAL,
    taxa_aprov_calibracao_v2   REAL,
    mob_maturacao              INTEGER NOT NULL,
    dias_atraso_mau            INTEGER NOT NULL
);

-- Faixas de risco de cada versão do score (limite e taxa iguais por faixa;
-- os pontos de corte do v2 foram calibrados para manter o mesmo mix de faixas)
CREATE TABLE politica_faixas (
    versao        TEXT NOT NULL,
    faixa         TEXT NOT NULL,
    score_min     INTEGER NOT NULL,
    mult_limite   REAL NOT NULL,      -- limite = multiplicador x faturamento mensal
    taxa_am       REAL NOT NULL,
    pct_contrata  REAL NOT NULL,      -- premissa de conversão usada na simulação
    PRIMARY KEY (versao, faixa)
);

-- Cadastro fixo da empresa
CREATE TABLE empresas (
    id_empresa  TEXT PRIMARY KEY,
    porte       TEXT NOT NULL CHECK (porte IN ('MEI', 'ME', 'EPP')),
    setor       TEXT NOT NULL,
    regiao      TEXT NOT NULL
);

-- Braço sorteado para cada empresa (o sorteio é por empresa, não por proposta)
CREATE TABLE atribuicao (
    id_empresa      TEXT PRIMARY KEY REFERENCES empresas(id_empresa),
    id_experimento  TEXT NOT NULL REFERENCES experimento(id_experimento),
    grupo_teste     TEXT NOT NULL CHECK (grupo_teste IN ('CAMPEAO', 'DESAFIANTE'))
);

-- Pedido de crédito com a foto da empresa no dia do pedido
CREATE TABLE propostas (
    id_proposta                TEXT PRIMARY KEY,
    id_empresa                 TEXT NOT NULL REFERENCES empresas(id_empresa),
    data_proposta              TEXT NOT NULL,
    mes_proposta               TEXT NOT NULL,   -- AAAA-MM
    idade_empresa_meses        INTEGER,
    faturamento_mensal         REAL,
    restricoes_bureau          INTEGER,
    consultas_90d              INTEGER,
    endividamento_pct          REAL,
    socio_com_restricao        INTEGER,
    regularidade_recebimentos  REAL,            -- dado transacional (só o v2 usa)
    tendencia_faturamento_6m   REAL,            -- dado transacional (só o v2 usa)
    valor_solicitado           REAL,
    prazo_meses                INTEGER
);

-- Os dois scores, calculados para todas as propostas ("modo sombra")
CREATE TABLE scores (
    id_proposta  TEXT PRIMARY KEY REFERENCES propostas(id_proposta),
    score_v1     INTEGER NOT NULL,
    score_v2     INTEGER NOT NULL
);

-- O que a esteira decidiu
CREATE TABLE decisoes (
    id_proposta        TEXT PRIMARY KEY REFERENCES propostas(id_proposta),
    grupo_teste        TEXT NOT NULL,
    score_versao       TEXT NOT NULL,       -- v1 no campeão, v2 no desafiante
    score_decisao      INTEGER NOT NULL,
    corte_aplicado     INTEGER NOT NULL,
    decisao            TEXT NOT NULL CHECK (decisao IN ('APROVADO', 'REPROVADO')),
    motivo_reprovacao  TEXT,
    faixa_risco        TEXT,
    valor_aprovado     REAL,
    taxa_am            REAL,
    contratou          INTEGER NOT NULL
);

CREATE TABLE contratos (
    id_contrato      TEXT PRIMARY KEY,
    id_proposta      TEXT NOT NULL UNIQUE REFERENCES propostas(id_proposta),
    data_liberacao   TEXT NOT NULL,
    safra            TEXT NOT NULL,          -- AAAA-MM da liberação
    valor_liberado   REAL NOT NULL,
    taxa_am          REAL NOT NULL,
    prazo_meses      INTEGER NOT NULL
);

-- Fechamento mensal: uma linha por contrato por mês de vida (MOB)
CREATE TABLE desempenho_mensal (
    id_contrato    TEXT NOT NULL REFERENCES contratos(id_contrato),
    mob            INTEGER NOT NULL,
    data_ref       TEXT NOT NULL,
    dias_atraso    INTEGER NOT NULL,
    saldo_devedor  REAL NOT NULL,
    PRIMARY KEY (id_contrato, mob)
);

-- Tabela de pontos dos scorecards (para auditoria e documentação)
CREATE TABLE scorecard_pontos (
    versao       TEXT NOT NULL,
    variavel     TEXT NOT NULL,
    faixa        TEXT NOT NULL,
    qtd          INTEGER,
    taxa_mau     REAL,
    woe          REAL,
    iv_parcial   REAL,
    pontos       REAL,
    PRIMARY KEY (versao, variavel, faixa)
);

-- Amostra de desenvolvimento com os scores (base para o PSI)
CREATE TABLE base_desenvolvimento (
    id_empresa  TEXT PRIMARY KEY,
    amostra     TEXT NOT NULL CHECK (amostra IN ('treino', 'validacao')),
    score_v1    INTEGER,
    score_v2    INTEGER,
    mau         INTEGER
);

CREATE INDEX ix_propostas_empresa ON propostas(id_empresa);
CREATE INDEX ix_propostas_data ON propostas(data_proposta);
CREATE INDEX ix_decisoes_grupo ON decisoes(grupo_teste, decisao);
CREATE INDEX ix_contratos_safra ON contratos(safra);
CREATE INDEX ix_desempenho_ref ON desempenho_mensal(data_ref);
