"""MVP acadêmico AV04 — importação e certificado demonstrativo."""

from nucleo_av03 import Tecnico, Equipamento, Medicao as MedicaoAV03, BancoDados as BancoAV03, SQL_BASE
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from decimal import Decimal, InvalidOperation
from collections import defaultdict
from contextlib import contextmanager
from datetime import datetime
from xml.sax.saxutils import escape

import hashlib
import json
import posixpath
import re
import sqlite3
import sys
import unicodedata


# Pasta do programa ou do executável.
if getattr(sys, "frozen", False):
    BASE = Path(sys.executable).resolve().parent
else:
    BASE = Path(__file__).resolve().parent


NULOS = {
    "",
    "---",
    "------",
    "não consta",
    "não informado",
    "00/00/0000",
}


def limpar(valor):
    """Remove espaços indevidos, preservando símbolos técnicos."""
    texto = str(valor if valor is not None else "")
    texto = unicodedata.normalize("NFC", texto)

    texto = "".join(
        " " if unicodedata.category(caractere) == "Cc" else caractere
        for caractere in texto
    )

    texto = " ".join(texto.split())

    if texto.casefold() in NULOS:
        return None

    return texto


def numero(valor):
    """Converte um valor válido para Decimal."""
    texto = limpar(valor)

    if texto is None:
        raise ValueError(
            "Número obrigatório ausente. "
            "O campo não será substituído por zero."
        )

    try:
        resultado = Decimal(texto.replace(",", "."))
    except InvalidOperation:
        raise ValueError(f"Número inválido: {texto}")

    if not resultado.is_finite():
        raise ValueError("Valores NaN e infinitos não são permitidos.")

    return resultado


def formatar_numero(valor):
    """Arredonda somente para apresentação."""
    return format(numero(valor), ".6f")


def normalizar_data(valor):
    """Aceita data ISO ou brasileira e retorna AAAA-MM-DD."""
    texto = limpar(valor)

    if not texto:
        raise ValueError("Data obrigatória ausente.")

    # Aceita o horário ISO exportado pela planilha,
    # usando apenas a parte da data neste campo.
    if re.fullmatch(
        r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?)?",
        texto,
    ):
        return datetime.strptime(
            texto[:10], "%Y-%m-%d"
        ).date().isoformat()

    if re.fullmatch(r"\d{2}/\d{2}/\d{4}", texto):
        return datetime.strptime(
            texto, "%d/%m/%Y"
        ).date().isoformat()

    raise ValueError(
        "Data inválida. Use AAAA-MM-DD ou DD/MM/AAAA."
    )


