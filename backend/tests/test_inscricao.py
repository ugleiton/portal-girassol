from tests.conftest import CPF_DAVI, incluir_filho, inscrever, ok


def inscricoes(gestor, periodo):
    lista = ok(gestor.get(f"/api/periodos/{periodo['id']}/inscricoes"))
    return {i["crianca"]: i for i in lista}


def mover(gestor, inscricao, turma, motivo=""):
    return gestor.patch(
        f"/api/inscricoes/{inscricao['id']}/turma",
        json={"turma_id": turma and turma["id"], "motivo": motivo},
    )


def test_familia_renova_sem_redigitar(portal, gestor, clara, periodo):
    bia = incluir_filho(clara, restricoes="Lactose")
    ok(inscrever(clara, periodo, bia))
    filho = ok(clara.get("/api/meus"))["filhos"][0]
    assert (filho["situacao"], filho["idade"], filho["camiseta"]) == ("enviada", 7, "8 anos")

    novo = {
        "nome": "2028",
        "inicio": "2028-02-01",
        "fim": "2028-11-30",
        "inscricoes_de": "2028-01-10",
        "inscricoes_ate": "2028-01-31",
        "copiar_turmas_de": periodo["id"],
    }
    novo = ok(gestor.post("/api/periodos", json=novo))
    portal.relogio.ir_para(2028, 1, 15)
    clara = portal.pai("64900000001", "52998224725")
    familia = ok(clara.get("/api/meus"))
    assert familia["periodo"]["nome"] == "2028"
    filho = familia["filhos"][0]
    assert (filho["situacao"], filho["restricoes"]) == (None, "Lactose")
    ok(inscrever(clara, novo, bia))
    gestor = portal.equipe_novamente()
    assert inscricoes(gestor, novo)["Bia Moreira"]["turma_sugerida_id"]


def test_inscricao_exige_prazo_aceite_e_camiseta_da_lista(portal, clara, periodo):
    bia = incluir_filho(clara)
    corpo = {"periodo_id": periodo["id"], "criancas": [{"crianca_id": bia}], "aceite": False}
    assert clara.post("/api/meus/inscricoes", json=corpo).status_code == 422
    assert inscrever(clara, periodo, bia, camiseta="enorme").status_code == 422
    portal.banco.periodos.update_one({}, {"$set": {"inscricoes_ate": None}})
    assert inscrever(clara, periodo, bia).status_code == 422


def test_enviar_duas_vezes_mantem_uma_inscricao(clara, periodo, gestor):
    bia = incluir_filho(clara)
    ok(inscrever(clara, periodo, bia))
    ok(inscrever(clara, periodo, bia, camiseta="10 anos"))
    assert inscricoes(gestor, periodo)["Bia Moreira"]["camiseta"] == "10 anos"
    assert ok(gestor.get(f"/api/periodos/{periodo['id']}/camisetas")) == [
        {"turma": "Sem turma", "tamanho": "10 anos", "quantidade": 1}
    ]


def test_segundo_responsavel_nao_duplica_a_crianca(portal, gestor, clara, periodo):
    incluir_filho(clara)
    davi = portal.navegador()
    dados = {"nome": "Davi Moreira", "celular": "64900000002", "cpf": CPF_DAVI}
    ok(davi.post("/api/acesso/cadastro", json=dados))
    assert incluir_filho(davi) is None
    assert incluir_filho(davi) is None
    assert ok(davi.get("/api/meus"))["aguardando_vinculo"] == ["Bia Moreira"]
    [pedido] = ok(gestor.get("/api/vinculos"))
    assert pedido["responsaveis_atuais"] == ["Clara Moreira"]
    ok(gestor.post(f"/api/vinculos/{pedido['id']}"))
    assert [f["nome"] for f in ok(davi.get("/api/meus"))["filhos"]] == ["Bia Moreira"]
    assert ok(gestor.get("/api/vinculos")) == []


def test_encaixe_ajuste_manual_e_publicacao(clara, gestor, periodo):
    bia = incluir_filho(clara)
    caio = incluir_filho(clara, "Caio Moreira", "2022-09-02")
    tom = incluir_filho(clara, "Tom Moreira", "2012-01-01")
    ok(inscrever(clara, periodo, bia, caio, tom))
    url = f"/api/periodos/{periodo['id']}"
    turmas = periodo["turmas"]

    simulado = ok(gestor.post(f"{url}/encaixe/simular"))
    assert [p["motivo"] for p in simulado if not p["turma_id"]] == ["Nenhuma turma para 15 anos"]
    assert not any(i["turma_id"] for i in inscricoes(gestor, periodo).values())

    ok(gestor.post(f"{url}/encaixe"))
    lista = inscricoes(gestor, periodo)
    assert lista["Bia Moreira"]["turma_id"] == turmas["D"]["id"]
    assert lista["Caio Moreira"]["turma_id"] == turmas["B"]["id"]
    assert lista["Tom Moreira"]["status"] == "enviada"

    assert mover(gestor, lista["Bia Moreira"], turmas["C"]).status_code == 422
    ok(mover(gestor, lista["Bia Moreira"], turmas["C"], "Fica com a prima"))
    ok(gestor.post(f"{url}/encaixe"))
    bia_agora = inscricoes(gestor, periodo)["Bia Moreira"]
    assert bia_agora["turma_id"] == turmas["C"]["id"]
    assert bia_agora["fora_da_faixa"] and bia_agora["encaixe"]["motivo"] == "Fica com a prima"

    def filho():
        return next(f for f in ok(clara.get("/api/meus"))["filhos"] if f["id"] == bia)

    assert (filho()["situacao"], filho()["turma"]) == ("enviada", None)
    ok(gestor.post(f"{url}/publicacao"))
    assert (filho()["situacao"], filho()["turma"]) == ("encaixada", "C - 5-6")


