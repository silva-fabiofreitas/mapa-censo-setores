"""Leitura em fluxo das planilhas .xlsx do IBGE.

As planilhas do Brasil inteiro passam de 4 GB de XML. Abrir tudo com
pandas/openpyxl seria muito lento, então aqui só as linhas do município ou UF
pedido são interpretadas; as demais são descartadas pelo código do setor.
"""

import re
import zipfile
from collections.abc import Callable, Iterator
from decimal import Decimal
from pathlib import Path
from typing import IO
from xml.etree import ElementTree as ET

import pandas as pd

_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_FIM_LINHA = b"</row>"
_PLANILHA = re.compile(r"xl/worksheets/[^/]+\.xml")
_VARIAVEL = re.compile(r"V\d{4,5}", re.IGNORECASE)


def ler_xlsx(
    arquivo: IO[bytes],
    prefixo: str,
    achar_coluna: Callable[[list[str]], str],
    bytes_por_bloco: int = 8 * 1024 * 1024,
) -> pd.DataFrame:
    """Devolve, como texto, as linhas cujo código do setor começa com `prefixo`.

    `achar_coluna` recebe o cabeçalho e devolve o nome da coluna do setor.
    """
    with zipfile.ZipFile(arquivo) as x:
        planilhas = [n for n in x.namelist() if _PLANILHA.fullmatch(n)]
        if len(planilhas) != 1:
            raise ValueError(f"esperava 1 planilha no .xlsx, achei {len(planilhas)}")
        textos = _textos_compartilhados(x)

        with x.open(planilhas[0]) as f:
            linhas = _linhas(f, bytes_por_bloco)
            cabecalho = _celulas(next(linhas, b""), textos)  # letra da coluna -> nome
            coluna = achar_coluna(list(cabecalho.values()))
            letra = next(k for k, v in cabecalho.items() if v == coluna)
            celula_setor = re.compile(rb'<c r="' + letra.encode() + rb'\d+".*?</c>', re.DOTALL)

            registros = []
            for linha in linhas:
                achado = celula_setor.search(linha)
                if not achado:
                    continue
                codigo = _codigo(_valor(ET.fromstring(achado.group()), textos))
                if codigo.startswith(prefixo):
                    valores = _celulas(linha, textos)
                    valores[letra] = codigo
                    # Célula ausente vira texto vazio, como num .csv.
                    registros.append([valores.get(k, "") for k in cabecalho])

    return pd.DataFrame(registros, columns=list(cabecalho.values()), dtype=str)


def ler_dicionario(caminho: Path) -> dict[str, str]:
    """Lê um dicionário de dados do IBGE e devolve {código da variável: descrição}."""
    descricoes = {}
    with zipfile.ZipFile(caminho) as x:
        textos = _textos_compartilhados(x)
        for nome in x.namelist():
            if not _PLANILHA.fullmatch(nome):
                continue
            with x.open(nome) as f:
                for linha in _linhas(f, 1024 * 1024):
                    celulas = [v.strip() for v in _celulas(linha, textos).values()]
                    i = next((i for i, v in enumerate(celulas) if _VARIAVEL.fullmatch(v)), None)
                    # A descrição é o texto mais longo depois do código.
                    if i is not None and (texto := max(celulas[i + 1 :], key=len, default="")):
                        descricoes[celulas[i].upper()] = texto
    return descricoes


def _linhas(f: IO[bytes], tamanho: int) -> Iterator[bytes]:
    """Separa o XML da planilha em linhas, sem carregá-lo inteiro na memória."""
    resto = b""
    while bloco := f.read(tamanho):
        *completas, resto = (resto + bloco).split(_FIM_LINHA)
        yield from completas


def _celulas(linha: bytes, textos: list[str]) -> dict[str, str]:
    inicio = linha.rfind(b"<row")  # antes dela pode haver linhas vazias, <row/>
    if inicio < 0:
        raise ValueError("planilha .xlsx vazia ou em formato inesperado")
    # Troca a tag de abertura, que pode ter atributos de namespaces não declarados aqui.
    conteudo = linha[linha.index(b">", inicio) + 1 :]
    raiz = ET.fromstring(b"<row>" + conteudo + _FIM_LINHA)
    return {c.get("r").rstrip("0123456789"): _valor(c, textos) for c in raiz.iter("c")}


def _valor(celula: ET.Element, textos: list[str]) -> str:
    if celula.get("t") == "inlineStr":
        return "".join(t.text or "" for t in celula.iter("t"))
    v = celula.findtext("v") or ""
    return textos[int(v)] if celula.get("t") == "s" else v


def _codigo(texto: str) -> str:
    """O código do setor pode estar gravado como número, até em notação científica."""
    texto = texto.strip()
    return format(Decimal(texto), "f") if "E+" in texto.upper() else texto


def _textos_compartilhados(x: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in x.namelist():
        return []
    raiz = ET.fromstring(x.read("xl/sharedStrings.xml"))
    return ["".join(t.text or "" for t in si.iter(f"{_NS}t")) for si in raiz.iter(f"{_NS}si")]
