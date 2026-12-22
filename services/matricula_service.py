import json
from datetime import datetime
from core.database import db_transaction
from services.financeiro_service import gerar_parcelas_da_matricula
from services.sla_service import registrar_etapa_sla

def validar_conflito_horarios(cursos_selecionados: list[dict]) -> tuple[bool, str]:
    """Valida se há sobreposição de dia e horário entre os cursos escolhidos."""
    for i in range(len(cursos_selecionados)):
        for j in range(i + 1, len(cursos_selecionados)):
            c1, c2 = cursos_selecionados[i], cursos_selecionados[j]
            if c1["dia"] == c2["dia"]:
                if max(c1["inicio"], c2["inicio"]) < min(c1["fim"], c2["fim"]):
                    return False, f"Conflito de horário entre {c1['curso']} ({c1['inicio']}-{c1['fim']}) e {c2['curso']} ({c2['inicio']}-{c2['fim']}) na {c1['dia']}."
    return True, "Sem conflitos."

def efetivar_matricula_e_gerar_ra(pre_matricula_id: int, curso_idx: int, aluno_nome: str, aluno_cpf: str, 
                                  curso_sigla: str, turma: str, professor: str, dia_hora: str) -> str:
    ano_atual = datetime.now().year
    novo_matricula_id = None
    canal_pre = ""
    
    with db_transaction() as client:
        res_pre = client.execute("SELECT cursos_json, canal FROM pre_matriculas WHERE id = ?", [pre_matricula_id])
        cursos_lista = json.loads(res_pre.rows[0][0])
        canal_pre = res_pre.rows[0][1] or ""
        
        res_seq = client.execute("SELECT ultimo_numero FROM sequencia_ra WHERE ano = ?", [ano_atual])
        if res_seq.rows:
            novo_seq = res_seq.rows[0][0] + 1
            client.execute("UPDATE sequencia_ra SET ultimo_numero = ? WHERE ano = ?", [novo_seq, ano_atual])
        else:
            novo_seq = 1
            client.execute("INSERT INTO sequencia_ra (ano, ultimo_numero) VALUES (?, ?)", [ano_atual, novo_seq])
        
        dia_hora_limpo = dia_hora.replace(" ", "").replace(":", "").upper()
        ra_gerado = f"{ano_atual}-{novo_seq:05d}-{curso_sigla.upper()}-{dia_hora_limpo}"
        
        cursos_lista[curso_idx]["status_validacao"] = "APROVADO"
        cursos_lista[curso_idx]["ra_gerado"] = ra_gerado
        
        todos_aprovados = all(c.get("status_validacao") == "APROVADO" for c in cursos_lista)
        novo_status_pre = "APROVADA" if todos_aprovados else "EM_VALIDACAO"
        
        res_batch = client.batch([
            (
                "INSERT INTO matriculas (pre_matricula_id, ra, aluno_nome, aluno_cpf, curso_sigla, turma, professor, dia_hora) VALUES (?, ?, ?, ?, ?, ?, ?, ?) RETURNING id",
                [pre_matricula_id, ra_gerado, aluno_nome, aluno_cpf, curso_sigla, turma, professor, dia_hora]
            ),
            (
                "UPDATE pre_matriculas SET cursos_json = ?, status = ? WHERE id = ?",
                [json.dumps(cursos_lista), novo_status_pre, pre_matricula_id]
            )
        ])
        if res_batch and res_batch[0].rows:
            novo_matricula_id = res_batch[0].rows[0][0]

    if novo_matricula_id:
        gerar_parcelas_da_matricula(novo_matricula_id)

    registrar_etapa_sla(
        pre_matricula_id=pre_matricula_id,
        etapa_codigo="4_VALIDACAO_RA",
        canal=canal_pre,
        operador_nome="Secretaria / Staff",
        detalhe=f"RA emitido: {ra_gerado} ({aluno_nome})"
    )
        
    return ra_gerado
