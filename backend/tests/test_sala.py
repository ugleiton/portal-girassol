import pytest

from portal.infra.pdf.gerador import GeradorPdfWeasy
from tests.conftest import SENHA, incluir_filho, inscrever, ok


def encontro(data, tema, inicio="19:00", fim="20:00", **extras):
    return {"data": data, "inicio": inicio, "fim": fim, "tipo": "aula", "tema_id": tema, **extras}


@pytest.fixture
def cena(portal, gestor, clara, periodo):
    """Turma D publicada, com duas crianças, a instrutora Nina e dois encontros."""
    dados = {"celular": "64900000200", "perfis": ["instrutor"], "senha": SENHA}
    nina = ok(gestor.post("/api/equipe", json={"nome": "Nina Prado", **dados}))
    dados["celular"] = "64900000300"
    ok(gestor.post("/api/equipe", json={"nome": "Otto Lins", **dados}))
    turma = periodo["turmas"]["D"]
    campos = {k: turma[k] for k in ("letra", "faixa", "idade_minima", "idade_maxima")}
    ok(gestor.put(f"/api/turmas/{turma['id']}", json={**campos, "instrutores_ids": [nina["id"]]}))
    bia = incluir_filho(clara, restricoes="Amendoim <b>")
    lia = incluir_filho(clara, "Lia Moreira", "2018-06-01")
    ok(inscrever(clara, periodo, bia, lia))
    ok(gestor.post(f"/api/periodos/{periodo['id']}/encaixe"))
    ok(gestor.post(f"/api/periodos/{periodo['id']}/publicacao"))
    tema = ok(gestor.post("/api/temas", json={"titulo": "Cuidar da natureza"}))["id"]
    outro = ok(gestor.post("/api/temas", json={"titulo": "Amizade"}))["id"]
    url = f"/api/turmas/{turma['id']}"
    encontros = [encontro("2027-02-12", outro), encontro("2027-02-05", tema)]
    ok(gestor.put(f"{url}/cronograma", json={"encontros": encontros, "publicado": True}))
    cronograma = ok(gestor.get(f"{url}/cronograma"))["encontros"]
    return {
        "url": url, "turma": turma["id"], "bia": bia, "lia": lia, "tema": tema, "outro": outro,
        "encontros": cronograma, "nina": portal.equipe("64900000200"),
        "otto": portal.equipe("64900000300"),
    }  # fmt: skip


def test_instrutor_ve_so_as_suas_turmas(cena):
    assert [t["nome"] for t in ok(cena["nina"].get("/api/minhas-turmas"))] == ["D - 7-8"]
    alunos = ok(cena["nina"].get(f"{cena['url']}/criancas"))
    assert [a["nome"] for a in alunos] == ["Bia Moreira", "Lia Moreira"]
    assert alunos[0]["responsaveis"] == [{"nome": "Clara Moreira", "celular": "64900000001"}]
    assert ok(cena["otto"].get("/api/minhas-turmas")) == []
    e = cena["encontros"][0]["id"]
    for caminho in ("criancas", "cronograma", "frequencia", "lista/pdf", "cronograma/pdf",
                    f"encontros/{e}/chamada"):  # fmt: skip
        assert cena["otto"].get(f"{cena['url']}/{caminho}").status_code == 403, caminho


def test_instrutor_perde_a_turma_enquanto_nao_publicada(cena, gestor, periodo):
    ok(gestor.delete(f"/api/periodos/{periodo['id']}/publicacao"))
    assert cena["nina"].get(f"{cena['url']}/criancas").status_code == 403


def test_instrutor_nao_altera_cronograma_nem_gestao(cena, periodo):
    corpo = {"encontros": [], "publicado": True}
    assert cena["nina"].put(f"{cena['url']}/cronograma", json=corpo).status_code == 403
    for caminho in ("criancas", "equipe", "vinculos", "historico", "qrcode.svg",
                    f"periodos/{periodo['id']}/inscricoes"):  # fmt: skip
        assert cena["nina"].get(f"/api/{caminho}").status_code == 403, caminho


def test_chamada_e_frequencia(portal, cena):
    nina, (primeiro, segundo) = cena["nina"], cena["encontros"]
    url = f"{cena['url']}/encontros/{primeiro['id']}/chamada"
    corpo = {"presencas": {cena["bia"]: "presente", cena["lia"]: "falta"}}
    assert nina.put(url, json=corpo).status_code == 422  # ainda não chegou o dia
    portal.relogio.ir_para(2027, 2, 5)
    nina = portal.equipe_novamente("64900000200")
    assert nina.put(url, json={"presencas": {cena["bia"]: "presente"}}).status_code == 422
    ok(nina.put(url, json=corpo))
    corpo["presencas"][cena["lia"]] = "justificada"
    ok(nina.put(url, json=corpo))
    assert ok(nina.get(url)) == {"feita": True, "presencas": corpo["presencas"]}
    frequencia = {f["nome"]: f for f in ok(nina.get(f"{cena['url']}/frequencia"))}
    assert frequencia["Bia Moreira"]["presente"] == 1
    assert (frequencia["Lia Moreira"]["falta"], frequencia["Lia Moreira"]["justificada"]) == (0, 1)

    gestor = portal.equipe_novamente()
    corpo = {"encontros": [segundo], "publicado": True}
    assert gestor.put(f"{cena['url']}/cronograma", json=corpo).status_code == 409