def apresentar_data(valor):
    """Formata a data sem modificar o registro original."""
    try:
        data = normalizar_data(valor)
        return datetime.strptime(data, "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return limpar(valor) or "Não informado"


class Medicao(MedicaoAV03):
    """Representa uma característica com duas leituras."""

    def __init__(
        self,
        nome,
        nominal,
        superior,
        inferior,
        primeira,
        segunda,
    ):
        self.nome = limpar(nome)

        if not self.nome:
            raise ValueError("Nome da característica ausente.")

        self.nominal = numero(nominal)
        self.superior = numero(superior)
        self.inferior = numero(inferior)
        self.primeira = numero(primeira)
        self.segunda = numero(segunda)

        if self.inferior > self.superior:
            raise ValueError(
                f"{self.nome}: tolerância inferior maior "
                "que a tolerância superior."
            )

        self.media = (self.primeira + self.segunda) / Decimal("2")
        self.erro = self.media - self.nominal

        super().__init__(self.nome, self.nominal, abs(self.inferior),
                         abs(self.superior), self.media)
        self.status = self.avaliar()

    @property
    def limite_minimo(self):
        return self.nominal + self.inferior

    @property
    def limite_maximo(self):
        return self.nominal + self.superior

    def dados(self):
        return {
            chave: str(valor)
            for chave, valor in vars(self).items() if not chave.startswith("_")
        }


def ler_excel(arquivo):
    """
    Lê arquivos OOXML Strict e Transitional.

    Não executa macros nem calcula fórmulas.
    """

    def nome_local(tag):
        return tag.rsplit("}", 1)[-1]

    with ZipFile(arquivo) as pacote:
        textos = []

        if "xl/sharedStrings.xml" in pacote.namelist():
            raiz_textos = ET.fromstring(
                pacote.read("xl/sharedStrings.xml")
            )

            for item in raiz_textos:
                texto = "".join(
                    elemento.text or ""
                    for elemento in item.iter()
                    if nome_local(elemento.tag) == "t"
                )
                textos.append(texto)

        raiz_relacoes = ET.fromstring(
            pacote.read("xl/_rels/workbook.xml.rels")
        )

        relacoes = {
            item.get("Id"): item.get("Target")
            for item in raiz_relacoes
            if item.get("TargetMode") != "External"
        }

        raiz_pasta = ET.fromstring(
            pacote.read("xl/workbook.xml")
        )

        resultado = {}

        for aba in raiz_pasta.iter():
            if nome_local(aba.tag) != "sheet":
                continue

            identificador = next(
                (
                    valor
                    for chave, valor in aba.attrib.items()
                    if nome_local(chave) == "id"
                ),
                None,
            )

            if identificador not in relacoes:
                raise ValueError(
                    f"Não foi possível localizar a aba {aba.get('name')}."
                )

            destino = relacoes[identificador]

            if destino.startswith("/"):
                caminho = destino.lstrip("/")
            else:
                caminho = posixpath.normpath("xl/" + destino)

            raiz_aba = ET.fromstring(pacote.read(caminho))
            celulas = {}

            for celula in raiz_aba.iter():
                if nome_local(celula.tag) != "c":
                    continue

                valor = next(
                    (
                        item.text
                        for item in celula
                        if nome_local(item.tag) == "v"
                    ),
                    None,
                )

                tipo = celula.get("t")

                if tipo == "s" and valor is not None:
                    valor = textos[int(valor)]

                elif tipo == "inlineStr":
                    valor = "".join(
                        item.text or ""
                        for item in celula.iter()
                        if nome_local(item.tag) == "t"
                    )

                possui_formula = any(
                    nome_local(item.tag) == "f"
                    for item in celula
                )

                if possui_formula:
                    valor = "#FORMULA_NAO_VALIDADA"

                endereco = celula.get("r")

                if endereco:
                    celulas[endereco] = valor

            resultado[aba.get("name")] = celulas

        return resultado


def extrair(arquivo):
    """Identifica o layout e extrai as medições."""
    abas = ler_excel(arquivo)
    medicoes = []

    avisos = [
        "Regra acadêmica: média de duas leituras comparada "
        "às tolerâncias assinadas. Incerteza não calculada; "
        "critério industrial ainda requer validação."
    ]

    metadata = {
        "arquivo": Path(arquivo).name,
        "tecnico": "",
        "matricula": "",
        "codigo": "",
        "descricao": "Dispositivo de controle",
        "unidade": "",
        "solicitante": "",
        "data": "",
    }

    if "Importação" in abas:
        entrada = abas["Importação"]
        complemento = abas.get("Complemento", {})

        mapeamento = {
            "tecnico": "B76",
            "matricula": "B77",
            "codigo": "B40",
            "descricao": "B41",
            "unidade": "B56",
            "solicitante": "B24",
            "data": "B72",
        }

        for campo, endereco in mapeamento.items():
            metadata[campo] = limpar(
                complemento.get(endereco)
            ) or ""

        metadata["data_original_complemento"] = complemento.get("B72")
        metadata["data_importacao_planilha"] = entrada.get("C3")
        metadata["procedimento"] = limpar(complemento.get("B6"))
        metadata["revisao"] = limpar(complemento.get("B4"))
        metadata["signatario"] = limpar(complemento.get("B78"))

        try:
            data_entrada = normalizar_data(entrada.get("C3"))
            data_complemento = normalizar_data(complemento.get("B72"))

            if data_entrada != data_complemento:
                avisos.append(
                    "Datas divergentes: Importação!C3 e "
                    "Complemento!B72. Não conciliadas automaticamente."
                )
        except ValueError:
            avisos.append(
                "Uma das datas da planilha está ausente ou inválida."
            )

        try:
            metadata["data"] = normalizar_data(metadata["data"])
        except ValueError:
            avisos.append(
                "Confira e informe uma data válida no formulário."
            )
            metadata["data"] = ""

        if not metadata["signatario"]:
            avisos.append("Signatário ausente.")

        linhas = sorted(
            {
                int(endereco[1:])
                for endereco in entrada
                if re.fullmatch(r"B\d+", endereco)
                and int(endereco[1:]) >= 7
            }
        )

        for linha in linhas:
            nome = limpar(entrada.get(f"B{linha}"))

            if not nome:
                continue

            valores = [
                entrada.get(f"{coluna}{linha}")
                for coluna in "BCDEFG"
            ]

            medicoes.append(Medicao(*valores))

    elif "Report" in abas:
        entrada = abas["Report"]

        metadata["tecnico"] = limpar(entrada.get("B11")) or ""
        metadata["programa"] = limpar(entrada.get("B5"))
        metadata["mmc"] = limpar(entrada.get("D11"))
        metadata["data_excel_original"] = entrada.get("D5")

        grupos = defaultdict(list)

        linhas = sorted(
            {
                int(endereco[1:])
                for endereco in entrada
                if re.fullmatch(r"A\d+", endereco)
                and int(endereco[1:]) >= 14
            }
        )

        for linha in linhas:
            nome = limpar(entrada.get(f"A{linha}"))

            if nome:
                valores = [
                    entrada.get(f"{coluna}{linha}")
                    for coluna in "BCDE"
                ]
                grupos[nome].append(valores)

        for nome, leituras in grupos.items():
            if len(leituras) != 2:
                raise ValueError(
                    f"{nome}: esperadas duas medições; "
                    f"encontradas {len(leituras)}."
                )

            primeira, segunda = leituras

            parametros_primeira = list(map(numero, primeira[1:]))
            parametros_segunda = list(map(numero, segunda[1:]))

            if parametros_primeira != parametros_segunda:
                raise ValueError(
                    f"{nome}: nominal ou tolerâncias divergentes "
                    "entre as duas medições."
                )

            medicoes.append(
                Medicao(
                    nome,
                    primeira[1],
                    primeira[2],
                    primeira[3],
                    primeira[0],
                    segunda[0],
                )
            )

        avisos.append(
            "Report não fornece todos os dados cadastrais. "
            "Complete os campos com informações verificadas. "
            "O arquivo não foi associado automaticamente "
            "à planilha consolidada."
        )

    else:
        raise ValueError(
            "Layout não reconhecido. "
            "Esperada uma aba Importação ou Report."
        )

    if not medicoes:
        raise ValueError(
            "Modelo vazio: nenhuma medição válida encontrada."
        )

    return metadata, medicoes, avisos


class BancoDados(BancoAV03):
    """Evolui o esquema AV03 e mantém o contrato usado pela interface AV04."""

    def __init__(self, caminho=None):
        self.caminho = Path(caminho or BASE / 'schulz_integrado.db')
        self._caminho_banco = self.caminho
        with self.transacao() as c:
            c.executescript(SQL_BASE)
            c.executescript('''
                CREATE TABLE IF NOT EXISTS calibracao (
                    id INTEGER PRIMARY KEY, hash TEXT UNIQUE NOT NULL,
                    tecnico_id INTEGER NOT NULL REFERENCES tecnico(id_tecnico),
                    equipamento_id INTEGER NOT NULL REFERENCES equipamento(id_equipamento),
                    metadata TEXT NOT NULL, avisos TEXT NOT NULL,
                    origem BLOB NOT NULL, criado_em TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS leitura_calibracao (
                    id INTEGER PRIMARY KEY,
                    calibracao_id INTEGER NOT NULL REFERENCES calibracao(id),
                    medicao_id INTEGER UNIQUE NOT NULL REFERENCES medicao(id_medicao),
                    dados TEXT NOT NULL);
            ''')

    @contextmanager
    def transacao(self):
        # Reutiliza a conexão com foreign_keys e Row implementada na AV03.
        c = super().conectar()
        try:
            yield c
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()

    def importar(self, arquivo, meta, medicoes, avisos):
        meta = dict(meta)
        for k in ['tecnico','matricula','codigo','descricao','unidade','solicitante','data']:
            meta[k] = limpar(meta.get(k))
            if not meta[k]:
                raise ValueError(f'Preencha o campo {k}.')
        meta['data'] = normalizar_data(meta['data'])
        if meta['unidade'] not in ['mm','µm','um']:
            raise ValueError('Unidade deve ser mm ou µm (um).')
        if not medicoes:
            raise ValueError('Nenhuma medição disponível.')
        tecnico = Tecnico(meta['matricula'], meta['tecnico'],
                         limpar(meta.get('email')), limpar(meta.get('setor')))
        equipamento = Equipamento(meta['codigo'], meta['descricao'],
                                 limpar(meta.get('fabricante')), limpar(meta.get('modelo')))
        blob = Path(arquivo).read_bytes()
        digest = hashlib.sha256(blob).hexdigest()
        with self.transacao() as c:
            old = c.execute('SELECT id FROM calibracao WHERE hash=?',(digest,)).fetchone()
            if old:
                raise ValueError(f'Arquivo já importado na calibração {old[0]}.')
            t = c.execute('SELECT * FROM tecnico WHERE matricula=?',(tecnico.matricula,)).fetchone()
            if t and t['nome_tecnico'] != tecnico.nome:
                raise ValueError('Nome divergente para a matrícula informada.')
            tid = t['id_tecnico'] if t else c.execute(
                'INSERT INTO tecnico(nome_tecnico,matricula,email,setor) VALUES(?,?,?,?)',
                (tecnico.nome,tecnico.matricula,tecnico.email,tecnico.setor)).lastrowid
            e = c.execute('SELECT * FROM equipamento WHERE codigo_tag=?',(equipamento.codigo_tag,)).fetchone()
            if e and e['nome_equipamento'] != equipamento.descricao:
                raise ValueError('Descrição divergente para o código informado.')
            eid = e['id_equipamento'] if e else c.execute(
                'INSERT INTO equipamento(codigo_tag,nome_equipamento,fabricante,modelo) VALUES(?,?,?,?)',
                (equipamento.codigo_tag,equipamento.descricao,equipamento.fabricante,equipamento.modelo)).lastrowid
            cid = c.execute('INSERT INTO calibracao(hash,tecnico_id,equipamento_id,metadata,avisos,origem,criado_em) VALUES(?,?,?,?,?,?,?)',
                (digest,tid,eid,json.dumps(meta,ensure_ascii=False),json.dumps(avisos,ensure_ascii=False),blob,datetime.now().isoformat())).lastrowid
            for m in medicoes:
                # AV03 conserva amplitudes positivas; os sinais e as duas leituras
                # ficam no registro decimal exato vinculado à medição.
                mid = c.execute('''INSERT INTO medicao(id_equipamento,id_tecnico,parametro_medido,
                    valor_nominal,tolerancia_min,tolerancia_max,valor_obtido,status_resultado)
                    VALUES(?,?,?,?,?,?,?,?)''',
                    (eid,tid,m.nome,float(m.nominal),float(abs(m.inferior)),float(abs(m.superior)),float(m.media),m.status)).lastrowid
                c.execute('INSERT INTO leitura_calibracao(calibracao_id,medicao_id,dados) VALUES(?,?,?)',
                    (cid,mid,json.dumps(m.dados(),ensure_ascii=False)))
        return cid

    def consultar(self, identificador):
        with self.transacao() as c:
            cab = c.execute('''SELECT c.*, t.nome_tecnico AS nome,t.matricula,
                e.codigo_tag AS codigo,e.nome_equipamento AS descricao
                FROM calibracao c JOIN tecnico t ON t.id_tecnico=c.tecnico_id
                JOIN equipamento e ON e.id_equipamento=c.equipamento_id WHERE c.id=?''',
                (identificador,)).fetchone()
            if not cab:
                raise ValueError('Calibração não encontrada.')
            rows = c.execute('''SELECT l.dados,m.status_resultado FROM leitura_calibracao l
                JOIN medicao m ON m.id_medicao=l.medicao_id
                WHERE l.calibracao_id=? ORDER BY l.id''',(identificador,)).fetchall()
            result = []
            for row in rows:
                data = json.loads(row['dados'])
                if data['status'] != row['status_resultado']:
                    raise ValueError('Resultado divergente no banco; revise antes de emitir.')
                result.append(data)
        return dict(cab),result

    def listar(self):
        with self.transacao() as c:
            return c.execute('SELECT id,criado_em FROM calibracao ORDER BY id DESC').fetchall()


def gerar_pdf(banco, identificador, destino):
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle,
    )
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib import colors

    cabecalho, medicoes = banco.consultar(identificador)
    metadata = json.loads(cabecalho["metadata"])
    avisos = json.loads(cabecalho["avisos"])

    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    # Fontes incorporadas: não depende das fontes instaladas no Windows.
    recursos = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    fontes = recursos / "fontes"
    pdfmetrics.registerFont(TTFont("SchulzSans", str(fontes / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("SchulzSansBold", str(fontes / "DejaVuSans-Bold.ttf")))
    estilos = getSampleStyleSheet()
    estilos["BodyText"].fontName = "SchulzSans"
    estilos["Title"].fontName = "SchulzSansBold"
    estilos["Title"].fontSize = 18
    estilos["Title"].leading = 23
    estilos["BodyText"].fontSize = 8
    estilos["BodyText"].leading = 11

    def paragrafo(texto):
        return Paragraph(
            escape(str(texto)),
            estilos["BodyText"],
        )

    reprovadas = sum(
        medicao["status"] == "REPROVADO"
        for medicao in medicoes
    )
    aprovadas = len(medicoes) - reprovadas

    status = "REPROVADO" if reprovadas else "APROVADO"

    conteudo = [
        Paragraph(
            "Certificado demonstrativo de calibração",
            estilos["Title"],
        ),
        paragrafo(
            "PROTÓTIPO ACADÊMICO - "
            "NÃO LIBERADO PARA USO OPERACIONAL"
        ),
        Spacer(1, 12),
    ]

    informacoes = [
        f"Identificação acadêmica: AV04-{identificador:06d}",
        (
            f"Equipamento: {cabecalho['codigo']} - "
            f"{cabecalho['descricao']}"
        ),
        (
            f"Técnico: {cabecalho['nome']} | "
            f"Matrícula: {cabecalho['matricula']}"
        ),
        (
            f"Solicitante: {metadata['solicitante']} | "
            f"Data informada: {apresentar_data(metadata['data'])}"
        ),
        (
            f"Unidade: {metadata['unidade']} | "
            f"Origem: {metadata['arquivo']}"
        ),
        f"Resultado pela regra simplificada: {status}",
        (
            f"Características: {len(medicoes)} | "
            f"Aprovadas: {aprovadas} | Reprovadas: {reprovadas}"
        ),
    ]

    for informacao in informacoes:
        conteudo.append(paragrafo(informacao))

    conteudo.append(Spacer(1, 12))

    tabela_dados = [
        [
            paragrafo(titulo)
            for titulo in [
                "Parâmetro",
                "Nominal",
                "Tol. -",
                "Tol. +",
                "Média",
                "Erro",
                "Status",
            ]
        ]
    ]

    for medicao in medicoes:
        linha = [paragrafo(medicao["nome"])]

        for campo in [
            "nominal",
            "inferior",
            "superior",
            "media",
            "erro",
        ]:
            linha.append(
                paragrafo(formatar_numero(medicao[campo]))
            )

        linha.append(paragrafo(medicao["status"]))
        tabela_dados.append(linha)

    tabela = Table(
        tabela_dados,
        colWidths=[132, 61, 58, 58, 61, 61, 80],
        repeatRows=1,
    )

    tabela.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#dbeafe"),
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.3,
                    colors.grey,
                ),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )

    conteudo.append(tabela)
    conteudo.append(Spacer(1, 12))

    conteudo.append(
        paragrafo(
            "Média = (leitura 1 + leitura 2)/2. "
            "Erro = média - nominal. Limites inclusivos. "
            "Arredondamento apenas na exibição."
        )
    )

    for aviso in avisos:
        conteudo.append(
            paragrafo("Pendência/limitação: " + aviso)
        )

    conteudo.append(
        paragrafo(
            "Este documento não reproduz a incerteza expandida "
            "nem a aprovação do signatário do modelo industrial. "
            "Não é certificado oficial da Schulz."
        )
    )

    documento = SimpleDocTemplate(
        str(destino),
        rightMargin=28,
        leftMargin=28,
        topMargin=32,
        bottomMargin=32,
    )

    documento.build(conteudo)
    return status


