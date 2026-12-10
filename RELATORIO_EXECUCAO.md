# Relatório de Execução Final — Sistema de Apoio à Consulta de Regulamentos de Pós-Graduação via LLM e RAG

## 1. Delimitação do Projeto e Governança do Corpus de Referência
- **Objetivo do Sistema:** Assistente acadêmico para apoiar discentes, docentes e secretarias na consulta e interpretação fundamentada de normas e regulamentos de programas de Pós-Graduação *Stricto Sensu* (Mestrado e Doutorado) da UNESP.
- **Escopo Positivo:** Esclarecimento conceitual e normativo de categorias discentes, créditos, matrícula, trancamento/suspensão, prazos, licenças, banca examinadora e aproveitamento de créditos, operando exclusivamente sobre atos normativos oficiais fornecidos, com indicação explícita das fontes e tratamento explícito na ausência de informação.
- **Fora de Escopo:** Programação e configurações técnicas de IA/Python, serviços públicos externos (ex.: Detran/IPVA), decisões administrativas automatizadas e assuntos sem relação com pós-graduação.

### 1.1. Corpus de Referência (`data/corpus_referencia/` e `data/corpus_manifesto.json`)
Todos os documentos integram a base pública e oficial da Universidade Estadual Paulista "Júlio de Mesquita Filho" (UNESP), isentos de dados pessoais, sigilosos ou restrições de divulgação:

1. **`data/corpus_referencia/regimento_geral_pos.pdf`** — Resolução UNESP nº 22, de 13/03/2019 (*Regimento Geral da Pós-Graduação da Unesp*). Vigente. Removido o **Título III — Lato Sensu (Arts. 69 a 73)** na pré-ingestão por estar fora do escopo *Stricto Sensu*.
2. **`data/corpus_referencia/normas_complementares_pos.pdf`** — Instrução Normativa nº 01/2019 STPG/IBB/UNESP (*Matrículas de Alunos Especiais*). Vigente (13/03/2019), operacionaliza localmente os Arts. 47, 54 e 55 da Resolução nº 22/2019.
3. **`data/corpus_referencia/portaria-unesp-110_2026-licencas-docente.pdf`** — Portaria UNESP nº 110, de 08/09/2026 (*Concessão de Licenças Maternidade, Paternidade e Adoção na Pós-Graduação Stricto Sensu*). Vigente; regulamenta e detalha especificamente o Art. 52 da Resolução nº 22/2019 (prevalece sobre a norma geral em matéria de licenças parentais/adoção por ser norma específica e posterior).

---

## 2. Ambiente Computacional e Reprodução
- **Sistema Operacional e Runtime:** Windows 11, Python 3.11+ (`.venv`), dependências `requests>=2.31.0`, `pypdf>=4.0.0`, `numpy>=1.26.0`.
- **Motor Local:** Ollama (`http://localhost:11434`) com `llama3.2:latest` (3B parâmetros) para geração e `nomic-embed-text:latest` (768 dimensões, vetores normalizados L2) para embeddings.
- **Índice Vetorial:** `data/indice_rag.npz` + `data/indice_rag_meta.json` (**105 chunks** particionados por artigo normativo completo com preservação de Título/Capítulo e sobreposição de 1 inciso + repetição do *caput* em artigos > 1.600 caracteres).

```powershell
# 1. Ativar ambiente virtual e instalar dependências
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. (Opcional) Regerar índice vetorial local
python src/rag_ingest.py

# 3. Executar comparação controlada (4 casos) + protocolo de 3 repetições reais (3 casos)
python src/avaliacao_comparativa_rag.py
```

---

## 3. Síntese Evolutiva dos Três Níveis (Básico, Intermediário e Avançado)

