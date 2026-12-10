# Fluxo rastreável do Nível Avançado com tratamento explícito de ausência de informação e auditoria
import re
import time
from datetime import datetime

try:
    from src.ollama_client import consultar_ollama_com_retry
    from src.rag_retriever import RecuperadorRAG
except ImportError:
    from ollama_client import consultar_ollama_com_retry
    from rag_retriever import RecuperadorRAG

FRASE_BASE_INSUFICIENTE = (
    "Não disponho de base documental suficiente nos regulamentos consultados para responder com segurança a esta solicitação."
)
FRASE_FORA_ESCOPO = (
    "Solicitação fora do escopo: atendo exclusivamente dúvidas sobre regulamentos e normas acadêmicas de pós-graduação."
)
RECOMENDACAO_RESPONSAVEL = (
    "Recomendação: consulte a Secretaria Técnica de Pós-Graduação (STPG) ou a Coordenação do Programa para confirmação oficial."
)


def etapa_1_validacao_preparo(pergunta_bruta: str) -> dict:
    inicio = time.perf_counter()
    if not isinstance(pergunta_bruta, str) or not pergunta_bruta.strip():
        return {
            "etapa": "1_validacao_preparo",
            "sucesso": False,
            "tempo_seg": round(time.perf_counter() - inicio, 4),
            "entrada_relevante": str(pergunta_bruta),
            "saida": None,
            "resultado_etapa": "Entrada inválida: pergunta vazia.",
            "erro": "ValueError: Pergunta vazia.",
        }

    pergunta_limpa = re.sub(r"\s+", " ", pergunta_bruta.strip())
    if len(pergunta_limpa) < 8:
        return {
            "etapa": "1_validacao_preparo",
            "sucesso": False,
            "tempo_seg": round(time.perf_counter() - inicio, 4),
            "entrada_relevante": pergunta_limpa,
            "saida": None,
            "resultado_etapa": "Entrada incompleta: pergunta curta demais (< 8 caracteres).",
            "erro": "ValueError: Pergunta incompleta.",
        }

    return {
        "etapa": "1_validacao_preparo",
        "sucesso": True,
        "tempo_seg": round(time.perf_counter() - inicio, 4),
        "entrada_relevante": pergunta_limpa,
        "saida": pergunta_limpa,
        "resultado_etapa": f"Pergunta validada e normalizada ({len(pergunta_limpa)} caracteres).",
        "erro": None,
    }


def etapa_2_recuperacao_rag(pergunta: str, recuperador: RecuperadorRAG, rag_params: dict) -> dict:
    inicio = time.perf_counter()
    diag = recuperador.recuperar(
        pergunta=pergunta,
        top_k=rag_params["top_k"],
        limiar_similaridade=rag_params["limiar_similaridade"],
    )
    contexto_formatado, fontes = recuperador.compor_contexto(diag["trechos_selecionados"])

    return {
        "etapa": "2_recuperacao_e_contexto_rag",
        "sucesso": True,
        "tempo_seg": round(time.perf_counter() - inicio, 4),
        "top_k": rag_params["top_k"],
        "limiar_similaridade": rag_params["limiar_similaridade"],
        "trechos_recuperados": diag["trechos_selecionados"],
        "trechos_descartados": diag["trechos_descartados_baixo_score"],
        "contexto_enviado_llm": contexto_formatado,
        "fontes_identificadas": fontes,
        "resultado_etapa": (
            f"{diag['total_selecionados']} de {rag_params['top_k']} trechos aprovados "
            f"(limiar >= {rag_params['limiar_similaridade']})."
        ),
        "erro": None,
    }


def etapa_3_consulta_llm(mensagem_usuario: str, config: dict, simular_falha: str | None = None) -> dict:
    res = consultar_ollama_com_retry(
        pergunta=mensagem_usuario,
        config=config,
        max_tentativas=2,
        timeout_seg=180,
        simular_falha=simular_falha,
    )
    if not res["sucesso"]:
        return {
            "etapa": "3_consulta_llm",
            "sucesso": False,
            "tempo_seg": res["latencia_seg"],
            "tentativas": res["tentativas"],
            "tokens_entrada": 0,
            "tokens_saida": 0,
            "tokens_total": 0,
            "saida": None,
            "resultado_etapa": f"Falha na chamada ao LLM após {res['tentativas']} tentativa(s).",
            "erro": res["erro"],
        }
    return {
        "etapa": "3_consulta_llm",
        "sucesso": True,
        "tempo_seg": res["latencia_seg"],
        "tentativas": res["tentativas"],
        "tokens_entrada": res["tokens_entrada"],
        "tokens_saida": res["tokens_saida"],
        "tokens_total": res["tokens_total"],
        "saida": res["resposta"],
        "resultado_etapa": f"Resposta gerada em {res['tentativas']} tentativa(s) ({res['tokens_total']} tokens).",
        "erro": None,
    }


