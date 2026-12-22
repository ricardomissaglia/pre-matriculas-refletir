import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
from services.sla_service import formatar_duracao

def _parse_ts(ts_str: str):
    if not ts_str:
        return None
    try:
        return datetime.fromisoformat(str(ts_str).replace("Z", "").strip()[:19])
    except Exception:
        return None

def renderizar_aba_sla(logs_rows: list):
    """Renderiza o painel executivo de cronometragem, gráficos de gargalo e recordes (Best vs Pior)."""
    st.caption("Análise executiva de velocidade operacional, gargalos do funil e recordes de atendimento por período.")
    if not logs_rows:
        st.info("Nenhum log de etapa registrado até o momento.")
        return

    processos = {}
    for pre_id, aluno, canal, vendedor, status_pre, etapa_cod, ocorrido in logs_rows:
        if pre_id not in processos:
            processos[pre_id] = {
                "ID": pre_id, "Aluno": aluno, "Canal": canal or "-",
                "Operador": vendedor or "-", "Status": status_pre, "etapas": {}
            }
        if etapa_cod and ocorrido:
            processos[pre_id]["etapas"][etapa_cod] = _parse_ts(ocorrido)

    linhas_df = []
    for pid, info in processos.items():
        et = info["etapas"]
        t1, t2, t3 = et.get("1_PRE_MATRICULA"), et.get("2_FICHA_CLIENTE"), et.get("3_EMAIL_SECRETARIA")
        t4, t5 = et.get("4_VALIDACAO_RA"), et.get("5_CONFIRMACAO_PGTO")

        d_cliente = (t2 - t1).total_seconds() if (t1 and t2) else None
        d_ra = (t4 - t2).total_seconds() if (t2 and t4) else None
        d_pgto = (t5 - t4).total_seconds() if (t4 and t5) else None
        ultimo_t = t5 or t4 or t2 or t1
        d_total = (ultimo_t - t1).total_seconds() if (t1 and ultimo_t and ultimo_t > t1) else None

        trilha = (
            f"{'✅' if t1 else '⏳'}Pré → "
            f"{'✅' if t2 else '⏳'}Ficha → "
            f"{'✅' if t3 else '⏳'}E-mail → "
            f"{'✅' if t4 else '⏳'}RA → "
            f"{'✅' if t5 else '⏳'}Pgto"
        )
        etapa_atual = (
            "5. Concluído (Pgto ADM)" if t5 else
            "4. Aguardando Pgto ADM" if t4 else
            "3. Fila Validação RA" if t2 else
            "2. Aguardando Aluno (Portal)"
        )

        # Identifica qual etapa demorou mais neste processo
        tempos_etapas = {
            "Resposta do Cliente (1→2)": d_cliente,
            "Validação RA Secretaria (2→4)": d_ra,
            "Confirmação Pgto ADM (4→5)": d_pgto,
        }
        validos_et = {k: v for k, v in tempos_etapas.items() if v is not None and v > 0}
        maior_gargalo_etapa = max(validos_et, key=validos_et.get) if validos_et else "Em andamento"

        linhas_df.append({
            "Pré #": pid,
            "Aluno": info["Aluno"],
            "Canal": info["Canal"],
            "Comercial / Staff": info["Operador"],
            "Data_Ref": t1.date() if t1 else date.today(),
            "Jornada Visual": trilha,
            "Onde Está Agora": etapa_atual,
            "Maior Gargalo": maior_gargalo_etapa,
            "1. Abertura": t1.strftime("%d/%m %H:%M") if t1 else "-",
            "Cliente (1→2)": formatar_duracao(d_cliente),
            "Secretaria RA (2→4)": formatar_duracao(d_ra),
            "Pgto ADM (4→5)": formatar_duracao(d_pgto),
            "Tempo Total": formatar_duracao(d_total),
            "_sec_cli": d_cliente,
            "_sec_ra": d_ra,
            "_sec_pg": d_pgto,
            "_sec_tot": d_total,
            "_concluido": bool(t4 or t5),
        })

    df_sla = pd.DataFrame(linhas_df)
    min_dt = df_sla["Data_Ref"].min()
    max_dt = df_sla["Data_Ref"].max()

    # Filtros de Período, Canal e Operador
    f1, f2, f3, f4 = st.columns([1.2, 1.2, 1.8, 1.8])
    dt_ini = f1.date_input("📅 Data Inicial:", value=min(min_dt, date.today() - timedelta(days=30)), key="sla_dt_ini")
    dt_fim = f2.date_input("📅 Data Final:", value=max(max_dt, date.today()), key="sla_dt_fim")
    sel_c = f3.multiselect("🏢 Canal / Parceiro:", sorted(df_sla["Canal"].unique()), default=sorted(df_sla["Canal"].unique()), key="sla_canal")
    sel_o = f4.multiselect("👤 Comercial / Staff:", sorted(df_sla["Comercial / Staff"].unique()), default=sorted(df_sla["Comercial / Staff"].unique()), key="sla_op")

    df_f = df_sla[
        (df_sla["Data_Ref"] >= dt_ini) &
        (df_sla["Data_Ref"] <= dt_fim) &
        (df_sla["Canal"].isin(sel_c)) &
        (df_sla["Comercial / Staff"].isin(sel_o))
    ]

    if df_f.empty:
        st.warning("Nenhum processo encontrado para o intervalo de datas e filtros selecionados.")
        return
    # 1. KPIs Executivos
    med_cli = df_f["_sec_cli"].dropna().mean() if not df_f["_sec_cli"].dropna().empty else None
    med_ra = df_f["_sec_ra"].dropna().mean() if not df_f["_sec_ra"].dropna().empty else None
    med_pg = df_f["_sec_pg"].dropna().mean() if not df_f["_sec_pg"].dropna().empty else None
    med_tot = df_f["_sec_tot"].dropna().mean() if not df_f["_sec_tot"].dropna().empty else None

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.container(border=True).metric("📋 Vendas / Leads", len(df_f))
    k2.container(border=True).metric("📱 Média Cliente", formatar_duracao(med_cli))
    k3.container(border=True).metric("🏛️ Média Sec. RA", formatar_duracao(med_ra))
    k4.container(border=True).metric("💰 Média Pgto ADM", formatar_duracao(med_pg))
    k5.container(border=True).metric("⏱️ Ciclo Médio Total", formatar_duracao(med_tot))

    # 2. Destaques: THE BEST OF BEST vs. PIOR TEMPO DE RESPOSTA
    df_validos_tempo = df_f[df_f["_sec_tot"].notna() & (df_f["_sec_tot"] > 0)]
    c_best, c_worst = st.columns(2, gap="large")

    with c_best.container(border=True):
        st.markdown("**🏆 The Best of Best (Venda / Jornada Mais Rápida)**")
        if df_validos_tempo.empty:
            st.caption("Aguardando conclusão de etapas com diferença de horário para apurar o recorde.")
        else:
            best = df_validos_tempo.sort_values("_sec_tot", ascending=True).iloc[0]
            st.success(
                f"⚡ **{best['Tempo Total']}** — Aluno: **{best['Aluno']}** (Pré #{best['Pré #']})\n\n"
                f"🏢 Canal: **{best['Canal']}** | 👤 Operador: **{best['Comercial / Staff']}** | Status: `{best['Onde Está Agora']}`"
            )

    with c_worst.container(border=True):
        st.markdown("**🐢 Pior Tempo de Resposta (Maior Gargalo no Período)**")
        if df_validos_tempo.empty:
            st.caption("Aguardando dados de tempo entre etapas no período selecionado.")
        else:
            worst = df_validos_tempo.sort_values("_sec_tot", ascending=False).iloc[0]
            st.error(
                f"⏳ **{worst['Tempo Total']}** — Aluno: **{worst['Aluno']}** (Pré #{worst['Pré #']})\n\n"
                f"🏢 Canal: **{worst['Canal']}** | 🚦 Gargalo: **{worst['Maior Gargalo']}**"
            )

    # 3. Gráficos Visuais: Funil de Etapas & Tempo Médio por Etapa (em minutos)
    g1, g2 = st.columns(2, gap="large")
    with g1.container(border=True):
        st.markdown("**📊 Volume de Processos por Etapa Atual (Funil)**")
        df_funil_chart = df_f.groupby("Onde Está Agora", as_index=False).agg(Processos=("Pré #", "count")).set_index("Onde Está Agora")
        st.bar_chart(df_funil_chart, height=220)

    with g2.container(border=True):
        st.markdown("**⏱️ Tempo Médio por Etapa (em Minutos — Onde Está o Gargalo)**")
        dados_tempos_chart = pd.DataFrame({
            "Etapa": ["1. Resposta Cliente", "2. Validação RA", "3. Confirmação Pgto"],
            "Minutos Médios": [
                round((med_cli or 0) / 60, 1),
                round((med_ra or 0) / 60, 1),
                round((med_pg or 0) / 60, 1),
            ]
        }).set_index("Etapa")
        st.bar_chart(dados_tempos_chart, height=220)

    # 4. Tabela Analítica Completa
    st.markdown("#### 🔍 Detalhamento Cronometrado por Aluno")
    colunas_ocultar = ["Data_Ref", "_sec_cli", "_sec_ra", "_sec_pg", "_sec_tot", "_concluido"]
    st.dataframe(df_f.drop(columns=colunas_ocultar), use_container_width=True, hide_index=True)
