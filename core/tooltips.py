"""Catálogo centralizado de dicas contextuais (?) para os campos do Instituto Refletir."""

DICAS = {
    # Pré-Matrícula
    "canal_venda": "Canal comercial originador da matrícula. Apenas administradores podem alternar entre canais.",
    "vendedor_resp": "Consultor ou operador responsável pela abertura comercial e pelo recebimento da comissão.",
    "cursos_pre": "Selecione de 1 a 3 cursos para a mesma pré-matrícula. O sistema valida conflitos de horário automaticamente.",
    "dia_horario_1": "Obrigatório: escolha o dia da semana e o horário inicial da aula (duração padrão de 1h).",
    "dia_horario_2": "Opcional: preencha apenas se o curso tiver 2 encontros semanais.",
    "plano_comercial": "Tabela de preços e duração acordada com o aluno. Define a base de cálculo das comissões.",
    "tx_matricula": "Taxa única cobrada no ato da matrícula. Comissionada após confirmação do ADM no Financeiro.",
    "tx_material": "Taxa referente ao material didático. Comissionada conforme a regra do vendedor ou canal.",
    "email_cliente": "O link exclusivo de autoatendimento (válido por 72h) será enviado automaticamente para este endereço.",
    "nome_contato_pre": "Nome do responsável ou interessado que receberá o e-mail com o link da ficha cadastral.",
    "condicoes_comerciais": "Observações de negociação, bolsas ou condições especiais combinadas com o cliente.",

    # Portal do Cliente (Ficha Pública)
    "aluno_nome": "Nome completo do aluno exatamente como deve constar no certificado e no registro acadêmico.",
    "aluno_cpf": "CPF do aluno (opcional para menores sem documento próprio, mas recomendado para emissão fiscal).",
    "aluno_nasc": "Data de nascimento do aluno para controle de faixa etária e turma.",
    "aluno_mae": "Nome completo da mãe do aluno para identificação acadêmica.",
    "resp_nome": "Nome completo do responsável financeiro e contratual pela matrícula.",
    "resp_doc": "CPF ou RG do responsável financeiro que assinará o termo de matrícula.",
    "resp_cel": "WhatsApp ou celular principal do responsável para comunicados da secretaria.",
    "resp_email": "E-mail do responsável para envio de boletos, recibos e avisos acadêmicos.",
    "resp_end": "Endereço residencial completo (Rua, número, bairro, cidade/UF e CEP).",

    # Validação de RA
    "codigo_turma": "Identificador interno da turma onde o aluno será alocado (ex: T1-EOL).",
    "prof_habilitado": "Lista filtrada apenas com professores ativos habilitados para ministrar esta disciplina.",
    "dia_hora_ra": "Sigla de dia e horário que comporá o sufixo do RA Oficial (ex: SEG08H-SAB10H).",
    # Cadastros: Canais, Usuários, Cursos, Professores & Planos
    "canal_nome": "Nome fantasia ou razão social do parceiro comercial ou unidade interna.",
    "canal_tipo": "INTERNO para equipe própria do Instituto Refletir; PARCEIRO para escolas, consultorias e afiliados B2B.",
    "canal_cnpj_cpf": "CNPJ da empresa parceira ou CPF do representante autônomo para controle contratual.",
    "canal_responsavel": "Nome do gestor ou ponto focal principal deste canal de venda.",
    "canal_email": "E-mail institucional do canal para recebimento de extratos e notificações.",
    "canal_modalidade": "Regra padrão de comissionamento aplicada às vendas originadas por este canal.",
    "usr_nome": "Nome completo do colaborador ou parceiro que acessará a plataforma.",
    "usr_email": "E-mail usado como login de acesso ao sistema. Deve ser único na base.",
    "usr_senha": "Senha inicial de acesso (armazenada com criptografia SHA-256). O usuário poderá alterá-la depois.",
    "usr_cargo": "Função ou departamento do usuário (ex: Diretoria, Secretaria, Comercial, Consultor).",
    "usr_perfil": "ADMIN tem acesso irrestrito; STAFF opera secretaria/financeiro; PARCEIRO visualiza apenas o próprio canal.",
    "usr_menus": "Define quais abas do menu lateral ficarão visíveis para este usuário.",
    "usr_telefone": "Telefone fixo ou ramal comercial de contato.",
    "usr_celular": "Celular / WhatsApp do usuário para contato rápido.",
    "curso_sigla": "Código curto e único do curso (ex: EOL, IRP, JOL) usado na composição do RA do aluno.",
    "curso_nome": "Nome oficial completo do curso exibido nas propostas e fichas de matrícula.",
    "curso_modalidade": "Formato de ensino do curso (ex: Presencial, Online Ao Vivo, Híbrido).",
    "plano_nome": "Nome comercial do plano exibido na abertura da pré-matrícula (ex: Anual Padrão, VIP 6 Meses).",
    "plano_vip": "Marque se este plano corresponde a atendimento individual ou turma VIP diferenciada.",
    "plano_duracao": "Duração total do contrato em meses (define a quantidade de parcelas geradas no Financeiro).",
    "plano_forma_pgto": "Meio de pagamento padrão previsto para este plano (ex: PIX, Boleto, Cartão Recorrente).",
    "plano_valor_bruto": "Valor integral da mensalidade antes do desconto de pontualidade.",
    "plano_desc_pont": "Desconto concedido para pagamentos realizados até a data de vencimento.",
    "prof_nome": "Nome completo do docente exibido na grade horária e na validação de RA.",
    "prof_cursos": "Selecione todos os cursos que este professor está habilitado a ministrar.",

    # Financeiro & Comissões
    "dt_confirmacao": "Data efetiva em que o pagamento entrou no caixa/extrato do Instituto Refletir.",
    "val_confirmado": "Valor líquido recebido. Servirá como base exata para o cálculo percentual da comissão.",
    "motivo_estorno": "Justificativa obrigatória para trilha de auditoria. Reverte automaticamente a comissão vinculada.",
    "pct_matricula": "Percentual pago ao vendedor/canal sobre o valor confirmado da Taxa de Matrícula.",
    "pct_material": "Percentual pago sobre o valor confirmado do Material Didático.",
    "pct_1a_mensalidade": "Percentual pago sobre o valor confirmado da 1ª Mensalidade do aluno.",
    "pct_recorrente": "Percentual aplicado nas mensalidades seguintes dentro do prazo de recorrência configurado.",
    "dias_estorno": "Prazo legal/contratual (em dias) para estorno sem perda de rastreabilidade.",
    "filtro_status_fin": "Filtre parcelas por situação de caixa (PENDENTE, PAGA, ATRASADA ou ESTORNADA).",
    "filtro_competencia": "Mês/ano de referência (AAAA-MM) para fechamento e repasse das comissões.",
}

def tip(chave: str) -> str:
    """Retorna o texto da dica pelo identificador."""
    return DICAS.get(chave, "")
