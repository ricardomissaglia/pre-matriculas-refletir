from datetime import datetime, date, timedelta

class FakeResult:
    def __init__(self, rows=None):
        self.rows = rows or []

def simular_consulta_demo(sql: str, params=None) -> FakeResult:
    """Responde às consultas SQL do sistema com dados fictícios realistas em memória (Modo Demo)."""
    q = " ".join((sql or "").strip().lower().split())

    # 1. Contadores do Dashboard
    if "select count(*)" in q and "pre_matriculas" in q and "aguardando_cliente" in q:
        return FakeResult([(3,)])
    if "select count(*)" in q and "pre_matriculas" in q and "em_validacao" in q:
        return FakeResult([(2,)])
    if "select count(*)" in q and "matriculas" in q and "ativa" in q:
        return FakeResult([(18,)])
    if "select count(*)" in q and "cursos" in q:
        return FakeResult([(5,)])
    if "select count(*)" in q and "canais_venda" in q:
        return FakeResult([(4,)])

    # 2. Últimas Matrículas Efetivadas
    if "select m.ra, m.aluno_nome" in q:
        return FakeResult([
            ("2026-00018-EOL-TER10H", "Mariana Costa Silva", "EOL", "T1-EOL", "Consultoria EduMais", "Prof. Olívio Aniceto", "TER10H", "ATIVA"),
            ("2026-00017-IRP-QUA14H", "Lucas Mendes Oliveira", "IRP", "T1-IRP", "Comercial Interno", "Profa. Helena Martins", "QUA14H", "ATIVA"),
            ("2026-00016-JOL-SEG09H-QUA09H", "Beatriz Almeida", "JOL", "T2-JOL", "Colégio Parceiro Horizonte", "Prof. Rodrigo Vasconcelos", "SEG09H-QUA09H", "ATIVA"),
        ])

    # 3. Logs de Cronometragem & SLA
    if "from pre_matriculas p left join logs_etapas_matricula l" in q:
        hoje = datetime.now()
        t_a1 = (hoje - timedelta(hours=5)).strftime("%Y-%m-%d %H:%M:%S")
        t_a2 = (hoje - timedelta(hours=4, minutes=42)).strftime("%Y-%m-%d %H:%M:%S")
        t_a4 = (hoje - timedelta(hours=4, minutes=10)).strftime("%Y-%m-%d %H:%M:%S")
        t_a5 = (hoje - timedelta(hours=3, minutes=30)).strftime("%Y-%m-%d %H:%M:%S")

        t_b1 = (hoje - timedelta(days=2, hours=6)).strftime("%Y-%m-%d %H:%M:%S")
        t_b2 = (hoje - timedelta(days=1, hours=2)).strftime("%Y-%m-%d %H:%M:%S")
        t_b4 = (hoje - timedelta(hours=18)).strftime("%Y-%m-%d %H:%M:%S")

        return FakeResult([
            (101, "Mariana Costa Silva", "Consultoria EduMais", "Carla Ribeiro (Comercial)", "APROVADA", "1_PRE_MATRICULA", t_a1),
            (101, "Mariana Costa Silva", "Consultoria EduMais", "Carla Ribeiro (Comercial)", "APROVADA", "2_FICHA_CLIENTE", t_a2),
            (101, "Mariana Costa Silva", "Consultoria EduMais", "Carla Ribeiro (Comercial)", "APROVADA", "3_EMAIL_SECRETARIA", t_a2),
            (101, "Mariana Costa Silva", "Consultoria EduMais", "Carla Ribeiro (Comercial)", "APROVADA", "4_VALIDACAO_RA", t_a4),
            (101, "Mariana Costa Silva", "Consultoria EduMais", "Carla Ribeiro (Comercial)", "APROVADA", "5_CONFIRMACAO_PGTO", t_a5),

            (102, "Lucas Mendes Oliveira", "Colégio Parceiro Horizonte", "Marcos Vinícius (Parceiro)", "APROVADA", "1_PRE_MATRICULA", t_b1),
            (102, "Lucas Mendes Oliveira", "Colégio Parceiro Horizonte", "Marcos Vinícius (Parceiro)", "APROVADA", "2_FICHA_CLIENTE", t_b2),
            (102, "Lucas Mendes Oliveira", "Colégio Parceiro Horizonte", "Marcos Vinícius (Parceiro)", "APROVADA", "3_EMAIL_SECRETARIA", t_b2),
            (102, "Lucas Mendes Oliveira", "Colégio Parceiro Horizonte", "Marcos Vinícius (Parceiro)", "APROVADA", "4_VALIDACAO_RA", t_b4),

            (103, "Gabriel Santos Rocha", "Comercial Interno", "Tia Maria (Vendas)", "EM_VALIDACAO", "1_PRE_MATRICULA", t_a2),
            (103, "Gabriel Santos Rocha", "Comercial Interno", "Tia Maria (Vendas)", "EM_VALIDACAO", "2_FICHA_CLIENTE", t_a4),
        ])

    # 4. Apoio Pré-Matrícula & Cadastros
    if "select sigla, nome from cursos" in q:
        return FakeResult([("EOL", "Escrita & Oratória Líder"), ("IRP", "Inteligência Relacional"), ("JOL", "Jovens Oradores"), ("LP", "Liderança na Prática")])
    if "from canais_venda" in q:
        if "modalidade_comissao_id" in q:
            return FakeResult([(1, "Instituto Refletir (Direto)", "INTERNO", 2), (2, "Consultoria EduMais", "PARCEIRO", 1), (3, "Colégio Parceiro Horizonte", "PARCEIRO", 1)])
        if "responsavel_nome" in q:
            return FakeResult([(1, "Instituto Refletir (Direto)", "Carla Ribeiro"), (2, "Consultoria EduMais", "Eduarda Lima"), (3, "Colégio Parceiro Horizonte", "Marcos Vinícius")])
        return FakeResult([(1, "Instituto Refletir (Direto)", "INTERNO", "00.000.000/0001-00", "Carla Ribeiro", "contato@demo.com", 1)])
    if "from usuarios_sistema" in q:
        if "modalidade_comissao_id" in q:
            return FakeResult([(1, "Visitante Demonstração", "demo@itrustyou.com.br", "ADMIN", "Instituto Refletir (Direto)", 2), (2, "Carla Ribeiro", "carla@demo.com", "STAFF", "Comercial Interno", 2)])
        if "canal_vinculado" in q:
            return FakeResult([(1, "Visitante Demonstração", "Diretoria", "Instituto Refletir (Direto)"), (2, "Carla Ribeiro", "Comercial", "Comercial Interno")])
        return FakeResult([(1, "Visitante Demonstração", "Diretoria"), (2, "Carla Ribeiro", "Comercial")])
    if "from planos_comerciais" in q:
        return FakeResult([
            (1, "EOL", "Plano Anual Padrão", 0, 12, "Boleto / PIX", 299.90, 30.00, 150.00, 90.00, 10.0),
            (2, "TODOS", "Mentoria VIP Individual", 1, 6, "Cartão / PIX", 590.00, 0.00, 200.00, 120.00, 15.0),
        ])
    return _simular_demais_tabelas(q)