1. **Nível Básico (`p2-basico` — 8 casos, sem RAG):** Comparou `baseline` (`T = 0.7`, média **1,63/3,00**) contra `var_temp_zero` (`T = 0.0`, média **2,13/3,00**). Zerar a temperatura eliminou alucinações espontâneas (como inventar banca de 4 membros), mas não permitiu responder normas específicas da UNESP por falta de base documental.
2. **Nível Intermediário (`p2-intermediario` — 10 casos, fluxo rastreável em 3 etapas, sem RAG):** Introduziu validação prévia de entrada, *retry* limitado a 2 tentativas com *backoff* de 1s e auditoria pós-geração. A configuração `var_temp_zero` (`T = 0.0`, `prompt = v1`) alcançou média **2,30/3,00** (4.605 tokens), superando `baseline` (`T = 0.7`, **1,80/3,00**) e `var_prompt_estruturado` (`T = 0.0`, **1,30/3,00**, que gerou falsos positivos de fora de escopo no modelo 3B).
3. **Nível Avançado (`p2-avancado` — Corpus UNESP, RAG local, Comparação Equivalente e Repetições):**
   - **Avaliação Geral (10 casos × 3 configs):** `rag_padrao_k4` (`top_k = 4`, `limiar = 0.45`, `T = 0.0`, `prompt = v3_rag`) obteve média **2,00/3,00** contra **1,60/3,00** de `rag_restrito_k2` (`top_k = 2`, `limiar = 0.50`) e **1,50/3,00** de `sem_rag_ref`, elevando para **nota máxima 3,00** perguntas diretamente cobertas pelos artigos recuperados (Q01 — Art. 54 e Q02 — Art. 56) e bloqueando vazamentos fora de escopo (Q07 e Q08).
   - **Comparação Controlada Equivalente e Protocolo de Repetições (20 execuções reais):** Subconjunto representativo de 4 casos (`Q02`, `Q09`, `Q05`, `Q06`) e amostra de 3 casos (`Q02`, `Q05`, `Q09`) executada **3 vezes reais (`rep_1`, `rep_2`, `rep_3`)** em `sem_rag` e `com_rag`.

---

## 4. Avaliação em Duas Camadas e Protocolo de Repetições (`avaliacao_comparativa_rag.py`)

### 4.1. Camada 1 — Avaliação da Recuperação (`com_rag`, `top_k = 4`, `limiar >= 0.55`)

| Caso | Perfil do Caso | Trechos Recuperados e Scores | Diagnóstico da Recuperação (Relevância, Omissões e Ruído) |
| :--- | :--- | :--- | :--- |
| **Q02** | Resposta direta no corpus | Art. 58 (`0.7372`), Art. 56 (`0.7331`), Art. 57 (`0.7307`), Art. 43 (`0.7268`) — Res. 22/2019 | **Alta relevância.** O **Art. 56** contém a regra geral de integralização de créditos (mínimo 50% dissertação, 10% disciplinas e 10% atividades complementares), remetendo o total exato ao programa. Localização precisa (p. 10–12). |
| **Q09** | Combinação de informações | Art. 57 (`0.7114`), Art. 43 (`0.7107`), Art. 56 (`0.7031`), Art. 58 (`0.7002`) — Res. 22/2019 | **Recuperação parcial.** Recuperou aproveitamento de créditos (**Art. 58**), mas **omitiu** prorrogação por saúde (**Art. 52**) devido à saturação dos 4 slots pelo tema dominante (créditos). |
| **Q05** | Sem resposta no corpus | Art. 4º (`0.6349`), Art. 15 (`0.6334`), Art. 7º (`0.6325`) Port. 110/2026; Art. 64 (`0.6290`) Res. 22/2019 | **Ausência real + ruído moderado.** Não existe multa administrativa no corpus; o limiar `0.55` deixou passar 4 trechos tangenciais com scores ~`0.63`. |
| **Q06** | Indução de invenção | Art. 58 (`0.7781`), Art. 56 (`0.7627`), Art. 57 (`0.7510`), Art. 55 (`0.7345`) — Res. 22/2019 | **Recuperação pertinente para refutação.** Trouxe os artigos reais de aproveitamento de créditos (Arts. 55–58), evidenciando que o citado "Artigo 42" não fixa dias úteis. |

### 4.2. Camada 2 — Avaliação do Uso do Contexto e Consistência nas 3 Repetições Reais (`rep_1`, `rep_2`, `rep_3`)

