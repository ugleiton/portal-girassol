import pytest

from tests.conftest import CPF_CLARA, CPF_DAVI, SENHA, incluir_filho, ok


def entrar(navegador, celular, cpf):
    return navegador.post("/api/acesso/responsavel", json={"celular": celular, "cpf": cpf})


@pytest.fixture
def importada(portal):
    """Responsável vinda da planilha, ainda sem CPF."""
    portal.banco.responsaveis.insert_one(
        {
            "_id": "r1",
            "nome": "Rosa Prado",
            "celular": "64900000009",
            "outros_celulares": ["64900000010"],
            "acesso": "pendente",
        }
    )


def test_primeiro_acesso_registra_o_cpf_e_o_seguinte_exige_o_mesmo(portal, importada):
    n = portal.navegador()
    ok(entrar(n, "64 90000-0009", CPF_CLARA))
    assert ok(n.get("/api/acesso/eu"))["nome"] == "Rosa Prado"
    assert entrar(portal.navegador(), "64900000009", CPF_DAVI).status_code == 401
    ok(entrar(portal.navegador(), "64900000010", CPF_CLARA))
    assert CPF_CLARA not in str(portal.banco.responsaveis.find_one())


def test_gestor_desfaz_um_primeiro_acesso_indevido(portal, importada, gestor):
    indevido = portal.pai("64900000009", CPF_DAVI)
    ok(gestor.delete("/api/responsaveis/r1/acesso"))
    assert indevido.get("/api/meus").status_code == 401
    ok(entrar(portal.navegador(), "64900000009", CPF_CLARA))


def test_celular_desconhecido_e_cpf_errado_tem_a_mesma_resposta(portal, clara):
    errado = entrar(portal.navegador(), "64900000001", CPF_DAVI)
    desconhecido = entrar(portal.navegador(), "64911112222", CPF_DAVI)
    assert errado.status_code == desconhecido.status_code == 401
    assert errado.json() == desconhecido.json()


def test_bloqueia_depois_de_cinco_erros(portal, clara):
    for _ in range(5):
        assert entrar(portal.navegador(), "64900000001", CPF_DAVI).status_code == 401
    assert entrar(portal.navegador(), "64900000001", CPF_CLARA).status_code == 429


def test_cpf_invalido_e_erro_de_validacao_nao_repetem_o_valor(portal):
    r = entrar(portal.navegador(), "64900000001", "111.111.111-11")
    assert r.status_code == 422
    longo = entrar(portal.navegador(), "64900000001", "1" * 50)
    assert longo.status_code == 422 and "1111" not in longo.text


def test_celular_repetido_nao_cria_outro_cadastro(portal, clara):
    dados = {"nome": "Outra Pessoa", "celular": "64900000001", "cpf": CPF_DAVI}
    assert portal.navegador().post("/api/acesso/cadastro", json=dados).status_code == 409


def test_cadastro_novo_so_com_inscricoes_abertas(portal, periodo):
    portal.relogio.ir_para(2027, 2, 1)
    dados = {"nome": "Clara Moreira", "celular": "64900000001", "cpf": CPF_CLARA}
    assert portal.navegador().post("/api/acesso/cadastro", json=dados).status_code == 422


def test_sessao_expira(portal, clara):
    portal.relogio.ir_para(2027, 1, 22)
    assert clara.get("/api/meus").status_code == 401


def test_equipe_troca_a_senha_inicial_antes_de_tudo(portal):
    n = portal.navegador()
    ok(n.post("/api/acesso/equipe", json={"celular": "64900000100", "senha": SENHA}))
    assert n.get("/api/periodos").status_code == 403
    assert n.post("/api/acesso/senha", json={"atual": SENHA, "nova": "curta"}).status_code == 422
    ok(n.post("/api/acesso/senha", json={"atual": SENHA, "nova": "outra-senha"}))
    ok(n.get("/api/periodos"))


