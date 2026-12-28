import streamlit as st
import pandas as pd
from datetime import date
from core.database import init_db, executar_com_retry
from core.security import exigir_acesso
from core.layout import renderizar_menu
from core.error_handler import bloco_seguro

with bloco_seguro("Inicialização de Alunos & Checklists", parar_pagina=True):
    init_db()
    exigir_acesso("VALIDACAO_RA")
    renderizar_menu(mostrar_voltar=True)

st.title("🎓 Gestão de Alunos, Status & Checklists Externos")
st.caption("Controle de matrículas efetivadas, datas de vigência, status acadêmico e lançamento manual no Proesc, EaD e Contrato.")

with bloco_seguro("Carregamento de Matrículas", parar_pagina=True):
    rows_mats = executar_com_retry(lambda c: c.execute("""
        SELECT m.id, m.ra, m.aluno_nome, m.aluno_cpf, m.curso_sigla, m.turma, m.professor, m.dia_hora,
               m.status, COALESCE(m.data_inicio, ''), COALESCE(m.data_termino, ''),
               COALESCE(m.proesc_ok, 0), COALESCE(m.ead_ok, 0), COALESCE(m.contrato_ok, 0),
               COALESCE(m.origem_base, 'NOVA'), COALESCE(m.observacao_academica, ''),
               COALESCE(p.canal, 'Base Legada')
        FROM matriculas m
        LEFT JOIN pre_matriculas p ON m.pre_matricula_id = p.id
        ORDER BY m.id DESC
    """)).rows

if not rows_mats:
    st.info("Nenhuma matrícula efetivada encontrada no banco até o momento.")
    st.stop()

df = pd.DataFrame(rows_mats, columns=[
    "ID", "RA", "Aluno", "CPF", "Curso", "Turma", "Professor", "Horário",
    "Status", "Início", "Término", "Proesc", "EaD", "Contrato", "Base", "Observação", "Canal"
])
ativos_df = df[df["Status"] == "ATIVA"]
pend_proesc = int((ativos_df["Proesc"] == 0).sum())
pend_ead = int((ativos_df["EaD"] == 0).sum())
pend_ctr = int((ativos_df["Contrato"] == 0).sum())

k1, k2, k3, k4 = st.columns(4)
k1.container(border=True).metric("🎓 Alunos Ativos", len(ativos_df))
k2.container(border=True).metric("📋 Pendentes Proesc", pend_proesc)
k3.container(border=True).metric("💻 Pendentes EaD", pend_ead)
k4.container(border=True).metric("✍️ Contratos Pendentes", pend_ctr)

st.divider()

f1, f2, f3, f4 = st.columns(4)
status_disp = sorted(df["Status"].unique().tolist())
sel_status = f1.multiselect("Status Acadêmico:", status_disp, default=["ATIVA"] if "ATIVA" in status_disp else status_disp, help="Filtre alunos ativos, cancelados, concluídos ou fantasmas.")
profs_disp = sorted(df["Professor"].unique().tolist())
sel_prof = f2.multiselect("Professor:", profs_disp, default=profs_disp, help="Filtre a listagem por docente responsável.")
cursos_disp = sorted(df["Curso"].unique().tolist())
sel_curso = f3.multiselect("Curso:", cursos_disp, default=cursos_disp, help="Filtre por sigla de curso.")
filtro_chk = f4.selectbox(
    "Filtro de Checklist:",
    ["Todos", "Com Pendência (Proesc/EaD/Contrato)", "100% Concluídos"],
    help="Localize rapidamente alunos que ainda precisam ser lançados no Proesc, EaD ou assinar contrato."
)

df_view = df[df["Status"].isin(sel_status) & df["Professor"].isin(sel_prof) & df["Curso"].isin(sel_curso)].copy()
if filtro_chk == "Com Pendência (Proesc/EaD/Contrato)":
    df_view = df_view[(df_view["Proesc"] == 0) | (df_view["EaD"] == 0) | (df_view["Contrato"] == 0)]
elif filtro_chk == "100% Concluídos":
    df_view = df_view[(df_view["Proesc"] == 1) & (df_view["EaD"] == 1) & (df_view["Contrato"] == 1)]

