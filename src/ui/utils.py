"""Componentes e funções auxiliares para a interface PySide6."""

from datetime import date, datetime
from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QDateEdit,
    QDoubleSpinBox,
    QHeaderView,
    QMessageBox,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
)


def criar_tabela(colunas):
    tabela = QTableWidget()
    tabela.setColumnCount(len(colunas))
    tabela.setHorizontalHeaderLabels(colunas)
    tabela.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    tabela.setEditTriggers(QTableWidget.NoEditTriggers)
    tabela.setSelectionBehavior(QTableWidget.SelectRows)
    return tabela


def preencher_tabela(tabela, colunas, linhas):
    tabela.setColumnCount(len(colunas))
    tabela.setHorizontalHeaderLabels(colunas)
    tabela.setRowCount(len(linhas))
    for linha_indice, linha in enumerate(linhas):
        for coluna_indice, valor in enumerate(linha):
            texto = "" if valor is None else str(valor)
            tabela.setItem(linha_indice, coluna_indice, QTableWidgetItem(texto))


def preencher_combo(combo, itens, campo_texto="nome", incluir_vazio=True, texto_vazio="(nenhum)"):
    combo.clear()
    if incluir_vazio:
        combo.addItem(texto_vazio, userData=None)
    for item in itens:
        combo.addItem(str(item[campo_texto]), userData=item)


def criar_campo_valor(maximo=9999999.99, largura_min=150):
    campo = QDoubleSpinBox()
    campo.setRange(0.0, maximo)
    campo.setDecimals(2)
    campo.setPrefix("R$ ")
    campo.setMinimumWidth(largura_min)
    return campo


def criar_campo_qtd(minimo=1, maximo=999999, largura_min=100):
    campo = QSpinBox()
    campo.setRange(minimo, maximo)
    campo.setMinimumWidth(largura_min)
    return campo


def criar_campo_data(data_qt=None, largura_min=120):
    campo = QDateEdit(data_qt or QDate.currentDate())
    campo.setCalendarPopup(True)
    campo.setMinimumWidth(largura_min)
    return campo


def id_linha_selecionada(tabela, aviso="Selecione um registro na lista."):
    linha = tabela.currentRow()
    if linha < 0:
        QMessageBox.warning(tabela, "Aviso", aviso)
        return None
    return int(tabela.item(linha, 0).text())


def data_qt_para_date(data_qt):
    return date(data_qt.year(), data_qt.month(), data_qt.day())


def data_qt_para_datetime(data_qt):
    agora = datetime.now()
    return datetime(data_qt.year(), data_qt.month(), data_qt.day(), agora.hour, agora.minute, agora.second)
