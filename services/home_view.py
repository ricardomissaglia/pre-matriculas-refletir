import streamlit as st
import pandas as pd
from datetime import datetime
from core.database import executar_com_retry
from core.error_handler import bloco_seguro
from services.sla_service import sincronizar_logs_retroativos
from services.sla_dashboard_view import renderizar_aba_sla

@st.cache_data(ttl=30, show_spinner=False)
def carregar_dados_dashboard(perfil: str, canal: str):
    """Carrega indicadores e logs de cronometragem em batch."""
    sincronizar_logs_retroativos()

    def _fetch(client):
        if perfil in ("ADMIN", "STAFF"):
            res = client.batch([
                "SELECT COUNT(*) FROM pre_matriculas WHERE status = 'AGUARDANDO_CLIENTE'",
                "SELECT COUNT(*) FROM pre_matriculas WHERE status = 'EM_VALIDACAO'",
                "SELECT COUNT(*) FROM matriculas WHERE status = 'ATIVA'",
                "SELECT COUNT(*) FROM cursos WHERE ativo = 1",
                "SELECT COUNT(*) FROM canais_venda WHERE ativo = 1",
                """SELECT m.ra, m.aluno_nome, m.curso_sigla, m.turma, p.canal, m.professor, m.dia_hora, m.status
                   FROM matriculas m JOIN pre_matriculas p ON m.pre_matricula_id = p.id
                   ORDER BY m.id DESC LIMIT 10""",
                """SELECT p.id, p.nome_contato, p.canal, p.vendedor, p.status, l.etapa_codigo, l.ocorrido_em
                   FROM pre_matriculas p
                   LEFT JOIN logs_etapas_matricula l ON p.id = l.pre_matricula_id
                   ORDER BY p.id DESC"""
            ])
            return {
                "aguardando": res[0].rows[0][0],
                "em_validacao": res[1].rows[0][0],
                "ativas": res[2].rows[0][0],
                "cursos_ativos": res[3].rows[0][0],
                "canais_ativos": res[4].rows[0][0],
                "ultimas": res[5].rows,
                "logs_sla": res[6].rows,
            }
        elif perfil == "PARCEIRO":
            res = client.batch([
                ("SELECT COUNT(*) FROM pre_matriculas WHERE status = 'AGUARDANDO_CLIENTE' AND canal = ?", [canal]),
                ("SELECT COUNT(*) FROM pre_matriculas WHERE status = 'EM_VALIDACAO' AND canal = ?", [canal]),
                ("""SELECT COUNT(*) FROM matriculas m JOIN pre_matriculas p ON m.pre_matricula_id = p.id
                    WHERE m.status = 'ATIVA' AND p.canal = ?""", [canal]),
                "SELECT COUNT(*) FROM cursos WHERE ativo = 1",
                ("""SELECT m.ra, m.aluno_nome, m.curso_sigla, m.turma, m.dia_hora, m.status
                    FROM matriculas m JOIN pre_matriculas p ON m.pre_matricula_id = p.id
                    WHERE p.canal = ? ORDER BY m.id DESC LIMIT 10""", [canal]),
                ("""SELECT p.id, p.nome_contato, p.canal, p.vendedor, p.status, l.etapa_codigo, l.ocorrido_em
                    FROM pre_matriculas p
                    LEFT JOIN logs_etapas_matricula l ON p.id = l.pre_matricula_id
                    WHERE p.canal = ? ORDER BY p.id DESC""", [canal]),
            ])
            return {
                "aguardando": res[0].rows[0][0],
                "em_validacao": res[1].rows[0][0],
                "ativas": res[2].rows[0][0],
                "cursos_ativos": res[3].rows[0][0],
                "canais_ativos": 0,
                "ultimas": res[4].rows,
                "logs_sla": res[5].rows,
            }
        else:
            res = client.batch([
                "SELECT COUNT(*) FROM pre_matriculas WHERE status = 'AGUARDANDO_CLIENTE'",
                "SELECT COUNT(*) FROM matriculas WHERE status = 'ATIVA'",
                "SELECT COUNT(*) FROM cursos WHERE ativo = 1",
                "SELECT m.ra, m.aluno_nome, m.curso_sigla, m.turma, m.status FROM matriculas m ORDER BY m.id DESC LIMIT 10",
            ])
            return {
                "aguardando": res[0].rows[0][0],
                "em_validacao": 0,
                "ativas": res[1].rows[0][0],
                "cursos_ativos": res[2].rows[0][0],
                "canais_ativos": 0,
                "ultimas": res[3].rows,
                "logs_sla": [],
            }

    return executar_com_retry(_fetch)

