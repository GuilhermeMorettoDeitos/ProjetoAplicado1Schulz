# Projeto Aplicado I - AV04
## Finalização da Construção do MVP e Geração do Executável

Equipe: Grupo 15 (Guilherme Moretto Deitos, Luis Marcelo Barbosa, Augusto Giequelin Neto, Edinaldo Garcia)

Curso: Superior de Tecnologia em Segurança Cibernética - SENAI

Empresa parceira: Schulz S.A.

Docentes: Prof. MSc. Hugo Menezes Barra e Prof. Rodrigo Losina

Repositório: https://github.com/GuilhermeMorettoDeitos/ProjetoAplicado1Schulz

---

## 1. Introdução

Nas entregas anteriores a equipe levantou o problema do laboratório de metrologia da Schulz e as regras de higienização das planilhas (AV01), modelou o banco SQLite (AV02) e criou as classes em Python com Programação Orientada a Objetos (AV03).

Nesta entrega (AV04) juntamos tudo em uma aplicação com interface, o arquivo `07_gerador_certificado.py`, e geramos o executável `Schulz_Calibracao.exe` para Windows. Assim o técnico não precisa de terminal nem de IDE: ele abre o executável, escolhe a planilha e recebe o certificado de calibração em PDF com o resultado APROVADO ou REPROVADO.

## 2. Arquitetura final

Arquivos do projeto:

- `04_classes.py`: classes ConexaoBanco, Tecnico, Equipamento e Medicao (AV03)
- `07_gerador_certificado.py`: ETL, geração do PDF e interface (Tkinter)
- `build_script.bat`: gera o executável com o PyInstaller
- `requirements.txt`: bibliotecas usadas (openpyxl, fpdf2 e pyinstaller)
- `schulz_metrologia.db`: banco SQLite, criado automaticamente na primeira execução

Fluxo da solução, de ponta a ponta:

```
Planilha da Schulz (.xlsx / .xlsm)
        |
        v
1. Ingestão e ETL (07_gerador_certificado.py)
   - lê a planilha (exportação Calypso ou planilha Registro)
   - limpa os dados (nulos, sufixo _TESTE, #VALUE!, datas)
   - junta a medição 1 e a medição 2 de cada cota
        |
        v
2. Classes em POO (04_classes.py)
   - Tecnico e Equipamento
   - Medicao calcula a média, o erro e o status (RN-04)
        |
        v
3. Banco SQLite (schulz_metrologia.db)
   - grava tecnicos, equipamentos e medicoes
   - consulta com JOIN para pegar os dados consolidados
        |
        v
4. Emissão do certificado
   - parecer final APROVADO / REPROVADO (RN-05)
   - mostra a tabela na tela
   - gera o certificado em PDF
```

### Regras de higienização aplicadas (AV01)

- Textos: remove espaços extras e quebras de linha.
- Valores nulos como "----", "???", "nan" e "Não consta" são tratados como vazios.
- O sufixo "_TESTE" do código do instrumento é removido (ex.: 703.1209_TESTE vira 703.1209).
- Datas vazias ou "00/00/0000" viram a data de hoje, e datas no formato ISO viram dd/mm/aaaa.
- Números com vírgula, unidades coladas e valores como "#VALUE!" são tratados, e linhas que não dá para converter são descartadas.
- O nome do técnico é padronizado (ex.: "José A. Rosa Jr" vira "Jose Alcides Rosa Junior").
- Na exportação do Calypso, as leituras repetidas de uma mesma cota viram a medição 1 e a medição 2. Cota com menos de 2 leituras é descartada.

### Regras de cálculo

- Valor obtido = média da medição 1 e da medição 2.
- Erro = valor obtido - valor nominal.
- RN-04: a cota é APROVADA se o valor obtido ficar entre (nominal + tolerância negativa) e (nominal + tolerância positiva). Se não, é REPROVADA.
- RN-05: o certificado é APROVADO só se todas as cotas forem aprovadas. Qualquer cota reprovada deixa o certificado REPROVADO.

## 3. Como gerar o executável (build)

Precisa de Python 3.11 e de Windows.

1. Coloque na mesma pasta: `04_classes.py`, `07_gerador_certificado.py`, `requirements.txt` e `build_script.bat`.
2. Dê um duplo clique no `build_script.bat`.
3. O script faz duas coisas:
   - instala as bibliotecas: `python -m pip install pyinstaller openpyxl fpdf2`
   - gera o executável:
     `python -m PyInstaller --noconfirm --onefile --windowed --name Schulz_Calibracao --add-data "04_classes.py;." --hidden-import=04_classes 07_gerador_certificado.py`
4. No final ele copia o `Schulz_Calibracao.exe` da pasta `dist` para a pasta do projeto e mostra a mensagem [SUCESSO]. Se aparecer [ERRO], é só ler o log acima da mensagem.

Observações:

- `--onefile` gera um único arquivo e `--windowed` não abre a janela do terminal.
- `--hidden-import=04_classes` é necessário porque o módulo é carregado com `import_module`, e o PyInstaller não percebe isso sozinho.
- O executável não precisa de Python instalado no computador do técnico.

## 4. Manual do usuário (técnico da Schulz)

