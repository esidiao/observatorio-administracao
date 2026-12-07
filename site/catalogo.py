"""
site/catalogo.py
Catálogo único dos indicadores: fonte de verdade para formatação, cor,
glossário e exportação.

POR QUE UM CATÁLOGO SÓ
-----------------------
No observatório de Farmácia o glossário mora num arquivo JS e os metadados de
formatação moram em outro. Nada garante que uma entrada exista nos dois, e
quando não existe o valor cai num fallback de três casas decimais: uma
contagem de 19 municípios aparece como `19,000` — dezenove mil, em pt-BR, na
página de uma UF.

Aqui as duas coisas são a MESMA estrutura, em Python, e o build gera o JS a
partir dela. Não é possível registrar um indicador no glossário e esquecer da
formatação, porque são o mesmo registro. `tests/test_catalogo.py` fecha a outra
ponta: todo campo publicado em data/nacional.json precisa estar aqui.

CAMPOS
------
  key        nome do campo no JSON publicado
  sigla      rótulo curto (tabelas, eixos)
  nome       nome por extenso (glossário, tooltips)
  cat        categoria para agrupar no glossário
  oque       explicação em linguagem corrente, sem jargão
  escala     texto da unidade ("0 a 1", "vagas/ano", "municípios")
  dir        'maior' | 'menor' | 'contextual'  — direção normativa
  fonte      origem do dado
  dec        casas decimais na formatação pt-BR
  min, max   limites para a escala de cor; None = sem escala de cor
  mult       fator aplicado antes de formatar (ex.: fração -> percentual)
  aliases    termos que a busca do glossário também aceita
"""

DIRECOES = {"maior", "menor", "contextual"}


def _i(key, sigla, nome, cat, oque, escala, direcao, fonte,
       dec=0, min=None, max=None, mult=None, aliases=()):
    return {
        "key": key, "sigla": sigla, "nome": nome, "cat": cat, "oque": oque,
        "escala": escala, "dir": direcao, "fonte": fonte, "dec": dec,
        "min": min, "max": max, "mult": mult, "aliases": list(aliases),
    }