def renderizar_dashboard():
    usuario = st.session_state.get("usuario") or {}
    perfil = usuario.get("perfil", "STAFF").upper()
    canal = usuario.get("canal") or usuario.get("canal_vinculado", "")
    menus = usuario.get("menus", [])
    primeiro_nome = (usuario.get("nome") or "Usuário").strip().split()[0]

    col_h1, col_h2 = st.columns([3, 1])
    col_h1.title(f"Olá, {primeiro_nome}! 👋")
    col_h2.markdown(
        f"<div style='text-align:right;padding-top:4px;color:#64748b;font-size:0.80rem;'>📅 {datetime.now().strftime('%d/%m/%Y')} &nbsp;|&nbsp; Perfil: <b>{perfil}</b></div>",
        unsafe_allow_html=True
    )

    with bloco_seguro("Carregamento dos Indicadores do Painel", parar_pagina=True):
        dados = carregar_dados_dashboard(perfil, canal)

    aba_geral, aba_sla = st.tabs(["📊 Visão Geral & Operação", "⏱️ Cronometragem & SLA do Funil"])

    with aba_geral:
        em_validacao = dados["em_validacao"]
        if perfil in ("ADMIN", "STAFF"):
            k1, k2, k3, k4 = st.columns(4)
            k1.container(border=True).metric("⏳ Aguardando Cliente", dados["aguardando"])
            k2.container(border=True).metric("📋 Fila Validação RA", em_validacao)
            k3.container(border=True).metric("🎓 Matrículas Ativas", dados["ativas"])
            k4.container(border=True).metric(
                "🏢 Canais / 📚 Cursos" if perfil == "ADMIN" else "📚 Cursos Ativos",
                f"{dados['canais_ativos']} canais | {dados['cursos_ativos']} cursos" if perfil == "ADMIN" else dados["cursos_ativos"]
            )
        elif perfil == "PARCEIRO":
            k1, k2, k3, k4 = st.columns(4)
            k1.container(border=True).metric("⏳ Leads Pendentes", dados["aguardando"])
            k2.container(border=True).metric("🔍 Validação RA", em_validacao)
            k3.container(border=True).metric("🎓 Matrículas Ativas", dados["ativas"])
            k4.container(border=True).metric("📚 Cursos", dados["cursos_ativos"])
        else:
            k1, k2, k3 = st.columns(3)
            k1.container(border=True).metric("⏳ Pendentes", dados["aguardando"])
            k2.container(border=True).metric("🎓 Matrículas Ativas", dados["ativas"])
            k3.container(border=True).metric("📚 Cursos", dados["cursos_ativos"])

        st.subheader("⚡ Ações Rápidas")
        acoes = []
        if perfil == "ADMIN" or "PRE_MATRICULA" in menus or menus == "TODOS":
            acoes.append(("📝 Pré-Matrícula", "pages/Pre_Matricula.py", "primary"))
        if perfil == "ADMIN" or "VALIDACAO_RA" in menus or menus == "TODOS":
            acoes.append((f"✅ Fila RA ({em_validacao})", "pages/Validacao_RA.py", "secondary"))
        if perfil == "ADMIN" or "COMISSOES" in menus or menus == "TODOS":
            acoes.append(("🤝 Comissões", "pages/Comissões.py", "secondary"))
        if perfil == "ADMIN" or "FINANCEIRO" in menus or menus == "TODOS":
            acoes.append(("💰 Financeiro", "pages/Financeiro.py", "secondary"))

        cols_acoes = st.columns(len(acoes) + 1)
        for idx, (label, page_path, btn_type) in enumerate(acoes):
            if cols_acoes[idx].button(label, use_container_width=True, type=btn_type):
                st.switch_page(page_path)

        if cols_acoes[-1].button("🔄 Atualizar", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

        st.subheader("🎓 Últimas Matrículas Efetivadas (RAs Emitidos)")
        if dados["ultimas"]:
            colunas_map = {
                "ADMIN": ["RA Oficial", "Aluno", "Curso", "Turma", "Canal", "Professor", "Horário", "Status"],
                "STAFF": ["RA Oficial", "Aluno", "Curso", "Turma", "Canal", "Professor", "Horário", "Status"],
                "PARCEIRO": ["RA Oficial", "Aluno", "Curso", "Turma", "Horário", "Status"],
                "USER": ["RA Oficial", "Aluno", "Curso", "Turma", "Status"],
            }
            st.dataframe(pd.DataFrame(dados["ultimas"], columns=colunas_map.get(perfil, colunas_map["USER"])), use_container_width=True, hide_index=True)
        else:
            st.info("Nenhuma matrícula efetivada encontrada para este perfil.")

    with aba_sla:
        renderizar_aba_sla(dados.get("logs_sla", []))
