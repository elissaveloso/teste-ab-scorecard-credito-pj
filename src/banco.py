"""Funções pequenas para falar com o SQLite."""
import sqlite3
from pathlib import Path

import pandas as pd

import config as C


def conectar(caminho: Path = C.CAMINHO_BANCO) -> sqlite3.Connection:
    con = sqlite3.connect(caminho)
    con.execute("PRAGMA foreign_keys = ON")
    return con


def criar_estrutura(con: sqlite3.Connection) -> None:
    con.executescript((C.PASTA_SQL / "00_schema.sql").read_text(encoding="utf-8"))


def ler_sql(nome_arquivo: str) -> str:
    """Lê um arquivo de sql/analises/ (ex.: '03_aprovacao_por_braco.sql')."""
    return (C.PASTA_SQL / "analises" / nome_arquivo).read_text(encoding="utf-8")


def consultar(con: sqlite3.Connection, nome_arquivo: str, data_base: str | None = None) -> pd.DataFrame:
    """
    Roda uma consulta da pasta sql/analises/.
    Todas aceitam o parâmetro :data_base — se vier vazio, usam a data-base
    gravada na tabela experimento. Isso permite "voltar no tempo" e ver o que
    o teste mostrava num fechamento anterior.
    """
    return pd.read_sql_query(ler_sql(nome_arquivo), con, params={"data_base": data_base})