INDICADORES = [

    # ---------------------------------------------------------------- índices
    _i("ICT", "ICT", "Índice de Concentração Territorial", "Território",
       "Mede o quanto a oferta de vagas se concentra em poucos municípios. "
       "Metade do índice olha a fatia de vagas na capital; a outra metade, a "
       "fração de municípios sem nenhuma oferta. Perto de 1, a formação está "
       "concentrada e o interior fica descoberto.",
       "0 a 1", "menor", "Censo INEP", dec=3, min=0, max=1, aliases=["ict"]),

    _i("E", "E", "Equidade Territorial", "Território",
       "Complemento do ICT (E = 1 − ICT). Quanto maior, mais distribuída pelo "
       "território está a oferta.",
       "0 a 1", "maior", "Calculado", dec=3, min=0, max=1,
       aliases=["equidade"]),

    _i("IAF", "IAF", "Índice de Adequação Formativa", "Qualidade",
       "Combina num só número de 0 a 100 três coisas: a qualidade dos cursos "
       "avaliados (CPC), a fatia das vagas que está em curso avaliado, e a "
       "equidade territorial. Fica em branco quando falta qualquer uma das "
       "três — um IAF calculado sobre dois terços dos componentes não é "
       "comparável com um calculado sobre três.",
       "0 a 100", "maior", "CPC INEP + Censo INEP", dec=1, min=0, max=100,
       aliases=["iaf", "adequação formativa"]),

    _i("IAP", "IAP", "Índice de Absorção Profissional", "Absorção",
       "Fração dos municípios do estado com ao menos um administrador "
       "formalmente empregado, segundo os vínculos ativos em 31 de dezembro na "
       "RAIS (CBO 2002, família 2521). Responde onde a economia formal já "
       "absorve quem se forma. Aqui — e só aqui — zero é medida e não lacuna: "
       "a RAIS varre todos os estabelecimentos formais do município, então "
       "\"nenhum administrador vinculado\" é o que a fonte encontrou.",
       "0 a 1", "maior", "RAIS/MTE", dec=3, min=0, max=1,
       aliases=["iap", "absorção", "administradores por município"]),

    _i("administradores_por_mil_ocupados", "Adm. / mil ocupados",
       "Administradores por mil ocupados", "Absorção",
       "Administradores com vínculo formal para cada mil pessoas ocupadas na "
       "economia formal do estado. É o número que torna o IAP interpretável: "
       "um estado pode ter administrador em quase todo município e ainda "
       "assim uma densidade baixa. São perguntas diferentes, e por isso são "
       "dois indicadores e não um.",
       "por mil ocupados", "contextual", "RAIS/MTE + CEMPRE/IBGE", dec=2,
       aliases=["densidade de administradores"]),

    # ------------------------------------------------------------ capacidade
    _i("vagas_total", "Vagas totais", "Capacidade total (presencial + EaD)",
       "Capacidade",
       "Todas as vagas anuais de Administração: presenciais mais EaD. Dois "
       "terços da capacidade nacional são EaD, e essas vagas estão "
       "registradas no estado-SEDE DA MANTENEDORA, que é onde o Censo as "
       "registra — não onde o aluno estuda. O número descreve onde a vaga foi "
       "ofertada.",
       "vagas/ano", "contextual", "Censo INEP", dec=0,
       aliases=["vagas totais", "capacidade"]),

    _i("vagas_presencial", "Vagas presenciais", "Vagas em cursos presenciais",
       "Capacidade",
       "Vagas anuais em cursos presenciais em funcionamento. Não inclui EaD.",
       "vagas/ano", "contextual", "Censo INEP", dec=0,
       aliases=["vagas presenciais"]),

    _i("vagas_ead", "Vagas EaD", "Vagas a distância", "Capacidade",
       "Vagas anuais em cursos a distância, registradas na sede da "
       "mantenedora. Um único curso EaD atende centenas de municípios por meio "
       "de polos: em Administração são 20.892 registros de polo com aluno em "
       "3.045 municípios, contra oferta presencial em 674.",
       "vagas/ano", "contextual", "Censo INEP", dec=0, aliases=["vagas ead"]),

    # ------------------------------------------- Censo 2025: formato e situação
    #
    # O Decreto 12.456/2025 reorganizou a oferta: criou o formato
    # semipresencial e encerrou a graduação inteiramente a distância nos cursos
    # da área da saúde. O Censo 2025 registra as duas mudanças em colunas
    # novas, e estes verbetes existem para que o leitor entenda por que a série
    # muda de forma justamente aqui.

    _i("pct_nao_presencial", "% não presencial",
       "Participação da oferta que não exige presença integral", "Capacidade",
       "Fatia da capacidade ativa em cursos que não são inteiramente "
       "presenciais. Até o Censo 2024 isso é a própria EaD; de 2025 em diante "
       "inclui o semipresencial, formato criado pelo Marco Regulatório. O "
       "indicador atravessa a mudança de lei porque faz a mesma pergunta nas "
       "duas edições: que parte da oferta dispensa presença integral.",
       "%", "contextual", "Censo INEP", dec=1, min=0, max=100,
       aliases=["pct nao presencial"]),

    _i("vagas_semipresencial", "Vagas semipres.", "Vagas em cursos semipresenciais",
       "Capacidade",
       "Vagas anuais em cursos de formato semipresencial, categoria criada "
       "pelo Marco Regulatório de 2025. O semipresencial combina ensino a "
       "distância com atividade presencial obrigatória, e por isso ocupa um "
       "município de verdade — diferente do curso inteiramente a distância, "
       "que é registrado na sede da mantenedora.",
       "vagas/ano", "contextual", "Censo INEP", dec=0,
       aliases=["vagas semipresencial", "semipresencial"]),

    _i("n_cursos_semipresencial", "Cursos semipres.", "Cursos semipresenciais",
       "Capacidade",
       "Número de cursos no formato semipresencial em atividade.",
       "cursos", "contextual", "Censo INEP", dec=0),

    _i("matriculas_semipresencial", "Mat. semipres.",
       "Matrículas em cursos semipresenciais", "Fluxo",
       "Estudantes matriculados em cursos de formato semipresencial, contados "
       "no polo ou local de oferta onde estão.",
       "matrículas", "contextual", "Censo INEP", dec=0),

    _i("polos_em_extincao", "Polos em extinção",
       "Polos de apoio de cursos em extinção", "Território",
       "Registros de polo com aluno em cursos declarados em extinção: a rede "
       "que está sendo desmontada e ainda atende quem está matriculado. A "
       "unidade é a do polo ativo, uma linha por curso e local de oferta.",
       "polos", "contextual", "Censo INEP", dec=0),

    _i("polos_em_extincao_municipios", "Munic. com polo em extinção",
       "Municípios alcançados por polo de curso em extinção", "Território",
       "Municípios que têm ao menos um polo de apoio de curso em extinção. "
       "Publicado ao lado do alcance ativo porque a diferença entre os dois é "
       "o tamanho do recuo territorial que a mudança de regulação provoca.",
       "municípios", "contextual", "Censo INEP", dec=0),

    _i("vagas_em_extincao", "Vagas em extinção",
       "Vagas em cursos em extinção", "Capacidade",
       "Vagas de cursos que a instituição declarou em extinção, ou que já "
       "constam como extintos. Não entram na capacidade ativa: são oferta que "
       "a regulação encerrou. Ficam publicadas à parte porque, no ano da "
       "virada, esses cursos ainda receberam ingressantes — a extinção é um "
       "processo, não um fato consumado.",
       "vagas/ano", "contextual", "Censo INEP", dec=0,
       aliases=["vagas em extincao"]),

    _i("n_cursos_em_extincao", "Cursos em extinção", "Cursos em extinção",
       "Capacidade",
       "Número de cursos declarados em extinção ou já extintos. Onde o "
       "Decreto 12.456/2025 encerrou a graduação a distância, são justamente "
       "os cursos daquela modalidade.",
       "cursos", "contextual", "Censo INEP", dec=0),

    _i("matriculas_em_extincao", "Mat. em extinção",
       "Matrículas em cursos em extinção", "Fluxo",
       "Estudantes matriculados em cursos em extinção. São pessoas que estão "
       "matriculadas agora e têm direito a concluir no formato em que "
       "ingressaram, por isso entram no total de matrículas — ao contrário "
       "das vagas, que não entram na capacidade ativa.",
       "matrículas", "contextual", "Censo INEP", dec=0),

    _i("ingressos_em_extincao", "Ingressos em extinção",
       "Ingressantes em cursos em extinção", "Fluxo",
       "Pessoas que ingressaram no ano em curso já declarado em extinção. O "
       "número existe porque o encerramento tem prazo: enquanto ele não "
       "chega, a matrícula continua sendo possível.",
       "ingressantes", "contextual", "Censo INEP", dec=0),

    _i("vagas_capital", "Vagas na capital", "Vagas presenciais na capital",
       "Capacidade",
       "Vagas presenciais oferecidas na capital do estado. É metade do cálculo "
       "do ICT.",
       "vagas/ano", "contextual", "Censo INEP", dec=0),

    _i("pct_ead", "% EaD", "Participação da EaD na capacidade", "Capacidade",
       "Percentual das vagas que são a distância — 67,2% no país inteiro. A "
       "direção deste indicador é CONTEXTUAL, não normativa: o observatório "
       "não afirma que mais EaD é pior. O que ele afirma é que a vaga EaD está "
       "registrada na sede da mantenedora, então um estado com percentual alto "
       "pode estar sediando mantenedoras, não formando ali.",
       "0 a 100%", "contextual", "Censo INEP", dec=1, min=0, max=100,
       aliases=["% ead", "ead"]),

    _i("vagas_por_100k", "Vagas / 100 mil hab.", "Densidade de vagas",
       "Capacidade",
       "Vagas totais por 100 mil habitantes. Normaliza a capacidade pela "
       "população e revela excesso ou escassez que o número absoluto esconde.",
       "vagas/100 mil", "contextual", "Censo INEP + IBGE", dec=1,
       aliases=["100 mil", "densidade"]),

    _i("populacao", "População", "População residente estimada", "Capacidade",
       "Estimativa populacional do IBGE para o estado, usada como base dos "
       "indicadores per capita.",
       "habitantes", "contextual", "IBGE", dec=0, aliases=["população"]),

    _i("n_cursos_presencial", "Cursos presenciais", "Cursos presenciais",
       "Capacidade", "Número de cursos presenciais em funcionamento.",
       "cursos", "contextual", "Censo INEP", dec=0),

    _i("n_cursos_ead", "Cursos EaD", "Cursos a distância (sede)", "Capacidade",
       "Número de cursos EaD com sede no estado.",
       "cursos", "contextual", "Censo INEP", dec=0),

    _i("n_ies", "IES", "Instituições de ensino superior", "Capacidade",
       "Instituições distintas que ofertam o curso no estado, somando "
       "presencial, semipresencial e EaD. A partir de 2025, só as que têm "
       "curso em atividade.",
       "instituições", "contextual", "Censo INEP", dec=0,
       aliases=["instituições"]),

    _i("n_mantenedoras", "Mantenedoras", "Mantenedoras distintas", "Capacidade",
       "Grupos mantenedores distintos. Uma mantenedora pode operar várias "
       "instituições — é por isso que a concentração medida por mantenedora "
       "costuma ser bem maior que a medida por instituição.",
       "mantenedoras", "contextual", "Censo INEP", dec=0),

    # --------------------------------------------------------- concentração
    _i("HHI", "HHI (IES)", "Concentração por instituição", "Concentração",
       "Índice Herfindahl-Hirschman das fatias de vagas por instituição. "
       "Perto de 1, quase toda a capacidade está numa instituição só.",
       "0 a 1", "menor", "Censo INEP", dec=4, min=0, max=1, aliases=["hhi"]),

    _i("HHI_mantenedora", "HHI (mantenedora)", "Concentração por mantenedora",
       "Concentração",
       "O mesmo índice, agrupando por grupo mantenedor em vez de instituição. "
       "Calculado sobre a capacidade total, incluindo EaD — só assim os "
       "grandes grupos aparecem.",
       "0 a 1", "menor", "Censo INEP", dec=4, min=0, max=1,
       aliases=["hhi mantenedora", "concentração"]),

    _i("CR2", "CR2", "Participação das 2 maiores", "Concentração",
       "Fatia das vagas concentrada nas duas maiores instituições.",
       "0 a 100%", "menor", "Censo INEP", dec=1, min=0, max=1, mult=100,
       aliases=["cr2"]),

    _i("CR10", "CR10", "Participação das 10 maiores", "Concentração",
       "Fatia das vagas concentrada nas dez maiores instituições.",
       "0 a 100%", "menor", "Censo INEP", dec=1, min=0, max=1, mult=100,
       aliases=["cr10"]),

    # ------------------------------------------------------------ território
    _i("municipios_total", "Municípios do estado", "Municípios do estado",
       "Território",
       "Total de municípios do estado, conforme a base de localidades do "
       "IBGE. São 5.571 no país desde 2025, não 5.570.",
       "municípios", "contextual", "IBGE", dec=0),

    _i("municipios_oferta", "Municípios com curso",
       "Municípios com oferta presencial", "Território",
       "Municípios onde existe ao menos um curso presencial.",
       "municípios", "maior", "Censo INEP", dec=0,
       aliases=["municípios com oferta"]),

    _i("municipios_deserto", "Municípios sem curso",
       "Municípios sem oferta presencial", "Território",
       "Municípios do estado sem nenhum curso presencial de Administração. "
       "São 4.883 no país — 88% dos municípios brasileiros.",
       "municípios", "menor", "Censo INEP", dec=0, aliases=["deserto"]),

    _i("cobertura_municipal", "Cobertura municipal",
       "Fração de municípios com curso", "Território",
       "Municípios com oferta presencial divididos pelo total de municípios "
       "do estado.",
       "0 a 1", "maior", "Censo INEP + IBGE", dec=4, min=0, max=1),

    _i("ead_polos_registros", "Polos EaD", "Polos EaD (registros)",
       "Território",
       "Polos de cursos a distância ou semipresenciais que têm aluno, um "
       "registro por curso e local de oferta; um município pode ter vários. "
       "Local apenas declarado pela instituição, sem estudante, não conta. A "
       "partir de 2025, só cursos em atividade.",
       "registros", "contextual", "Censo INEP", dec=0, aliases=["polos"]),

    _i("ead_polos_municipios", "Municípios com polo",
       "Municípios com polo EaD", "Território",
       "Municípios distintos com ao menos um polo com aluno, de curso a "
       "distância ou semipresencial em atividade.",
       "municípios", "contextual", "Censo INEP", dec=0),

    _i("municipios_so_ead", "Municípios só EaD",
       "Municípios atendidos apenas por EaD", "Território",
       "Municípios que têm polo EaD e nenhum curso presencial. Mede até onde "
       "a EaD chega em território que a oferta presencial não alcança.",
       "municípios", "contextual", "Censo INEP", dec=0),

    # ------------------------------------------------------------- cobertura
    _i("municipios_com_administrador", "Municípios com administrador",
       "Municípios com administrador formalmente empregado", "Absorção",
       "Municípios com ao menos um vínculo ativo em 31 de dezembro na família "
       "CBO 2521. É o numerador do IAP.",
       "municípios", "maior", "RAIS/MTE", dec=0),

    _i("administradores_rais", "Administradores (RAIS)",
       "Vínculos formais de administrador", "Absorção",
       "Vínculos, não pessoas: quem tem dois empregos formais como "
       "administrador conta duas vezes. A RAIS não permite desduplicar por "
       "pessoa nos microdados públicos, e estimar a desduplicação seria "
       "inventar o número que falta.",
       "vínculos", "contextual", "RAIS/MTE", dec=0),

    _i("administradores_por_100k", "Administradores / 100 mil hab.",
       "Densidade de administradores formais", "Absorção",
       "Vínculos formais de administrador por 100 mil habitantes.",
       "vínculos/100 mil", "contextual", "RAIS/MTE + IBGE", dec=1),

    _i("empresas_atuantes", "Empresas atuantes",
       "Empresas e outras organizações atuantes", "Absorção",
       "Empresas e outras organizações em atividade no município ou estado, "
       "segundo o Cadastro Central de Empresas do IBGE. Mede o tamanho do "
       "mercado que poderia absorver — não quanto ele absorve de fato.",
       "empresas", "contextual", "CEMPRE/IBGE", dec=0,
       aliases=["cempre", "empresas"]),

    _i("pessoal_ocupado", "Pessoal ocupado", "Pessoal ocupado total",
       "Absorção",
       "Pessoas ocupadas nas empresas e organizações atuantes, incluindo "
       "sócios e proprietários. É o denominador da densidade de "
       "administradores.",
       "pessoas", "contextual", "CEMPRE/IBGE", dec=0),

    _i("empresas_por_mil_hab", "Empresas / mil hab.",
       "Densidade de empresas atuantes", "Absorção",
       "Empresas e organizações atuantes por mil habitantes. Normaliza o "
       "tamanho do mercado pela população.",
       "empresas/mil hab.", "contextual", "CEMPRE/IBGE + IBGE", dec=1),

    # -------------------------------------------------------------- qualidade
    _i("CPC", "CPC (faixa)", "Conceito Preliminar de Curso — faixa",
       "Qualidade",
       "Média das faixas do CPC dos cursos do estado, ponderada pelo número "
       "de concluintes que participaram do ENADE. É deste valor que sai o "
       "componente de qualidade do IAF.",
       "1 a 5", "maior", "CPC INEP", dec=3, min=1, max=5, aliases=["cpc"]),

    _i("CPC_cont", "CPC contínuo", "Conceito Preliminar de Curso — contínuo",
       "Qualidade",
       "Média ponderada do CPC contínuo. Três casas decimais: com duas, "
       "nenhuma UF reproduz o valor publicado.",
       "0 a 5", "maior", "CPC INEP", dec=3, min=0, max=5),

    _i("ENADE_cont", "ENADE", "Conceito ENADE contínuo", "Qualidade",
       "Média ponderada do conceito ENADE contínuo dos cursos avaliados.",
       "0 a 5", "maior", "ENADE INEP", dec=3, min=0, max=5,
       aliases=["enade"]),

    _i("IDD", "IDD", "Indicador de Diferença entre Desempenhos", "Qualidade",
       "Mede quanto o curso agrega além do que a nota de ingresso do aluno já "
       "previa. Em Administração a cobertura é praticamente total: os 1.805 "
       "cursos avaliados no ciclo 2022 têm IDD. Quem fica sem conceito é o "
       "CPC contínuo, ausente em 81 deles.",
       "0 a 5", "maior", "CPC INEP", dec=3, min=0, max=5, aliases=["idd"]),

    _i("n_cursos_avaliados", "Cursos avaliados", "Cursos no ciclo do CPC",
       "Qualidade",
       "Cursos do estado avaliados no ciclo CPC 2022 — que é o ciclo de "
       "Administração, não o de 2023, que avaliou saúde e engenharias. As 27 "
       "UFs têm curso avaliado; um estado com oferta e nenhum curso avaliado "
       "apareceria sem dados de qualidade, e isso seria dado, não falha.",
       "cursos", "contextual", "CPC INEP", dec=0),

    _i("vagas_avaliadas", "Vagas avaliadas", "Vagas em cursos avaliados",
       "Qualidade",
       "Vagas dos cursos que passaram pelo ciclo do CPC. É o componente de "
       "cobertura da avaliação dentro do IAF.",
       "vagas/ano", "maior", "CPC INEP + Censo INEP", dec=0),

    _i("pct_doc_mestres", "% Mestres", "Docentes com mestrado ou mais",
       "Qualidade",
       "Percentual do corpo docente com titulação de mestre ou superior.",
       "0 a 100%", "maior", "CPC INEP", dec=1, min=0, max=100),

    _i("pct_doc_doutores", "% Doutores", "Docentes com doutorado", "Qualidade",
       "Percentual do corpo docente com doutorado.",
       "0 a 100%", "maior", "CPC INEP", dec=1, min=0, max=100),

    _i("pct_doc_regime_integral", "% Regime integral",
       "Docentes em regime integral ou parcial", "Qualidade",
       "Percentual do corpo docente em regime de trabalho integral ou parcial "
       "— não horista.",
       "0 a 100%", "maior", "CPC INEP", dec=1, min=0, max=100),

    _i("dim_didatico_pedagogica", "Org. didático-pedagógica",
       "Organização didático-pedagógica", "Qualidade",
       "Dimensão avaliada pelos próprios estudantes no questionário do ENADE.",
       "0 a 6", "maior", "CPC INEP", dec=3, min=0, max=6),

    _i("dim_infraestrutura", "Infraestrutura",
       "Infraestrutura e instalações físicas", "Qualidade",
       "Dimensão avaliada pelos próprios estudantes no questionário do ENADE.",
       "0 a 6", "maior", "CPC INEP", dec=3, min=0, max=6),

    _i("dim_oportunidade_formacao", "Oport. de ampliação",
       "Oportunidade de ampliação da formação", "Qualidade",
       "Dimensão avaliada pelos próprios estudantes no questionário do ENADE.",
       "0 a 6", "maior", "CPC INEP", dec=3, min=0, max=6),

    # ------------------------------------------------------------------ fluxo
    _i("matriculas", "Matrículas", "Matrículas totais", "Fluxo",
       "Alunos matriculados em todos os formatos, contados onde estão: no "
       "endereço do curso presencial ou no polo de apoio. É por isso que o "
       "estado-sede de uma grande oferta a distância pode ter muitas vagas e "
       "poucas matrículas.",
       "alunos", "contextual", "Censo INEP", dec=0, aliases=["matrículas"]),

    _i("matriculas_presencial", "Matrículas presenciais",
       "Matrículas em cursos presenciais", "Fluxo",
       "Alunos matriculados em cursos presenciais.",
       "alunos", "contextual", "Censo INEP", dec=0),

    _i("matriculas_ead", "Matrículas EaD", "Matrículas em cursos a distância",
       "Fluxo",
       "Alunos matriculados em cursos a distância, contados no polo onde "
       "estão — não na sede da mantenedora, que é onde ficam as vagas.",
       "alunos", "contextual", "Censo INEP", dec=0),

    _i("ingressos", "Ingressos", "Ingressantes no ano", "Fluxo",
       "Alunos que ingressaram no curso no ano do Censo, contados onde estão: "
       "no endereço do curso presencial ou no polo de apoio.",
       "alunos", "contextual", "Censo INEP", dec=0),

    _i("concluintes", "Concluintes", "Concluintes no ano", "Fluxo",
       "Alunos que concluíram o curso no ano do Censo, contados onde estavam: "
       "no endereço do curso presencial ou no polo de apoio.",
       "alunos", "contextual", "Censo INEP", dec=0),

    _i("taxa_conclusao", "Taxa de conclusão", "Concluintes sobre matrículas",
       "Fluxo",
       "Concluintes divididos por matriculados no mesmo ano. É um retrato "
       "pontual, não o acompanhamento de uma turma ao longo do tempo.",
       "0 a 100%", "maior", "Censo INEP", dec=1, min=0, max=25,
       aliases=["conclusão"]),

    # ----------------------------------------------------------------- perfil
    # Sexo, cor, financiamento, apoio e reserva são só do presencial: por polo
    # o INEP suprime as contagens de até três pessoas. Ver etl/ingestao.py.
    _i("pct_mulheres", "% Mulheres", "Mulheres entre os matriculados presenciais",
       "Perfil",
       "Percentual de mulheres entre os matriculados em cursos presenciais. A "
       "distância fica de fora: por polo, o INEP suprime as contagens de até "
       "três pessoas, e somar só o que sobra distorce o percentual.",
       "0 a 100%", "contextual", "Censo INEP", dec=1, min=0, max=100),

    _i("pct_ppi", "% Pretos, pardos e indígenas",
       "Pretos, pardos e indígenas entre os matriculados presenciais", "Perfil",
       "Percentual de alunos de cursos presenciais autodeclarados pretos, "
       "pardos ou indígenas. "
       "Leia junto com a cor não declarada: onde esta é alta, o percentual "
       "está subestimado.",
       "0 a 100%", "contextual", "Censo INEP", dec=1, min=0, max=100,
       aliases=["ppi"]),

    _i("pct_cor_nao_declarada", "% Cor não declarada",
       "Alunos presenciais sem declaração de cor ou raça", "Perfil",
       "Percentual de matriculados presenciais sem cor ou raça declarada. É a "
       "margem de "
       "incerteza do indicador de PPI, não um grupo à parte.",
       "0 a 100%", "contextual", "Censo INEP", dec=1, min=0, max=100),

    _i("pct_noturno", "% Noturno", "Matrículas em curso noturno", "Perfil",
       "Percentual de matriculados em cursos noturnos.",
       "0 a 100%", "contextual", "Censo INEP", dec=1, min=0, max=100),

    _i("pct_rede_publica", "% Rede pública", "Matrículas na rede pública",
       "Perfil",
       "Percentual de matriculados em instituições públicas.",
       "0 a 100%", "contextual", "Censo INEP", dec=1, min=0, max=100),

    _i("pct_financiamento", "% Com financiamento",
       "Matrículas presenciais com financiamento estudantil", "Perfil",
       "Percentual de matriculados em cursos presenciais com algum "
       "financiamento — FIES, ProUni ou outros, reembolsáveis ou não.",
       "0 a 100%", "contextual", "Censo INEP", dec=1, min=0, max=100,
       aliases=["fies", "prouni"]),

    _i("pct_apoio_social", "% Com apoio social",
       "Matrículas presenciais com apoio social", "Perfil",
       "Percentual de matriculados em cursos presenciais que recebem alguma "
       "modalidade de apoio social — moradia, alimentação, transporte, "
       "material.",
       "0 a 100%", "contextual", "Censo INEP", dec=1, min=0, max=100),

    # ------------------------------------------------- só no nível municipal
    # Existem apenas nas páginas de município. Precisam de entrada igual às
    # demais: a formatação vem do catálogo, e sem registro `polos_ead` cairia
    # no fallback de três casas — "2 polos" viraria "2,000".
    _i("cursos_presencial", "Cursos presenciais", "Cursos presenciais no município",
       "Capacidade", "Cursos presenciais de Administração no município.",
       "cursos", "contextual", "Censo INEP", dec=0),

    _i("polos_ead", "Polos EaD", "Polos de EaD no município", "Território",
       "Polos com aluno, de cursos a distância ou semipresenciais em "
       "atividade, um registro por curso e local de oferta. É por eles que a "
       "EaD alcança território sem curso presencial.",
       "registros", "contextual", "Censo INEP", dec=0),

    _i("pct_reserva_vaga", "% Reserva de vagas",
       "Matrículas presenciais por reserva de vagas", "Perfil",
       "Percentual de matriculados em cursos presenciais que ingressaram por "
       "alguma política de reserva de vagas.",
       "0 a 100%", "contextual", "Censo INEP", dec=1, min=0, max=100,
       aliases=["cotas"]),
]

