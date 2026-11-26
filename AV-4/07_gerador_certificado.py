import os
import re
import sys
import zipfile
import warnings
import xml.etree.ElementTree as ET
from datetime import datetime
from importlib import import_module
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import openpyxl
from fpdf import FPDF

warnings.filterwarnings("ignore")

# Garante que os caminhos funcionem tanto no VS Code quanto dentro do .exe
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

_classes = import_module("04_classes")
ConexaoBanco = _classes.ConexaoBanco
Tecnico = _classes.Tecnico
Equipamento = _classes.Equipamento
Medicao = _classes.Medicao


# ==============================================================================
# 1. MODULO DE INGESTAO E SANEAMENTO (REGRAS DE ETL DA AV01)
# ==============================================================================

VALORES_NULOS = {"", "-", "--", "---", "----", "-----", "???", "nan", "none", "null", "não consta", "nao consta"}


def limpar_texto(valor):
    if valor is None:
        return ""
    texto = str(valor).replace("\n", " ").replace("\r", " ").replace("\t", " ")
    texto = re.sub(r"\s+", " ", texto).strip()
    if texto.lower() in VALORES_NULOS:
        return ""
    return texto


def limpar_codigo_instrumento(codigo):
    texto = limpar_texto(codigo)
    # Remove sufixos de teste gerados pelo Calypso (ex: 703.1208_TESTE)
    texto = re.sub(r"(_TESTE|_TEST)$", "", texto, flags=re.IGNORECASE).strip()
    return texto


def padronizar_tecnico(nome):
    texto = limpar_texto(nome)
    mapa = {
        "josé a. rosa jr": "Jose Alcides Rosa Junior",
        "jose a. rosa jr": "Jose Alcides Rosa Junior",
        "josé alcides rosa jr": "Jose Alcides Rosa Junior",
        "cleocir de souza": "Cleocir de Souza",
    }
    return mapa.get(texto.lower(), texto)


def normalizar_data(valor):
    if valor is None:
        return datetime.now().strftime("%d/%m/%Y")
    if isinstance(valor, datetime):
        return valor.strftime("%d/%m/%Y")
    texto = limpar_texto(valor)
    if not texto or texto == "00/00/0000":
        return datetime.now().strftime("%d/%m/%Y")
    # Trata ISO 8601 estendido (ex: 2026-08-26T16:47:10.00000465)
    match_iso = re.match(r"^(\d{4})-(\d{2})-(\d{2})", texto)
    if match_iso:
        ano, mes, dia = match_iso.groups()
        return f"{dia}/{mes}/{ano}"
    return texto


def converter_numero(valor):
    if valor is None:
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = limpar_texto(valor)
    if not texto or "#VALUE!" in texto or texto.lower() == "rep":
        return None
    # Remove unidades coladas (ex: "20,4°" ou "10 mm") e troca virgula por ponto
    texto = texto.replace(",", ".")
    texto = re.sub(r"[^\d.\-+eE]", "", texto)
    try:
        return float(texto)
    except ValueError:
        return None


def _ler_strict_xml_registro(caminho):
    """Fallback para ler planilhas salvas no formato Strict Open XML do Excel."""
    celulas = {}
    with zipfile.ZipFile(caminho, "r") as z:
        ss = []
        if "xl/sharedStrings.xml" in z.namelist():
            root_ss = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root_ss:
                partes = [t.text or "" for t in si.iter() if t.tag.endswith("}t")]
                ss.append("".join(partes))
        if "xl/worksheets/sheet1.xml" not in z.namelist():
            return celulas
        root_sh = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        for c in root_sh.iter():
            if c.tag.endswith("}c"):
                ref = c.attrib.get("r", "")
                tipo = c.attrib.get("t")
                v_el = next((ch for ch in c if ch.tag.endswith("}v")), None)
                val = v_el.text if v_el is not None else None
                if tipo == "s" and val is not None:
                    val = ss[int(val)]
                if ref:
                    celulas[ref] = val
    return celulas


