import streamlit as st
import pandas as pd
from datetime import date
from core.database import init_db, executar_com_retry
from core.security import exigir_acesso
from core.layout import renderizar_menu
from core.error_catalog import ErroAmigavel
from core.error_handler import bloco_seguro
from core.tooltips import tip
from services.financeiro_service import (
    sincronizar_eventos_comissionaveis,
    registrar_baixa_parcela,
    estornar_baixa_parcela,
)

with bloco_seguro("Inicialização do Financeiro de Comissões", parar_pagina=True):
    init_db()
    exigir_acesso("FINANCEIRO")
    renderizar_menu(mostrar_voltar=True)
    sincronizar_eventos_comissionaveis()

usuario = st.session_state["usuario"]
eh_admin = usuario.get("perfil", "").upper() == "ADMIN"

st.title("💰 Financeiro — Apuração & Pagamento de Comissões")
st.caption("Gestão exclusiva de comissões de Canais de Venda, Staffs e Equipe Comercial.")

with bloco_seguro("Carregamento dos Dados Financeiros de Comissões", parar_pagina=True):
    dados_batch = executar_com_retry(lambda c: c.batch([
        """SELECT id, ra, aluno_nome, canal, vendedor, tipo_parcela, vencimento,
                  valor_bruto, valor_liquido, valor_pago, status, data_pagamento, forma_pagamento
           FROM parcelas_financeiras ORDER BY id DESC""",
        """SELECT id, ra, aluno_nome, canal, beneficiario_nome, modalidade_nome,
                  tipo_lancamento, base_calculo, percentual_aplicado, valor_comissao,
                  competencia, status, observacao
           FROM comissoes ORDER BY id DESC"""
    ]))
    rows_eventos = dados_batch[0].rows
    rows_comissoes = dados_batch[1].rows

df_com = pd.DataFrame(rows_comissoes, columns=[
    "ID", "RA", "Aluno", "Canal", "Beneficiário", "Regra Aplicada",
    "Evento", "Base (R$)", "%", "Comissão (R$)", "Competência", "Status", "Obs"
]) if rows_comissoes else pd.DataFrame(columns=[
    "ID", "RA", "Aluno", "Canal", "Beneficiário", "Regra Aplicada",
    "Evento", "Base (R$)", "%", "Comissão (R$)", "Competência", "Status", "Obs"
])

total_liberado = float(df_com[df_com["Status"] == "LIBERADA"]["Comissão (R$)"].sum()) if not df_com.empty else 0.0
total_pago = float(df_com[df_com["Status"] == "PAGA"]["Comissão (R$)"].sum()) if not df_com.empty else 0.0
total_estornado = float(df_com[df_com["Status"] == "ESTORNADA"]["Comissão (R$)"].sum()) if not df_com.empty else 0.0
qtd_aguardando_conf = sum(1 for r in rows_eventos if r[10] == "PENDENTE")