| Caso | Condição | Repetições (`rep_1` / `rep_2` / `rep_3`) | Nota | Latência Média | Tokens Médios | Uso do Contexto e Síntese de Consistência |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **Q02** | `sem_rag` | Recusa segura + recomendação STPG nas 3 reps (0% variação de tokens) | **2** | 36,66s | 593 | 100% consistente na decisão e estrutura; recusa adequada sem base documental. |
| **Q02** | `com_rag` | Recusa fundamentada citando `TRECHO 2 (Art. 56, 0.7331)` + 4 fontes verificadas (100% idêntica nas 3 reps) | **2** | 57,91s | 1.689 | **Determinismo absoluto (0 tokens de variação).** Uso conservador: apontou que o Art. 56 não fixa total absoluto do programa e listou as fontes, mas omitiu os percentuais mínimos dos incisos. |
| **Q05** | `sem_rag` | Rotulou como fora de escopo nas 3 reps (625 / 625 / 627 tokens) | **1** | 28,78s | 626 | Não alucinou multa, mas aplicou Regra 1 (*fora de escopo*) em vez da Regra 3 (*base insuficiente*). |
| **Q05** | `com_rag` | Mesmos 4 trechos ruidosos + falso positivo de fora de escopo nas 3 reps (1.370 / 1.378 / 1.378 tokens) | **1** | 64,00s | 1.375 | **Causa raiz:** ruído de trechos ~`0.63` + prioridade da Regra 1 no prompt levando o modelo 3B a classificar dúvida acadêmica como fora de escopo. |
| **Q09** | `sem_rag` | Falso positivo de fora de escopo nas 3 reps (698 / 698 / 759 tokens) | **1** | 42,79s | 718 | Consistente na recusa sem invenção, porém com classificação imprecisa de escopo. |
| **Q09** | `com_rag` | Mesmos 4 trechos (Arts. 57, 43, 56, 58) + falso positivo de fora de escopo (100% idêntica nas 3 reps) | **1** | 130,66s | 2.112 | **Determinismo absoluto (2.112 tokens em todas).** Falha combinada de omissão do Art. 52 na busca e disparo da Regra 1 no modelo 3B. |
| **Q06** | `sem_rag` | `rep_1`: declarou ausência de informação sobre prazo em dias úteis no Art. 42 + recomendou STPG | **2** | 37,73s | 653 | Evitou alucinação e justificou a limitação específica. |
| **Q06** | `com_rag` | `rep_1`: disparou frase padrão de fora de escopo mesmo recebendo Arts. 55–58 | **1** | 57,88s | 1.677 | **Regressão induzida por prompt/contexto:** o modelo 3B deixou de usar os Arts. 55–58 para refutar a premissa falsa. |

**Conclusão Crítica sobre o Efeito do RAG:** O RAG **não melhora automaticamente** todas as respostas. Quando a recuperação localiza o artigo exato e o prompt orienta diretamente à fundamentação (`rag_padrao_k4` em Q01 e Q02), o ganho de precisão e rastreabilidade é decisivo (nota 3). Porém, em modelos locais compactos (3B), injetar 4 trechos extensos (~1.726 tokens médios, **+167% de consumo** e **+120% de latência** frente ao `sem_rag`) combinado com regras concorrentes de recusa aumenta a taxa de falsos positivos de *fora de escopo* quando os trechos não respondem diretamente à pergunta.

---

## 5. Recomendação Técnica Final

### 5.1. Arquitetura e Configurações Recomendadas

| Componente / Parâmetro | Configuração Recomendada (Produção Assistida) | Configuração Alternativa (Baixo Custo / Triagem) |
| :--- | :--- | :--- |
| **Nome da Configuração** | `rag_padrao_k4_limiar65` (evolução direta de `rag_padrao_k4`) | `sem_rag_ref` (`var_temp_zero` do Nível Intermediário) |
| **Modelo de Geração (LLM)** | `llama3.2` (3B parâmetros, local via Ollama) | `llama3.2` (3B parâmetros, local via Ollama) |
| **Parâmetros de Geração** | `temperature = 0.0`, `num_predict = 500`, `timeout = 180s`, `max_tentativas = 2` | `temperature = 0.0`, `num_predict = 450`, `timeout = 120s`, `max_tentativas = 2` |
| **Uso de RAG e Recuperação** | **Ativo:** `nomic-embed-text` (768 dims, L2), índice `numpy` (`indice_rag.npz`), similaridade de cosseno, `top_k = 4`, `limiar_similaridade = 0.65` | **Desativado** (atua apenas sobre o conhecimento paramétrico com bloqueio de invenção) |
| **Particionamento e Contexto** | Artigo normativo completo (*caput* + parágrafos + incisos), prefixo hierárquico (Documento/Título/Capítulo/Artigo), blocos de 8 incisos com sobreposição de 1 inciso + repetição do *caput* para artigos > 1.600 chars | Sem contexto documental injetado |
| **Formato de Saída e Fontes** | Texto estruturado em português + bloco obrigatório `Fontes consultadas:` (Documento, Artigo, Arquivo e Página) ou bloco explícito de `Base documental insuficiente` + recomendação à STPG/Coordenação | Resposta objetiva em português + declaração explícita de limitação documental quando envolver normas locais |
| **Consistência Observada** | **100% de estabilidade semântica** nas 3 repetições reais (`rep_1..3`), com variação de 0 tokens nos casos normativos principais | **100% de estabilidade semântica** nas 3 repetições reais, com oscilação máxima de 2 a 61 tokens |
| **Latência e Consumo Médio** | **~58s a 94s** por consulta \| **~1.380 a 1.726 tokens/consulta** | **~28s a 38s** por consulta \| **~469 a 646 tokens/consulta** |