def carregar_planilha_schulz(caminho):
    """
    Le planilhas da Schulz (.xlsx / .xlsm) nos dois formatos usados no laboratorio:
    1) Exportacao direta do software Calypso (aba 'Report')
    2) Planilha intermediaria LightLab (aba 'Registro')
    """
    wb = openpyxl.load_workbook(caminho, data_only=True)
    abas = wb.sheetnames

    # Mantem vazios os campos unicos de cada calibracao para nao sobrescrever sem aviso
    metadados = {
        "codigo": "",
        "denominacao": "Dispositivo de controle",
        "fabricante": "Não consta",
        "setor": "Usinagem I",
        "os": "",
        "certificado": "",
        "data": datetime.now().strftime("%d/%m/%Y"),
        "tecnico": "",
        "signatario": "João Carlos Gomes de Oliveira",
        "padrao": "500.011 - Carl Zeiss",
        # Referencia extraida do modelo oficial da Schulz fornecido no inicio do projeto
        "cert_padrao": "241120502390 - Carl Zeiss; de 20/11/2024 - Próxima Calibração: 31/08/2026",
        "procedimento": "Calibração de dispositivo de controle - ITL-0026 (revisão 2)",
        "incerteza": "0,002",
        "fator_k": "2,23",
    }
    medicoes = []
    rejeitadas = []

    # Caso A: Planilha no formato Strict Open XML (ex: Dispositivo de controle (1).xlsx)
    if not abas:
        celulas = _ler_strict_xml_registro(caminho)
        metadados["data"] = normalizar_data(celulas.get("C5"))
        metadados["setor"] = limpar_texto(celulas.get("C7")) or "Usinagem I"
        metadados["os"] = limpar_texto(celulas.get("H7"))
        metadados["tecnico"] = padronizar_tecnico(celulas.get("C9"))
        metadados["codigo"] = limpar_codigo_instrumento(celulas.get("C18"))
        metadados["denominacao"] = limpar_texto(celulas.get("C20")) or "Dispositivo de controle"
        metadados["fabricante"] = limpar_texto(celulas.get("C24")) or "Não consta"

        for linha in range(30, 80):
            param = limpar_texto(celulas.get(f"B{linha}")).upper()
            nom = converter_numero(celulas.get(f"C{linha}"))
            tp = converter_numero(celulas.get(f"D{linha}"))
            tn = converter_numero(celulas.get(f"E{linha}"))
            m1 = converter_numero(celulas.get(f"F{linha}"))
            m2 = converter_numero(celulas.get(f"G{linha}"))

            if not param and nom is None and m1 is None and m2 is None:
                continue
            if not param or nom is None or tp is None or tn is None or m1 is None or m2 is None:
                rejeitadas.append(f"Linha {linha}: registro incompleto ou com erro #VALUE! descartado no ETL.")
                continue

            medicoes.append({
                "nome_parametro": param,
                "valor_nominal": round(nom, 6),
                "tol_pos": round(tp, 6),
                "tol_neg": round(tn, 6),
                "med_1": round(m1, 6),
                "med_2": round(m2, 6),
            })

        return metadados, medicoes, rejeitadas

    # Caso B: Exportacao do software Calypso (aba 'Report')
    if "Report" in abas:
        ws = wb["Report"]
        metadados["codigo"] = limpar_codigo_instrumento(ws["B5"].value)
        metadados["data"] = normalizar_data(ws["D5"].value)
        os_lida = limpar_texto(ws["F5"].value)
        if os_lida:
            metadados["os"] = os_lida
        tec_lido = padronizar_tecnico(ws["B11"].value)
        if tec_lido:
            metadados["tecnico"] = tec_lido
        forn_lido = limpar_texto(ws["F11"].value)
        if forn_lido:
            metadados["fabricante"] = forn_lido

        agrupado = {}
        ordem = []

        for r in range(14, ws.max_row + 1):
            c_param = ws.cell(r, 1).value
            c_actual = ws.cell(r, 2).value
            c_nom = ws.cell(r, 3).value
            c_ut = ws.cell(r, 4).value
            c_lt = ws.cell(r, 5).value

            if all(v is None or str(v).strip() == "" for v in [c_param, c_actual, c_nom, c_ut, c_lt]):
                continue
            if str(c_param).strip().lower() == "characteristic":
                continue

            param = limpar_texto(c_param).upper()
            actual = converter_numero(c_actual)
            nom = converter_numero(c_nom)
            ut = converter_numero(c_ut)
            lt = converter_numero(c_lt)

            if not param or actual is None or nom is None or ut is None or lt is None:
                rejeitadas.append(f"Linha {r}: dado invalido ou nulo ({c_param}) descartado.")
                continue

            if param not in agrupado:
                agrupado[param] = {
                    "nome_parametro": param,
                    "valor_nominal": round(nom, 6),
                    "tol_pos": round(ut, 6),
                    "tol_neg": round(lt, 6),
                    "leituras": [],
                }
                ordem.append(param)
            agrupado[param]["leituras"].append(round(actual, 6))

        for p in ordem:
            item = agrupado[p]
            if len(item["leituras"]) < 2:
                rejeitadas.append(f"Parametro {p}: apenas {len(item['leituras'])} leitura encontrada (minimo 2).")
                continue
            medicoes.append({
                "nome_parametro": item["nome_parametro"],
                "valor_nominal": item["valor_nominal"],
                "tol_pos": item["tol_pos"],
                "tol_neg": item["tol_neg"],
                "med_1": item["leituras"][0],
                "med_2": item["leituras"][1],
            })

        return metadados, medicoes, rejeitadas

    # Caso C: Planilha padrao com aba 'Registro'
    ws = wb["Registro"] if "Registro" in abas else wb[abas[0]]
    metadados["data"] = normalizar_data(ws["C5"].value)
    metadados["setor"] = limpar_texto(ws["C7"].value) or "Usinagem I"
    metadados["os"] = limpar_texto(ws["H7"].value)
    metadados["tecnico"] = padronizar_tecnico(ws["C9"].value)
    metadados["codigo"] = limpar_codigo_instrumento(ws["C18"].value)
    metadados["denominacao"] = limpar_texto(ws["C20"].value) or "Dispositivo de controle"
    metadados["fabricante"] = limpar_texto(ws["C24"].value) or "Não consta"

    for r in range(30, ws.max_row + 1):
        param = limpar_texto(ws.cell(r, 2).value).upper()
        nom = converter_numero(ws.cell(r, 3).value)
        tp = converter_numero(ws.cell(r, 4).value)
        tn = converter_numero(ws.cell(r, 5).value)
        m1 = converter_numero(ws.cell(r, 6).value)
        m2 = converter_numero(ws.cell(r, 7).value)

        if not param and nom is None and m1 is None and m2 is None:
            continue
        if not param or nom is None or tp is None or tn is None or m1 is None or m2 is None:
            rejeitadas.append(f"Linha {r}: registro incompleto ou invalido descartado.")
            continue

        medicoes.append({
            "nome_parametro": param,
            "valor_nominal": round(nom, 6),
            "tol_pos": round(tp, 6),
            "tol_neg": round(tn, 6),
            "med_1": round(m1, 6),
            "med_2": round(m2, 6),
        })

    return metadados, medicoes, rejeitadas


