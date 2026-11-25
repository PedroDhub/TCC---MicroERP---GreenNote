import sqlite3
from src.auditoria import registrar_acao
from src.db import consultar, consultar_um, gerar_hash_senha, transacao

MODULOS_PERMISSOES = [
    ("vendas", "Vendas (registrar vendas)"),
    ("servicos", "Serviços (registrar e consultar serviços)"),
    ("estoque_ver", "Estoque — Consultar saldos e movimentações"),
    ("estoque_mov", "Estoque — Registrar entradas e saídas"),
    ("produtos_ver", "Produtos — Consultar catálogo"),
    ("produtos_ger", "Produtos — Cadastrar, editar e excluir"),
    ("clientes", "Clientes — Consultar e gerenciar"),
    ("fornecedores", "Fornecedores — Consultar e gerenciar"),
    ("financeiro_receber", "Financeiro — Contas a Receber"),
    ("financeiro_pagar", "Financeiro — Contas a Pagar"),
    ("relatorios", "Relatórios Gerenciais e Fluxo de Caixa"),
]



# Fornecedores

def listar_fornecedores():
    return consultar("SELECT * FROM fornecedores ORDER BY nome")


def buscar_fornecedor(id_fornecedor):
    return consultar_um("SELECT * FROM fornecedores WHERE id = ?", (id_fornecedor,))


def criar_fornecedor(nome, cidade=None, contato=None, usuario=None):
    nome = (nome or "").strip()
    if not nome:
        raise ValueError("Nome do fornecedor é obrigatório.")
    cidade = cidade.strip() if cidade and cidade.strip() else None
    contato = contato.strip() if contato and contato.strip() else None

    with transacao() as cursor:
        cursor.execute(
            "INSERT INTO fornecedores (nome, cidade, contato) VALUES (?, ?, ?)",
            (nome, cidade, contato),
        )
        id_fornecedor = cursor.lastrowid
        registrar_acao(cursor, usuario, "Cadastrou fornecedor", nome)
    return id_fornecedor


def atualizar_fornecedor(id_fornecedor, nome, cidade=None, contato=None, usuario=None):
    nome = (nome or "").strip()
    if not nome:
        raise ValueError("Nome do fornecedor é obrigatório.")
    cidade = cidade.strip() if cidade and cidade.strip() else None
    contato = contato.strip() if contato and contato.strip() else None

    with transacao() as cursor:
        cursor.execute(
            "UPDATE fornecedores SET nome = ?, cidade = ?, contato = ? WHERE id = ?",
            (nome, cidade, contato, id_fornecedor),
        )
        registrar_acao(cursor, usuario, "Editou fornecedor", nome)


def excluir_fornecedor(id_fornecedor, usuario=None):
    fornecedor = buscar_fornecedor(id_fornecedor)
    if not fornecedor:
        raise ValueError("Fornecedor não encontrado.")
    try:
        with transacao() as cursor:
            cursor.execute("DELETE FROM fornecedores WHERE id = ?", (id_fornecedor,))
            registrar_acao(cursor, usuario, "Excluiu fornecedor", fornecedor["nome"])
    except sqlite3.IntegrityError:
        raise ValueError("Não é possível excluir este fornecedor pois existem produtos ou contas vinculados a ele.")

# Produtos

def listar_produtos():
    return consultar(
        """SELECT p.*, f.nome AS fornecedor_nome
           FROM produtos p
           JOIN fornecedores f ON f.id = p.fornecedor_id
           ORDER BY p.nome"""
    )


def listar_estoque_baixo():
    return consultar(
        """SELECT p.*, f.nome AS fornecedor_nome
           FROM produtos p
           JOIN fornecedores f ON f.id = p.fornecedor_id
           WHERE p.estoque_atual < p.estoque_minimo
           ORDER BY p.nome"""
    )


def buscar_produto(id_produto):
    return consultar_um(
        """SELECT p.*, f.nome AS fornecedor_nome
           FROM produtos p
           JOIN fornecedores f ON f.id = p.fornecedor_id
           WHERE p.id = ?""",
        (id_produto,),
    )


