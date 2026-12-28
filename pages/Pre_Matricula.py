import streamlit as st
import json
from email_validator import validate_email, EmailNotValidError
from core.database import executar_com_retry, init_db
from core.security import gerar_token_acesso, exigir_acesso
from core.layout import renderizar_menu
from core.validators import validar_e_formatar_celular
from core.error_catalog import ErroAmigavel
from core.error_handler import bloco_seguro, exibir_aviso_inteligente
from core.tooltips import tip
from services.brevo_service import enviar_link_cliente
from services.pre_matricula_planos_helper import carregar_dados_pre_matricula, renderizar_bloco_comercial
from services.sla_service import registrar_etapa_sla

with bloco_seguro("Inicialização da Pré-Matrícula", parar_pagina=True):
    init_db()
    exigir_acesso("PRE_MATRICULA")
    renderizar_menu(mostrar_voltar=True)

st.markdown("### 📝 Nova Pré-Matrícula")
st.caption("Abertura comercial rápida: escolha os cursos, defina os horários, confirme os valores e envie o link ao cliente.")

with bloco_seguro("Carregamento de Cursos e Canais", parar_pagina=True):
    dados_apoio = carregar_dados_pre_matricula()

CURSOS_DISPONIVEIS = {sigla: nome for sigla, nome in dados_apoio["cursos"]}
LISTA_CANAIS = [nome for _, nome, _ in dados_apoio["canais"]]
MAP_RESP_CANAL = {nome: resp for _, nome, resp in dados_apoio["canais"]}