# ==============================================================================
# 2. MOTOR DE EMISSAO DO CERTIFICADO DE CALIBRACAO EM PDF
# ==============================================================================

def fmt_br(valor):
    return f"{valor:.3f}".replace(".", ",")


class CertificadoPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 16)
        self.set_text_color(0, 51, 102)
        self.cell(0, 8, "SCHULZ S.A. - METROLOGIA", ln=True, align="L")
        self.set_font("Helvetica", "", 9)
        self.set_text_color(80, 80, 80)
        self.cell(0, 5, "Laboratorio de Calibracao Dimensional - Joinville / SC", ln=True, align="L")
        self.line(10, 24, 200, 24)
        self.ln(4)

    def footer(self):
        self.set_y(-18)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(2)
        self.set_font("Helvetica", "", 7)
        self.set_text_color(90, 90, 90)
        self.cell(
            0, 4,
            "SCHULZ Metrologia - Rua Dona Francisca, 6901 - Distrito Industrial - CEP 89219-600 - Joinville/SC",
            ln=True, align="C"
        )
        self.cell(
            0, 4,
            f"CNPJ 84.684.182/0001-57 | e-mail: metrologia@schulz.com.br | Pagina {self.page_no()}/{{nb}}",
            align="C"
        )


def gerar_pdf_certificado(caminho_saida, dados_cert, linhas_resultado, parecer_final):
    pdf = CertificadoPDF()
    pdf.alias_nb_pages()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=22)

    # Titulo do Certificado
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(0, 8, f"Certificado de Calibracao n. {dados_cert['certificado']}", ln=True, align="C")
    pdf.ln(2)

    # Cabecalho de identificacao
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(35, 6, "Solicitante:", border=0)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(75, 6, dados_cert["setor"], border=0)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(30, 6, "Ordem Servico:", border=0)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, dados_cert["os"], ln=True)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(35, 6, "Data Emissao:", border=0)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(75, 6, dados_cert["data"], border=0)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(30, 6, "Parecer Final:", border=0)
    if parecer_final == "APROVADO":
        pdf.set_text_color(0, 128, 0)
    else:
        pdf.set_text_color(180, 0, 0)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, parecer_final, ln=True)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(3)

    # Secao 1
    pdf.set_fill_color(230, 236, 245)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, " 1. Descricao do instrumento calibrado", ln=True, fill=True)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 5, f"Denominacao: {dados_cert['denominacao']}", ln=True)
    pdf.cell(0, 5, f"Codigo / TAG: {dados_cert['codigo']}", ln=True)
    pdf.cell(0, 5, f"Fabricante: {dados_cert['fabricante']}", ln=True)
    pdf.ln(2)

    # Secao 2
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, " 2. Padrao utilizado", ln=True, fill=True)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 5, f"* Maquina de medicao por coordenadas {dados_cert['padrao']}", ln=True)
    pdf.cell(0, 5, f"Certificado de Calibracao n. {dados_cert['cert_padrao']}", ln=True)
    pdf.ln(2)

    # Secao 3
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, " 3. Procedimento de calibracao", ln=True, fill=True)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 5, f"Nr. do procedimento / revisao: {dados_cert['procedimento']}", ln=True)
    pdf.multi_cell(
        0, 4.5,
        "O instrumento foi medido na maquina de medicao por coordenadas atraves de elementos geometricos "
        "definidos, sendo o resultado apresentado a media de duas medicoes realizadas (temperatura de 20 C)."
    )
    pdf.ln(2)

    # Secao 4 - Tabela de Resultados
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, " 4. Resultados (mm)", ln=True, fill=True)
    pdf.ln(1)

    larguras = [54, 22, 20, 20, 22, 22, 30]
    cabecalhos = ["Parametro avaliado", "Nominal", "Tol. +", "Tol. -", "Obtido", "Erro", "Status"]
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.set_fill_color(240, 240, 240)
    for i, titulo in enumerate(cabecalhos):
        alin = "L" if i == 0 else ("C" if i == 6 else "R")
        pdf.cell(larguras[i], 6, titulo, border=1, align=alin, fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 8.5)
    for row in linhas_resultado:
        param, nom, tp, tn, obt, erro, status = row
        pdf.set_text_color(0, 0, 0)
        pdf.cell(larguras[0], 5.5, str(param), border=1, align="L")
        pdf.cell(larguras[1], 5.5, fmt_br(nom), border=1, align="R")
        pdf.cell(larguras[2], 5.5, fmt_br(tp), border=1, align="R")
        pdf.cell(larguras[3], 5.5, fmt_br(tn), border=1, align="R")
        pdf.cell(larguras[4], 5.5, fmt_br(obt), border=1, align="R")
        pdf.cell(larguras[5], 5.5, fmt_br(erro), border=1, align="R")

        if status == "APROVADO":
            pdf.set_text_color(0, 128, 0)
        else:
            pdf.set_text_color(180, 0, 0)
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.cell(larguras[6], 5.5, status, border=1, align="C")
        pdf.set_font("Helvetica", "", 8.5)
        pdf.ln()

    pdf.set_text_color(0, 0, 0)
    pdf.ln(3)

    # Secao 5 - Incerteza
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, " 5. Incerteza de medicao", ln=True, fill=True)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(
        0, 5,
        f"Incerteza expandida declarada: {dados_cert['incerteza']} mm   |   Fator de abrangencia k = {dados_cert['fator_k']}",
        ln=True
    )
    pdf.ln(2)

    # Secao 6 - Observacoes e Assinaturas
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, " 6. Observacoes e Responsabilidade Tecnica", ln=True, fill=True)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.multi_cell(
        0, 4.5,
        "* Os parametros avaliados foram obtidos da Ficha de Auto Controle do produto que o dispositivo controla.\n"
        "* Os resultados deste certificado referem-se exclusivamente ao instrumento submetido a calibracao.\n"
        "* Nao e permitida a reproducao parcial deste certificado."
    )
    pdf.ln(8)

    pdf.set_font("Helvetica", "", 9)
    pdf.cell(95, 5, "_____________________________________", align="C")
    pdf.cell(95, 5, "_____________________________________", align="C", ln=True)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(95, 5, dados_cert["tecnico"], align="C")
    pdf.cell(95, 5, dados_cert["signatario"], align="C", ln=True)
    pdf.set_font("Helvetica", "", 8)
    pdf.cell(95, 4, "Tecnico Executante", align="C")
    pdf.cell(95, 4, "Signatario Autorizado", align="C", ln=True)

    pdf.output(caminho_saida)