POR_CHAVE = {i["key"]: i for i in INDICADORES}

CATEGORIAS = ["Território", "Capacidade", "Concentração", "Absorção",
              "Qualidade", "Fluxo", "Perfil"]


# --------------------------------------------------------------------------- #
# Campos publicados que NÃO são indicadores: identificam ou descrevem, não
# medem. Ficam declarados para que o teste de catálogo saiba distinguir "campo
# sem entrada no catálogo" de "campo que não precisa de entrada".
# --------------------------------------------------------------------------- #
CAMPOS_NAO_INDICADORES = {
    # identificação
    "uf", "regiao", "capital", "nome", "codigo", "slug",
    # sinalizadores de estado, lidos pelos templates para escolher o texto
    "tem_oferta_presencial", "tem_avaliacao", "tem_curso_presencial",
    # detalhamentos auxiliares, não exibidos como medida isolada
    "n_ies_presencial", "n_ies_ead", "n_com_cpc", "n_com_idd",
    "concluintes_participantes", "cursos_sem_vagas_no_censo",
    # quantos municípios do estado o CEMPRE alcançou. É controle de cobertura
    # da fonte, não medida do estado: publicá-lo como indicador sugeriria que
    # um estado pode ir "melhor" ou "pior" nele.
    "municipios_no_cempre",
}


