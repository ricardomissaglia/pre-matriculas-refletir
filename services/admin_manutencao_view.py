import os
import streamlit as st
from core.database import executar_com_retry
from core.error_handler import bloco_seguro
from core.tooltips import tip
from services.sla_service import sincronizar_logs_retroativos
from services.financeiro_service import sincronizar_eventos_comissionaveis

def aba_manutencao_adm():
    """Ferramentas exclusivas de saneamento e auditoria para o Administrador."""
    usuario = st.session_state.get("usuario") or {}
    if usuario.get("perfil", "").upper() != "ADMIN":
        st.error("⛔ Acesso restrito à Gestão ADM.")
        return

    st.subheader("🛠️ Manutenção & Saneamento de Dados (Exclusivo ADM)")
    st.caption("Corrija vínculos históricos de professores, sincronize cronogramas ou consulte protocolos de erro.")

    with bloco_seguro("Carregamento de Matrículas e Professores"):
        dados = executar_com_retry(lambda c: c.batch([
            "SELECT id, ra, aluno_nome, curso_sigla, turma, professor, status FROM matriculas ORDER BY id DESC",
            """SELECT p.id, p.nome, c.sigla
               FROM professores p
               LEFT JOIN professor_cursos pc ON p.id = pc.professor_id
               LEFT JOIN cursos c ON pc.curso_id = c.id
               WHERE p.ativo = 1 ORDER BY p.nome ASC"""
        ]))
        mats = dados[0].rows
        profs_rows = dados[1].rows

    profs_por_curso = {}
    todos_profs = []
    for _, pnome, csigla in profs_rows:
        if pnome not in todos_profs:
            todos_profs.append(pnome)
        if csigla:
            profs_por_curso.setdefault(csigla.upper(), [])
            if pnome not in profs_por_curso[csigla.upper()]:
                profs_por_curso[csigla.upper()].append(pnome)

    c1, c2 = st.columns(2, gap="large")
    with c1.container(border=True):
        st.markdown("**👨‍🏫 1. Atualizar Professor em Matrícula Existente**")
        if not mats or not todos_profs:
            st.info("Cadastre professores ativos e matrículas para usar esta ferramenta.")
        else:
            op_mats = {f"#{m[0]} | {m[1]} — {m[2]} ({m[3]}) | Atual: {m[5]}": m for m in mats}
            sel_m = st.selectbox(
                "Selecione a Matrícula:",
                list(op_mats.keys()),
                key="adm_sel_mat_prof",
                help="Escolha a matrícula efetivada cujo docente responsável precisa ser corrigido."
            )
            mat_escolhida = op_mats[sel_m]
            sigla_m = (mat_escolhida[3] or "").upper()
            opcoes_prof = profs_por_curso.get(sigla_m) or todos_profs

            novo_prof = st.selectbox(
                "Novo Professor Habilitado:",
                opcoes_prof,
                key="adm_novo_prof",
                help=tip("prof_habilitado")
            )
            if st.button("💾 Atualizar Professor na Matrícula", type="primary", use_container_width=True):
                with bloco_seguro("Atualizar Professor Histórico"):
                    executar_com_retry(lambda c: c.execute(
                        "UPDATE matriculas SET professor = ? WHERE id = ?",
                        [novo_prof, mat_escolhida[0]]
                    ))
                    st.cache_data.clear()
                    st.success(f"✅ Professor atualizado para **{novo_prof}**!")
                    st.rerun()

    with c2.container(border=True):
        st.markdown("**🔄 2. Sincronização & Saneamento Automático**")
        st.caption("Atualiza os marcos históricos de cronometragem (SLA) e eventos financeiros sem duplicar registros.")
        if st.button("⏱️ Reprocessar Cronometragem (SLA) & Financeiro", use_container_width=True):
            with bloco_seguro("Reprocessamento SLA e Financeiro"):
                sincronizar_logs_retroativos()
                sincronizar_eventos_comissionaveis()
                st.cache_data.clear()
                st.success("✅ Marcos de SLA e eventos financeiros sincronizados com sucesso!")

        st.divider()
        st.markdown("**🔖 3. Últimos Protocolos de Erro (`logs/erros_sistema.log`)**")
        if os.path.exists("logs/erros_sistema.log"):
            with open("logs/erros_sistema.log", encoding="utf-8") as f:
                ultimas_linhas = f.readlines()[-25:]
            st.code("".join(ultimas_linhas) if ultimas_linhas else "Nenhum erro registrado.", language="text")
        else:
            st.success("Nenhum erro registrado até o momento.")