# ==============================================================================
# 3. INTERFACE GRAFICA (VERSAO SIMPLES)
# ==============================================================================

class AppCalibracaoSchulz:
    def __init__(self, root):
        self.root = root
        self.root.title("Schulz S.A. - Gerador de Certificados de Calibracao")
        self.root.geometry("700x560")

        self.medicoes_carregadas = []
        self.ultimo_pdf_gerado = None

        self._montar_tela()

    def _montar_tela(self):
        # Titulo
        tk.Label(self.root, text="Gerador de Certificados de Calibracao", font=("Arial", 14, "bold")).pack(pady=8)

        # Selecao da planilha
        frame_arq = tk.Frame(self.root)
        frame_arq.pack(fill="x", padx=10, pady=5)

        tk.Button(frame_arq, text="Selecionar Planilha", command=self.acao_selecionar_planilha).pack(side="left")
        self.var_arquivo = tk.StringVar(value="Nenhuma planilha selecionada")
        tk.Label(frame_arq, textvariable=self.var_arquivo, anchor="w").pack(side="left", padx=10)

        # Campos do certificado: apenas defaults do laboratorio vêm preenchidos
        frame_meta = tk.Frame(self.root)
        frame_meta.pack(fill="x", padx=10, pady=5)

        self.campos = {}
        definicao_campos = [
            ("certificado", "N. Certificado:", ""),
            ("os", "Ordem de Servico:", ""),
            ("data", "Data Emissao:", datetime.now().strftime("%d/%m/%Y")),
            ("codigo", "Codigo Instrumento:", ""),
            ("denominacao", "Denominacao:", "Dispositivo de controle"),
            ("fabricante", "Fabricante:", "Não consta"),
            ("setor", "Setor Solicitante:", "Usinagem I"),
            ("tecnico", "Tecnico:", ""),
            ("signatario", "Signatario:", "João Carlos Gomes de Oliveira"),
        ]

        for i, (chave, rotulo, padrao) in enumerate(definicao_campos):
            linha = i // 2
            col = (i % 2) * 2
            tk.Label(frame_meta, text=rotulo).grid(row=linha, column=col, sticky="e", padx=4, pady=2)
            var = tk.StringVar(value=padrao)
            tk.Entry(frame_meta, textvariable=var, width=28).grid(row=linha, column=col + 1, padx=4, pady=2)
            self.campos[chave] = var

        # Botoes
        frame_acoes = tk.Frame(self.root)
        frame_acoes.pack(fill="x", padx=10, pady=8)

        tk.Button(frame_acoes, text="Gerar Certificado", command=self.acao_processar_e_gerar).pack(side="left")
        self.btn_abrir_pdf = tk.Button(frame_acoes, text="Abrir PDF", command=self.acao_abrir_pdf, state="disabled")
        self.btn_abrir_pdf.pack(side="left", padx=10)

        self.lbl_parecer = tk.Label(frame_acoes, text="Parecer: -", font=("Arial", 11, "bold"))
        self.lbl_parecer.pack(side="right")

        # Tabela de resultados
        colunas = ("parametro", "nominal", "tol_pos", "tol_neg", "obtido", "erro", "status")
        self.tree = ttk.Treeview(self.root, columns=colunas, show="headings", height=10)
        titulos = ["Parametro", "Nominal", "Tol +", "Tol -", "Obtido", "Erro", "Status"]
        for col_id, texto in zip(colunas, titulos):
            self.tree.heading(col_id, text=texto)
            self.tree.column(col_id, width=90, anchor="center")
        self.tree.column("parametro", width=170, anchor="w")
        self.tree.pack(fill="both", expand=True, padx=10, pady=5)

        # Barra de status
        self.lbl_status = tk.Label(self.root, text="Selecione uma planilha para comecar.", anchor="w")
        self.lbl_status.pack(fill="x", padx=10, pady=4)

    def acao_selecionar_planilha(self):
        caminho = filedialog.askopenfilename(
            title="Selecione a planilha de medicao",
            filetypes=[("Planilhas Excel", "*.xlsx *.xlsm")]
        )
        if not caminho:
            return

        try:
            metadados, medicoes, rejeitadas = carregar_planilha_schulz(caminho)
            self.var_arquivo.set(os.path.basename(caminho))
            self.medicoes_carregadas = medicoes

            # Limpa campos especificos de calibracao anterior antes de carregar os da nova planilha
            for chave_limpar in ["certificado", "os", "codigo", "tecnico"]:
                self.campos[chave_limpar].set("")

            # Preenche apenas os campos que efetivamente vieram da planilha
            for chave in ["codigo", "denominacao", "fabricante", "setor", "os", "tecnico"]:
                if metadados.get(chave):
                    self.campos[chave].set(metadados[chave])

            self.lbl_status.config(
                text=f"{len(medicoes)} parametros validos | {len(rejeitadas)} linhas descartadas."
            )

            if not medicoes:
                messagebox.showwarning("Aviso", "Nenhuma medicao valida encontrada nesta planilha.")
        except Exception as e:
            messagebox.showerror("Erro", f"Falha ao ler a planilha:\n{e}")

    def acao_processar_e_gerar(self):
        if not self.medicoes_carregadas:
            messagebox.showwarning("Atencao", "Selecione primeiro uma planilha com medicoes validas.")
            return

        # Coleta e valida os 4 campos obrigatorios antes de gravar ou gerar PDF
        certificado = limpar_texto(self.campos["certificado"].get())
        os_num = limpar_texto(self.campos["os"].get())
        codigo = limpar_codigo_instrumento(self.campos["codigo"].get())
        tecnico_nome = padronizar_tecnico(self.campos["tecnico"].get())

        faltando = []
        if not certificado:
            faltando.append("N. Certificado")
        if not os_num:
            faltando.append("Ordem de Servico")
        if not codigo:
            faltando.append("Codigo Instrumento")
        if not tecnico_nome:
            faltando.append("Tecnico")

        if faltando:
            messagebox.showwarning(
                "Campos Obrigatorios",
                "Preencha os seguintes campos antes de gerar o certificado:\n- " + "\n- ".join(faltando)
            )
            return

        try:
            # Banco de dados
            caminho_db = os.path.join(BASE_DIR, "schulz_metrologia.db")
            db = ConexaoBanco(caminho_db)
            db.conectar()
            db.criar_tabelas()

            tec = Tecnico(tecnico_nome, "Técnico executante", 2)
            id_tec = tec.salvar(db)

            equip = Equipamento(
                codigo,
                limpar_texto(self.campos["denominacao"].get()) or "Dispositivo de controle",
                limpar_texto(self.campos["fabricante"].get()) or "Não consta"
            )
            id_eq = equip.salvar(db)

            # Apaga medicoes antigas deste equipamento
            db.cursor.execute("DELETE FROM medicoes WHERE id_equipamento = ?", (id_eq,))
            db.conn.commit()

            for item in self.medicoes_carregadas:
                med = Medicao(
                    id_equipamento=id_eq,
                    id_tecnico=id_tec,
                    nome_parametro=item["nome_parametro"],
                    valor_nominal=item["valor_nominal"],
                    tol_pos=item["tol_pos"],
                    tol_neg=item["tol_neg"],
                    med_1=item["med_1"],
                    med_2=item["med_2"]
                )
                med.salvar(db)

            # Consulta com JOIN
            db.cursor.execute("""
                SELECT
                    m.nome_parametro, m.valor_nominal, m.tol_positiva, m.tol_negativa,
                    m.valor_obtido, m.erro, m.status
                FROM medicoes m
                JOIN equipamentos e ON m.id_equipamento = e.id_equipamento
                JOIN tecnicos t ON m.id_tecnico = t.id_tecnico
                WHERE e.id_equipamento = ?
                ORDER BY m.id_medicao ASC
            """, (id_eq,))
            resultados = db.cursor.fetchall()
            db.desconectar()

            # Mostra na tabela
            for row_id in self.tree.get_children():
                self.tree.delete(row_id)

            reprovados = 0
            for r in resultados:
                param, nom, tp, tn, obt, erro, status = r
                if status == "REPROVADO":
                    reprovados += 1
                self.tree.insert("", "end", values=(
                    param, fmt_br(nom), fmt_br(tp), fmt_br(tn), fmt_br(obt), fmt_br(erro), status
                ))

            # RN-05: todos aprovados = APROVADO, qualquer falha = REPROVADO
            parecer_final = "APROVADO" if reprovados == 0 else "REPROVADO"
            self.lbl_parecer.config(text=f"Parecer: {parecer_final}")

            # Gera o PDF
            pasta_saida = os.path.join(BASE_DIR, "certificados_gerados")
            os.makedirs(pasta_saida, exist_ok=True)
            num_cert_limpo = re.sub(r'[\\/*?:"<>|]', "-", certificado)
            nome_pdf = f"Certificado_{num_cert_limpo}_{codigo}_{parecer_final}.pdf"
            caminho_pdf = os.path.join(pasta_saida, nome_pdf)

            dados_cert = {
                "certificado": certificado,
                "os": os_num,
                "data": limpar_texto(self.campos["data"].get()) or datetime.now().strftime("%d/%m/%Y"),
                "codigo": codigo,
                "denominacao": limpar_texto(self.campos["denominacao"].get()) or "Dispositivo de controle",
                "fabricante": limpar_texto(self.campos["fabricante"].get()) or "Não consta",
                "setor": limpar_texto(self.campos["setor"].get()) or "Usinagem I",
                "tecnico": tecnico_nome,
                "signatario": limpar_texto(self.campos["signatario"].get()) or "João Carlos Gomes de Oliveira",
                "padrao": "500.011 - Carl Zeiss",
                "cert_padrao": "241120502390 - Carl Zeiss; de 20/11/2024 - Próxima Calibração: 31/08/2026",
                "procedimento": "Calibração de dispositivo de controle - ITL-0026 (revisão 2)",
                "incerteza": "0,002",
                "fator_k": "2,23",
            }
            gerar_pdf_certificado(caminho_pdf, dados_cert, resultados, parecer_final)

            self.ultimo_pdf_gerado = caminho_pdf
            self.btn_abrir_pdf.config(state="normal")
            self.lbl_status.config(text=f"Certificado salvo em: {caminho_pdf}")
            messagebox.showinfo("Pronto", f"Certificado gerado!\nParecer: {parecer_final}")
        except Exception as e:
            messagebox.showerror("Erro", f"Ocorreu um erro:\n{e}")

    def acao_abrir_pdf(self):
        if self.ultimo_pdf_gerado and os.path.exists(self.ultimo_pdf_gerado):
            os.startfile(self.ultimo_pdf_gerado)


if __name__ == "__main__":
    root = tk.Tk()
    app = AppCalibracaoSchulz(root)
    root.mainloop()