def test_turma_lotada_pede_motivo(clara, gestor, periodo):
    turma = periodo["turmas"]["D"]
    dados = {k: turma[k] for k in ("letra", "faixa", "idade_minima", "idade_maxima")}
    ok(gestor.put(f"/api/turmas/{turma['id']}", json={**dados, "vagas": 1}))
    filhos = [incluir_filho(clara, f"{n} Moreira") for n in ("Bia", "Lia Rosa")]
    ok(inscrever(clara, periodo, *filhos))
    ok(gestor.post(f"/api/periodos/{periodo['id']}/encaixe"))
    fora = next(i for i in inscricoes(gestor, periodo).values() if not i["turma_id"])
    assert "lotada" in mover(gestor, fora, turma).json()["mensagem"]
    assert gestor.delete(f"/api/turmas/{turma['id']}").status_code == 409


def test_cancelar_libera_a_turma_e_permite_nova_inscricao(clara, gestor, periodo):
    bia = incluir_filho(clara)
    ok(inscrever(clara, periodo, bia))
    ok(gestor.post(f"/api/periodos/{periodo['id']}/encaixe"))
    inscricao = inscricoes(gestor, periodo)["Bia Moreira"]
    ok(gestor.patch(f"/api/inscricoes/{inscricao['id']}/status/cancelada"))
    assert inscricoes(gestor, periodo)["Bia Moreira"]["turma_id"] is None
    corpo = {"crianca_id": bia, "periodo_id": periodo["id"]}
    ok(gestor.post("/api/inscricoes", json=corpo))
    assert gestor.post("/api/inscricoes", json=corpo).status_code == 409


def test_gestor_confere_ficha(portal, clara, gestor):
    bia = incluir_filho(clara)
    portal.banco.criancas.update_one({"_id": bia}, {"$set": {"conferir": ["algo"]}})
    assert len(ok(gestor.get("/api/criancas", params={"conferir": True}))) == 1
    ficha = {"nome": "Bia Moreira", "nascimento": "2019-05-15"}
    ok(gestor.put(f"/api/criancas/{bia}", json=ficha))
    assert ok(gestor.get("/api/criancas", params={"conferir": True})) == []
    achadas = ok(gestor.get("/api/criancas", params={"busca": "clara"}))
    assert achadas[0]["crianca"]["nascimento"] == "2019-05-15"
    assert ok(gestor.get("/api/historico", params={"alvo_id": bia}))[0]["acao"] == "ficha alterada"


def test_convite_so_aparece_para_quem_se_inscreveu(portal, gestor, clara, periodo):
    dados = {
        k: periodo[k] for k in ("nome", "inicio", "fim", "inscricoes_de", "inscricoes_ate")
    } | {"convite_mensagem": "Entre no grupo"}
    url = f"/api/periodos/{periodo['id']}"
    assert gestor.put(url, json=dados).status_code == 422  # mensagem sem link
    assert gestor.put(url, json=dados | {"convite_link": "javascript:x"}).status_code == 422
    ok(gestor.put(url, json=dados | {"convite_link": " https://chat.exemplo/abc "}))

    bia = incluir_filho(clara)
    antes = clara.get("/api/meus")
    assert ok(antes)["convites"] == [] and "chat.exemplo" not in antes.text
    ok(inscrever(clara, periodo, bia))
    [convite] = ok(clara.get("/api/meus"))["convites"]
    assert (convite["link"], convite["mensagem"]) == ("https://chat.exemplo/abc", "Entre no grupo")

    portal.relogio.ir_para(2027, 3, 1)  # inscrições encerradas
    clara = portal.pai("64900000001", "52998224725")
    assert len(ok(clara.get("/api/meus"))["convites"]) == 1

    [inscricao] = inscricoes(portal.equipe_novamente(), periodo).values()
    ok(portal.equipe_novamente().patch(f"/api/inscricoes/{inscricao['id']}/status/cancelada"))
    assert ok(clara.get("/api/meus"))["convites"] == []
