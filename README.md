# p2-avancado
Nível Avançado — Comparações e Avaliação do RAG
# Sistema de Apoio à Consulta de Regulamentos de Pós-Graduação via LLM e RAG

Assistente acadêmico desenvolvido para apoiar discentes, docentes e secretarias na consulta e interpretação fundamentada de normas de Pós-Graduação *Stricto Sensu* (Mestrado e Doutorado) com base nos atos normativos oficiais da **UNESP**, executado 100% localmente via **Ollama**.

## Etapas Concluídas
- **Nível Básico (`p2-basico`):** Protótipo inicial com 8 casos de teste e análise comparativa de temperatura (`0.7` vs `0.0`).
- **Nível Intermediário (`p2-intermediario`):** Fluxo rastreável em 3 etapas, controle de falhas (*retry* limitado e validação de entrada), 10 casos de teste e auditoria de prompts.
- **Nível Avançado — Corpus e Implementação RAG (`p2-avancado`):** Governança de 3 documentos normativos públicos da UNESP, particionamento por artigo, indexação vetorial local (`nomic-embed-text` + `numpy`) e comparação `sem_rag` vs. `rag_padrao_k4` vs. `rag_restrito_k2`.
- **Nível Avançado — Comparações, Avaliação e Recomendação Final (`p2-avancado-final`):** Comparação controlada sob condições estritamente equivalentes (`sem_rag` vs. `com_rag`), protocolo de **3 repetições reais (`rep_1`, `rep_2`, `rep_3`)**, avaliação em duas camadas (recuperação e uso do contexto), recomendação técnica final com condições para piloto e revisão crítica da IDE agêntica.

---

## Corpus Normativo (`data/corpus_referencia/`)
1. `regimento_geral_pos.pdf` — Resolução UNESP nº 22/2019 (*Regimento Geral da Pós-Graduação da Unesp*, excluído o Título III *Lato Sensu*).
2. `normas_complementares_pos.pdf` — Instrução Normativa nº 01/2019 STPG/IBB/UNESP (*Matrículas de Alunos Especiais*).
3. `portaria-unesp-110_2026-licencas-docente.pdf` — Portaria UNESP nº 110/2026 (*Licenças Maternidade, Paternidade e Adoção na Pós-Graduação Stricto Sensu*).

---

## Estrutura do Projeto

```text
.
├── data/
│   ├── corpus_referencia/               # PDFs normativos oficiais da UNESP
│   ├── casos_teste.json                 # Conjunto de 10 casos de teste (Q01–Q10)
│   ├── corpus_manifesto.json            # Governança, vigência e hierarquia normativa
│   ├── indice_rag.npz                   # Matriz local de embeddings (105 chunks × 768 dims)
│   └── indice_rag_meta.json             # Metadados e texto de cada chunk indexado
├── outputs/
│   ├── log_ingestao_rag.json            # Log de limpeza, chunking e indexação
│   ├── execucoes_avancado.json          # Logs completos dos 10 casos (k=4 e k=2)
│   ├── tabela_comparativa_avanc.csv     # Tabela comparativa geral
│   ├── avaliacao_comparativa_rag.json   # Logs das 20 execuções equivalentes e repetições
│   └── tabela_repeticoes_rag.csv        # Resultados consolidados das repetições reais
├── src/
│   ├── __init__.py
│   ├── ollama_client.py                 # Cliente local Ollama com retry, backoff e timeout
│   ├── rag_ingest.py                    # Pré-processamento PDF, chunking por artigo e índice
│   ├── rag_retriever.py                 # Busca por cosseno, limiar e montagem de contexto
│   ├── configs.py                       # Instruções equivalentes (sem_rag vs. com_rag)
│   ├── pipeline.py                      # Fluxo rastreável em 4 etapas + tratamento de ausência
│   ├── runner.py                        # Executor dos 10 casos completos
│   └── avaliacao_comparativa_rag.py     # Executor da comparação controlada e 3 repetições reais
├── README.md
├── RELATORIO_EXECUCAO.md
└── requirements.txt
```

---

## Como Executar

```powershell
# 1. Garantir modelos no Ollama
ollama pull llama3.2
ollama pull nomic-embed-text

# 2. Ativar ambiente virtual e instalar dependências
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 3. Gerar o índice vetorial local (caso ainda não exista em data/)
python src/rag_ingest.py

# 4. Executar a comparação controlada (4 casos) e as 3 repetições reais (3 casos)
python src/avaliacao_comparativa_rag.py
```

A avaliação completa em duas camadas, a recomendação técnica final, as condições para o piloto e a revisão crítica da IDE agêntica estão documentadas em [`RELATORIO_EXECUCAO.md`](RELATORIO_EXECUCAO.md).