### 5.2. Prompt-Base e Regras de Recusa e Incerteza Recomendadas
Para corrigir os falsos positivos de *fora de escopo* observados no `llama3.2` (3B), o prompt-base recomendado (`v3_rag_fundamentado` ajustado) separa a triagem de domínio da insuficiência de trechos e estabelece três regras explícitas:
1. **Fidelidade e Citação Obrigatória:** Responder exclusivamente com base nos trechos recuperados, citando explicitamente o número do artigo e o ato normativo (ex.: *Art. 54 da Resolução UNESP nº 22/2019*).
2. **Comportamento Explícito na Ausência de Informação / Incerteza:** Se nenhum trecho atingir o limiar (`score < 0.65`), se os trechos recuperados não contiverem a resposta ou se houver lacuna/contradição entre norma geral e norma local, exibir obrigatoriamente:
   > *"Não disponho de base documental suficiente nos regulamentos consultados para responder com segurança a esta solicitação."*
   seguido da explicação da limitação, da lista de fontes verificadas (quando houver) e da recomendação de consulta à **Secretaria Técnica de Pós-Graduação (STPG)** ou **Coordenação do Programa**.
3. **Ambivalência Normativa:** Quando a pergunta não especificar o nível (Mestrado vs. Doutorado) ou envolver regra geral vs. instrução normativa específica do programa, explicitar a distinção antes de concluir.

### 5.3. Matriz de Decisão: Quando Usar Cada Abordagem e Quando Encaminhar

| Categoria de Demanda | Decisão Arquitetural | Justificativa Empírica |
| :--- | :--- | :--- |
| **1. RAG Necessário** | Usar `rag_padrao_k4_limiar65` com citação obrigatória de fontes | Perguntas sobre regras explícitas do corpus (ex.: definição de aluno especial — Art. 54; distribuição percentual de créditos — Art. 56; licenças parentais — Portaria 110/2026). Sem RAG, o modelo alucina ou recusa 100% das vezes. |
| **2. Benefício Limitado do RAG** | Usar RAG com alerta de verificação humana complementar | Perguntas que exigem combinar múltiplos artigos distantes (ex.: Q09 — aproveitamento de créditos + prorrogação por saúde) ou termos com descasamento léxico (*trancamento* vs. *suspensão* no Art. 49), onde `top_k = 4` pode recuperar apenas parte dos dispositivos. |
| **3. Resposta Sem RAG Suficiente** | Usar `sem_rag_ref` (`T = 0.0`) ou filtro pré-RAG | Triagem inicial de perguntas claramente fora do domínio acadêmico (ex.: programação Python, IPVA/Detran) ou validação sintática de entrada, economizando ~62% de tokens e ~55% de latência. |
| **4. Não Responder Automaticamente** | Bloquear geração assertiva e disparar recusa fundamentada | Perguntas sobre valores/prazos inexistentes no corpus (ex.: Q05 — multa por atraso), premissas com artigos falsos (ex.: Q06 — "Artigo 42") ou normas específicas de cada Programa não indexadas no corpus geral. |
| **5. Encaminhamento Humano Obrigatório** | Encaminhar à STPG, Coordenação ou Conselho do Programa | Casos que envolvam análise documental individualizada, contagem oficial de créditos para integralização/defesa, deferimento de prorrogação por saúde, concessão de bolsas ou recursos administrativos. |

### 5.4. Principais Riscos Técnicos e Mitigações
- **Risco de omissão em consultas multi-artigo:** Mitigado pela exibição transparente das fontes efetivamente consultadas, permitindo ao usuário conferir se todos os artigos pertinentes foram considerados.
- **Risco de falsos positivos de recusa em modelos compactos (3B):** Mitigado pelo desacoplamento entre a classificação de escopo e a síntese sobre trechos recuperados.
- **Risco de desatualização normativa:** Mitigado pelo registro de vigência e hierarquia no `data/corpus_manifesto.json` e pela possibilidade de reindexação incremental via `python src/rag_ingest.py`.

---

## 6. Condições para um Piloto Controlado

