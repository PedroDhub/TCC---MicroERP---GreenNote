#auto save e view do Histórico de Ações

from datetime import datetime
from src.db import consultar


def registrar_acao(cursor, usuario, acao, item_envolvido, quantidade=1):
    #salva ação na tabela historico_acoes dentro da transação atual
    id_funcionario = usuario["id"] if usuario else None
    nome_funcionario = usuario["nome"] if usuario else "Sistema"
    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute(
        """INSERT INTO historico_acoes
           (funcionario_id, funcionario_nome, acao, item_envolvido, quantidade, data_hora)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (id_funcionario, nome_funcionario, acao, item_envolvido, quantidade, agora),
    )


def listar_historico(limite=300):
    return consultar(
        """SELECT id, funcionario_nome, acao, item_envolvido, quantidade, data_hora
           FROM historico_acoes
           ORDER BY id DESC
           LIMIT ?""",
        (limite,),
    )
