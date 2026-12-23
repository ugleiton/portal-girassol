class ErroPortal(Exception):
    """Erro com mensagem que pode ser mostrada a quem usa o portal."""


class RegraViolada(ErroPortal, ValueError):
    pass


class NaoEncontrado(ErroPortal):
    pass


class SemPermissao(ErroPortal):
    pass


class Conflito(ErroPortal):
    pass


class CredencialInvalida(ErroPortal):
    pass


class MuitasTentativas(ErroPortal):
    pass
