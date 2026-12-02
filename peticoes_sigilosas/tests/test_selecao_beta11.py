"""Resposta síncrona lenta do SAJ não invalida seleção nem consome a leitura."""
import importlib.util
from pathlib import Path
from unittest.mock import Mock, patch

p = Path(__file__).resolve().parents[1] / 'robo_retira_sigilo_peticao_v1.py'
spec = importlib.util.spec_from_file_location('pet_beta11', p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

def motor(confirma=True):
    x = object.__new__(m.Motor)
    x.processo_confirmado = True
    x.itens_nativos = ['peticao:80000']
    x.mapa_itens = {'peticao:80000': 200}
    x.conferidas = x.salvas = x.nao_identificadas = 0
    clock = [0.]
    def mensagem(msg, param, item):
        if msg == 0x110B:
            clock[0] += .8  # O clique funciona, mas SendMessage demora no SAJ.
        return (200 if confirma else 100) if msg == 0x110A else 1
    x.mensagem_arvore = Mock(side_effect=mensagem)
    x.aguardar = Mock(side_effect=lambda t: clock.__setitem__(0, clock[0] + t))
    for nome in ('contexto', 'log', 'registrar', 'clicar_ponto', 'salvar'):
        setattr(x, nome, Mock())
    x.pg = Mock()
    x.estado_sigilo = Mock(return_value=(False, None))
    x.protocolo = Mock(return_value='PROTOCOLO-TESTE')
    return x, clock

x, clock = motor()
with patch.object(m.time, 'monotonic', side_effect=lambda: clock[0]):
    # Também simula um prazo de versão anterior já expirado: deve ser ignorado.
    x.limite_conferencia = .5
    x.selecionar_item_nativo('peticao:80000')
    assert clock[0] >= .8
    x.processar_item(1, 'peticao:80000')
assert x.pg.screenshot.call_count == 2, 'Conferência deve acontecer após a seleção lenta'
assert x.conferidas == 1 and x.nao_identificadas == 0
x.clicar_ponto.assert_not_called()
x.salvar.assert_not_called()

x, clock = motor(confirma=False)
with patch.object(m.time, 'monotonic', side_effect=lambda: clock[0]):
    try:
        x.selecionar_item_nativo('peticao:80000')
    except RuntimeError as exc:
        assert 'não confirmou' in str(exc)
    else:
        raise AssertionError('Caret em outra petição deve interromper')
assert .8 + .5 <= clock[0] < 1.31
x.pg.screenshot.assert_not_called()
x.clicar_ponto.assert_not_called()
x.salvar.assert_not_called()
print('PASSOU: seleção síncrona demora 0,8 s e é confirmada; leitura efetiva recebe prazo próprio; caret incorreto bloqueia sem alterar/salvar.')