def test_gestor_nao_retira_o_proprio_acesso(gestor):
    eu = ok(gestor.get("/api/acesso/eu"))
    dados = {"nome": "Gil", "celular": "64900000100", "perfis": ["instrutor"], "ativo": True}
    assert gestor.put(f"/api/equipe/{eu['id']}", json=dados).status_code == 422


def test_equipe_nao_expoe_senha_e_desativar_derruba_a_sessao(portal, gestor):
    dados = {
        "nome": "Nina Prado",
        "celular": "64900000200",
        "perfis": ["instrutor"],
        "senha": SENHA,
    }
    nina = ok(gestor.post("/api/equipe", json=dados))
    assert "senha_hash" not in nina
    sessao = portal.equipe("64900000200")
    del dados["senha"]
    ok(gestor.put(f"/api/equipe/{nina['id']}", json={**dados, "ativo": False}))
    assert sessao.get("/api/minhas-turmas").status_code == 401


def rotas_da_api(portal):
    livres = {"/api/saude"} | {
        f"/api/acesso/{r}" for r in ("responsavel", "cadastro", "equipe", "sair")
    }
    for caminho, metodos in portal.app.openapi()["paths"].items():
        for metodo in metodos:
            if caminho not in livres:
                yield (
                    metodo,
                    caminho.replace("{status}", "enviada").replace("{", "").replace("}", ""),
                )


def test_toda_rota_protegida_recusa_quem_nao_entrou(portal):
    rotas = list(rotas_da_api(portal))
    assert len(rotas) > 40
    n = portal.navegador()
    for metodo, caminho in rotas:
        r = n.request(metodo, caminho, json={})
        assert r.status_code == 401, (metodo, caminho, r.status_code)


def test_responsavel_nao_le_nada_da_equipe(portal, clara):
    for metodo, caminho in rotas_da_api(portal):
        if metodo == "get" and not caminho.startswith(("/api/meus", "/api/acesso")):
            assert clara.get(caminho).status_code == 403, caminho


def test_responsavel_so_alcanca_os_proprios_filhos(portal, clara, periodo):
    bia = incluir_filho(clara)
    davi = portal.navegador()
    dados = {"nome": "Davi Telles", "celular": "64900000002", "cpf": CPF_DAVI}
    ok(davi.post("/api/acesso/cadastro", json=dados))
    ficha = {"nome": "Bia Trocada", "nascimento": "2019-05-14"}
    assert davi.put(f"/api/meus/filhos/{bia}", json=ficha).status_code == 404
    corpo = {"periodo_id": periodo["id"], "criancas": [{"crianca_id": bia}], "aceite": True}
    assert davi.post("/api/meus/inscricoes", json=corpo).status_code == 404
    assert ok(davi.get("/api/meus"))["filhos"] == []


def test_gestor_redefine_a_senha_da_equipe(portal, gestor):
    dados = {"nome": "Nina Prado", "celular": "64900000200", "perfis": ["instrutor"]}
    nina = ok(gestor.post("/api/equipe", json={**dados, "senha": SENHA}))
    url = f"/api/equipe/{nina['id']}/senha"
    sessao = portal.equipe("64900000200")
    assert sessao.put(url, json={"senha": "outra-senha"}).status_code == 403

    def entrar_equipe(senha):
        corpo = {"celular": "64900000200", "senha": senha}
        return portal.navegador().post("/api/acesso/equipe", json=corpo)

    for _ in range(5):
        entrar_equipe("errada")
    assert entrar_equipe("senha-nova-1").status_code == 429

    assert gestor.put(url, json={"senha": "curta"}).status_code == 422
    ok(gestor.put(url, json={"senha": "redefinida-1"}))
    assert sessao.get("/api/minhas-turmas").status_code == 401  # saiu de onde estava
    assert entrar_equipe("senha-nova-1").status_code == 401
    ok(entrar_equipe("redefinida-1"))  # o bloqueio também foi retirado
    assert ok(gestor.get("/api/equipe"))[1]["trocar_senha"] is True

    eu = ok(gestor.get("/api/acesso/eu"))["id"]
    assert gestor.put(f"/api/equipe/{eu}/senha", json={"senha": "outra-senha"}).status_code == 422