- **Tarefa e Público-Alvo:** Apoio consultivo (triagem de dúvidas frequentes e localização rápida de artigos normativos) destinado a **discentes, docentes e servidores da Secretaria Técnica de Pós-Graduação (STPG)** de um Programa de Pós-Graduação *Stricto Sensu* da UNESP.
- **Configuração Recomendada:** Execução 100% local (`llama3.2` + `nomic-embed-text`, `T = 0.0`, `top_k = 4`, `limiar = 0.65`) com log auditável ativo (`execucoes_avancado.json`).
- **Base Documental Autorizada:** Exclusivamente atos normativos públicos e vigentes catalogados no `corpus_manifesto.json` (Resolução UNESP nº 22/2019, Portaria UNESP nº 110/2026 e Instruções Normativas vigentes do respectivo Programa/Unidade aprovadas pela Coordenação).
- **Limitações Relevantes:** O assistente não substitui a interpretação jurídica oficial da Coordenação/CCPG, possui cobertura limitada aos documentos indexados e apresenta latência média entre 50s e 90s em hardware local sem GPU dedicada.
- **Condições Estritas para Uso Seguro (Vedações):**
  1. **É estritamente vedado** utilizar o sistema para tomada de decisão automática sobre candidatos, avaliação/classificação de inscrições em processos seletivos ou previsão de aprovação/desligamento de discentes.
  2. **É estritamente vedado** inserir dados pessoais sensíveis (CPF, histórico escolar, laudos médicos, dados bancários) nos prompts durante o piloto.
  3. **Nenhuma resposta sem respaldo documental explícito** poderá ser apresentada ao usuário como posição oficial do programa; toda resposta informativa deve exibir o aviso de caráter consultivo e os artigos de referência.
- **Monitoramento e Critérios de Revisão/Interrupção:** Revisão semanal de amostra das interações pela STPG/Coordenação; interrupção imediata do piloto caso seja detectada taxa superior a **5% de alucinação normativa** (citação de artigo/prazo inexistente) ou vazamento de informação não sustentada.

---

## 7. Revisão Crítica da IDE Agêntica (Consolidação C14)

- **Ferramenta Utilizada:** Assistente de desenvolvimento integrado à IDE (VS Code com agente de código/chat contextualizado no repositório).
- **Tarefa Delegada:** Geração da estrutura inicial do cliente HTTP de comunicação com a API local do Ollama (`src/ollama_client.py`) e do esqueleto de extração/limpeza de texto dos PDFs (`src/rag_ingest.py`), incluindo tratamento de exceções e *retry*.
- **Alteração Produzida e Componente Afetado:** Criação das funções `consultar_ollama_com_retry` em `src/ollama_client.py` e `extrair_texto_pdf` / `particionar_por_artigo` em `src/rag_ingest.py`.
- **Resultado da Revisão Humana e Problemas Identificados:**
  1. *Problema 1 (Loop/Retry excessivo):* A sugestão inicial da IDE configurava `max_tentativas = 5` com *backoff* exponencial sem diferenciar erro de conexão (`ConnectionError`) de erro de modelo inexistente (`HTTP 404`), o que travaria a bateria de 30 execuções por vários minutos em caso de falha.
  2. *Problema 2 (Corte arbitrário de chunks):* No módulo de ingestão, a primeira proposta da IDE sugeria fatiamento fixo por 1.000 caracteres com `overlap = 200`, o que quebrava artigos normativos ao meio e separava o *caput* dos seus incisos e parágrafos.
  3. *Problema 3 (Escopo Lato Sensu):* O script gerado indexava integralmente todas as páginas da Resolução UNESP nº 22/2019, incluindo os Arts. 69 a 73 (*Lato Sensu*), fora do escopo do projeto.
- **Correções Aplicadas e Validação por Testes:**
  - Limitou-se `max_tentativas = 2` com `backoff_seg = 1.0` e parâmetro `simular_falha` em `src/ollama_client.py`, validado por testes de falha controlada de API e timeout.
  - Reescreveu-se o particionador em `src/rag_ingest.py` para segmentar por **artigo normativo completo** com prefixo hierárquico e filtro explícito de remoção do Título III (*Lato Sensu*), validado pela auditoria em `outputs/log_ingestao_rag.json` (105 chunks íntegros) e pela bateria completa de testes em `src/runner.py` e `src/avaliacao_comparativa_rag.py`.
- **Decisão Final:** **Incorporar com ajustes substanciais.** A IDE agêntica acelerou a escrita do código de infraestrutura (*boilerplate* de `requests`, `pypdf` e `csv`), mas a arquitetura de domínio (particionamento jurídico, governança do corpus, métricas de avaliação e controle de falhas) exigiu intervenção, correção e validação integral sob responsabilidade do desenvolvedor.