DIAS_SEMANA = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado"]
HORARIOS = ["08:00", "09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "16:00", "17:00", "18:00", "19:00"]

usuario = st.session_state["usuario"]
eh_admin = (usuario.get("perfil") or "").upper() == "ADMIN"
with st.container(border=True):
    col1, col2 = st.columns(2)
    if not eh_admin:
        canal = col1.text_input("Canal de Venda", value=usuario["canal"], disabled=True, help=tip("canal_venda"))
        operador_formatado = f"{usuario['nome']} ({usuario.get('setor_cargo', 'Operador')})" if usuario.get("setor_cargo") else usuario["nome"]
        vendedor = col2.text_input("Vendedor / Operador Responsável", value=operador_formatado, disabled=True, help=tip("vendedor_resp"))
    else:
        idx_canal = LISTA_CANAIS.index(usuario["canal"]) if usuario["canal"] in LISTA_CANAIS else 0
        canal = col1.selectbox("Canal de Venda", LISTA_CANAIS, index=idx_canal, help=tip("canal_venda"))

        operadores_canal = [
            f"{nome} ({setor})"
            for _, nome, setor, c_vinc in dados_apoio["usuarios"]
            if (c_vinc or "").strip() == canal
        ]

        if not operadores_canal:
            resp_padrao = (MAP_RESP_CANAL.get(canal) or "").strip()
            if resp_padrao:
                operadores_canal = [f"{resp_padrao} (Responsável do Canal)"]
            else:
                operadores_canal = [f"{usuario['nome']} ({usuario.get('setor_cargo', 'Admin')})"]

        operador_atual = f"{usuario['nome']} ({usuario.get('setor_cargo', '')})"
        idx_op = operadores_canal.index(operador_atual) if operador_atual in operadores_canal else 0
        vendedor = col2.selectbox("Vendedor / Operador Responsável", operadores_canal, index=idx_op, help=tip("vendedor_resp"))

    opcoes_cursos = [f"{nome} - {sigla}" for sigla, nome in CURSOS_DISPONIVEIS.items()]
    cursos_escolhidos = st.multiselect("1. Cursos para Matrícula (selecione de 1 a 3 cursos)", opcoes_cursos, max_selections=3, help=tip("cursos_pre"))

horarios_escolhidos_ui = {}
if cursos_escolhidos:
    st.markdown("#### 2. Dias e Horários das Aulas (até 2 encontros por curso)")
    cols_turmas = st.columns(len(cursos_escolhidos))
    for idx, curso_label in enumerate(cursos_escolhidos):
        with cols_turmas[idx].container(border=True):
            st.markdown(f"**📘 {curso_label}**")
            c_d1, c_h1 = st.columns(2)
            dia1 = c_d1.selectbox("1º Dia *", ["Selecione..."] + DIAS_SEMANA, key=f"d1_{curso_label}", help=tip("dia_horario_1"))
            hora1 = c_h1.selectbox("1º Horário *", ["Selecione..."] + HORARIOS, key=f"h1_{curso_label}", help=tip("dia_horario_1"))

            c_d2, c_h2 = st.columns(2)
            dia2 = c_d2.selectbox("2º Dia (Opcional)", ["Nenhum"] + DIAS_SEMANA, key=f"d2_{curso_label}", help=tip("dia_horario_2"))
            hora2 = c_h2.selectbox("2º Horário (Opcional)", ["Nenhum"] + HORARIOS, key=f"h2_{curso_label}", help=tip("dia_horario_2"))

            horarios_escolhidos_ui[curso_label] = [(dia1, hora1), (dia2, hora2)]

with bloco_seguro("Condições Comerciais", parar_pagina=True):
    condicoes, planos_por_curso, condicoes_confirmadas = renderizar_bloco_comercial(cursos_escolhidos, dados_apoio["planos"])

st.markdown("#### 4. Dados de Contato do Cliente / Responsável Financeiro")
with st.container(border=True):
    c_nome, c_cel = st.columns([2, 1])
    nome_contato = c_nome.text_input("Nome do Cliente / Responsável Financeiro *", placeholder="Ex: João da Silva", help=tip("nome_contato_pre"))
    celular_contato = c_cel.text_input("Celular / WhatsApp *", placeholder="(99) 9 9999-9999", help=tip("resp_cel"))

    col3, col4 = st.columns(2)
    email_contato = col3.text_input("E-mail para envio do link seguro *", placeholder="Ex: cliente@email.com", help=tip("email_cliente"))
    email_confirmacao = col4.text_input("Confirme o e-mail *", placeholder="Repita o e-mail do cliente", help="Digite novamente o mesmo e-mail para evitar erros de digitação no envio do link.")
if st.button("🚀 Gerar Link (60 min) e Enviar E-mail ao Cliente", type="primary", use_container_width=True):
    with bloco_seguro("Gerar Link e Salvar Pré-Matrícula"):
        if not cursos_escolhidos or not nome_contato.strip() or not celular_contato.strip() or not email_contato.strip() or not email_confirmacao.strip():
            raise ErroAmigavel(
                titulo="Campos obrigatórios incompletos",
                mensagem="Selecione ao menos 1 curso e preencha o nome, celular e os dois campos de e-mail do Cliente / Responsável Financeiro.",
                dica="Revise os campos marcados com asterisco (*) e tente novamente."
            )

        ok_cel, celular_fmt = validar_e_formatar_celular(celular_contato)
        if not ok_cel:
            raise ErroAmigavel(
                titulo="Celular inválido",
                mensagem=celular_fmt,
                dica="Informe o DDD + 9 dígitos no formato (99) 9 9999-9999."
            )

        if not condicoes_confirmadas:
            raise ErroAmigavel(
                titulo="Confirmação das condições pendente",
                mensagem="Marque a caixa de confirmação no Item 3 atestando que os planos e valores foram conferidos.",
                dica="Confira o resumo consolidado no Item 3 e marque a caixa de confirmação."
            )

        if email_contato.strip().lower() != email_confirmacao.strip().lower():
            raise ErroAmigavel(
                titulo="Os e-mails digitados não coincidem",
                mensagem="O e-mail principal e a confirmação estão diferentes.",
                dica="Verifique se houve algum erro de digitação em um dos dois campos."
            )

        try:
            email_normalizado = validate_email(email_contato.strip(), check_deliverability=True).normalized
        except EmailNotValidError:
            raise ErroAmigavel(
                titulo="Endereço de e-mail inválido",
                mensagem=f"O e-mail '{email_contato.strip()}' não parece válido ou o domínio não existe.",
                dica="Confira se o '@', o provedor (ex: gmail.com) e as letras estão corretos."
            )

        cursos_selecionados_final = []
        horarios_ocupados = {}

        for curso_label in cursos_escolhidos:
            nome, sigla = curso_label.rsplit(" - ", 1)
            pares = horarios_escolhidos_ui.get(curso_label, [])
            marcacoes = []

            for idx_par, (d_sel, h_sel) in enumerate(pares):
                if idx_par == 0 and (d_sel == "Selecione..." or h_sel == "Selecione..."):
                    raise ErroAmigavel(
                        titulo="Horário obrigatório não informado",
                        mensagem=f"Selecione o 1º Dia e o 1º Horário para o curso **{curso_label}**.",
                        dica="Preencha os dois campos da primeira linha de horário do curso."
                    )
                if idx_par == 1 and ((d_sel == "Nenhum") != (h_sel == "Nenhum")):
                    raise ErroAmigavel(
                        titulo="2º horário incompleto",
                        mensagem=f"No curso **{curso_label}**, você preencheu apenas o 2º Dia ou apenas o 2º Horário.",
                        dica="Selecione tanto o dia quanto o horário para o segundo encontro, ou deixe ambos em 'Nenhum'."
                    )
                if d_sel not in ("Selecione...", "Nenhum") and h_sel not in ("Selecione...", "Nenhum"):
                    if (d_sel, h_sel) in marcacoes:
                        raise ErroAmigavel(
                            titulo="Horário repetido no mesmo curso",
                            mensagem=f"Você escolheu **{d_sel} às {h_sel}** duas vezes para **{curso_label}**.",
                            dica="Escolha um dia ou horário diferente para o segundo encontro."
                        )
                    marcacoes.append((d_sel, h_sel))

            resumo_horarios, sigla_horarios_ra = [], []
            for dia, hora in marcacoes:
                if (dia, hora) in horarios_ocupados:
                    raise ErroAmigavel(
                        titulo="Conflito de horário entre cursos",
                        mensagem=f"O horário de **{dia} às {hora}** já está ocupado por **{horarios_ocupados[(dia, hora)]}**.",
                        dica="Escolha horários diferentes para que o aluno consiga assistir a todos os cursos."
                    )
                horarios_ocupados[(dia, hora)] = curso_label
                hora_fim = f"{int(hora.split(':')[0]) + 1:02d}:00"
                resumo_horarios.append(f"{dia} das {hora} às {hora_fim}")
                sigla_horarios_ra.append(f"{dia[:3].upper()}{hora[:2]}H")

            cursos_selecionados_final.append({
                "curso": sigla,
                "nome": nome,
                "dia_completo": " e ".join(resumo_horarios),
                "dia": "-".join(sigla_horarios_ra),
                "inicio": marcacoes[0][1],
                "fim": f"{int(marcacoes[-1][1].split(':')[0]) + 1:02d}:00",
                "status_validacao": "PENDENTE",
                "plano_comercial": planos_por_curso.get(curso_label, {})
            })

        dados_iniciais_cliente = json.dumps({"responsavel": {"celular": celular_fmt}}, ensure_ascii=False)
        token_puro, token_hash, expira_em = gerar_token_acesso(minutos_validade=60)
        res_ins = executar_com_retry(lambda client: client.execute(
            """INSERT INTO pre_matriculas (canal, vendedor, cursos_json, condicoes_comerciais, nome_contato, email_contato, token_hash, token_expira_em, dados_cliente_json)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id""",
            [canal, vendedor, json.dumps(cursos_selecionados_final, ensure_ascii=False), condicoes, nome_contato.strip(), email_normalizado, token_hash, expira_em, dados_iniciais_cliente]
        ))
        if res_ins and res_ins.rows:
            registrar_etapa_sla(
                pre_matricula_id=res_ins.rows[0][0],
                etapa_codigo="1_PRE_MATRICULA",
                canal=canal,
                operador_nome=vendedor,
                detalhe=f"Lead: {nome_contato.strip()} | Tel: {celular_fmt}"
            )

        st.cache_data.clear()
        link_portal = f"{st.secrets['app']['base_url']}/?token={token_puro}"

        try:
            enviar_link_cliente(email_normalizado, nome_contato.strip(), link_portal, token_puro, cursos_selecionados_final, condicoes)
            st.success("✅ Pré-matrícula criada (token válido por 60 minutos) e e-mail enviado com sucesso ao cliente!")
        except Exception as exc_email:
            exibir_aviso_inteligente(
                ErroAmigavel(
                    titulo="Pré-matrícula salva, mas o e-mail não foi disparado",
                    mensagem="Os dados já estão gravados no sistema, mas houve uma oscilação no serviço de e-mail.",
                    dica="Copie o link seguro abaixo e envie diretamente ao cliente pelo WhatsApp."
                ),
                contexto=f"Envio Brevo ({exc_email})"
            )

        st.info(f"🔗 **Link seguro do Portal do Cliente — validade de 60 minutos (copie para enviar):**\n\n{link_portal}")
st.divider()
with st.expander("🔄 Reemitir Link de Acesso (Pré-Matrículas Aguardando Cliente)"):
    with bloco_seguro("Listagem de Links Pendentes"):
        if eh_admin:
            pendentes_link = executar_com_retry(lambda c: c.execute("""
                SELECT id, canal, vendedor, nome_contato, email_contato, cursos_json, COALESCE(condicoes_comerciais, ''), token_expira_em
                FROM pre_matriculas WHERE status = 'AGUARDANDO_CLIENTE' ORDER BY id DESC
            """)).rows
        else:
            pendentes_link = executar_com_retry(lambda c: c.execute("""
                SELECT id, canal, vendedor, nome_contato, email_contato, cursos_json, COALESCE(condicoes_comerciais, ''), token_expira_em
                FROM pre_matriculas WHERE status = 'AGUARDANDO_CLIENTE' AND canal = ? ORDER BY id DESC
            """, [usuario["canal"]])).rows

    if not pendentes_link:
        st.caption("Nenhuma pré-matrícula aguardando preenchimento do cliente no momento.")
    else:
        op_pend = {
            f"#{r[0]} — {r[3]} ({r[4]}) | Canal: {r[1]} | Expira: {str(r[7])[:16].replace('T', ' ')}": r
            for r in pendentes_link
        }
        sel_pend = st.selectbox(
            "Selecione a pré-matrícula pendente:",
            list(op_pend.keys()),
            key="sel_reemitir_link_pre",
            help="Escolha o cadastro aguardando preenchimento para gerar um novo link seguro válido por 60 minutos."
        )
        p_sel = op_pend[sel_pend]
        reenviar_email_chk = st.checkbox("Enviar também o novo link por e-mail ao cliente", value=True, key="chk_reenviar_email_pre")

        if st.button("🔑 Gerar Novo Link (60 min)", key="btn_reemitir_link_pre"):
            with bloco_seguro("Reemissão de Link de Pré-Matrícula"):
                novo_token, novo_hash, nova_exp = gerar_token_acesso(minutos_validade=60)
                executar_com_retry(lambda c: c.execute(
                    "UPDATE pre_matriculas SET token_hash = ?, token_expira_em = ?, token_usado = 0 WHERE id = ?",
                    [novo_hash, nova_exp, p_sel[0]]
                ))
                st.cache_data.clear()
                novo_link = f"{st.secrets['app']['base_url']}/?token={novo_token}"

                if reenviar_email_chk:
                    try:
                        cursos_lista = json.loads(p_sel[5] or "[]")
                        enviar_link_cliente(p_sel[4], p_sel[3], novo_link, novo_token, cursos_lista, p_sel[6])
                        st.success("✅ Novo link gerado (válido por 60 min) e reenviado por e-mail!")
                    except Exception as exc_re:
                        exibir_aviso_inteligente(
                            ErroAmigavel(
                                titulo="Novo link gerado, mas houve falha no envio do e-mail",
                                mensagem="O novo token de 60 minutos já está ativo no sistema.",
                                dica="Copie o link abaixo e envie manualmente pelo WhatsApp."
                            ),
                            contexto=f"Reenvio Brevo ({exc_re})"
                        )
                else:
                    st.success("✅ Novo link gerado com validade de 60 minutos!")

                st.info(f"🔗 **Novo Link Seguro (copie para enviar):**\n\n{novo_link}")
