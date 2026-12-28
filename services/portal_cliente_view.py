import streamlit as st
import json
from datetime import date
from email_validator import validate_email, EmailNotValidError
from core.database import executar_com_retry
from core.security import hash_texto, token_esta_valido
from core.validators import (
    validar_cpf_ou_cnpj,
    validar_cpf,
    consultar_cep,
    limpar_numeros,
    validar_e_formatar_telefone,
    formatar_e_validar_cep,
    buscar_cep_por_endereco,
)
from core.error_catalog import ErroAmigavel
from core.error_handler import bloco_seguro
from core.tooltips import tip
from services.brevo_service import notificar_staff_cadastro_concluido
from services.sla_service import registrar_etapa_sla

def renderizar_portal_cliente(token_url: str):
    st.markdown("<style>[data-testid='stSidebar'], [data-testid='stSidebarNav'] {display: none !important;}</style>", unsafe_allow_html=True)
    st.title("🎓 Portal de Autoatendimento - Matrícula")
    
    if not token_url or not token_url.strip():
        raise ErroAmigavel(
            titulo="Link de acesso incompleto",
            mensagem="Não identificamos o código de segurança no endereço acessado.",
            dica="Clique novamente no link completo enviado pelo seu consultor.",
            nivel="error"
        )

    t_hash = hash_texto(token_url.strip())
    res = executar_com_retry(lambda client: client.execute("""
        SELECT id, canal, cursos_json, condicoes_comerciais, nome_contato, email_contato, token_expira_em, token_usado, COALESCE(dados_cliente_json, '{}')
        FROM pre_matriculas WHERE token_hash = ?
    """, [t_hash]))

    if not res.rows:
        raise ErroAmigavel(
            titulo="Link inválido ou não encontrado",
            mensagem="Este link de matrícula não existe ou foi digitado de forma incompleta.",
            dica="Solicite um novo link de matrícula ao seu consultor do Instituto Refletir.",
            nivel="error"
        )

    pre_id, canal_pre, cursos_json, condicoes, nome_contato, email_contato, expira_em, usado, dados_iniciais_raw = res.rows[0]
    try:
        dados_iniciais = json.loads(dados_iniciais_raw or "{}")
    except Exception:
        dados_iniciais = {}
    cel_inicial_resp = (dados_iniciais.get("responsavel") or {}).get("celular", "")

    valido, msg = token_esta_valido(expira_em, usado)
    if not valido:
        raise ErroAmigavel(
            titulo="Link expirado ou já utilizado",
            mensagem=msg,
            dica="Caso precise alterar algum dado ou reabrir o cadastro, fale com o nosso atendimento.",
            nivel="warning"
        )

    cursos = json.loads(cursos_json)
    st.success(f"Bem-vindo(a), **{nome_contato}**!")
    st.subheader("📚 Confirme os cursos em que deseja se matricular:")

    cursos_confirmados = []
    for idx, c in enumerate(cursos):
        dia_txt = c.get("dia_completo", c["dia"])
        if st.checkbox(f"**{c['nome']} ({c['curso']})** — {dia_txt}", value=True, key=f"chk_curso_{idx}", help="Mantenha marcado para confirmar sua matrícula neste curso e horário."):
            cursos_confirmados.append(c)

    if condicoes:
        condicoes_seguras = condicoes.replace("$", r"\$")
        linhas_cond = [ln.strip() for ln in condicoes_seguras.splitlines() if ln.strip()]
        st.info("**📋 Condições comerciais acordadas:**\n\n" + "\n\n".join(linhas_cond))
    st.divider()
    st.subheader("1. Dados do Responsável Financeiro")

    st.session_state.setdefault("portal_cep_val", "")
    st.session_state.setdefault("portal_end_val", "")
    st.session_state.setdefault("portal_opcoes_cep", [])
    st.session_state.setdefault("portal_cep_unico_cidade", False)

    nao_sei_cep = st.checkbox("🔎 Não sei o CEP (buscar pelo nome da rua e cidade)", value=False, help="Marque esta opção se você não souber o CEP e quiser pesquisar pelo nome da rua.")

    if nao_sei_cep:
        with st.container(border=True):
            b1, b2, b3, b4 = st.columns([1, 2, 3, 1.3])
            uf_busca = b1.selectbox("UF *", ["SP", "RJ", "MG", "PR", "SC", "RS", "BA", "PE", "CE", "DF", "GO", "ES", "MT", "MS", "PA", "AM", "MA", "PB", "RN", "AL", "SE", "PI", "RO", "TO", "AC", "AP", "RR"], help="Selecione o Estado (UF) do endereço.")
            cid_busca = b2.text_input("Cidade *", placeholder="Ex: São Paulo", help="Digite o nome completo da cidade.")
            rua_busca = b3.text_input("Nome da Rua / Avenida *", placeholder="Ex: Rua Silva Bueno (sem número)", help="Informe apenas o nome da rua ou avenida, sem colocar o número da casa.")
            b4.markdown("<div style='padding-top:26px'></div>", unsafe_allow_html=True)
            clicou_buscar_cep = b4.button("🔍 Buscar CEP", use_container_width=True)

            if clicou_buscar_cep:
                encontrados = buscar_cep_por_endereco(uf_busca, cid_busca, rua_busca)
                st.session_state["portal_opcoes_cep"] = encontrados
                if not encontrados:
                    st.warning("Nenhum CEP encontrado para essa rua (cidades com CEP único não possuem busca por rua). Digite o CEP da cidade ou preencha o endereço abaixo.")

            if st.session_state["portal_opcoes_cep"]:
                mapa_ceps = {f"{it['cep']} — {it['endereco']}": it for it in st.session_state["portal_opcoes_cep"]}
                sel_end = st.selectbox("Selecione o trecho/endereço correto abaixo:", list(mapa_ceps.keys()), key="sel_cep_encontrado", help="Escolha a faixa correspondente ao número do seu imóvel.")
                item_escolhido = mapa_ceps[sel_end]
                if st.session_state["portal_cep_val"] != item_escolhido["cep"]:
                    st.session_state["portal_cep_val"] = item_escolhido["cep"]
                    st.session_state["portal_end_val"] = item_escolhido["endereco"]
                    st.session_state["portal_cep_unico_cidade"] = False
                    st.session_state["input_resp_cep"] = item_escolhido["cep"]
                    st.session_state["input_resp_end"] = item_escolhido["endereco"]
                    st.rerun()

    c_cep1, c_cep_btn, c_cep2 = st.columns([1.1, 0.8, 2.1])
    resp_cep_raw = c_cep1.text_input(
        "CEP * (Formato: 99999-999)",
        key="input_resp_cep",
        max_chars=9,
        placeholder="99999-999",
        help="Digite os 8 dígitos do CEP e pressione Enter ou clique em Buscar Endereço."
    )
    c_cep_btn.markdown("<div style='padding-top:26px'></div>", unsafe_allow_html=True)
    forcar_busca_cep = c_cep_btn.button("🔍 Buscar Endereço", use_container_width=True)

    cep_ok, resp_cep_fmt = formatar_e_validar_cep(resp_cep_raw)
    if resp_cep_raw.strip():
        if not cep_ok:
            c_cep2.warning("⚠️ Use o formato **99999-999** (ex: 04285-002).")
        else:
            if forcar_busca_cep or st.session_state["portal_cep_val"] != resp_cep_fmt or not st.session_state.get("input_resp_end", "").strip():
                dados_cep = consultar_cep(resp_cep_fmt)
                if dados_cep:
                    st.session_state["portal_cep_val"] = resp_cep_fmt
                    end_api = dados_cep["endereco_completo"]
                    eh_unico = "," not in end_api
                    st.session_state["portal_cep_unico_cidade"] = eh_unico
                    st.session_state["portal_end_val"] = "" if eh_unico else end_api
                    st.session_state["input_resp_cep"] = resp_cep_fmt
                    st.session_state["input_resp_end"] = "" if eh_unico else end_api
                    if eh_unico:
                        st.session_state["portal_cidade_uf_unica"] = end_api
                    st.rerun()
                else:
                    c_cep2.error("❌ CEP não encontrado nas bases dos Correios (ViaCEP/OpenCEP/BrasilAPI). Confira os 8 números ou preencha o endereço manualmente abaixo.")

            if st.session_state.get("portal_cep_unico_cidade"):
                cid_uf = st.session_state.get("portal_cidade_uf_unica", "município")
                c_cep2.info(f"📍 CEP único de **{cid_uf}** — informe a Rua, Bairro e Número nos campos abaixo.")
            elif st.session_state.get("input_resp_end", "").strip():
                c_cep2.success(f"📍 CEP **{resp_cep_fmt}** localizado! Informe apenas o **Número** abaixo.")

    resp_nome = st.text_input("Nome Completo do Responsável *", value=nome_contato, help=tip("resp_nome"))
    r1, r2, r3 = st.columns(3)
    resp_nasc = r1.date_input("Data de Nascimento *", min_value=date(1920, 1, 1), max_value=date.today(), value=date(1990, 1, 1), help="Data de nascimento do responsável financeiro (deve ser maior de 18 anos).")
    resp_genero = r2.selectbox("Sexo / Gênero *", ["Feminino", "Masculino", "Não-binário", "Outro", "Prefiro não informar"], help="Selecione o gênero para registro cadastral.")
    resp_doc = r3.text_input("CPF ou CNPJ *", placeholder="Somente números ou formatado", help=tip("resp_doc"))

    r4, r5, r6 = st.columns(3)
    resp_rg = r4.text_input("RG (Opcional)", help="Número do documento de identidade (RG) do responsável, se desejar informar.")
    resp_email = r5.text_input("E-mail de Comunicação *", value=email_contato, help=tip("resp_email"))
    resp_cel = r6.text_input("Telefone Celular / WhatsApp *", value=cel_inicial_resp, placeholder="(99) 9 9999-9999", help=tip("resp_cel"))

    r7, r8 = st.columns(2)
    resp_mae = r7.text_input("Nome Completo da Mãe (do Responsável) *", help="Nome completo da mãe do responsável financeiro para validação cadastral.")
    resp_pai = r8.text_input("Nome Completo do Pai (Opcional)", help="Nome completo do pai do responsável (campo opcional).")

    r9, r10, r11 = st.columns([2.5, 0.8, 1.2])
    placeholder_end = f"Ex: Rua Direita, Centro - {st.session_state.get('portal_cidade_uf_unica', 'Ouro Preto/MG')}" if st.session_state.get("portal_cep_unico_cidade") else "Rua/Av, Bairro, Cidade/UF"
    resp_endereco = r9.text_input("Endereço (Rua/Av, Bairro, Cidade/UF) *", key="input_resp_end", placeholder=placeholder_end, help=tip("resp_end"))
    resp_numero = r10.text_input("Número *", placeholder="Ex: 1040", help="Número do imóvel (ou 'S/N' caso não possua numeração).")
    resp_complemento = r11.text_input("Complemento (Opcional)", placeholder="Apto, Bloco", help="Apartamento, bloco, casa dos fundos ou ponto de referência.")
    st.divider()
    st.subheader("2. Dados do Aluno")
    mesma_pessoa = st.checkbox("O aluno é o próprio responsável financeiro", value=False, help="Marque se você mesmo fará o curso; os dados acima serão copiados automaticamente.")

    if mesma_pessoa:
        st.info("Os dados do responsável serão replicados para o aluno.")
        aluno_nome, aluno_nasc, aluno_cpf, aluno_genero = resp_nome, resp_nasc, resp_doc, resp_genero
        aluno_mae, aluno_pai, aluno_email, aluno_cel = resp_mae, resp_pai, resp_email, resp_cel
    else:
        aluno_nome = st.text_input("Nome Completo do Aluno *", help=tip("aluno_nome"))
        a1, a2, a3 = st.columns(3)
        aluno_nasc = a1.date_input("Data de Nascimento do Aluno *", min_value=date(1920, 1, 1), max_value=date.today(), value=date(2010, 1, 1), help=tip("aluno_nasc"))
        aluno_cpf = a2.text_input("CPF do Aluno *", placeholder="000.000.000-00", help=tip("aluno_cpf"))
        aluno_genero = a3.selectbox("Sexo / Gênero do Aluno *", ["Feminino", "Masculino", "Não-binário", "Outro", "Prefiro não informar"], help="Selecione o gênero do aluno.")
        a4, a5 = st.columns(2)
        aluno_mae = a4.text_input("Nome Completo da Mãe do Aluno *", help=tip("aluno_mae"))
        aluno_pai = a5.text_input("Nome Completo do Pai do Aluno (Opcional)", help="Nome completo do pai do aluno (campo opcional).")
        a6, a7 = st.columns(2)
        aluno_email = a6.text_input("E-mail do Aluno (opcional)", help="Se o aluno tiver e-mail próprio, informe aqui; caso contrário, usaremos o do responsável.")
        aluno_cel = a7.text_input("Celular do Aluno (opcional)", placeholder="(99) 9 9999-9999", help="WhatsApp ou celular do aluno (opcional).")
    st.divider()
    if st.button("Concluir e Enviar Cadastro", type="primary", use_container_width=True):
        with bloco_seguro("Envio de Cadastro pelo Portal do Cliente"):
            if not cursos_confirmados or not all([
                resp_nome.strip(), resp_doc.strip(), resp_email.strip(), resp_cel.strip(),
                resp_mae.strip(), resp_cep_raw.strip(), resp_endereco.strip(), resp_numero.strip(),
                aluno_nome.strip(), aluno_cpf.strip(), aluno_mae.strip()
            ]):
                raise ErroAmigavel(
                    titulo="Existem campos obrigatórios em branco",
                    mensagem="Para concluir sua matrícula, preencha todos os campos marcados com asterisco (*) — incluindo o Número do endereço — e mantenha pelo menos 1 curso selecionado.",
                    dica="Revise os dados do Responsável e do Aluno acima e tente enviar novamente."
                )

            if not cep_ok:
                raise ErroAmigavel(
                    titulo="CEP em formato inválido",
                    mensagem="Informe o CEP no formato 99999-999 (8 dígitos).",
                    dica="Caso não saiba o CEP, marque a opção 'Não sei o CEP' acima para buscar pela rua."
                )

            doc_valido, _ = validar_cpf_ou_cnpj(resp_doc)
            if not doc_valido:
                raise ErroAmigavel(
                    titulo="CPF ou CNPJ do responsável inválido",
                    mensagem="O número de documento informado para o responsável financeiro não é válido.",
                    dica="Confira os dígitos do CPF ou CNPJ e tente novamente."
                )

            if not mesma_pessoa and not validar_cpf(aluno_cpf):
                raise ErroAmigavel(
                    titulo="CPF do aluno inválido",
                    mensagem="O número de CPF informado para o aluno não é válido.",
                    dica="Confira os 11 dígitos do CPF do aluno e tente novamente."
                )

            ok_resp_cel, resp_cel_fmt = validar_e_formatar_telefone(resp_cel)
            if not ok_resp_cel:
                raise ErroAmigavel(
                    titulo="Celular do responsável inválido",
                    mensagem=resp_cel_fmt,
                    dica="Informe o DDD + número de celular com 9 dígitos. Ex: (11) 9 9999-9999."
                )

            if not mesma_pessoa and aluno_cel.strip():
                ok_aluno_cel, aluno_cel_fmt = validar_e_formatar_telefone(aluno_cel)
                if not ok_aluno_cel:
                    raise ErroAmigavel(
                        titulo="Celular do aluno inválido",
                        mensagem=aluno_cel_fmt,
                        dica="Informe o DDD + número de celular com 9 dígitos ou deixe em branco."
                    )
            else:
                aluno_cel_fmt = resp_cel_fmt

            try:
                resp_email_norm = validate_email(resp_email.strip(), check_deliverability=True).normalized
                aluno_email_final = validate_email(aluno_email.strip(), check_deliverability=True).normalized if aluno_email.strip() else resp_email_norm
            except EmailNotValidError:
                raise ErroAmigavel(
                    titulo="E-mail inválido",
                    mensagem="Um dos endereços de e-mail informados parece incorreto ou não existe.",
                    dica="Verifique se há espaços ou erros de digitação no e-mail."
                )

            endereco_final_completo = f"{resp_endereco.strip()}, nº {resp_numero.strip()}"

            payload = {
                "responsavel": {
                    "nome": resp_nome.strip(), "data_nascimento": str(resp_nasc), "genero": resp_genero,
                    "documento": limpar_numeros(resp_doc), "rg": resp_rg.strip(), "email": resp_email_norm,
                    "celular": resp_cel_fmt, "nome_mae": resp_mae.strip(), "nome_pai": resp_pai.strip(),
                    "cep": resp_cep_fmt, "endereco": endereco_final_completo, "complemento": resp_complemento.strip()
                },
                "aluno": {
                    "nome": aluno_nome.strip(), "data_nascimento": str(aluno_nasc), "cpf": limpar_numeros(aluno_cpf),
                    "genero": aluno_genero, "nome_mae": aluno_mae.strip(), "nome_pai": aluno_pai.strip(),
                    "email": aluno_email_final, "celular": aluno_cel_fmt
                }
            }
            
            executar_com_retry(lambda client: client.execute(
                "UPDATE pre_matriculas SET cursos_json = ?, dados_cliente_json = ?, status = 'EM_VALIDACAO', token_usado = 1 WHERE id = ?",
                [json.dumps(cursos_confirmados), json.dumps(payload), pre_id]
            ))

            registrar_etapa_sla(
                pre_matricula_id=pre_id,
                etapa_codigo="2_FICHA_CLIENTE",
                canal=canal_pre or "",
                operador_nome=aluno_nome.strip(),
                detalhe="Ficha concluída no portal"
            )
                
            try:
                notificar_staff_cadastro_concluido(pre_id, aluno_nome.strip())
                registrar_etapa_sla(
                    pre_matricula_id=pre_id,
                    etapa_codigo="3_EMAIL_SECRETARIA",
                    canal=canal_pre or "",
                    operador_nome="Sistema Brevo",
                    detalhe="Secretaria notificada por e-mail"
                )
            except Exception:
                pass
                
            st.balloons()
            st.success("🎉 Cadastro enviado com sucesso! Nossa secretaria recebeu seus dados.")
