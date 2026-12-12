from contextlib import contextmanager
import hashlib
from pathlib import Path
import sqlite3
import sys

if getattr(sys, "frozen", False):
    PASTA_RECURSOS = Path(sys._MEIPASS)
    PASTA_DADOS = Path.home() / "GreenNote" / "database"
else:
    PASTA_RECURSOS = Path(__file__).resolve().parent.parent
    PASTA_DADOS = PASTA_RECURSOS / "database"

CAMINHO_BANCO = PASTA_DADOS / "greennote.db"
CAMINHO_SCHEMA = PASTA_RECURSOS / "database" / "schema.sql"

PERFIS_PADRAO = [
    ("Repositor", "estoque_ver,estoque_mov,produtos_ver,fornecedores"),
    ("Caixa", "vendas,produtos_ver,estoque_ver,clientes,financeiro_receber"),
    ("Prestador de serviços", "servicos,clientes,produtos_ver"),
    ("Financeiro", "financeiro_receber,financeiro_pagar,clientes,fornecedores"),
    (
        "Gerente",
        "vendas,servicos,estoque_ver,estoque_mov,produtos_ver,clientes,fornecedores,financeiro_receber,financeiro_pagar,relatorios",
    ),
]


def gerar_hash_senha(senha):
    return hashlib.sha256(senha.encode("utf-8")).hexdigest()


def conectar_banco():
    CAMINHO_BANCO.parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(CAMINHO_BANCO)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON;")
    return conexao


@contextmanager
def transacao():
    #desfaz se der ruim
    conexao = conectar_banco()
    try:
        cursor = conexao.cursor()
        yield cursor
        conexao.commit()
    except Exception:
        conexao.rollback()
        raise
    finally:
        conexao.close()


def inicializar_banco():
    # inicia com os valores padrões
    sql_schema = CAMINHO_SCHEMA.read_text(encoding="utf-8")
    conexao = conectar_banco()
    try:
        conexao.executescript(sql_schema)
        conexao.execute("PRAGMA foreign_keys = ON;")

        conexao.execute(
            """CREATE TABLE IF NOT EXISTS empresa (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                cnpj TEXT,
                telefone TEXT,
                cidade TEXT,
                criado_em TEXT DEFAULT (datetime('now', 'localtime'))
            )"""
        )

        colunas_cargos = [linha["name"] for linha in conexao.execute("PRAGMA table_info(cargos)").fetchall()]
        if "perfil_id" not in colunas_cargos:
            conexao.execute(
                "ALTER TABLE cargos ADD COLUMN perfil_id INTEGER NULL REFERENCES perfis(id) ON DELETE SET NULL"
            )

        total_perfis = conexao.execute("SELECT COUNT(*) AS total FROM perfis").fetchone()["total"]
        if total_perfis == 0:
            for nome_perfil, permissoes in PERFIS_PADRAO:
                conexao.execute(
                    "INSERT INTO perfis (nome, permissoes, pre_definido) VALUES (?, ?, 1)",
                    (nome_perfil, permissoes),
                )

        conexao.commit()
    finally:
        conexao.close()


def consultar(sql, parametros=()):
    conexao = conectar_banco()
    try:
        linhas = conexao.execute(sql, parametros).fetchall()
        return [dict(linha) for linha in linhas]
    finally:
        conexao.close()


def consultar_um(sql, parametros=()):
    linhas = consultar(sql, parametros)
    return linhas[0] if linhas else None

def buscar_empresa():
    return consultar_um("SELECT * FROM empresa LIMIT 1")

def cadastrar_empresa_inicial(nome_empresa, cnpj, telefone, cidade, nome_admin, login_admin, senha_admin):
    nome_empresa = (nome_empresa or "").strip()
    nome_admin = (nome_admin or "").strip()
    login_admin = (login_admin or "").strip()

    if not nome_empresa:
        raise ValueError("O nome da empresa é obrigatório.")
    if not nome_admin or not login_admin or not (senha_admin and senha_admin.strip()):
        raise ValueError("Preencha o nome, login e senha do administrador.")

    try:
        with transacao() as cursor:
            cursor.execute(
                "INSERT INTO empresa (nome, cnpj, telefone, cidade) VALUES (?, ?, ?, ?)",
                (
                    nome_empresa,
                    cnpj.strip() if cnpj and cnpj.strip() else None,
                    telefone.strip() if telefone and telefone.strip() else None,
                    cidade.strip() if cidade and cidade.strip() else None,
                ),
            )

            cargo = cursor.execute("SELECT id FROM cargos WHERE nome = ?", ("Administrador",)).fetchone()
            if cargo is None:
                cursor.execute(
                    "INSERT INTO cargos (nome, salario_base, perfil_id) VALUES (?, ?, NULL)",
                    ("Administrador", 0.0),
                )
                id_cargo = cursor.lastrowid
            else:
                id_cargo = cargo["id"]

            cursor.execute(
                "INSERT INTO funcionarios (nome, cargo_id, eh_proprietario, login, senha_hash) VALUES (?, ?, 1, ?, ?)",
                (nome_admin, id_cargo, login_admin, gerar_hash_senha(senha_admin.strip())),
            )
    except sqlite3.IntegrityError:
        raise ValueError("Já existe um funcionário cadastrado com este login.")