def validar():
    """
    Confere a coerência interna do catálogo. Chamado pelo build e pelos testes.

    Devolve a lista de problemas; vazia significa catálogo íntegro.
    """
    problemas = []
    vistos = set()
    for ind in INDICADORES:
        key = ind["key"]
        if key in vistos:
            problemas.append(f"{key}: chave duplicada")
        vistos.add(key)
        if ind["dir"] not in DIRECOES:
            problemas.append(f"{key}: direção {ind['dir']!r} inválida")
        if ind["cat"] not in CATEGORIAS:
            problemas.append(f"{key}: categoria {ind['cat']!r} desconhecida")
        if not ind["oque"].strip():
            problemas.append(f"{key}: sem explicação")
        if (ind["min"] is None) != (ind["max"] is None):
            problemas.append(f"{key}: min e max precisam vir juntos ou nenhum")
        # Contagem com casa decimal é o defeito que este catálogo existe para
        # impedir: 19 municípios formatados com 3 casas viram "19,000".
        if ind["escala"] in ("municípios", "cursos", "instituições", "alunos",
                             "vagas/ano", "habitantes", "registros",
                             "profissionais", "mantenedoras", "vínculos",
                             "empresas", "pessoas") and ind["dec"] != 0:
            problemas.append(
                f"{key}: escala {ind['escala']!r} é contagem e exige dec=0, "
                f"tem dec={ind['dec']}")
    return problemas


