import streamlit as st
import json
from core.database import db_transaction, init_db, executar_com_retry
from core.security import exigir_acesso
from core.layout import renderizar_menu
from core.error_catalog import ErroAmigavel
from core.error_handler import bloco_seguro
from core.tooltips import tip
from services.matricula_service import efetivar_matricula_e_gerar_ra

with bloco_seguro("Inicialização da Fila de Validação", parar_pagina=True):
    init_db()
    exigir_acesso("VALIDACAO_RA")
    renderizar_menu(mostrar_voltar=True)

st.title("✅ Fila de Validação e Geração de RA")

with bloco_seguro("Carregamento da Fila e Professores Habilitados", parar_pagina=True):
    dados_val = executar_com_retry(lambda c: c.batch([
        """SELECT id, canal, vendedor, cursos_json, condicoes_comerciais, dados_cliente_json, criado_em
           FROM pre_matriculas WHERE status = 'EM_VALIDACAO' ORDER BY id ASC""",
        """SELECT p.id, p.nome, c.sigla
           FROM professores p
           LEFT JOIN professor_cursos pc ON p.id = pc.professor_id
           LEFT JOIN cursos c ON pc.curso_id = c.id
           WHERE p.ativo = 1 ORDER BY p.nome ASC"""
    ]))
    pendentes = dados_val[0].rows
    rows_profs = dados_val[1].rows

profs_por_curso = {}
todos_profs_ativos = []
for pid, pnome, csigla in rows_profs:
    if pnome not in todos_profs_ativos:
        todos_profs_ativos.append(pnome)
    if csigla:
        profs_por_curso.setdefault(csigla.upper(), [])
        if pnome not in profs_por_curso[csigla.upper()]:
            profs_por_curso[csigla.upper()].append(pnome)

if not pendentes:
    st.info("Nenhuma pré-matrícula aguardando validação no momento.")
    st.stop()

for item in pendentes:
    pre_id, canal, vendedor, cursos_json, condicoes, dados_json, criado_em = item
    dados = json.loads(dados_json)
    cursos = json.loads(cursos_json)
    aluno = dados["aluno"]
    resp = dados["responsavel"]
    
    qtd_aprovados = sum(1 for c in cursos if c.get("status_validacao") == "APROVADO")
    
    with st.expander(f"Pré-Matrícula #{pre_id} | Aluno: {aluno['nome']} | Cursos Validados: {qtd_aprovados}/{len(cursos)}", expanded=True):
        col1, col2 = st.columns(2)
        col1.markdown(
            f"**Aluno:** {aluno['nome']}\n\n"
            f"**CPF:** {aluno.get('cpf', 'Não inf.')} | **Nasc:** {aluno.get('data_nascimento', '-')}\n\n"
            f"**Mãe:** {aluno.get('nome_mae', '-')}"
        )
        col2.markdown(
            f"**Responsável:** {resp['nome']}\n\n"
            f"**Doc:** {resp.get('documento', '-')} | **Cel:** {resp.get('celular', '-')}\n\n"
            f"**E-mail:** {resp.get('email', '-')} | **Endereço:** {resp.get('endereco', '-')}"
        )

        if condicoes:
            condicoes_seguras = condicoes.replace("$", r"\$")
            linhas_cond = [ln.strip() for ln in condicoes_seguras.splitlines() if ln.strip()]
            with st.container(border=True):
                st.markdown(f"**💳 Condições Comerciais Acordadas** &nbsp;|&nbsp; **Canal:** `{canal}` &nbsp;|&nbsp; **Consultor:** `{vendedor}`")
                for ln in linhas_cond:
                    st.markdown(ln)
        
        st.write("**Atribuição de Turma, Professor Habilitado e Emissão de RA por Curso:**")
        
        for idx, c in enumerate(cursos):
            dia_txt = c.get("dia_completo", c["dia"])
            sigla_c = c["curso"].upper()
            
            if c.get("status_validacao") == "APROVADO":
                st.success(f"🎓 **{c['nome']} ({c['curso']})** — Já aprovado! **RA Emitido:** `{c.get('ra_gerado', '-')}`")
                continue

            lista_profs_opcoes = profs_por_curso.get(sigla_c) or todos_profs_ativos
                
            with st.form(key=f"form_aprova_{pre_id}_{idx}"):
                st.markdown(f"Curso: **{c['nome']} ({c['curso']})** — Horário: `{dia_txt}`")
                c1, c2, c3 = st.columns(3)
                turma = c1.text_input("Código da Turma", value=f"T1-{c['curso']}", help=tip("codigo_turma"))
                professor = c2.selectbox(
                    "Professor Habilitado *",
                    lista_profs_opcoes if lista_profs_opcoes else ["(Cadastre professores em Cadastros & Acessos)"],
                    key=f"prof_{pre_id}_{idx}",
                    help=tip("prof_habilitado")
                )
                
                sugestao_ra_horario = c["dia"] if "-" in c["dia"] else f"{c['dia']}{c['inicio'][:2]}H"
                dia_hora = c3.text_input("Dia/Hora (para o RA)", value=sugestao_ra_horario, help=tip("dia_hora_ra"))
                
                aprovar = st.form_submit_button(f"Aprovar e Gerar RA ({c['curso']})", type="primary")
                
                if aprovar:
                    with bloco_seguro(f"Aprovar Matrícula #{pre_id} ({c['curso']})"):
                        if not lista_profs_opcoes:
                            raise ErroAmigavel(
                                titulo="Nenhum professor ativo cadastrado",
                                mensagem="Cadastre um professor ativo e vincule-o à matéria antes de emitir o RA.",
                                dica="Acesse o menu 'Cadastros & Acessos' para cadastrar."
                            )
                        if not turma.strip() or not dia_hora.strip():
                            raise ErroAmigavel(
                                titulo="Campos da turma incompletos",
                                mensagem="Informe o Código da Turma e o Dia/Hora antes de gerar o RA.",
                                dica="Preencha os dois campos acima e clique novamente em aprovar."
                            )

                        ra = efetivar_matricula_e_gerar_ra(
                            pre_matricula_id=pre_id,
                            curso_idx=idx,
                            aluno_nome=aluno["nome"],
                            aluno_cpf=aluno.get("cpf", ""),
                            curso_sigla=c["curso"],
                            turma=turma.strip(),
                            professor=professor,
                            dia_hora=dia_hora.strip()
                        )
                        st.cache_data.clear()
                        st.success(f"🎓 Matrícula efetivada! **RA Gerado:** `{ra}`")
                        st.rerun()
