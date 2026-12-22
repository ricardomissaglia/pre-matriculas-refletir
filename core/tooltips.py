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

    # Validação de RA
    "codigo_turma": "Identificador interno da turma onde o aluno será alocado (ex: T1-EOL).",
    "prof_habilitado": "Lista filtrada apenas com professores ativos habilitados para ministrar esta disciplina.",
    "dia_hora_ra": "Sigla de dia e horário que comporá o sufixo do RA Oficial (ex: SEG08H-SAB10H).",

    # Financeiro & Comissões
    "dt_confirmacao": "Data efetiva em que o pagamento entrou no caixa/extrato do Instituto Refletir.",
    "val_confirmado": "Valor líquido recebido. Servirá como base exata para o cálculo percentual da comissão.",
    "motivo_estorno": "Justificativa obrigatória para trilha de auditoria. Reverte automaticamente a comissão vinculada.",
    "pct_matricula": "Percentual pago ao vendedor/canal sobre o valor confirmado da Taxa de Matrícula.",
    "pct_material": "Percentual pago sobre o valor confirmado do Material Didático.",
    "pct_1a_mensalidade": "Percentual pago sobre o valor confirmado da 1ª Mensalidade do aluno.",
    "pct_recorrente": "Percentual aplicado nas mensalidades seguintes dentro do prazo de recorrência configurado.",
    "dias_estorno": "Prazo legal/contratual (em dias) para estorno sem perda de rastreabilidade.",
}

def tip(chave: str) -> str:
    """Retorna o texto da dica pelo identificador."""
    return DICAS.get(chave, "")
