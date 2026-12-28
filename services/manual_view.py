import streamlit as st

def renderizar_manual_sistema():
    """Renderiza o guia interativo de operação e perguntas frequentes dentro do app."""
    st.title("❓ Manual & Guia de Operação do Sistema")
    st.caption("Consulte rapidamente o passo a passo de cada perfil, regras de comissão, SLA e códigos de suporte.")

    busca = st.text_input(
        "🔍 Pesquisar no manual:",
        placeholder="Ex: RA, comissão, CEP, estorno, senha, parceiro, SLA...",
        help="Digite uma palavra-chave para destacar tópicos relacionados nas abas do manual."
    ).strip().lower()

    abas = st.tabs([
        "🚀 Visão Geral & Fluxo",
        "📝 Comercial & Parceiros",
        "🏛️ Secretaria (Validação RA)",
        "💰 Financeiro & Comissões",
        "🛠️ Gestão ADM & Suporte"
    ])

    with abas[0]:
        st.subheader("Como funciona a jornada completa de matrícula")
        st.markdown("""
        1. **Abertura Comercial (`Nova Pré-Matrícula`):** O vendedor ou parceiro escolhe o curso (até 3), define os dias/horários e confirma o plano comercial. O sistema envia um **link exclusivo válido por 72 horas** ao e-mail do responsável.
        2. **Autoatendimento (`Portal do Cliente`):** O responsável/aluno acessa o link, busca o CEP automaticamente e preenche os documentos cadastrais.
        3. **Aviso à Secretaria:** Assim que o cliente conclui o envio, a secretaria recebe um e-mail automático e o aluno entra na **Fila Validação RA**.
        4. **Efetivação (`Fila Validação RA`):** A secretaria confere os dados, vincula a turma e o professor habilitado e gera o **RA Oficial** (`AAAA-00001-CURSO-DIAHORA`).
        5. **Financeiro & Comissões:** A Gestão ADM confirma o pagamento inicial (Matrícula, Material e 1ª Mensalidade) e o sistema libera automaticamente a comissão do vendedor/canal.
        """)
        st.info("💡 **Dica:** Acompanhe o tempo de cada etapa e onde estão os gargalos na aba **⏱️ Cronometragem & SLA do Funil** do Painel Inicial.")

    with abas[1]:
        st.subheader("Guia para Equipe Comercial & Canais Parceiros")
        with st.expander("1. Como abrir uma Nova Pré-Matrícula?", expanded=True):
            st.markdown("""
            - Acesse **📝 Nova Pré-Matrícula**.
            - Seu **Canal de Venda** e **Operador** já vêm preenchidos e travados no seu perfil (apenas o ADM pode alternar canais).
            - Escolha de **1 a 3 cursos**. No **Item 2**, defina até 2 dias/horários por curso (o sistema bloqueia conflitos de horário automaticamente).
            - No **Item 3**, confira o plano comercial de cada curso e marque a **caixa de confirmação**.
            - Preencha o nome e o e-mail do responsável e clique em **🚀 Gerar Link e Enviar E-mail ao Cliente**.
            - **Dica extra:** O link seguro também aparece na tela logo após salvar — você pode copiá-lo e enviar pelo WhatsApp!
            """)
        with st.expander("2. Como acompanhar minhas comissões?", expanded=True):
            st.markdown("""
            - Acesse **🤝 Comissões** no menu lateral.
            - Você visualiza exclusivamente os seus lançamentos (`LIBERADA`, `PAGA` ou `ESTORNADA`) filtrados por mês de competência.
            """)

    with abas[2]:
        st.subheader("Guia para Secretaria / Staff (Emissão de RA)")
        with st.expander("Como validar fichas e emitir o RA Oficial?", expanded=True):
            st.markdown("""
            - Acesse **✅ Fila Validação RA**.
            - Confira os dados pessoais do aluno e do responsável financeiro, além das condições comerciais acordadas.
            - Informe o **Código da Turma**, selecione um **Professor Habilitado** naquela matéria e confirme o **Dia/Hora**.
            - Clique em **Aprovar e Gerar RA**. Se o aluno comprou 2 ou 3 cursos, você pode aprovar um curso de cada vez.
            """)

    with abas[3]:
        st.subheader("Regras de Financeiro & Comissões")
        with st.expander("1. Como funciona a liberação e o pagamento de comissões?", expanded=True):
            st.markdown("""
            - **Gatilho por Liquidação:** A comissão só é liberada após a Gestão ADM confirmar o recebimento inicial (Taxa de Matrícula, Material Didático ou 1ª Mensalidade) na aba **💰 Financeiro**.
            - **Prioridade de Regra:** O sistema verifica primeiro se o **Usuário/Vendedor** possui uma regra individual; caso contrário, aplica a regra padrão do **Canal de Venda**.
            - **Estorno Auditável:** Se um pagamento confirmado for estornado no Financeiro (com motivo obrigatório), a comissão vinculada é estornada ou compensada automaticamente.
            """)

    with abas[4]:
        st.subheader("Ferramentas Exclusivas da Gestão ADM & Suporte")
        with st.expander("1. Como alterar senhas, criar usuários ou corrigir professores?", expanded=True):
            st.markdown("""
            - **Usuários & Senhas:** Em **⚙️ Cadastros & Acessos → 👥 Usuários Internos** (ou **🤝 Usuários dos Canais**), selecione o usuário na aba **✏️ Editar / Senha / Excluir**, digite a nova senha e clique em atualizar.
            - **Saneamento & Logs:** Na aba **🛠️ Manutenção ADM**, você pode atualizar o professor de matrículas antigas, reprocessar marcos de SLA e visualizar os últimos protocolos de erro (`ERR-...`).
            """)
        with st.expander("2. O que significam os protocolos ERR-XXXXXX?", expanded=True):
            st.markdown("""
            - Sempre que ocorre uma oscilação de rede, erro de preenchimento ou falha externa, o sistema exibe um cartão amigável com um código único (ex: `ERR-A1B2C3`) e grava os detalhes técnicos em `logs/erros_sistema.log`.
            """)

    if busca:
        st.caption(f"🔎 Filtro ativo: destacando tópicos relacionados a **`{busca}`** nas abas acima.")