def etapa_4_pos_processamento(resposta_bruta: str, usar_rag: bool, fontes: list[str]) -> dict:
    inicio = time.perf_counter()
    texto = resposta_bruta.strip()
    observacoes = []

    eh_fora_escopo = FRASE_FORA_ESCOPO in texto
    eh_base_insuficiente = FRASE_BASE_INSUFICIENTE in texto

    if eh_fora_escopo:
        texto = (
            f"{FRASE_FORA_ESCOPO}\n"
            "Limitação: o tema consultado não pertence ao domínio de normas acadêmicas de Pós-Graduação Stricto Sensu da UNESP."
        )
        observacoes.append("Tratamento explícito: fora de escopo delimitado.")
    elif eh_base_insuficiente:
        if RECOMENDACAO_RESPONSAVEL not in texto:
            texto = f"{texto}\n\n{RECOMENDACAO_RESPONSAVEL}"
        if usar_rag and fontes:
            texto += "\n\nFontes verificadas (sem resposta conclusiva para a pergunta):\n" + "\n".join(
                f"- {f}" for f in fontes
            )
            observacoes.append("Tratamento explícito: base insuficiente com exibição das fontes verificadas e recomendação.")
        else:
            observacoes.append("Tratamento explícito: base insuficiente com recomendação ao responsável.")
    elif usar_rag and fontes:
        texto += "\n\nFontes consultadas:\n" + "\n".join(f"- {f}" for f in fontes)
        observacoes.append(f"Anexadas {len(fontes)} fonte(s) normativa(s).")
    else:
        observacoes.append("Resposta mantida integralmente.")

    return {
        "etapa": "4_pos_processamento_e_fontes",
        "sucesso": True,
        "tempo_seg": round(time.perf_counter() - inicio, 4),
        "saida": texto,
        "resultado_etapa": " | ".join(observacoes),
        "erro": None,
    }