def para_js():
    """Serializa o catálogo para o JS consumido pelo site."""
    import json

    meta = {i["key"]: {"label": i["sigla"], "nome": i["nome"], "dec": i["dec"],
                       "min": i["min"], "max": i["max"],
                       "mult": i["mult"], "dir": i["dir"]}
            for i in INDICADORES}
    glossario = [{"key": i["key"], "sigla": i["sigla"], "nome": i["nome"],
                  "cat": i["cat"], "oque": i["oque"], "escala": i["escala"],
                  "dir": i["dir"], "fonte": i["fonte"],
                  "aliases": i["aliases"]}
                 for i in INDICADORES]
    return (
        "/* GERADO por site/catalogo.py — não editar à mão.\n"
        "   Metadados de formatação e glossário saem da MESMA estrutura, então\n"
        "   é impossível um indicador existir num e faltar no outro. */\n"
        f"const INDICADOR_META = {json.dumps(meta, ensure_ascii=False, indent=2)};\n\n"
        f"const GLOSSARIO = {json.dumps(glossario, ensure_ascii=False, indent=2)};\n\n"
        f"const CATEGORIAS = {json.dumps(CATEGORIAS, ensure_ascii=False)};\n"
    )


if __name__ == "__main__":
    import sys

    problemas = validar()
    if problemas:
        print("[CATALOGO] FALHOU:")
        for p in problemas:
            print("  -", p)
        sys.exit(1)
    print(f"[CATALOGO] OK — {len(INDICADORES)} indicadores em "
          f"{len(CATEGORIAS)} categorias.")
