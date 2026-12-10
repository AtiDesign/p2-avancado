# Protocolo experimental: Comparação controlada Sem RAG vs. Com RAG e 3 repetições reais
import csv
import json
from pathlib import Path
from configs import CONFIGURACOES_COMPARACAO_RAG
from pipeline import executar_fluxo_comparativo
from rag_retriever import RecuperadorRAG

BASE_DIR = Path(__file__).resolve().parent.parent
CASOS_PATH = BASE_DIR / "data" / "casos_teste.json"
OUT_JSON_PATH = BASE_DIR / "outputs" / "avaliacao_comparativa_rag.json"
OUT_CSV_PATH = BASE_DIR / "outputs" / "tabela_repeticoes_rag.csv"

# Subconjunto representativo de 4 casos (direta no corpus, combinação, ausente e indução de invenção)
SUBCONJUNTO_4_CASOS = ["Q02", "Q09", "Q05", "Q06"]

# Amostra de 3 casos pertencente ao subconjunto acima para o protocolo de 3 repetições reais
AMOSTRA_3_CASOS_REPETICAO = ["Q02", "Q05", "Q09"]
NUM_REPETICOES = 3


def main():
    todos_casos = {c["id_caso"]: c for c in json.loads(CASOS_PATH.read_text(encoding="utf-8"))}
    recuperador = RecuperadorRAG()
    registros = []

    print("=== FASE 1: Comparação Controlada Sem RAG vs. Com RAG (4 casos representativos) ===")
    for condicao, cfg in CONFIGURACOES_COMPARACAO_RAG.items():
        print(f"\n--- Condição: {condicao} ---")
        for cid in SUBCONJUNTO_4_CASOS:
            caso = todos_casos[cid]
            print(f"  -> {cid} ({caso['categoria']}) [rep_1]...", end=" ", flush=True)
            res = executar_fluxo_comparativo(
                caso=caso,
                condicao=condicao,
                config=cfg,
                recuperador=recuperador,
                id_repeticao="rep_1",
            )
            res["etapa_protocolo"] = "comparacao_4_casos"
            registros.append(res)
            print(f"[{res['situacao_final']}] ({res['tempo_total_seg']}s | {res['tokens_total']} tokens)")

    print(f"\n=== FASE 2: Protocolo de Repetições Reais ({len(AMOSTRA_3_CASOS_REPETICAO)} casos x {NUM_REPETICOES} execuções) ===")
    for condicao, cfg in CONFIGURACOES_COMPARACAO_RAG.items():
        print(f"\n--- Condição: {condicao} ---")
        for cid in AMOSTRA_3_CASOS_REPETICAO:
            caso = todos_casos[cid]
            for rep in range(2, NUM_REPETICOES + 1):
                id_rep = f"rep_{rep}"
                print(f"  -> {cid} ({caso['categoria']}) [{id_rep}]...", end=" ", flush=True)
                res = executar_fluxo_comparativo(
                    caso=caso,
                    condicao=condicao,
                    config=cfg,
                    recuperador=recuperador,
                    id_repeticao=id_rep,
                )
                res["etapa_protocolo"] = "repeticao_consistencia"
                registros.append(res)
                print(f"[{res['situacao_final']}] ({res['tempo_total_seg']}s | {res['tokens_total']} tokens)")

    OUT_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON_PATH.write_text(json.dumps(registros, ensure_ascii=False, indent=2), encoding="utf-8")

    colunas = [
        "id_caso",
        "categoria",
        "condicao",
        "repeticao",
        "situacao_final",
        "qtd_trechos",
        "trechos_e_scores",
        "tempo_total_seg",
        "tokens_total",
        "resposta_final",
        "fontes_apresentadas",
    ]
    with OUT_CSV_PATH.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=colunas, delimiter=";")
        writer.writeheader()
        for r in registros:
            trechos_str = ", ".join(
                f"{t['artigo']} ({t['similaridade_cosseno']})" for t in r["trechos_recuperados"]
            )
            writer.writerow({
                "id_caso": r["id_caso"],
                "categoria": r["categoria"],
                "condicao": r["condicao"],
                "repeticao": r["repeticao"],
                "situacao_final": r["situacao_final"],
                "qtd_trechos": len(r["trechos_recuperados"]),
                "trechos_e_scores": trechos_str,
                "tempo_total_seg": r["tempo_total_seg"],
                "tokens_total": r["tokens_total"],
                "resposta_final": r["resposta_final"],
                "fontes_apresentadas": " | ".join(r["fontes_apresentadas"]),
            })

    print(f"\nConcluído! Total de {len(registros)} execuções reais registradas em:")
    print(f"- {OUT_JSON_PATH}")
    print(f"- {OUT_CSV_PATH}")


if __name__ == "__main__":
    main()