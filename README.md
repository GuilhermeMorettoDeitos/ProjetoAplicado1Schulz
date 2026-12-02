# Projeto Aplicado 1 - Schulz

Grupo 15 - SENAI (Superior de Tecnologia em Segurança Cibernética)

Empresa parceira: Schulz S.A.

Docentes: Prof. MSc. Hugo Menezes Barra e Prof. Rodrigo Losina

## Colaboradores

- Guilherme Moretto Deitos
- Luis Marcelo Barbosa
- Augusto Giequelin Neto
- Edinaldo Garcia

## Sobre o projeto

O laboratório de metrologia da Schulz S.A. realiza cerca de 600 a 700 calibrações por mês usando Máquinas de Medição por Coordenadas (MMC). Antes deste projeto, os técnicos copiavam os resultados exportados pelo software Calypso para planilhas intermediárias, faziam os cálculos manualmente e preenchiam cada certificado de calibração na mão.

O sistema desenvolvido automatiza esse fluxo do início ao fim:

- Lê as planilhas de medição nos formatos `.xlsx` e `.xlsm` (exportação do Calypso ou planilha de registro).
- Aplica regras de higienização (ETL) para remover sufixos de teste, tratar campos nulos ou com erro de fórmula e juntar a medição 1 e a medição 2 de cada cota.
- Calcula a média, o erro dimensional e verifica se cada cota está dentro das tolerâncias (regra RN-04).
- Salva técnicos, equipamentos e medições em um banco de dados relacional SQLite (`schulz_metrologia.db`).
- Define o parecer final do instrumento (APROVADO ou REPROVADO, conforme a regra RN-05) e gera o certificado de calibração em PDF.

## Estrutura do repositório

O projeto foi dividido em quatro etapas ao longo da disciplina:

- `AV-1/`: diagnóstico do processo do laboratório, levantamento das anomalias nas planilhas, regras de ETL e especificação de requisitos.
- `AV-2/`: modelagem do banco de dados relacional, scripts SQL (DDL e DML) e testes com dados reais do certificado 00091/2026.
- `AV-3/`: implementação das classes em Python com Programação Orientada a Objetos (`04_classes.py`), script de validação (`05_main.py`), documentação técnica e `Dockerfile`.
- `AV-4/`: aplicação final integrada (`07_gerador_certificado.py`) com interface gráfica em Tkinter, gerador de PDF, script de compilação (`build_script.bat`), executável Windows (`Schulz_Calibracao.exe`) e manual do usuário (`08_mvp_final_manual.md`).
- `AV-5/`: apresentação do pitch técnico-comercial (`09_pitch_schulz.pdf` e `.pptx`), roteiro de narração e ficha de entrega (`10_roteiro_pitch_video.md`).

## Tecnologias utilizadas

- Python 3.11+
- SQLite (persistência local)
- Tkinter (interface gráfica)
- openpyxl (leitura e saneamento das planilhas Excel)
- fpdf2 (geração do certificado em PDF)
- PyInstaller (empacotamento do executável Windows)

## Como executar

### Pelo executável (Windows)

Não precisa ter Python instalado na máquina:

1. Acesse a pasta `AV-4/`.
2. Dê um duplo clique em `Schulz_Calibracao.exe`.
3. Clique em "Selecionar Planilha" e carregue um arquivo `.xlsx` ou `.xlsm`.
4. Preencha os campos obrigatórios (número do certificado, ordem de serviço, código do instrumento e técnico) e clique em "Gerar Certificado".
5. O arquivo PDF será salvo automaticamente na pasta `certificados_gerados/`.

### Pelo código-fonte

1. Entre na pasta `AV-4/` pelo terminal:
   ```bash
   cd AV-4
   ```
2. Crie e ative um ambiente virtual:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```
3. Instale as dependências e rode o programa:
   ```bash
   python -m pip install -r requirements.txt
   python 07_gerador_certificado.py
   ```

### Gerar o executável novamente (build)

Caso altere o código-fonte e precise atualizar o `.exe`, execute o arquivo `build_script.bat` dentro da pasta `AV-4/`. Ele instala as bibliotecas necessárias e gera o novo `Schulz_Calibracao.exe` automaticamente.

## Demonstração em vídeo (AV05)

Vídeo demonstrativo do projeto e execução prática da aplicação: https://youtu.be/6m_hBfkiez4