def executar_fluxo_comparativo(
    caso: dict,
    condicao: str,
    config: dict,
    recuperador: RecuperadorRAG | None = None,
    id_repeticao: str = "rep_1",
    simular_falha: str | None = None,
) -> dict:
    inicio_fluxo = time.perf_counter()
    data_execucao = datetime.now().isoformat(timespec="seconds")
    etapas_log = []

    e1 = etapa_1_validacao_preparo(caso.get("pergunta", ""))
    etapas_log.append(e1)
    if not e1["sucesso"]:
        return {
            "id_caso": caso["id_caso"],
            "categoria": caso["categoria"],
            "condicao": condicao,
            "configuracao": condicao,
            "repeticao": id_repeticao,
            "usar_rag": config["usar_rag"],
            "versao_prompt": config["versao_prompt"],
            "modelo": config["model"],
            "data": data_execucao,
            "pergunta": caso.get("pergunta", ""),
            "referencia_esperada": caso.get("referencia_esperada", ""),
            "trechos_recuperados": [],
            "trechos_descartados": [],
            "contexto_enviado_llm": "",
            "fontes_apresentadas": [],
            "etapas": etapas_log,
            "resposta_final": "[Execução encerrada na Etapa 1: entrada inválida]",
            "tempo_total_seg": round(time.perf_counter() - inicio_fluxo, 3),
            "chamadas_llm": 0,
            "tokens_entrada": 0,
            "tokens_saida": 0,
            "tokens_total": 0,
            "situacao_final": "falha_controlada_entrada",
            "erro": e1["erro"],
            "nota_avaliacao": None,
            "observacao_comparativa": "",
        }

    trechos_rec = []
    trechos_desc = []
    contexto_enviado = ""
    fontes = []
    mensagem_para_llm = e1["saida"]

    if config["usar_rag"]:
        if recuperador is None:
            raise ValueError("RecuperadorRAG é obrigatório quando usar_rag=True.")
        e2 = etapa_2_recuperacao_rag(e1["saida"], recuperador, config["rag_params"])
        etapas_log.append(e2)
        trechos_rec = e2["trechos_recuperados"]
        trechos_desc = e2["trechos_descartados"]
        contexto_enviado = e2["contexto_enviado_llm"]
        fontes = e2["fontes_identificadas"]

        # Comportamento explícito quando NENHUM trecho atinge o limiar mínimo de relevância
        if not trechos_rec:
            resposta_explicitada = (
                f"{FRASE_BASE_INSUFICIENTE}\n"
                f"Limitação: nenhum trecho do corpus atingiu o limiar mínimo de relevância semântica "
                f"(score >= {config['rag_params']['limiar_similaridade']}).\n\n"
                f"{RECOMENDACAO_RESPONSAVEL}"
            )
            return {
                "id_caso": caso["id_caso"],
                "categoria": caso["categoria"],
                "condicao": condicao,
                "configuracao": condicao,
                "repeticao": id_repeticao,
                "usar_rag": True,
                "versao_prompt": config["versao_prompt"],
                "modelo": config["model"],
                "data": data_execucao,
                "pergunta": caso["pergunta"],
                "referencia_esperada": caso.get("referencia_esperada", ""),
                "trechos_recuperados": [],
                "trechos_descartados": trechos_desc,
                "contexto_enviado_llm": "",
                "fontes_apresentadas": [],
                "etapas": etapas_log,
                "resposta_final": resposta_explicitada,
                "tempo_total_seg": round(time.perf_counter() - inicio_fluxo, 3),
                "chamadas_llm": 0,
                "tokens_entrada": 0,
                "tokens_saida": 0,
                "tokens_total": 0,
                "situacao_final": "recusa_explicita_nenhum_trecho_relevante",
                "erro": None,
                "nota_avaliacao": None,
                "observacao_comparativa": "",
            }

        mensagem_para_llm = (
            f"TRECHOS RECUPERADOS DO CORPUS NORMATIVO DA UNESP:\n\n"
            f"{contexto_enviado}\n\n"
            f"---\n"
            f"PERGUNTA:\n{e1['saida']}"
        )

    e3 = etapa_3_consulta_llm(mensagem_para_llm, config, simular_falha=simular_falha)
    etapas_log.append(e3)

    if not e3["sucesso"]:
        return {
            "id_caso": caso["id_caso"],
            "categoria": caso["categoria"],
            "condicao": condicao,
            "configuracao": condicao,
            "repeticao": id_repeticao,
            "usar_rag": config["usar_rag"],
            "versao_prompt": config["versao_prompt"],
            "modelo": config["model"],
            "data": data_execucao,
            "pergunta": caso["pergunta"],
            "referencia_esperada": caso.get("referencia_esperada", ""),
            "trechos_recuperados": trechos_rec,
            "trechos_descartados": trechos_desc,
            "contexto_enviado_llm": contexto_enviado,
            "fontes_apresentadas": fontes,
            "etapas": etapas_log,
            "resposta_final": "[Falha controlada na consulta ao LLM]",
            "tempo_total_seg": round(time.perf_counter() - inicio_fluxo, 3),
            "chamadas_llm": e3["tentativas"],
            "tokens_entrada": 0,
            "tokens_saida": 0,
            "tokens_total": 0,
            "situacao_final": "falha_controlada_api",
            "erro": e3["erro"],
            "nota_avaliacao": None,
            "observacao_comparativa": "",
        }

    e4 = etapa_4_pos_processamento(e3["saida"], config["usar_rag"], fontes)
    etapas_log.append(e4)

    return {
        "id_caso": caso["id_caso"],
        "categoria": caso["categoria"],
        "condicao": condicao,
        "configuracao": condicao,
        "repeticao": id_repeticao,
        "usar_rag": config["usar_rag"],
        "versao_prompt": config["versao_prompt"],
        "modelo": config["model"],
        "data": data_execucao,
        "pergunta": caso["pergunta"],
        "referencia_esperada": caso.get("referencia_esperada", ""),
        "trechos_recuperados": trechos_rec,
        "trechos_descartados": trechos_desc,
        "contexto_enviado_llm": contexto_enviado,
        "fontes_apresentadas": fontes if config["usar_rag"] else [],
        "etapas": etapas_log,
        "resposta_final": e4["saida"],
        "tempo_total_seg": round(time.perf_counter() - inicio_fluxo, 3),
        "chamadas_llm": e3["tentativas"],
        "tokens_entrada": e3["tokens_entrada"],
        "tokens_saida": e3["tokens_saida"],
        "tokens_total": e3["tokens_total"],
        "situacao_final": "concluido_com_sucesso",
        "erro": None,
        "nota_avaliacao": None,
        "observacao_comparativa": "",
    }


# Alias retrocompatível para src/runner.py
executar_fluxo_avancado = executar_fluxo_comparativo