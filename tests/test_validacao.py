"""
tests/test_validacao.py
Integridade do conjunto publicado, contra âncoras conhecidas.

As âncoras foram apuradas no Censo 2024 e no CPC 2022, lendo os arquivos
originais do INEP, e conferidas contra o recorte bruto. Servem como teste de
REGRESSÃO: se o pipeline passar a produzir outra coisa, o mais provável é
defeito no pipeline, não notícia nos dados. Uma edição nova do Censo muda os
números de propósito — e aí estas constantes mudam junto, num commit que diz
isso.

O RISCO AQUI É O OPOSTO DO DE UM CURSO PEQUENO
-----------------------------------------------
No observatório de Fonoaudiologia as lacunas eram grandes e visíveis, e os
testes existiam sobretudo para impedir que fossem preenchidas. Administração
tem oferta nas 27 unidades da federação, 1.805 cursos avaliados e IDD em todos
eles: quase nada fica em branco, e a tentação passa a ser tratar como sólido o
que é apenas volumoso. Por isso os testes daqui insistem em três coisas que
número grande nenhum resolve — a separação das camadas da EaD, a exatidão do
rótulo CINE e a diferença entre ausência e zero.

Roda como script ou sob pytest.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"
DADOS_BRUTOS = REPO / "etl" / "dados"

CENSO = 2025
CICLO_CPC = "2022"

# ------------------------------------------------------------------ âncoras
#
# A EDIÇÃO MUDOU DE FORMA, NÃO SÓ DE NÚMERO.
#
# O INEP normalizou os microdados em 2025: o cadastro único virou sete tabelas
# e `TP_DIMENSAO` deixou de existir. Por isso `REGISTROS_CENSO` cai de 19.205
# para 2.082 sem que nada tenha encolhido — antes era uma linha por curso E POR
# CAMADA, e em Administração, onde cada curso a distância tem milhares de
# polos, a diferença é brutal. Comparar os dois números como série anunciaria
# um colapso que não houve.
#
# E AQUI A OFERTA A DISTÂNCIA NÃO FOI ENCERRADA.
#
# O Decreto 12.456/2025 alcança os cursos da área da saúde; Administração não é
# um deles. Medido: 419 cursos a distância EM ATIVIDADE, com 781.403 vagas, dois
# terços da capacidade. Nos irmãos de saúde a mesma edição deixou a capacidade
# ativa a distância em zero. É por isso que o guarda `vagas_ead > 0` continua
# valendo aqui com o sinal original.
REGISTROS_CENSO = 2082            # cursos, não mais curso × camada
UFS_COM_PRESENCIAL = 27
MUNICIPIOS_COM_OFERTA = 674       # presencial ou semipresencial, em atividade
VAGAS_PRESENCIAL = 378153
VAGAS_EAD = 781403
VAGAS_SEMIPRESENCIAL = 3403       # categoria nova, ainda pequena aqui
CAPACIDADE_TOTAL = 1162959        # ativa: presencial + a distância + semipres.
PCT_EAD = 67.2
CURSOS_EAD_ATIVOS = 419

# Situação de curso, coluna que só existe de 2025 em diante.
VAGAS_EM_EXTINCAO = 1893
CURSOS_EM_EXTINCAO = 40

# Polo é o que TEM ALUNO: linha de nível 3 da tabela de aluno (curso x local de
# oferta), de curso não presencial, separada pela situação do curso. É a mesma
# unidade da camada de polo até 2024 (17.011 registros em 3.085 municípios).
# A tabela de local de oferta, que lista o local DECLARADO, dava 3.837.
POLOS_REGISTROS = 20892
POLOS_MUNICIPIOS = 3045
POLOS_EM_EXTINCAO = 10
POLOS_EM_EXTINCAO_MUNICIPIOS = 7
# Polo que a fonte não localiza: contado e declarado, nunca atribuído.
POLOS_SEM_UF_ATIVOS = 47
POLOS_SEM_UF_EM_EXTINCAO = 0

MUNICIPIOS_COM_OFERTA_OU_POLO = 3054
# Soma das UFs: quem a fonte não localiza (polo no exterior) fica fora, e
# declarado. Os dois juntos são o total da tabela de curso.
MATRICULAS = 653282
CONCLUINTES = 73940
INGRESSOS = 344565
SEM_UF_MATRICULAS = 167
SEM_UF_CONCLUINTES = 23
SEM_UF_INGRESSOS = 88

# Matrícula a distância no estado do POLO. Pela UF do curso o DF saía com
# 243.016, SP com 56.050 e MG com 7.938.
MATRICULAS_EAD_POR_POLO = {"DF": 5768, "SP": 108210, "MG": 41913}

# Perfil dos matriculados PRESENCIAIS no país, média das UFs ponderada pelas
# matrículas presenciais.
PERFIL_PRESENCIAL = {"pct_mulheres": 52.9, "pct_ppi": 38.4,
                     "pct_financiamento": 19.2, "pct_reserva_vaga": 11.4}

# 37 cursos a distância vêm sem local de oferta próprio e são atribuídos à
# UF-sede da mantenedora: 209.627 vagas, 18% da capacidade ativa. Nenhum curso
# presencial é atribuído assim, e um teste garante isso.
ATRIBUIDAS_PELA_SEDE_LINHAS = 37
ATRIBUIDAS_PELA_SEDE_VAGAS = 209627

IES_DISTINTAS = 1307              # com curso em atividade; distintas no país

CURSOS_AVALIADOS = 1805
UFS_AVALIADAS = 27
CURSOS_COM_CPC = 1724
CURSOS_SEM_CPC = 81
CURSOS_COM_IDD = 1805
CONCLUINTES_PARTICIPANTES = 82636

# Registros que uma busca por SUBSTRING "administra" acrescentaria, por rótulo.
# Estão aqui para que a exclusão de Administração pública seja uma decisão
# TESTADA, e não um efeito colateral de como o filtro foi escrito.
# Medido no Censo 2025. Os rótulos são os mesmos de 2024; as contagens caem em
# bloco pelo mesmo motivo de `REGISTROS_CENSO` — uma linha por curso em vez de
# uma por curso × camada.
VIZINHOS_CINE = {
    "Administração pública": 111,
    "Programas interdisciplinares abrangendo negócios, administração e direito": 26,
    "Programas abrangendo negócios, administração e direito em processo de "
    "definição da classificação": 7,
}
REGISTROS_A_MAIS_POR_SUBSTRING = 144

MUNICIPIOS_BRASIL = 5571          # IBGE, desde a instalação de Boa Esperança
MUNICIPIOS_MT = 142               # do Norte (MT) em 01/01/2025


def _ler(nome):
    caminho = DATA / nome
    if not caminho.exists():
        raise SystemExit(
            f"[ERRO] {caminho} ausente. Rode o pipeline antes dos testes.")
    return json.loads(caminho.read_text(encoding="utf-8"))


def _esquema():
    prov = _ler("_proveniencia.json").get("fontes", {}).get("censo", {})
    return prov.get("esquema", "unico")


def _fatia_de_curso():
    import csv
    csv.field_size_limit(1 << 24)
    caminho = DADOS_BRUTOS / f"curso_administracao_{CENSO}.csv"
    if not caminho.exists():
        return None
    with caminho.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def _soma(ufs, campo):
    return sum(d.get(campo) or 0 for d in ufs.values())


# ------------------------------------------------------------------ território

def test_27_ufs_presentes():
    ufs = _ler("nacional.json")["ufs"]
    assert len(ufs) == 27, f"esperado 27 UFs, veio {len(ufs)}"


def test_ufs_com_presencial():
    """
    As 27 têm curso presencial — e o teste continua olhando o SINALIZADOR, não
    presumindo o resultado.

    Administração é um dos poucos cursos em que nenhum estado fica de fora.
    Isso não autoriza tratar `tem_oferta_presencial` como sempre verdadeiro: se
    numa edição futura um estado perder a oferta, ele precisa aparecer no
    conjunto com os indicadores dependentes nulos, e não sumir do mapa. É por
    isso que a checagem de baixo existe mesmo com a lista vazia hoje.
    """
    ufs = _ler("nacional.json")["ufs"]
    com = [u for u, d in ufs.items() if d.get("tem_oferta_presencial")]
    sem = sorted(u for u, d in ufs.items() if not d.get("tem_oferta_presencial"))
    assert len(com) == UFS_COM_PRESENCIAL, (
        f"esperado {UFS_COM_PRESENCIAL} UFs com oferta presencial, "
        f"veio {len(com)} (sem oferta: {sem})")
    for sigla in sem:
        assert ufs[sigla]["municipios_total"] > 0, (
            f"{sigla} sem oferta presencial foi mantida, mas sem contagem de "
            "municípios — o estado precisa aparecer cinza, não vazio")


def test_contagem_de_municipios_do_ibge():
    ufs = _ler("nacional.json")["ufs"]
    total = _soma(ufs, "municipios_total")
    assert total == MUNICIPIOS_BRASIL, (
        f"esperado {MUNICIPIOS_BRASIL} municípios, veio {total}. "
        "Se o IBGE instalou ou extinguiu município, a mudança é real — "
        "atualize a âncora num commit que explique.")
    assert ufs["MT"]["municipios_total"] == MUNICIPIOS_MT, (
        f"MT deveria ter {MUNICIPIOS_MT} municípios, "
        f"veio {ufs['MT']['municipios_total']}")


def test_municipios_com_oferta():
    ufs = _ler("nacional.json")["ufs"]
    total = _soma(ufs, "municipios_oferta")
    assert total == MUNICIPIOS_COM_OFERTA, (
        f"esperado {MUNICIPIOS_COM_OFERTA}, veio {total}")


def test_contraste_entre_presencial_e_polo():
    """
    A manchete do observatório é a distância entre os dois alcances.

    674 municípios com curso presencial contra 3.045 com polo. Se algum dia os
    dois números convergirem, ou o país mudou ou o pipeline parou de separar as
    camadas — e nos dois casos alguém precisa olhar antes de publicar.
    """
    ufs = _ler("nacional.json")["ufs"]
    oferta = _soma(ufs, "municipios_oferta")
    polo = _soma(ufs, "ead_polos_municipios")
    assert polo == POLOS_MUNICIPIOS, f"municípios com polo: veio {polo}"
    assert polo > 4 * oferta, (
        f"polos em {polo} municípios contra oferta presencial em {oferta} — "
        "a proporção esperada é de mais de quatro para um")


def test_uniao_de_municipios_publicados():
    """Toda página municipal gerada precisa vir de um município do conjunto."""
    arquivos = sorted((DATA / "municipios").glob("*.json"))
    assert len(arquivos) == 27, (
        f"esperado 27 arquivos de município, veio {len(arquivos)}")
    codigos = set()
    for arquivo in arquivos:
        for m in json.loads(arquivo.read_text(encoding="utf-8"))["municipios"]:
            codigos.add(str(m["codigo"]))
    assert len(codigos) == MUNICIPIOS_COM_OFERTA_OU_POLO, (
        f"esperado {MUNICIPIOS_COM_OFERTA_OU_POLO} municípios com oferta ou "
        f"polo, veio {len(codigos)}")


# ------------------------------------------------------------------ capacidade

def test_vagas_presenciais_e_ead():
    """
    As duas camadas da EaD, somadas separadamente.

    Somar QT_VG_TOTAL por SG_UF sem separar sede de polo devolve vagas EaD
    zeradas — e o resultado parece plausível, que é o que torna o erro caro.
    Em Administração ele custaria dois terços da capacidade do país.
    """
    ufs = _ler("nacional.json")["ufs"]
    presencial = _soma(ufs, "vagas_presencial")
    ead = _soma(ufs, "vagas_ead")
    total = _soma(ufs, "vagas_total")
    assert presencial == VAGAS_PRESENCIAL, (
        f"vagas presenciais: esperado {VAGAS_PRESENCIAL}, veio {presencial}")
    assert ead == VAGAS_EAD, f"vagas EaD: esperado {VAGAS_EAD}, veio {ead}"
    assert total == CAPACIDADE_TOTAL, (
        f"capacidade total: esperado {CAPACIDADE_TOTAL}, veio {total}")
    assert ead > 0, ("vagas EaD zeradas — sintoma clássico de somar as linhas "
                     "de polo em vez das de sede")


def test_o_esquema_declarado_bate_com_a_edicao():
    """
    Garante que as invariantes do esquema normalizado vão ACORDAR.

    Sem isto, bastaria a proveniência trazer a chave errada para os testes que
    dependem do esquema ficarem inertes para sempre — passando sem olhar nada,
    inclusive depois de a edição nova entrar. Teste que se desliga sozinho e
    continua verde é pior que teste ausente, porque dá a impressão de
    cobertura.
    """
    esperado = "normalizado" if CENSO >= 2025 else "unico"
    assert _esquema() == esperado, (
        f"o Censo publicado é {CENSO} e a proveniência declara esquema "
        f"{_esquema()!r}; esperado {esperado!r}.")


def test_a_ead_aqui_continua_viva():
    """
    O guarda da EaD aqui tem o sinal ORIGINAL, e isso é uma decisão.

    Nos observatórios de saúde desta família o mesmo teste foi reescrito em
    2025: o Decreto 12.456/2025 encerrou a graduação inteiramente a distância
    naqueles cursos, e lá `vagas_ead == 0` passou a ser a verdade — com a
    exigência de que o zero venha acompanhado de capacidade em extinção, que é
    o rastro que a lei deixa.

    Administração não é curso de saúde, o decreto não a alcança, e a medição
    confirma: 419 cursos a distância em atividade. Então aqui zero continua
    sendo sintoma de leitura errada, como sempre foi — somar a tabela errada,
    ou ignorar as linhas sem local de oferta próprio, zeraria o campo.
    """
    ufs = _ler("nacional.json")["ufs"]
    ead = _soma(ufs, "vagas_ead")
    assert ead == VAGAS_EAD, f"vagas a distância: esperado {VAGAS_EAD}, veio {ead}"
    assert ead > 0, (
        "vagas a distância zeradas. Em Administração a modalidade não foi "
        "encerrada por decreto, então zero é sintoma de leitura errada — e o "
        "mais provável é a oferta sem local de oferta próprio ter caído num "
        "`continue`.")
    assert _soma(ufs, "n_cursos_ead") == CURSOS_EAD_ATIVOS, (
        f"cursos a distância em atividade: esperado {CURSOS_EAD_ATIVOS}, veio "
        f"{_soma(ufs, 'n_cursos_ead')}")
    semi = _soma(ufs, "vagas_semipresencial")
    assert semi == VAGAS_SEMIPRESENCIAL, (
        f"vagas semipresenciais: esperado {VAGAS_SEMIPRESENCIAL}, veio {semi}")
    assert _soma(ufs, "vagas_em_extincao") == VAGAS_EM_EXTINCAO, (
        f"vagas em extinção: esperado {VAGAS_EM_EXTINCAO}, veio "
        f"{_soma(ufs, 'vagas_em_extincao')}")
    assert (_soma(ufs, "vagas_presencial") + ead + semi) == CAPACIDADE_TOTAL, (
        "a capacidade ativa publicada não é a soma dos formatos ativos")


def test_so_a_oferta_sem_endereco_e_atribuida_pela_sede():
    """
    Atribuir pela mantenedora é legítimo para um caso e proibido para o outro.

    Até 2024 `TP_DIMENSAO` separava a SEDE de curso a distância — sem UF por
    natureza, e atribuída pela mantenedora — da camada "sem localização", que
    era a fonte dizendo que NÃO SABE onde aquilo está, e que não se atribui.
    Sem essa coluna, o que separa os dois é o FORMATO DE OFERTA: curso
    presencial tem endereço por definição, então presencial sem localização é
    informação faltando, não oferta deslocalizada.

    Aqui isso pesa 18% da capacidade: 209.627 vagas chegam à UF por atribuição.
    """
    if _esquema() != "normalizado":
        return
    cursos = _fatia_de_curso()
    if cursos is None:
        return
    sem_uf = [l for l in cursos if not (l.get("SG_UF_LO") or "").strip()]
    presenciais = [l for l in sem_uf
                   if (l.get("TP_MODALIDADE_ENSINO") or "").strip() == "1"]
    meta = _ler("bruto.json")["metadados"]
    por_ies = (meta.get("sem_localizacao") or {}).get(
        "atribuidas_pela_sede_da_ies") or {}
    assert por_ies.get("linhas", 0) == len(sem_uf) - len(presenciais), (
        f"{len(sem_uf)} cursos sem local de oferta, {len(presenciais)} deles "
        f"presenciais, e {por_ies.get('linhas')} atribuições pela sede. Os "
        "presenciais não podem estar entre as atribuídas.")
    assert por_ies.get("linhas") == ATRIBUIDAS_PELA_SEDE_LINHAS
    assert por_ies.get("vagas") == ATRIBUIDAS_PELA_SEDE_VAGAS


def test_participacao_da_ead():
    ufs = _ler("nacional.json")["ufs"]
    pct = round(100 * _soma(ufs, "vagas_ead") / _soma(ufs, "vagas_total"), 1)
    assert pct == PCT_EAD, f"participação da EaD: esperado {PCT_EAD}%, veio {pct}%"


def test_polos_ead():
    """
    Polo é o que tem aluno, de curso não presencial, separado pela situação.

    Contar o local apenas declarado (a tabela de local de oferta) dava 41.666
    polos em 3.837 municípios; 792 desses municípios não tinham nenhum aluno.
    """
    ufs = _ler("nacional.json")["ufs"]
    assert _soma(ufs, "ead_polos_registros") == POLOS_REGISTROS, (
        f"polos da rede ativa: esperado {POLOS_REGISTROS}, veio "
        f"{_soma(ufs, 'ead_polos_registros')}")
    assert _soma(ufs, "ead_polos_municipios") == POLOS_MUNICIPIOS
    assert _soma(ufs, "polos_em_extincao") == POLOS_EM_EXTINCAO
    assert (_soma(ufs, "polos_em_extincao_municipios")
            == POLOS_EM_EXTINCAO_MUNICIPIOS)

    sl = _ler("bruto.json")["metadados"].get("sem_localizacao") or {}
    sem_uf = sl.get("polos_sem_uf") or {}
    assert sem_uf.get("ativos") == POLOS_SEM_UF_ATIVOS, (
        f"polos ativos sem UF: esperado {POLOS_SEM_UF_ATIVOS}, veio "
        f"{sem_uf.get('ativos')}")
    assert sem_uf.get("em_extincao") == POLOS_SEM_UF_EM_EXTINCAO


def test_polo_da_pagina_municipal_e_da_serie_e_o_mesmo():
    """
    Estado, município e série contam polo pela mesma unidade.

    Antes o estado contava locais distintos e o município contava linhas: os
    dois totais publicados com o mesmo nome não fechavam, e nada acusava.
    """
    ufs = _ler("nacional.json")["ufs"]
    ano = str(CENSO)
    serie = _ler("serie.json")["ufs"]
    for sigla, d in ufs.items():
        lista = _ler(f"municipios/{sigla}.json")["municipios"]
        assert sum(m["polos_ead"] for m in lista) == d["ead_polos_registros"], sigla
        assert sum(1 for m in lista if m["polos_ead"]) == d["ead_polos_municipios"], sigla
        for campo in ("ead_polos_registros", "ead_polos_municipios", "n_ies",
                      "municipios_oferta"):
            assert (serie[sigla][ano][campo] or 0) == d[campo], (
                f"{sigla}.{campo}: série {serie[sigla][ano][campo]}, "
                f"página {d[campo]}")


def test_fluxo():
    ufs = _ler("nacional.json")["ufs"]
    sem = _ler("bruto.json")["metadados"]["sem_localizacao"]
    for campo, nas_ufs, fora in (
            ("matriculas", MATRICULAS, SEM_UF_MATRICULAS),
            ("concluintes", CONCLUINTES, SEM_UF_CONCLUINTES),
            ("ingressos", INGRESSOS, SEM_UF_INGRESSOS)):
        assert _soma(ufs, campo) == nas_ufs, (
            f"{campo}: esperado {nas_ufs}, veio {_soma(ufs, campo)}")
        assert sem[campo] == fora, (
            f"{campo} sem UF: esperado {fora}, veio {sem[campo]}")


def test_matricula_a_distancia_conta_no_polo():
    ufs = _ler("nacional.json")["ufs"]
    for sigla, esperado in MATRICULAS_EAD_POR_POLO.items():
        assert ufs[sigla]["matriculas_ead"] == esperado, (
            f"{sigla}: matrículas EaD {ufs[sigla]['matriculas_ead']}, esperado "
            f"{esperado} (pelos polos)")


def test_pessoas_fecham_entre_uf_municipio_e_serie():
    ufs = _ler("nacional.json")["ufs"]
    serie = _ler("serie.json")["ufs"]
    for sigla, d in ufs.items():
        lista = _ler(f"municipios/{sigla}.json")["municipios"]
        for campo in ("matriculas", "matriculas_ead", "concluintes"):
            soma = sum(m[campo] for m in lista)
            assert soma == d[campo], (
                f"{sigla}.{campo}: municípios somam {soma}, estado {d[campo]}")
        for campo in ("matriculas", "concluintes"):
            assert serie[sigla][str(CENSO)][campo] == d[campo], (
                f"{sigla}.{campo}: série {serie[sigla][str(CENSO)][campo]}, "
                f"página {d[campo]}")
        assert d["matriculas"] == (d["matriculas_presencial"]
                                   + d["matriculas_ead"]
                                   + d["matriculas_semipresencial"]), sigla


def test_perfil_e_o_do_presencial():
    """
    Pega os dois defeitos que o perfil já teve: o milhar com ponto lido como
    zero (DF publicava 9,4% de mulheres) e a base trocada.
    """
    ufs = _ler("nacional.json")["ufs"]
    total = _soma(ufs, "matriculas_presencial")
    for campo, esperado in PERFIL_PRESENCIAL.items():
        medio = sum(d[campo] * d["matriculas_presencial"]
                    for d in ufs.values()) / total
        assert abs(medio - esperado) <= 0.1, (
            f"{campo} presencial no país: {medio:.1f}, esperado {esperado}")


def test_regra_de_local_com_caso_sintetico():
    """
    Roda o agregador num curso a distância com sede no DF e alunos em SP e no
    exterior. Não depende de `etl/dados/`, então vale no CI.
    """
    sys.path.insert(0, str(REPO / "etl"))
    from extrair_censo import contagem
    from ingestao import agregar_normalizado

    assert contagem("3.760", "x") == 3760
    for suprimido in ("-", "", "3,5"):
        try:
            contagem(suprimido, "x")
        except SystemExit:
            continue
        raise AssertionError(f"{suprimido!r} virou número")

    base = {"CO_IES": "1", "TP_SITUACAO": "1", "TP_REDE": "2",
            "QT_VAGA_TOTAL": "100"}
    cursos = [
        {**base, "CO_CURSO": "p", "TP_MODALIDADE_ENSINO": "1",
         "SG_UF_LO": "DF", "CO_MUNICIPIO_LO": "5300108",
         "QT_MATRICULA_TOTAL": "10", "QT_CONCLUINTE_TOTAL": "1",
         "QT_INGRESSO_TOTAL": "4"},
        {**base, "CO_CURSO": "d", "TP_MODALIDADE_ENSINO": "2",
         "SG_UF_LO": "", "CO_MUNICIPIO_LO": "",
         "QT_MATRICULA_TOTAL": "32", "QT_CONCLUINTE_TOTAL": "3",
         "QT_INGRESSO_TOTAL": "9"},
    ]
    local = lambda curso, uf, mun, mat, conc, ing: {
        "TP_NIVEL_AGREGACAO": "3", "CO_CURSO": curso, "SG_UF_LO": uf,
        "CO_MUNICIPIO_LO": mun, "QT_MAT": mat, "QT_CONC": conc,
        "QT_ING": ing, "QT_MAT_NOTURNO": "0"}
    polos = [local("p", "DF", "5300108", "10", "1", "4"),
             local("d", "SP", "3550308", "30", "3", "8"),
             local("d", "", "", "2", "0", "1")]
    zeros = {f"QT_MAT_{c}": "0" for c in (
        "PRETA", "PARDA", "INDIGENA", "CORND", "FINANC", "APOIO_SOCIAL",
        "RESERVA_VAGA")}
    alunos = [{**zeros, "TP_NIVEL_AGREGACAO": "2", "CO_CURSO": "p",
               "QT_MAT_FEM": "5"},
              {**zeros, "TP_NIVEL_AGREGACAO": "2", "CO_CURSO": "d",
               "QT_MAT_FEM": "32"}]
    ufs, municipios, sem = agregar_normalizado(
        cursos, polos, alunos, {"1": {"uf_sede": "DF", "mantenedora": "m"}},
        {"DF": 1, "SP": 645}, {}, {})
    assert (ufs["DF"]["vagas_ead"], ufs["DF"]["matriculas_ead"]) == (100, 0)
    assert (ufs["SP"]["vagas_ead"], ufs["SP"]["matriculas_ead"]) == (0, 30)
    assert municipios["SP"][0]["matriculas_ead"] == 30
    assert (sem["matriculas"], sem["ingressos"]) == (2, 1)
    assert ufs["DF"]["pct_mulheres"] == 50.0, "perfil é o do presencial"
    assert ufs["SP"]["pct_mulheres"] is None, "sem presencial, sem perfil"


def test_concentracao_por_mantenedora_nunca_e_menor_que_por_ies():
    """
    Invariante algébrico, não valor de edição.

    Agrupar instituições sob a mesma mantenedora só pode SOMAR fatias, e somar
    fatias só pode aumentar o Herfindahl. Se `HHI_mantenedora` sair menor que
    `HHI`, o agrupamento está errado — tipicamente porque as duas contas foram
    feitas sobre universos de vagas diferentes.
    """
    ufs = _ler("nacional.json")["ufs"]
    problemas = []
    for sigla, d in ufs.items():
        if d.get("HHI") is None or d.get("HHI_mantenedora") is None:
            continue
        # Tolerância de um passo do arredondamento de quatro casas.
        if d["HHI_mantenedora"] < d["HHI"] - 0.0001:
            problemas.append(
                f"{sigla}: HHI_mantenedora {d['HHI_mantenedora']} < HHI {d['HHI']}")
    assert not problemas, "\n  - ".join(problemas)


def test_concentracao_e_calculada_sobre_a_capacidade_total():
    """
    Refaz o HHI de mantenedora de SP a partir do recorte bruto, incluindo a EaD.

    É reimplementação independente de propósito: o teste não chama o código do
    pipeline, refaz a conta do zero e compara. Calcular a concentração só sobre
    o presencial descreve outro mercado — no observatório de Farmácia a
    diferença em SP foi de 0,06 para 0,36.

    Pulado quando `etl/dados/` não está presente: os recortes brutos não são
    versionados, e um teste que falha por falta de insumo vira ruído no CI.
    """
    cursos = DADOS_BRUTOS / f"curso_administracao_{CENSO}.csv"
    ies_csv = DADOS_BRUTOS / f"ies_{CENSO}.csv"
    if not (cursos.exists() and ies_csv.exists()):
        print("          (pulado: etl/dados/ ausente — recorte bruto não versionado)")
        return

    csv.field_size_limit(1 << 24)
    mantenedora, uf_sede = {}, {}
    with open(ies_csv, encoding="utf-8") as f:
        for linha in csv.DictReader(f, delimiter=";"):
            codigo = (linha.get("CO_IES") or "").strip()
            if not codigo:
                continue
            mantenedora[codigo] = ((linha.get("CO_MANTENEDORA") or "").strip()
                                   or (linha.get("NO_MANTENEDORA") or "").strip()
                                   or f"IES:{codigo}")
            uf_sede[codigo] = (linha.get("SG_UF_IES") or "").strip().upper() or None

    # A REIMPLEMENTACAO TEM DE ACOMPANHAR O ESQUEMA DA EDICAO.
    #
    # Ate 2024 a camada vinha em `TP_DIMENSAO` (1 presencial, 3 sede de EaD) e
    # as quantidades em `QT_VG_TOTAL`. Em 2025 o INEP normalizou os microdados:
    # a camada deixou de existir, a UF virou `SG_UF_LO`, as vagas viraram
    # `QT_VAGA_TOTAL`, e passou a haver `TP_SITUACAO` — curso em extincao nao
    # entra na capacidade ativa, que e a base do HHI publicado.
    #
    # Deixar a leitura antiga aqui nao faria o teste "passar errado": as
    # colunas somem, a soma da zero, e ele falha. Mas falha dizendo
    # "recalculado 0", que parece defeito do pipeline e nao do teste — foi
    # exatamente o que aconteceu. A reimplementacao independente so vale
    # enquanto le a fonte do jeito que ela esta.
    normalizado = _esquema() == "normalizado"
    col_vagas = "QT_VAGA_TOTAL" if normalizado else "QT_VG_TOTAL"
    vagas = defaultdict(int)
    with open(cursos, encoding="utf-8") as f:
        for linha in csv.DictReader(f, delimiter=";"):
            cod_ies = (linha.get("CO_IES") or "").strip()
            if normalizado:
                if (linha.get("TP_SITUACAO") or "").strip() != "1":
                    continue
                formato = (linha.get("TP_MODALIDADE_ENSINO") or "").strip()
                sigla = (linha.get("SG_UF_LO") or "").strip().upper()
                if not sigla and formato != "1":
                    sigla = uf_sede.get(cod_ies)
            else:
                dim = (linha.get("TP_DIMENSAO") or "").strip()
                if dim not in ("1", "3"):
                    continue
                sigla = (uf_sede.get(cod_ies) if dim == "3"
                         else (linha.get("SG_UF") or "").strip().upper())
            bruto = (linha.get(col_vagas) or "").strip()
            if not bruto.lstrip("-").isdigit() or int(bruto) <= 0:
                continue
            if sigla != "SP":
                continue
            vagas[mantenedora.get(cod_ies, f"IES:{cod_ies}")] += int(bruto)

    total = sum(vagas.values())
    esperado = round(sum((v / total) ** 2 for v in vagas.values()), 4)
    publicado = _ler("nacional.json")["ufs"]["SP"]["HHI_mantenedora"]
    assert abs(publicado - esperado) <= 0.0001, (
        f"HHI_mantenedora de SP: publicado {publicado}, recalculado sobre a "
        f"capacidade total {esperado}")


# ------------------------------------------------------------- série histórica

def test_ies_no_brasil_nao_e_soma_das_contagens_por_uf():
    """
    Contagem de DISTINTOS não se soma.

    Uma instituição que atua em cinco UFs entra cinco vezes na soma das
    contagens estaduais. Em Administração, onde as grandes mantenedoras de EaD
    operam no país inteiro, a soma dá 3.024 contra as 1.386 instituições reais
    — mais que o dobro, e sem nenhum sinal na tela.

    O teste confere as duas pontas: o valor publicado tem de bater com a
    contagem de distintos, E tem de ser menor que a soma. A segunda metade é o
    que garante que o teste ainda serve para alguma coisa: se um dia a soma e o
    distinto coincidirem, o primeiro assert passaria por acaso.
    """
    caminho = DATA / "serie.json"
    if not caminho.exists():
        print("          (pulado: data/serie.json ausente — rode etl/serie.py)")
        return
    serie = json.loads(caminho.read_text(encoding="utf-8"))
    ano = serie["anos"][-1]
    publicado = serie["brasil"][ano]["n_ies"]
    soma = sum((d.get(ano) or {}).get("n_ies") or 0 for d in serie["ufs"].values())
    assert publicado == IES_DISTINTAS, (
        f"IES distintas no Brasil em {ano}: esperado {IES_DISTINTAS}, "
        f"veio {publicado}")
    assert publicado < soma, (
        f"o valor publicado ({publicado}) coincide com a soma das UFs "
        f"({soma}) — ou o país mudou, ou a correção foi desfeita")


def test_serie_reproduz_o_total_do_pipeline():
    """
    A série lê o Censo por um caminho independente do pipeline principal.

    Se os dois discordarem no ano que ambos cobrem, um deles está errado — e a
    coincidência é a única prova barata de que a separação sede/polo foi feita
    igual nos dois lugares.
    """
    caminho = DATA / "serie.json"
    if not caminho.exists():
        print("          (pulado: data/serie.json ausente)")
        return
    serie = json.loads(caminho.read_text(encoding="utf-8"))
    if str(CENSO) not in serie["brasil"]:
        print(f"          (pulado: a série não cobre {CENSO})")
        return
    b = serie["brasil"][str(CENSO)]
    assert b["vagas_presencial"] == VAGAS_PRESENCIAL, (
        f"série: vagas presenciais {b['vagas_presencial']} != {VAGAS_PRESENCIAL}")
    assert b["vagas_ead"] == VAGAS_EAD, (
        f"série: vagas EaD {b['vagas_ead']} != {VAGAS_EAD}")
    assert b["municipios_oferta"] == MUNICIPIOS_COM_OFERTA
    assert b["ead_polos_registros"] == POLOS_REGISTROS


# ------------------------------------------------------------- recorte CINE

def test_recorte_usa_rotulo_exato():
    """
    O número de linhas do recorte é a prova de que o match foi por igualdade.

    Uma busca por substring "administra" traria 4.905 registros a mais — 25% de
    acréscimo silencioso, vindo de três rótulos que são outras áreas. Nenhum
    erro apareceria na tela.
    """
    prov = _ler("_proveniencia.json")["fontes"]["censo"]
    assert prov.get("rotulo_cine") == "Administração", (
        f"rótulo do recorte: {prov.get('rotulo_cine')!r}")
    assert prov.get("linhas_curso") == REGISTROS_CENSO, (
        f"esperado {REGISTROS_CENSO} registros do rótulo exato, "
        f"veio {prov.get('linhas_curso')}")
    assert sum(VIZINHOS_CINE.values()) == REGISTROS_A_MAIS_POR_SUBSTRING, (
        "a própria tabela de vizinhos não fecha — corrija a âncora")


# ------------------------------------------------------------------- qualidade

def test_qualidade_cpc():
    q = _ler("qualidade.json")
    assert q["metadados"]["ciclo"] == CICLO_CPC, (
        f"ciclo do CPC: esperado {CICLO_CPC} (Administração não está no de "
        f"2023), veio {q['metadados']['ciclo']}")
    assert len(q["cursos"]) == CURSOS_AVALIADOS, (
        f"esperado {CURSOS_AVALIADOS} cursos avaliados, veio {len(q['cursos'])}")
    assert len(q["ufs"]) == UFS_AVALIADAS
    com_cpc = sum(1 for c in q["cursos"] if c["CPC_cont"] is not None)
    com_idd = sum(1 for c in q["cursos"] if c["IDD"] is not None)
    assert com_cpc == CURSOS_COM_CPC, (
        f"com CPC: esperado {CURSOS_COM_CPC}, veio {com_cpc}")
    assert com_idd == CURSOS_COM_IDD, (
        f"com IDD: esperado {CURSOS_COM_IDD}, veio {com_idd}")
    participantes = sum(u["concluintes_participantes"] for u in q["ufs"].values())
    assert participantes == CONCLUINTES_PARTICIPANTES, (
        f"concluintes participantes: esperado {CONCLUINTES_PARTICIPANTES}, "
        f"veio {participantes}")


def test_curso_sem_cpc_fica_nulo_e_nao_zero():
    """
    81 dos 1.805 cursos avaliados não têm CPC contínuo.

    Precisam sair `None`. Zero colocaria esses cursos — e as UFs que os abrigam
    — no fundo de qualquer ranking de qualidade como se tivessem sido medidos e
    tivessem ido mal. A cobertura quase total do IDD não muda isso: um conjunto
    quase completo continua tendo o buraco que tem.
    """
    q = _ler("qualidade.json")
    sem_cpc = [c for c in q["cursos"] if c["CPC_cont"] is None]
    assert len(sem_cpc) == CURSOS_SEM_CPC, (
        f"esperado {CURSOS_SEM_CPC} cursos sem CPC contínuo, veio {len(sem_cpc)}")
    zerados = [c["cod_curso"] for c in q["cursos"] if c["CPC_cont"] == 0]
    assert not zerados, f"cursos com CPC contínuo igual a zero: {zerados[:5]}"


# ------------------------------------------------------------------- absorção

def test_absorcao_respeita_a_diferenca_entre_zero_e_ausencia():
    """
    Aqui o zero É medida — e só aqui.

    A RAIS varre todos os estabelecimentos formais do município, então "nenhum
    administrador vinculado" é o que a fonte encontrou. Já o município que a
    fonte não alcançou tem de sair `None`. O teste confere as duas pontas e não
    exige que a RAIS esteja presente: sem ela, tudo fica nulo, que é o
    comportamento correto de fonte ausente.
    """
    ufs = _ler("nacional.json")["ufs"]
    fontes = _ler("_proveniencia.json")["fontes"]
    tem_rais = fontes.get("rais", {}).get("presente")

    if not tem_rais:
        for sigla, d in ufs.items():
            assert d.get("IAP") is None, (
                f"{sigla}.IAP = {d['IAP']} sem a RAIS na proveniência — "
                "fonte ausente tem de produzir nulo, nunca zero")
        return

    problemas = []
    for sigla, d in ufs.items():
        iap = d.get("IAP")
        if iap is None:
            problemas.append(f"{sigla}: sem IAP com a RAIS presente")
            continue
        if not 0 <= iap <= 1:
            problemas.append(f"{sigla}: IAP {iap} fora de 0..1")
        if d.get("municipios_com_administrador") is None:
            problemas.append(f"{sigla}: contagem de municípios ausente")
    assert not problemas, "\n  - ".join(problemas)


def test_densidade_so_existe_com_as_duas_fontes_do_mesmo_ano():
    """
    A densidade é RAIS sobre CEMPRE. Anos diferentes nos dois lados do
    quociente não medem nada que se possa nomear, e um número sem nome é pior
    que uma lacuna.
    """
    ufs = _ler("nacional.json")["ufs"]
    fontes = _ler("_proveniencia.json")["fontes"]
    rais = fontes.get("rais", {})
    cempre = fontes.get("cempre", {})
    casam = bool(rais.get("presente") and cempre.get("presente")
                 and str(rais.get("ano")) == str(cempre.get("ano")))
    problemas = []
    for sigla, d in ufs.items():
        valor = d.get("administradores_por_mil_ocupados")
        if not casam and valor is not None:
            problemas.append(
                f"{sigla}: densidade {valor} com RAIS {rais.get('ano')} e "
                f"CEMPRE {cempre.get('ano')} — anos que não casam")
        if casam and d.get("pessoal_ocupado") and valor is None:
            problemas.append(f"{sigla}: densidade nula com as duas fontes")
    assert not problemas, "\n  - ".join(problemas)


# ------------------------------------------------------- princípio inegociável

def test_ausencia_nunca_e_zero():
    """
    Varre o conjunto atrás de zeros que deveriam ser nulos.

    Regra: se a UF não tem oferta presencial, os índices que dependem dela não
    podem ter valor numérico. `None` chega à tela como "sem dados"; `0` chega
    como afirmação.
    """
    ufs = _ler("nacional.json")["ufs"]
    problemas = []
    for sigla, d in ufs.items():
        if d.get("tem_oferta_presencial"):
            continue
        for campo in ("ICT", "E", "IAF", "HHI", "HHI_mantenedora", "CR2", "CR10"):
            if d.get(campo) is not None:
                problemas.append(f"{sigla}.{campo} = {d[campo]} (deveria ser None)")
    assert not problemas, "valores numéricos onde deveria haver ausência:\n  - " \
                          + "\n  - ".join(problemas)


def test_iaf_so_existe_com_os_tres_componentes():
    ufs = _ler("nacional.json")["ufs"]
    problemas = []
    for sigla, d in ufs.items():
        tem_tudo = (d.get("CPC") is not None
                    and d.get("vagas_avaliadas") is not None
                    and d.get("ICT") is not None)
        if d.get("IAF") is not None and not tem_tudo:
            problemas.append(f"{sigla}: IAF={d['IAF']} sem os três componentes")
        if d.get("IAF") is None and tem_tudo:
            problemas.append(f"{sigla}: componentes completos mas IAF nulo")
    assert not problemas, "\n  - ".join(problemas)


def test_percentuais_dentro_da_faixa():
    ufs = _ler("nacional.json")["ufs"]
    problemas = []
    for sigla, d in ufs.items():
        for campo, valor in d.items():
            if campo.startswith("pct_") and valor is not None:
                if not 0 <= valor <= 100:
                    problemas.append(f"{sigla}.{campo} = {valor}")
    assert not problemas, ("percentuais fora de 0..100:\n  - "
                           + "\n  - ".join(problemas))


# ---------------------------------------------------------------- proveniência

def test_proveniencia_vem_do_arquivo():
    """
    O ano do Censo tem de vir do arquivo lido, não do calendário.

    Derivar `ano - 1` da data de hoje rotula o Censo 2024 como 2025 durante todo
    o ano seguinte, e o erro só aparece muito depois, num gráfico de série.
    """
    meta = _ler("nacional.json")["metadados"]
    assert meta["ano_censo"] == CENSO
    prov = meta["proveniencia"]["fontes"]["censo"]
    assert prov.get("ano_censo") == CENSO
    assert prov.get("md5_publicado"), "sem md5 publicado pelo INEP na proveniência"
    assert str(CENSO) in prov.get("membro_cursos", ""), (
        "o membro lido não confere com o ano declarado")


def test_limitacoes_declaradas():
    """O que não foi medido precisa estar escrito, não subentendido."""
    prov = _ler("_proveniencia.json")
    texto = " ".join(prov["limitacoes_conhecidas"]).lower()
    exigidas = {
        "mantenedora": "o registro das vagas de EaD na sede da mantenedora",
        "administração pública": "a exclusão de Administração pública do recorte",
        "2022": "o ciclo do CPC",
        "cempre": "a cobertura do CEMPRE",
        "vínculos": "a contagem de vínculos e não de pessoas na RAIS",
        "onde o aluno está": "o lugar em que matrícula e concluinte contam",
        "cursos presenciais": "a população que o perfil descreve",
    }
    faltando = [motivo for chave, motivo in exigidas.items() if chave not in texto]
    assert not faltando, "limitações não declaradas: " + "; ".join(faltando)


def main():
    testes = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    falhas = 0
    for teste in testes:
        try:
            teste()
            print(f"  OK      {teste.__name__}")
        except AssertionError as e:
            falhas += 1
            print(f"  FALHOU  {teste.__name__}: {e}")
    print(f"\n{len(testes) - falhas}/{len(testes)} testes de integridade passaram.")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