df_exibir = df_view.copy()
for col_flag in ("Proesc", "EaD", "Contrato"):
    df_exibir[col_flag] = df_exibir[col_flag].map({1: "✅ SIM", 0: "⏳ NÃO"})

st.dataframe(
    df_exibir[["RA", "Aluno", "Curso", "Turma", "Professor", "Status", "Início", "Término", "Proesc", "EaD", "Contrato", "Base", "Observação"]],
    use_container_width=True, hide_index=True
)
csv_alunos = df_exibir.to_csv(index=False, sep=";").encode("utf-8-sig")
st.download_button("📥 Exportar Lista de Alunos (CSV)", data=csv_alunos, file_name="alunos_matriculas_refletir.csv", mime="text/csv")
st.divider()
st.subheader("✏️ Atualizar Checklist Externo, Vigência ou Status do Aluno")

op_mats = {
    f"{r[1]} — {r[2]} ({r[4]} | Prof. {r[6]}) [{r[8]}]": r
    for r in rows_mats
}
sel_mat_lbl = st.selectbox("Selecione o Aluno / RA:", list(op_mats.keys()), help="Escolha a matrícula efetivada para atualizar checklists, datas ou status.")
m_sel = op_mats[sel_mat_lbl]
m_id, m_ra, m_aluno, _, m_curso, m_turma, m_prof, m_hora, m_status, m_ini, m_fim, m_proesc, m_ead, m_ctr, m_base, m_obs, _ = m_sel

status_lista = ["ATIVA", "TRANCADA", "CANCELADA", "CONCLUIDA", "FANTASMA"]

with st.form("form_atualiza_aluno_checklist"):
    c1, c2, c3, c4 = st.columns([1.3, 1.3, 1.2, 1.2])
    novo_status = c1.selectbox(
        "Status Acadêmico *",
        status_lista,
        index=status_lista.index(m_status) if m_status in status_lista else 0,
        help="ATIVA: cursando; TRANCADA: pausada; CANCELADA: rescindida; CONCLUIDA: formou; FANTASMA: pendência cadastral."
    )
    nova_turma = c2.text_input("Turma", value=m_turma, help="Código da turma atual do aluno (permite registrar transferência de turma).")
    nova_ini = c3.text_input("Data Início (AAAA-MM-DD)", value=m_ini, placeholder="Ex: 2026-08-01", help="Data oficial de início das aulas do aluno.")
    nova_fim = c4.text_input("Data Término (AAAA-MM-DD)", value=m_fim, placeholder="Ex: 2027-08-01", help="Data prevista ou efetiva de encerramento do contrato/curso.")

    st.markdown("**Checklist de Plataformas Externas & Documentação:**")
    ck1, ck2, ck3 = st.columns(3)
    chk_proesc = ck1.checkbox("📋 Cadastrado no Proesc", value=bool(m_proesc), help="Marque após lançar o aluno e os boletos no sistema Proesc.")
    chk_ead = ck2.checkbox("💻 Cadastrado no Portal EaD", value=bool(m_ead), help="Marque após liberar o login e a turma do aluno no ambiente EaD.")
    chk_ctr = ck3.checkbox("✍️ Contrato Assinado", value=bool(m_ctr), help="Marque após confirmar o recebimento do contrato assinado pelo responsável.")

    nova_obs = st.text_area("Observação Acadêmica / Financeira", value=m_obs, height=70, help="Registre detalhes de cancelamento, multas, transferências ou acordos especiais.")

    if st.form_submit_button("💾 Salvar Atualização do Aluno", type="primary", use_container_width=True):
        with bloco_seguro("Atualização de Checklist e Status do Aluno"):
            executar_com_retry(lambda c: c.execute("""
                UPDATE matriculas
                SET status = ?, turma = ?, data_inicio = ?, data_termino = ?,
                    proesc_ok = ?, ead_ok = ?, contrato_ok = ?, observacao_academica = ?
                WHERE id = ?
            """, [
                novo_status, nova_turma.strip(), nova_ini.strip(), nova_fim.strip(),
                1 if chk_proesc else 0, 1 if chk_ead else 0, 1 if chk_ctr else 0, nova_obs.strip(), m_id
            ]))
            st.cache_data.clear()
            st.success(f"✅ Ficha e checklists de **{m_aluno}** (`{m_ra}`) atualizados com sucesso!")
            st.rerun()