def main():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    from tkinter.scrolledtext import ScrolledText

    janela = tk.Tk()
    janela.title("Schulz | MVP acadêmico AV04")
    janela.geometry("1100x740")
    janela.minsize(900, 600)

    try:
        banco = BancoDados()
    except (sqlite3.Error, OSError) as erro:
        messagebox.showerror(
            "Erro ao abrir banco",
            f"Não foi possível abrir o banco de dados:\n{erro}",
        )
        janela.destroy()
        return

    estado = {}
    campos = {}

    ttk.Label(
        janela,
        text="Importação e certificado demonstrativo",
        font=("Arial", 16),
    ).pack(pady=10)

    ttk.Label(
        janela,
        text=(
            "Dados pendentes e critérios industriais ainda exigem "
            "revisão. Emissão apenas demonstrativa."
        ),
        wraplength=950,
    ).pack()

    formulario = ttk.Frame(janela)
    formulario.pack(fill="x", padx=15, pady=10)

    rotulos = [
        ("tecnico", "Técnico"),
        ("matricula", "Matrícula"),
        ("codigo", "Código"),
        ("descricao", "Descrição"),
        ("unidade", "Unidade"),
        ("solicitante", "Solicitante"),
        ("data", "Data (AAAA-MM-DD)"),
    ]

    for indice, (campo, rotulo) in enumerate(rotulos):
        linha = indice // 2
        coluna = (indice % 2) * 2

        ttk.Label(
            formulario,
            text=rotulo,
        ).grid(
            row=linha,
            column=coluna,
            sticky="w",
            padx=5,
            pady=3,
        )

        variavel = tk.StringVar()
        campos[campo] = variavel

        ttk.Entry(
            formulario,
            textvariable=variavel,
            width=35,
        ).grid(
            row=linha,
            column=coluna + 1,
            sticky="ew",
            padx=5,
        )

    formulario.columnconfigure(1, weight=1)
    formulario.columnconfigure(3, weight=1)

    botoes = ttk.Frame(janela)
    botoes.pack(side="bottom", pady=12)

    saida = ScrolledText(
        janela,
        height=20,
        wrap="word",
        font=("Consolas", 10),
    )
    saida.pack(fill="both", expand=True, padx=15, pady=10)

    id_variavel = tk.StringVar()

    ttk.Label(
        botoes,
        text="ID:",
    ).pack(side="left")

    ttk.Entry(
        botoes,
        textvariable=id_variavel,
        width=7,
    ).pack(side="left", padx=5)

    def executar(funcao):
        try:
            funcao()
        except Exception as erro:
            messagebox.showerror(
                "Operação não concluída",
                str(erro),
            )

    def obter_id():
        texto = id_variavel.get().strip()

        if not texto.isdigit() or int(texto) <= 0:
            raise ValueError(
                "Informe um ID válido de calibração."
            )

        return int(texto)

    def selecionar():
        pasta_inicial = BASE / "planilhas"

        if not pasta_inicial.exists():
            pasta_inicial = BASE

        arquivo = filedialog.askopenfilename(
            initialdir=str(pasta_inicial),
            filetypes=[
                ("Planilhas Excel", "*.xlsx *.xlsm"),
            ],
        )

        if not arquivo:
            return

        estado.clear()
        id_variavel.set("")

        for variavel in campos.values():
            variavel.set("")

        saida.delete("1.0", "end")

        metadata, medicoes, avisos = extrair(arquivo)

        estado.update(
            arquivo=arquivo,
            metadata=metadata,
            medicoes=medicoes,
            avisos=avisos,
        )

        for campo, variavel in campos.items():
            variavel.set(metadata.get(campo, "") or "")

        saida.insert(
            "end",
            f"{len(medicoes)} características lidas.\n\n",
        )

        for aviso in avisos:
            saida.insert("end", aviso + "\n")

        saida.insert(
            "end",
            "\nConfira os campos antes de importar.\n\n",
        )

        for medicao in medicoes:
            saida.insert(
                "end",
                (
                    f"{medicao.nome}: "
                    f"média {formatar_numero(medicao.media)} | "
                    f"{medicao.status}\n"
                ),
            )

    def importar():
        if not estado:
            raise ValueError(
                "Selecione uma planilha primeiro."
            )

        metadata = dict(estado["metadata"])

        metadata.update(
            {
                campo: variavel.get()
                for campo, variavel in campos.items()
            }
        )

        identificador = banco.importar(
            estado["arquivo"],
            metadata,
            estado["medicoes"],
            estado["avisos"],
        )

        id_variavel.set(str(identificador))

        saida.insert(
            "end",
            f"\nImportação concluída: ID {identificador}.\n",
        )
        saida.see("end")

    def consultar():
        if not id_variavel.get().strip():
            registros = banco.listar()
            saida.delete("1.0", "end")

            if not registros:
                saida.insert(
                    "end",
                    "Nenhuma calibração cadastrada.\n",
                )
                return

            saida.insert(
                "end",
                "Calibrações disponíveis:\n\n",
            )

            for registro in registros:
                saida.insert(
                    "end",
                    (
                        f"ID {registro['id']} | "
                        f"Importação: {registro['criado_em']}\n"
                    ),
                )

            return

        identificador = obter_id()
        cabecalho, medicoes = banco.consultar(identificador)

        metadata = json.loads(cabecalho["metadata"])
        avisos = json.loads(cabecalho["avisos"])

        for campo, variavel in campos.items():
            valor = metadata.get(campo, "") or ""

            if campo == "data":
                try:
                    valor = normalizar_data(valor)
                except ValueError:
                    pass

            variavel.set(valor)

        saida.delete("1.0", "end")

        saida.insert(
            "end",
            (
                f"Calibração ID {identificador}\n"
                f"{cabecalho['codigo']} | "
                f"{cabecalho['nome']}\n\n"
            ),
        )

        reprovadas = 0

        for medicao in medicoes:
            if medicao["status"] == "REPROVADO":
                reprovadas += 1

            saida.insert(
                "end",
                (
                    f"{medicao['nome']}: "
                    f"média {formatar_numero(medicao['media'])} | "
                    f"{medicao['status']}\n"
                ),
            )

        aprovadas = len(medicoes) - reprovadas
        resultado = "REPROVADO" if reprovadas else "APROVADO"

        saida.insert(
            "end",
            (
                f"\nTotal: {len(medicoes)}\n"
                f"Aprovadas: {aprovadas}\n"
                f"Reprovadas: {reprovadas}\n"
                f"Resultado pela regra simplificada: {resultado}\n"
            ),
        )

        saida.insert("end", "\nPendências e limitações:\n")

        for aviso in avisos:
            saida.insert("end", "- " + aviso + "\n")

    def exportar_pdf():
        identificador = obter_id()

        # Confere o ID antes de abrir a janela para salvar.
        banco.consultar(identificador)

        pasta = BASE / "certificados"
        pasta.mkdir(exist_ok=True)

        destino = filedialog.asksaveasfilename(
            initialdir=str(pasta),
            initialfile=(
                f"AV04_{identificador:03d}_demonstrativo.pdf"
            ),
            defaultextension=".pdf",
            filetypes=[("Documento PDF", "*.pdf")],
        )

        if not destino:
            return

        status = gerar_pdf(
            banco,
            identificador,
            destino,
        )

        messagebox.showinfo(
            "PDF gerado",
            (
                f"Documento demonstrativo salvo em:\n{destino}\n\n"
                f"Resultado pela regra simplificada: {status}"
            ),
        )

    acoes = [
        ("1. Selecionar planilha", selecionar),
        ("2. Importar", importar),
        ("3. Consultar", consultar),
        ("4. Gerar PDF", exportar_pdf),
    ]

    for rotulo, funcao in acoes:
        ttk.Button(
            botoes,
            text=rotulo,
            command=lambda acao=funcao: executar(acao),
        ).pack(side="left", padx=4)

    janela.mainloop()


if __name__ == "__main__":
    main()