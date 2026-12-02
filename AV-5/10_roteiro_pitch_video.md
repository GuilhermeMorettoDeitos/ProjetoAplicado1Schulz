# Projeto Aplicado I - AV05
## Roteiro de Narração e Ficha de Entrega do Pitch

Equipe: Grupo 15 (Guilherme Moretto Deitos, Luis Marcelo Barbosa, Augusto Giequelin Neto, Edinaldo Garcia)

Curso: Superior de Tecnologia em Segurança Cibernética - SENAI

Empresa parceira: Schulz S.A.

Docentes: Prof. MSc. Hugo Menezes Barra e Prof. Rodrigo Losina

---

## 1. Links Oficiais da Entrega

- **Vídeo Demonstrativo (YouTube - Não Listado):** https://youtu.be/6m_hBfkiez4 ou https://youtu.be/6m_hBfkiez4?si=rv-4Evw-cyJ3SBWA
- **Repositório GitHub Consolidado (AV01 a AV05):** https://github.com/GuilhermeMorettoDeitos/ProjetoAplicado1Schulz
- **Apresentação de Slides:** [09_pitch_schulz.pdf](09_pitch_schulz.pdf) e [09_pitch_schulz.pptx](09_pitch_schulz.pptx)

---

## 2. Divisão de Papéis na Apresentação e no projeto em geral

- **Apresentação, gravação, edição e demonstração prática no vídeo:** Guilherme Moretto Deitos (representante do grupo na narração do pitch e responsável pelo desenvolvimento técnico das etapas AV02 a AV05).
- **Apoio no diagnóstico inicial, mapeamento de anomalias (AV01):** Augusto Giequelin Neto, Edinaldo Garcia e Luis Marcelo Barbosa.

---

## 3. Roteiro Resumido do Vídeo (Conforme Capítulos da Gravação)

- **00:00 a 01:57 — Introdução e O Problema no Laboratório (Slides 01 a 03):**  
  Apresentação do Grupo 15 e da parceria com a Schulz S.A. Explicação do gargalo operacional nas 600 a 700 calibrações mensais feitas nas máquinas MMC, as 50 anomalias levantadas nas planilhas reais e os riscos de erro manual em auditorias ISO 9001 e IATF 16949.

- **01:57 a 03:47 — A Solução, Arquitetura e Banco de Dados (Slides 04 a 07):**  
  Apresentação do executável `Schulz_Calibracao.exe` e do fluxo ponta a ponta: limpeza de dados (ETL), cálculos encapsulados em Python (`04_classes.py`), gravação nas três tabelas do SQLite (`schulz_metrologia.db`) e regras de aprovação (RN-04 e RN-05).

- **03:47 a 04:26 — Estrutura do Repositório GitHub:**  
  Navegação rápida pelo repositório oficial mostrando a organização das entregas desde a AV01 até a AV05 e o `README.md`.

- **04:26 a 10:13 — Execução ao Vivo, Saneamento e Emissão dos Certificados (Slides 08 e 09):**  
  Execução prática do `Schulz_Calibracao.exe` fora do ambiente de desenvolvimento, importação de planilha com dados inconsistentes, verificação do saneamento no SQLite e emissão de dois laudos em PDF: o caso **REPROVADO** (certificado `00091/2026`, peça `703.1208`) e o caso **APROVADO** (certificado `00092/2026`, peça `703.1209`), detalhando como o status é definido.

- **10:13 a 12:15 — Ganhos Operacionais, Próximos Passos e Encerramento (Slides 10 e 11):**  
  Comparativo Antes vs. Depois mostrando a redução superior a 90% no tempo de montagem dos certificados, roadmap de evolução para produção (integração ERP/MES, assinatura digital e painel gerencial) e encerramento.