def test_cronograma_valida_datas_e_horarios(gestor, cena):
    def salvar(*encontros):
        corpo = {"encontros": encontros, "publicado": True}
        return gestor.put(f"{cena['url']}/cronograma", json=corpo).status_code

    tema = cena["tema"]
    primeiro = encontro("2027-02-05", tema)
    assert salvar(encontro("2028-02-05", tema)) == 422
    assert salvar(encontro("2027-02-05", tema, fim="18:00")) == 422
    assert salvar(primeiro, encontro("2027-02-05", tema, "19:30", "21:00")) == 422
    assert salvar(encontro("2027-02-05", tema, id="de-outra-turma")) == 409
    assert salvar(primeiro, encontro("2027-02-05", tema, "20:00", "21:00")) == 204


def test_copiar_cronograma_para_outro_ano_mantem_o_dia_da_semana(gestor, cena, periodo):
    novo = {"nome": "2028", "inicio": "2028-02-01", "fim": "2028-02-10"}
    novo = ok(gestor.post("/api/periodos", json={**novo, "copiar_turmas_de": periodo["id"]}))
    destino = ok(gestor.get(f"/api/periodos/{novo['id']}/turmas"))[0]["id"]
    url = f"/api/turmas/{destino}/cronograma"
    corpo = {"origem_turma_id": cena["turma"]}
    assert ok(gestor.post(f"{url}/copia", json=corpo)) == {"fora_do_periodo": 1}
    copiado = ok(gestor.get(url))
    assert [e["data"] for e in copiado["encontros"]] == ["2028-02-04"]  # sexta, como na origem
    assert copiado["publicado"] is False
    assert gestor.post(f"{url}/copia", json=corpo).status_code == 409


def test_plano_de_aula_rascunho_pronto_copia_e_impressao(gestor, cena, periodo):
    nina, otto, encontro_id = cena["nina"], cena["otto"], cena["encontros"][0]["id"]
    novo = {"turma_id": cena["turma"], "encontro_id": encontro_id}
    assert otto.post("/api/planos", json=novo).status_code == 403
    url = f"/api/planos/{ok(nina.post('/api/planos', json=novo))['id']}"
    assert otto.get(url).status_code == 404  # rascunho é só do autor
    assert nina.put(url, json={"status": "pronto"}).status_code == 422
    conteudo = {
        "objetivo": "Cuidar das plantas",
        "momentos": [{"titulo": "Acolhida", "minutos": 10, "descricao": "Música"}],
        "materiais": ["Sementes", " "],
        "status": "pronto",
    }
    ok(nina.put(url, json=conteudo))
    visto = ok(otto.get(url))
    assert (visto["tema"], visto["minutos_do_encontro"]) == ("Cuidar da natureza", 60)
    assert visto["pode_editar"] is False and visto["plano"]["materiais"] == ["Sementes"]
    assert otto.put(url, json=conteudo).status_code == 403

    da_turma = {"turma_id": cena["turma"]}
    assert [v["tema"] for v in ok(nina.get("/api/planos", params=da_turma))] == [visto["tema"]]
    assert otto.get("/api/planos", params=da_turma).status_code == 403
    outra = {"turma_id": periodo["turmas"]["C"]["id"]}
    assert ok(gestor.get("/api/planos", params=outra)) == []

    copia = {**novo, "copiar_de": visto["plano"]["id"]}
    id_copia = ok(gestor.post("/api/planos", json=copia))["id"]
    ok(gestor.put(f"/api/planos/{id_copia}", json={**conteudo, "objetivo": "Outro"}))
    assert ok(nina.get(url))["plano"]["objetivo"] == "Cuidar das plantas"
    copia["encontro_id"] = cena["encontros"][1]["id"]
    assert gestor.post("/api/planos", json=copia).status_code == 422  # outro tema

    html = nina.get(f"{url}/pdf").text
    assert "sexta-feira, 05/02/2027" in html and "19h às 20h" in html
    assert "restrição alimentar" in html
    assert "Amendoim" not in html and "Bia" not in html


def test_impressos_da_turma(gestor, cena):
    nina = cena["nina"]
    chamada = nina.get(f"{cena['url']}/lista/pdf").text
    assert "Bia Moreira" in chamada
    assert "Amendoim" not in chamada and "(64)" not in chamada
    completa = nina.get(f"{cena['url']}/lista/pdf", params={"completa": True}).text
    assert "Amendoim &lt;b&gt;" in completa and "(64) 90000-0001" in completa
    assert "Uso interno" in completa
    acoes = [h["acao"] for h in ok(gestor.get("/api/historico"))]
    assert acoes[0] == "lista completa impressa"
    cronograma = nina.get(f"{cena['url']}/cronograma/pdf", params={"mes": 2}).text
    assert "Fevereiro" in cronograma and "Bia" not in cronograma
    assert nina.get(f"{cena['url']}/cronograma/pdf", params={"mes": 5}).status_code == 422


def test_gera_pdf_de_verdade():
    contexto = {
        "turma": "D - 7-8", "periodo": "2027", "alunos": [], "data": None,
        "completa": False, "economico": True,
    }  # fmt: skip
    assert GeradorPdfWeasy().gerar("lista", contexto).startswith(b"%PDF")


def test_cronogramas_do_periodo_respeitam_o_perfil(gestor, cena, periodo):
    url = f"/api/periodos/{periodo['id']}/cronogramas"
    todos = ok(gestor.get(url))
    assert [(c["turma"], len(c["encontros"])) for c in todos] == [
        ("B - 3-4", 0),
        ("C - 5-6", 0),
        ("D - 7-8", 2),
    ]
    assert [c["turma"] for c in ok(cena["nina"].get(url))] == ["D - 7-8"]
    assert ok(cena["otto"].get(url)) == []
    corpo = {"encontros": cena["encontros"], "publicado": False}
    ok(gestor.put(f"{cena['url']}/cronograma", json=corpo))
    assert ok(cena["nina"].get(url))[0]["encontros"] == []