Instalação: copiar o `Schulz_Calibracao.exe` para uma pasta do computador. O banco `schulz_metrologia.db` e a pasta `certificados_gerados` são criados ao lado do executável.

Passo a passo:

1. **Abrir o programa.** Dê um duplo clique em `Schulz_Calibracao.exe`.

   ![Tela inicial](prints/01_tela_inicial.png)

2. **Selecionar a planilha.** Clique em "Selecionar Planilha" e escolha o arquivo .xlsx ou .xlsm exportado da máquina de medição. A barra de baixo mostra quantos parâmetros válidos foram lidos e quantas linhas foram descartadas.

   ![Carregando planilha](prints/02_carregando_planilha.png)
   ![Planilha carregada](prints/02_planilha_carregada.png)

3. **Conferir os dados.** Os campos (código do instrumento, denominação, fabricante, setor, ordem de serviço, e técnico) são preenchidos com o que veio da planilha. Se precisar, corrija. O código do instrumento e o técnico são obrigatórios.

4. **Gerar o certificado.** Clique em "Gerar Certificado". Os dados são gravados no banco, a tabela de resultados aparece na tela e o parecer final é mostrado (APROVADO ou REPROVADO).

   ![Resultado](prints/03_resultado.png)

5. **Abrir o PDF.** Clique em "Abrir PDF". O arquivo fica na pasta `certificados_gerados`, com o nome `Certificado_<numero>_<codigo>_<parecer>.pdf`.

   ![Certificado em PDF](prints/04_certificado_pdf.png)

Mensagens de erro mais comuns:

| Mensagem | O que fazer |
|---|---|
| Nenhuma medição válida encontrada | Ver se a planilha tem as leituras preenchidas |
| Selecione primeiro uma planilha | Clicar em "Selecionar Planilha" antes de gerar |
| Preencha o código do instrumento e o técnico | Completar os dois campos |
| Falha ao ler a planilha | Conferir se o arquivo é .xlsx ou .xlsm e se não está aberto em outro programa |

## 5. Plano de testes

| Caso | Entrada | Resultado esperado | Resultado |
|---|---|---|---|
| CT01 - Certificado aprovado | `planilha_teste_aprovado.xlsx` (Calypso, instrumento 703.1209_TESTE) | 6 cotas aprovadas e parecer APROVADO | Conferido no banco: as 6 cotas ficaram APROVADO |
| CT02 - Certificado reprovado | Planilha do instrumento 703.1208 | Cotas de posição acima da tolerância e parecer REPROVADO | Conferido no banco: 14 cotas, 8 APROVADO e 6 REPROVADO (todas de POSIÇÃO) |
| CT03 - Sufixo _TESTE | Código 703.1209_TESTE | Código salvo como 703.1209 | Conferido no banco: equipamento 703.1209 |
| CT04 - Planilha sem medições válidas | Planilha com as leituras vazias ou com #VALUE! | Aviso "Nenhuma medição válida" e nenhum certificado gerado | Ocorre um pop-up de erro indicando nenhuma medição válida |
| CT05 - Campos obrigatórios vazios | Gerar com o código do instrumento em branco | Aviso pedindo para preencher o campo | Mensagem pop-up de aviso pedindo para preencher o dado faltante |
| CT06 - Mesmo instrumento duas vezes | Gerar o certificado do 703.1208 de novo | As medições antigas são apagadas e o banco não duplica | O arquivo não é duplicado e as medições são sobreescritas no arquivo original |

Exemplos tirados do banco `schulz_metrologia.db` (valor obtido x tolerância):

- 62P_DIÂMETRO 1: nominal 6,075, obtido 6,079, erro 0,004, tolerância de -0,010 a +0,010, então APROVADO.
- 62P_POSIÇÃO 1: nominal 0,000, obtido 0,430, tolerância de 0,000 a +0,100, então REPROVADO.
- 13P_POSIÇÃO 1: nominal 0,000, obtido 0,959, tolerância de 0,000 a +0,100, então REPROVADO.

Os PDFs gerados nos testes ficam na pasta de resultados enviada junto com o executável.

## 6. Conclusões

Nesta etapa conseguimos juntar todas as partes do projeto em um sistema só, que lê a planilha, limpa os dados, grava no SQLite, calcula o resultado das medições e emite o certificado em PDF com o parecer. O executável deixa o uso mais simples, porque o técnico não precisa instalar nada além do próprio arquivo.

O que aprendemos:

- Planilhas reais têm muitos problemas (nulos, erros de fórmula, nomes diferentes), então a higienização foi uma parte importante do trabalho.
- Separar o código em classes (POO) deixou o cálculo e a gravação no banco mais fáceis de testar.
- Para gerar o executável foi preciso cuidar dos caminhos dos arquivos, porque o programa roda de um jeito dentro do .exe e de outro no VS Code.

Limitações e melhorias possíveis:

- Os dados do padrão utilizado, do procedimento e da incerteza ainda são fixos no código.
- O número do certificado é digitado pelo técnico, e poderia ser gerado automaticamente (varia de acordo com a preferência do operador).
- Só existe versão para Windows (Inicialmente o programa iria rodar também em um container docker, no entanto, devido as claras exigências da entrega AV04, a ideia teve que ser retirada do projeto, mantendo apenas o executavel).
- O sistema poderia ler outros formatos de planilha da Schulz.