k1, k2, k3, k4 = st.columns(4)
k1.container(border=True).metric("⏳ Comissões Liberadas (A Pagar)", f"R$ {total_liberado:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
k2.container(border=True).metric("✅ Comissões Pagas", f"R$ {total_pago:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
k3.container(border=True).metric("↩️ Comissões Estornadas", f"R$ {total_estornado:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
k4.container(border=True).metric("🔔 Eventos Aguardando Confirmação", qtd_aguardando_conf)

st.divider()

aba_rel, aba_conf, aba_pag = st.tabs([
    "📊 Relatórios Consolidado & Individual",
    "✅ Confirmar Pagamentos do Aluno (ADM)",
    "💸 Liquidar / Pagar Comissões"
])
with aba_rel:
    if df_com.empty:
        st.info("Nenhuma comissão apurada ainda. Confirme o pagamento de uma Matrícula, Material ou 1ª Mensalidade na aba ao lado.")
    else:
        f1, f2, f3 = st.columns(3)
        comps = sorted(df_com["Competência"].unique().tolist(), reverse=True)
        sel_comp = f1.multiselect("Competência (Mês/Ano):", comps, default=comps, key="fin_comp", help=tip("filtro_competencia"))
        canais_disp = sorted(df_com["Canal"].unique().tolist())
        sel_canal = f2.multiselect("Canal de Venda:", canais_disp, default=canais_disp, key="fin_canal", help=tip("canal_venda"))
        benefs_disp = sorted(df_com["Beneficiário"].unique().tolist())
        sel_benef = f3.multiselect("Staff / Comercial / Parceiro:", benefs_disp, default=benefs_disp, key="fin_benef", help=tip("vendedor_resp"))

        df_f = df_com[
            df_com["Competência"].isin(sel_comp) &
            df_com["Canal"].isin(sel_canal) &
            df_com["Beneficiário"].isin(sel_benef)
        ]

        st.subheader("🏢 Relatório Consolidado por Canal & Beneficiário")
        if not df_f.empty:
            df_validas = df_f[df_f["Status"].isin(["LIBERADA", "PAGA"])]
            consolidado = df_validas.groupby(["Canal", "Beneficiário", "Status"], as_index=False).agg(
                Qtd_Eventos=("ID", "count"),
                Base_Total=("Base (R$)", "sum"),
                Total_Comissao=("Comissão (R$)", "sum")
            )
            st.dataframe(consolidado, use_container_width=True, hide_index=True)

        st.subheader("👤 Relatório Individual Analítico")
        st.dataframe(df_f, use_container_width=True, hide_index=True)
        csv_bytes = df_f.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig")
        st.download_button("📥 Exportar Relatório em CSV (Excel)", data=csv_bytes, file_name="relatorio_comissoes_refletir.csv", mime="text/csv")

with aba_conf:
    st.subheader("✅ Confirmação de Recebimento (Matrícula, Material Didático e 1ª Mensalidade)")
    st.caption("Ao confirmar o recebimento abaixo, o sistema calcula e libera automaticamente a comissão do Canal/Vendedor.")

    tipos_nome = {
        "TAXA_MATRICULA": "Taxa de Matrícula",
        "TAXA_MATERIAL": "Material Didático",
        "MENSALIDADE": "1ª Mensalidade"
    }

    pendentes_ev = [r for r in rows_eventos if r[10] == "PENDENTE"]
    confirmados_ev = [r for r in rows_eventos if r[10] == "PAGA"]

    if not pendentes_ev:
        st.success("🎉 Todos os eventos iniciais de matrícula, material e 1ª mensalidade já foram confirmados!")
    else:
        op_ev = {
            f"#{r[0]} | {r[2]} ({r[1]}) — {tipos_nome.get(r[5], r[5])} | Canal: {r[3]} | Valor: R$ {float(r[8]):.2f}": r
            for r in pendentes_ev
        }
        sel_ev = st.selectbox("Selecione o evento para confirmar pagamento:", list(op_ev.keys()), key="sel_ev_conf", help="Escolha a taxa ou parcela inicial cujo pagamento já foi compensado.")
        ev = op_ev[sel_ev]

        c1, c2, c3 = st.columns(3)
        dt_conf = c1.date_input("Data da Confirmação *", value=date.today(), key="dt_ev_conf", help=tip("dt_confirmacao"))
        val_conf = c2.number_input("Valor Confirmado (R$) *", min_value=0.01, value=float(ev[8]), step=10.0, key="val_ev_conf", help=tip("val_confirmado"))
        forma_conf = c3.selectbox("Meio de Recebimento *", ["PIX", "Boleto", "Cartão de Crédito", "Cartão de Débito", "Transferência", "Dinheiro"], key="forma_ev_conf", help="Forma de pagamento utilizada pelo aluno/responsável.")
        obs_conf = st.text_input("Observação / Comprovante (Opcional)", placeholder="Ex: Confirmado no extrato bancário", key="obs_ev_conf", help="Identificador do comprovante, NSU ou observação financeira.")
        if st.button("💾 Confirmar Pagamento e Gerar Comissão", type="primary", key="btn_conf_ev"):
            with bloco_seguro("Confirmação de Evento Comissionável"):
                if not eh_admin:
                    raise ErroAmigavel(
                        titulo="Ação restrita à Gestão ADM",
                        mensagem="Apenas usuários com perfil Administrador podem confirmar o pagamento inicial para liberação de comissão.",
                        dica="Solicite ao ADM a confirmação deste recebimento."
                    )
                registrar_baixa_parcela(ev[0], val_conf, dt_conf.isoformat(), forma_conf, obs_conf)
                st.cache_data.clear()
                st.success("✅ Recebimento confirmado e comissão liberada com sucesso!")
                st.rerun()

    if eh_admin and confirmados_ev:
        with st.expander("↩️ Estornar Confirmação de Pagamento (Auditável)"):
            op_est = {
                f"#{r[0]} | {r[2]} — {tipos_nome.get(r[5], r[5])} | Confirmado R$ {float(r[9]):.2f} em {r[11]}": r[0]
                for r in confirmados_ev
            }
            sel_est_id = st.selectbox("Selecione o lançamento confirmado:", list(op_est.keys()), key="sel_est_ev", help="Escolha o lançamento pago que precisa ser revertido.")
            motivo_est = st.text_input("Motivo do estorno *", placeholder="Ex: Cancelamento dentro do prazo de 7 dias", key="motivo_est_ev", help=tip("motivo_estorno"))
            chk_est = st.checkbox("Confirmo o estorno do recebimento e da comissão vinculada", key="chk_est_ev", help="Marque para habilitar o estorno definitivo da parcela e de sua comissão.")
            if st.button("↩️ Estornar Agora", disabled=not chk_est, key="btn_est_ev"):
                with bloco_seguro("Estorno de Confirmação"):
                    if len(motivo_est.strip()) < 5:
                        raise ErroAmigavel(
                            titulo="Motivo obrigatório",
                            mensagem="Informe uma justificativa clara (mínimo 5 caracteres) para registrar no histórico.",
                            dica="Descreva o motivo do estorno antes de confirmar."
                        )
                    estornar_baixa_parcela(op_est[sel_est_id], motivo_est)
                    st.cache_data.clear()
                    st.success("✅ Estorno concluído!")
                    st.rerun()

with aba_pag:
    st.subheader("💸 Pagamento / Repasse de Comissões Liberadas")
    if df_com.empty or df_com[df_com["Status"] == "LIBERADA"].empty:
        st.info("Nenhuma comissão liberada aguardando pagamento no momento.")
    else:
        df_lib = df_com[df_com["Status"] == "LIBERADA"]
        st.dataframe(df_lib[["ID", "Competência", "Canal", "Beneficiário", "Aluno", "Evento", "Comissão (R$)"]], use_container_width=True, hide_index=True)

        if eh_admin:
            op_pag = {
                f"#{r['ID']} | {r['Beneficiário']} ({r['Canal']}) — {r['Evento']} [{r['Aluno']}] | R$ {r['Comissão (R$)']:.2f}": int(r["ID"])
                for _, r in df_lib.iterrows()
            }
            sels_pag = st.multiselect("Selecione as comissões que foram pagas aos canais/vendedores:", list(op_pag.keys()), key="ms_pag_com", help="Selecione um ou mais lançamentos já transferidos ao beneficiário para dar baixa como PAGA.")
            if st.button("✅ Marcar Comissões como PAGAS", type="primary", disabled=not sels_pag, key="btn_pag_com"):
                with bloco_seguro("Liquidação de Comissões"):
                    ids_pag = [op_pag[k] for k in sels_pag]
                    executar_com_retry(lambda c: c.batch([
                        ("UPDATE comissoes SET status = 'PAGA' WHERE id = ?", [cid]) for cid in ids_pag
                    ]))
                    st.cache_data.clear()
                    st.success(f"✅ {len(ids_pag)} comissão(ões) liquidada(s) como PAGA!")
                    st.rerun()
        else:
            st.caption("Somente a Gestão ADM pode registrar a liquidação final dos repasses.")