def criar_produto(
    nome,
    id_fornecedor,
    preco_custo,
    preco_venda,
    estoque_inicial=0,
    estoque_minimo=0,
    marca=None,
    descricao=None,
    usuario=None,
):
    nome = (nome or "").strip()
    if not nome:
        raise ValueError("Nome do produto é obrigatório.")
    if id_fornecedor is None:
        raise ValueError("Selecione um fornecedor obrigatório para o produto.")
    if preco_custo < 0 or preco_venda < 0:
        raise ValueError("Preços não podem ser negativos.")

    descricao = descricao.strip() if descricao and descricao.strip() else None
    marca = marca.strip() if marca and marca.strip() else None

    with transacao() as cursor:
        cursor.execute(
            """INSERT INTO produtos
               (nome, descricao, marca, fornecedor_id, preco_custo, preco_venda, estoque_atual, estoque_minimo)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (nome, descricao, marca, id_fornecedor, preco_custo, preco_venda, estoque_inicial, estoque_minimo),
        )
        id_produto = cursor.lastrowid
        registrar_acao(cursor, usuario, "Cadastrou produto", nome, estoque_inicial)
    return id_produto


def atualizar_produto(
    id_produto,
    nome,
    id_fornecedor,
    preco_custo,
    preco_venda,
    estoque_minimo,
    marca=None,
    descricao=None,
    usuario=None,
):
    nome = (nome or "").strip()
    if not nome:
        raise ValueError("Nome do produto é obrigatório.")
    if id_fornecedor is None:
        raise ValueError("Selecione um fornecedor obrigatório para o produto.")
    if preco_custo < 0 or preco_venda < 0:
        raise ValueError("Preços não podem ser negativos.")

    descricao = descricao.strip() if descricao and descricao.strip() else None
    marca = marca.strip() if marca and marca.strip() else None

    with transacao() as cursor:
        cursor.execute(
            """UPDATE produtos
               SET nome = ?, descricao = ?, marca = ?, fornecedor_id = ?,
                   preco_custo = ?, preco_venda = ?, estoque_minimo = ?
               WHERE id = ?""",
            (nome, descricao, marca, id_fornecedor, preco_custo, preco_venda, estoque_minimo, id_produto),
        )
        registrar_acao(cursor, usuario, "Editou produto", nome)


def excluir_produto(id_produto, usuario=None):
    produto = buscar_produto(id_produto)
    if not produto:
        raise ValueError("Produto não encontrado.")
    try:
        with transacao() as cursor:
            cursor.execute("DELETE FROM produtos WHERE id = ?", (id_produto,))
            registrar_acao(cursor, usuario, "Excluiu produto", produto["nome"])
    except sqlite3.IntegrityError:
        raise ValueError("Não é possível excluir este produto pois ele já possui vendas ou movimentações de estoque.")


# Clientes

def listar_clientes():
    return consultar("SELECT * FROM clientes ORDER BY nome")


def buscar_cliente(id_cliente):
    return consultar_um("SELECT * FROM clientes WHERE id = ?", (id_cliente,))


def criar_cliente(nome, telefone=None, usuario=None):
    nome = (nome or "").strip()
    if not nome:
        raise ValueError("Nome do cliente é obrigatório.")
    telefone = telefone.strip() if telefone and telefone.strip() else None

    with transacao() as cursor:
        cursor.execute("INSERT INTO clientes (nome, telefone) VALUES (?, ?)", (nome, telefone))
        id_cliente = cursor.lastrowid
        registrar_acao(cursor, usuario, "Cadastrou cliente", nome)
    return id_cliente


def atualizar_cliente(id_cliente, nome, telefone=None, usuario=None):
    nome = (nome or "").strip()
    if not nome:
        raise ValueError("Nome do cliente é obrigatório.")
    telefone = telefone.strip() if telefone and telefone.strip() else None

    with transacao() as cursor:
        cursor.execute("UPDATE clientes SET nome = ?, telefone = ? WHERE id = ?", (nome, telefone, id_cliente))
        registrar_acao(cursor, usuario, "Editou cliente", nome)


def excluir_cliente(id_cliente, usuario=None):
    cliente = buscar_cliente(id_cliente)
    if not cliente:
        raise ValueError("Cliente não encontrado.")
    try:
        with transacao() as cursor:
            cursor.execute("DELETE FROM clientes WHERE id = ?", (id_cliente,))
            registrar_acao(cursor, usuario, "Excluiu cliente", cliente["nome"])
    except sqlite3.IntegrityError:
        raise ValueError("Não é possível excluir este cliente pois existem vendas ou contas a receber vinculadas a ele.")


# Perfis de acesso

def listar_perfis():
    return consultar("SELECT * FROM perfis ORDER BY pre_definido DESC, nome")


def buscar_perfil(id_perfil):
    return consultar_um("SELECT * FROM perfis WHERE id = ?", (id_perfil,))


def criar_perfil(nome, permissoes, usuario=None):
    nome = (nome or "").strip()
    if not nome:
        raise ValueError("Nome do perfil é obrigatório.")
    if not permissoes:
        raise ValueError("Selecione pelo menos um módulo para o perfil de acesso.")

    try:
        with transacao() as cursor:
            cursor.execute(
                "INSERT INTO perfis (nome, permissoes, pre_definido) VALUES (?, ?, 0)",
                (nome, ",".join(permissoes)),
            )
            id_perfil = cursor.lastrowid
            registrar_acao(cursor, usuario, "Criou perfil de acesso", nome)
        return id_perfil
    except sqlite3.IntegrityError:
        raise ValueError("Já existe um perfil de acesso com este nome.")


def atualizar_perfil(id_perfil, nome, permissoes, usuario=None):
    nome = (nome or "").strip()
    if not nome:
        raise ValueError("Nome do perfil é obrigatório.")
    if not permissoes:
        raise ValueError("Selecione pelo menos um módulo para o perfil de acesso.")

    try:
        with transacao() as cursor:
            cursor.execute(
                "UPDATE perfis SET nome = ?, permissoes = ? WHERE id = ?",
                (nome, ",".join(permissoes), id_perfil),
            )
            registrar_acao(cursor, usuario, "Editou perfil de acesso", nome)
    except sqlite3.IntegrityError:
        raise ValueError("Já existe outro perfil de acesso com este nome.")


def excluir_perfil(id_perfil, usuario=None):
    perfil = buscar_perfil(id_perfil)
    if not perfil:
        raise ValueError("Perfil não encontrado.")

    cargo_vinculado = consultar_um("SELECT id FROM cargos WHERE perfil_id = ? LIMIT 1", (id_perfil,))
    if cargo_vinculado:
        raise ValueError("Não é possível excluir este perfil pois existe pelo menos um cargo vinculado a ele.")

    with transacao() as cursor:
        cursor.execute("DELETE FROM perfis WHERE id = ?", (id_perfil,))
        registrar_acao(cursor, usuario, "Excluiu perfil de acesso", perfil["nome"])


# Cargos

def autenticar_usuario(login, senha):
    login = (login or "").strip()
    if not login or not senha:
        return None

    usuario = consultar_um(
        """SELECT f.*, c.nome AS cargo_nome, c.perfil_id,
                  p.nome AS perfil_nome, p.permissoes
           FROM funcionarios f
           LEFT JOIN cargos c ON c.id = f.cargo_id
           LEFT JOIN perfis p ON p.id = c.perfil_id
           WHERE f.login = ? AND f.senha_hash = ?""",
        (login, gerar_hash_senha(senha)),
    )
    if not usuario:
        return None
    if not usuario["eh_proprietario"] and usuario["perfil_id"] is None:
        raise ValueError("O cargo deste funcionário não possui perfil de acesso vinculado ao sistema.")
    return usuario


def listar_cargos():
    return consultar(
        """SELECT c.id, c.nome, c.salario_base, c.perfil_id,
                  p.nome AS perfil_nome,
                  COUNT(f.id) AS qtd_funcionarios,
                  ROUND(c.salario_base * COUNT(f.id), 2) AS custo_total
           FROM cargos c
           LEFT JOIN perfis p ON p.id = c.perfil_id
           LEFT JOIN funcionarios f ON f.cargo_id = c.id
           GROUP BY c.id, c.nome, c.salario_base, c.perfil_id, p.nome
           ORDER BY c.nome"""
    )


def criar_cargo(nome, salario_base, id_perfil=None, usuario=None):
    nome = (nome or "").strip()
    if not nome:
        raise ValueError("Nome do cargo é obrigatório.")
    if salario_base < 0:
        raise ValueError("Salário base não pode ser negativo.")

    try:
        with transacao() as cursor:
            cursor.execute(
                "INSERT INTO cargos (nome, salario_base, perfil_id) VALUES (?, ?, ?)",
                (nome, salario_base, id_perfil),
            )
            id_cargo = cursor.lastrowid
            registrar_acao(cursor, usuario, "Cadastrou cargo", nome)
        return id_cargo
    except sqlite3.IntegrityError:
        raise ValueError("Já existe um cargo com este nome.")


def atualizar_cargo(id_cargo, nome, salario_base, id_perfil=None, usuario=None):
    nome = (nome or "").strip()
    if not nome:
        raise ValueError("Nome do cargo é obrigatório.")
    if salario_base < 0:
        raise ValueError("Salário base não pode ser negativo.")

    try:
        with transacao() as cursor:
            cursor.execute(
                "UPDATE cargos SET nome = ?, salario_base = ?, perfil_id = ? WHERE id = ?",
                (nome, salario_base, id_perfil, id_cargo),
            )
            registrar_acao(cursor, usuario, "Editou cargo", nome)
    except sqlite3.IntegrityError:
        raise ValueError("Já existe outro cargo com este nome.")


def excluir_cargo(id_cargo, usuario=None):
    cargo = consultar_um("SELECT * FROM cargos WHERE id = ?", (id_cargo,))
    if not cargo:
        raise ValueError("Cargo não encontrado.")
    try:
        with transacao() as cursor:
            cursor.execute("DELETE FROM cargos WHERE id = ?", (id_cargo,))
            registrar_acao(cursor, usuario, "Excluiu cargo", cargo["nome"])
    except sqlite3.IntegrityError:
        raise ValueError("Não é possível excluir um cargo que possui funcionários vinculados.")

# Funcionarios e auth

def listar_funcionarios():
    return consultar(
        """SELECT f.id, f.nome, f.cargo_id, c.nome AS cargo_nome,
                  p.nome AS perfil_nome, f.eh_proprietario, f.login
           FROM funcionarios f
           LEFT JOIN cargos c ON c.id = f.cargo_id
           LEFT JOIN perfis p ON p.id = c.perfil_id
           ORDER BY f.nome"""
    )


def criar_funcionario(nome, id_cargo, login=None, senha=None, eh_proprietario=False, usuario=None):
    nome = (nome or "").strip()
    if not nome:
        raise ValueError("Nome do funcionário é obrigatório.")

    login = login.strip() if login and login.strip() else None
    if login and not (senha and senha.strip()):
        raise ValueError("Informe uma senha para funcionários com login de acesso.")
    if not login and senha and senha.strip():
        raise ValueError("Informe um login junto com a senha.")

    senha_gravar = gerar_hash_senha(senha) if login else None
    flag_proprietario = 1 if eh_proprietario else 0

    try:
        with transacao() as cursor:
            cursor.execute(
                """INSERT INTO funcionarios (nome, cargo_id, eh_proprietario, login, senha_hash)
                   VALUES (?, ?, ?, ?, ?)""",
                (nome, id_cargo, flag_proprietario, login, senha_gravar),
            )
            id_funcionario = cursor.lastrowid
            registrar_acao(cursor, usuario, "Cadastrou funcionário", nome)
        return id_funcionario
    except sqlite3.IntegrityError:
        raise ValueError("Este login já está em uso por outro funcionário.")


def atualizar_funcionario(id_funcionario, nome, id_cargo, login=None, nova_senha=None, eh_proprietario=False, usuario=None):
    nome = (nome or "").strip()
    if not nome:
        raise ValueError("Nome do funcionário é obrigatório.")

    atual = consultar_um("SELECT * FROM funcionarios WHERE id = ?", (id_funcionario,))
    if not atual:
        raise ValueError("Funcionário não encontrado.")

    login = login.strip() if login and login.strip() else None
    if atual["login"] == "admin":
        login = "admin"
        eh_proprietario = True

    if login and atual["senha_hash"] is None and not (nova_senha and nova_senha.strip()):
        raise ValueError("Defina uma senha para habilitar o login deste funcionário.")

    if not login:
        senha_final = None
    elif nova_senha and nova_senha.strip():
        senha_final = gerar_hash_senha(nova_senha.strip())
    else:
        senha_final = atual["senha_hash"]

    flag_proprietario = 1 if eh_proprietario else 0

    try:
        with transacao() as cursor:
            cursor.execute(
                """UPDATE funcionarios
                   SET nome = ?, cargo_id = ?, eh_proprietario = ?, login = ?, senha_hash = ?
                   WHERE id = ?""",
                (nome, id_cargo, flag_proprietario, login, senha_final, id_funcionario),
            )
            registrar_acao(cursor, usuario, "Editou funcionário", nome)
    except sqlite3.IntegrityError:
        raise ValueError("Este login já está em uso por outro funcionário.")


def excluir_funcionario(id_funcionario, usuario=None):
    funcionario = consultar_um("SELECT * FROM funcionarios WHERE id = ?", (id_funcionario,))
    if not funcionario:
        raise ValueError("Funcionário não encontrado.")
    if funcionario["login"] == "admin":
        raise ValueError("O usuário administrador principal não pode ser excluído.")

    with transacao() as cursor:
        cursor.execute("DELETE FROM funcionarios WHERE id = ?", (id_funcionario,))
        registrar_acao(cursor, usuario, "Excluiu funcionário", funcionario["nome"])