def _simular_demais_tabelas(q: str) -> FakeResult:
    hoje_iso = date.today().isoformat()
    comp_atual = hoje_iso[:7]

    # 5. Fila Validação RA (Pendentes fictícios)
    if "from pre_matriculas where status = 'em_validacao'" in q:
        cursos_demo = '[{"curso": "EOL", "nome": "Escrita & Oratória Líder", "dia_completo": "Terça das 10:00 às 11:00", "dia": "TER10H", "inicio": "10:00", "fim": "11:00", "status_validacao": "PENDENTE"}]'
        cliente_demo = '{"aluno": {"nome": "Gabriel Santos Rocha", "cpf": "123.456.789-00", "data_nascimento": "2008-05-14", "nome_mae": "Patrícia Santos Rocha"}, "responsavel": {"nome": "Roberto Carlos Rocha", "documento": "987.654.321-11", "celular": "(11) 9 8888-7777", "email": "roberto.demo@email.com", "endereco": "Rua Silva Bueno, 1040 - Ipiranga/SP"}}'
        return FakeResult([(103, "Comercial Interno", "Carla Ribeiro (Comercial)", cursos_demo, "• Escrita & Oratória Líder (EOL): Plano Anual (12m) — R$ 269,90/mês | Matrícula: R$ 150,00", cliente_demo, hoje_iso)])

    if "select id, nome, email, telefone, ativo from professores" in q or "from professores order" in q:
        return FakeResult([(1, "Prof. Olívio Aniceto", "olivio@demo.com", "(11) 9 7777-1111", 1), (2, "Profa. Helena Martins", "helena@demo.com", "(11) 9 7777-2222", 1)])


    if "from professores p" in q:
        return FakeResult([(1, "Prof. Olívio Aniceto", "EOL"), (2, "Profa. Helena Martins", "IRP"), (3, "Prof. Rodrigo Vasconcelos", "JOL")])

    # 6. Financeiro & Comissões
    if "from parcelas_financeiras" in q:
        return FakeResult([
            (501, "2026-00018-EOL-TER10H", "Mariana Costa Silva", "Consultoria EduMais", "Eduarda Lima", "TAXA_MATRICULA", hoje_iso, 150.00, 150.00, 150.00, "PAGA", hoje_iso, "PIX"),
            (502, "2026-00017-IRP-QUA14H", "Lucas Mendes Oliveira", "Colégio Parceiro Horizonte", "Marcos Vinícius", "TAXA_MATRICULA", hoje_iso, 150.00, 150.00, 0.00, "PENDENTE", None, "Boleto"),
            (503, "2026-00017-IRP-QUA14H", "Lucas Mendes Oliveira", "Colégio Parceiro Horizonte", "Marcos Vinícius", "MENSALIDADE", hoje_iso, 299.90, 269.90, 0.00, "PENDENTE", None, "Boleto"),
        ])

    if "from comissoes" in q:
        return FakeResult([
            (901, "2026-00018-EOL-TER10H", "Mariana Costa Silva", "Consultoria EduMais", "Eduarda Lima", "Parceiro B2B Padrão (50% Matrícula + 10% Recorrente)", "CRÉDITO MATRÍCULA", 150.00, 50.0, 75.00, comp_atual, "LIBERADA", ""),
            (902, "2026-00016-JOL-SEG09H-QUA09H", "Beatriz Almeida", "Colégio Parceiro Horizonte", "Marcos Vinícius", "Parceiro B2B Padrão (50% Matrícula + 10% Recorrente)", "CRÉDITO 1ª MENSALIDADE", 269.90, 10.0, 26.99, comp_atual, "PAGA", ""),
            (903, "2026-00015-LP-QUI15H", "Fernanda Nogueira", "Comercial Interno", "Carla Ribeiro", "Equipe Interna / Comercial (10% Recorrente)", "CRÉDITO 1ª MENSALIDADE", 269.90, 10.0, 26.99, comp_atual, "LIBERADA", ""),
        ])

    if "from modalidades_comissao" in q:
        return FakeResult([
            (1, "Parceiro B2B Padrão (50% Matrícula + 10% Recorrente)", "50% na taxa de matrícula e 10% na 1ª mensalidade.", 50.0, 0.0, 10.0, 10.0, 12, 7, 1),
            (2, "Equipe Interna / Comercial (10% Recorrente)", "10% sobre valores quitados.", 0.0, 0.0, 10.0, 10.0, 12, 7, 1),
        ])

    if "from matriculas" in q:
        return FakeResult([(18, "2026-00018-EOL-TER10H", "Mariana Costa Silva", "EOL", "T1-EOL", "Prof. Olívio Aniceto", "ATIVA")])

    return FakeResult([])
