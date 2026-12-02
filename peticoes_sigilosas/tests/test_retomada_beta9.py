"""Recria/reordena a árvore após salvar; nenhuma ação real no SAJ."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

p = Path(__file__).resolve().parents[1] / 'robo_retira_sigilo_peticao_v1.py'
spec = importlib.util.spec_from_file_location('pet_beta9', p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
x = object.__new__(m.Motor)
x.processo_confirmado = True
x.arvore_nativa = 555
x.itens_nativos = []
x.salvas = x.conferidas = x.nao_identificadas = 0
x.ancora = NS(left=10, top=10)
state = {'geracao': 0, 'caret': 100, 'closed': False}
marcadas = {80000 + i: i in (6, 8) for i in range(10)}
visitadas, salvas, invalidos = [], [], []

def ordem():
    return list(range(80000, 80010)) if state['geracao'] == 0 else list(reversed(range(80000, 80010)))

def handles():
    return {codigo: state['geracao'] * 1000 + 200 + i for i, codigo in enumerate(ordem())}

def selecionada():
    return next((codigo for codigo, handle in handles().items() if handle == state['caret']), None)

def mensagem(msg, param=0, item=0):
    raiz = state['geracao'] * 1000 + 100
    itens = list(handles().values())
    if msg == 0x1105: return 11
    if msg == 0x110A:
        if param == 0: return raiz
        if param == 4: return itens[0] if item == raiz else 0
        if param == 1:
            return itens[itens.index(item) + 1] if itens.index(item) + 1 < len(itens) else 0
        if param == 9: return state['caret']
    if msg in (0x110B, 0x1114):
        if item not in itens:
            invalidos.append(item)
            return 0
        if msg == 0x110B: state['caret'] = item
        return 1
    raise AssertionError((msg, param, item))

x.mensagem_arvore = Mock(side_effect=mensagem)
x.descobrir_arvore_nativa = Mock(side_effect=lambda: setattr(x, 'arvore_nativa', 555 + state['geracao']) or True)
x.ler_rotulos_arvore = Mock(side_effect=lambda: {h: str(c) + ' - Pedido repetido' for c, h in handles().items()})
x.focar_lista_nativa = Mock()
x.preparar_retomada_cadastro = Mock(return_value=False)
for nome in ('verificar', 'contexto', 'log', 'aguardar', 'ativar_saj', 'abrir_cadastro',
             'conferir_autos', 'tecla', 'esperar_desmarcado'):
    setattr(x, nome, Mock())
x.protocolo = Mock(side_effect=lambda: 'PROTO-' + str(selecionada()))
x.esperar_dados = Mock(side_effect=lambda **kw: (marcadas[selecionada()], NS(left=20, top=20, width=14, height=14), x.protocolo()))
x.clicar_ponto = Mock(side_effect=lambda *a: marcadas.__setitem__(selecionada(), False))

def salvar(protocolo):
    codigo = selecionada()
    assert protocolo == 'PROTO-' + str(codigo)
    salvas.append(codigo)
    # O SAJ recria os handles, muda a ordem e volta a seleção a outra linha.
    state['geracao'] += 1
    state['caret'] = list(handles().values())[0]

x.salvar = Mock(side_effect=salvar)
x.clicar = Mock(side_effect=lambda chave, **kw: state.__setitem__('closed', True))
x.localizar = Mock(side_effect=lambda *a, **kw: None if state['closed'] else x.ancora)
x.registrar = Mock(side_effect=lambda numero, identidade, resultado: visitadas.append((numero, identidade)))
x.executar()
assert visitadas == [(i + 1, 'peticao:' + str(80000 + i)) for i in range(10)]
assert salvas == [80006, 80008]
assert x.conferidas == 10 and x.salvas == 2
assert not invalidos, 'Não deve reutilizar handles anteriores ao salvamento'
assert x.focar_lista_nativa.call_count == 2
x.clicar.assert_called_once_with('fechar', pausa=.25)
x.tecla.assert_called_once_with('f5')
print('PASSOU: dez petições com nomes repetidos, árvore recriada/reordenada após salvar, três restantes após a primeira retirada, segunda retirada salva uma vez, nenhum handle antigo enviado, Fechar/F5.')

# O painel pode atualizar o protocolo alguns instantes após selecionar a linha.
x = object.__new__(m.Motor)
x.processo_confirmado = True
x.contexto = Mock()
x.protocolo = Mock(side_effect=['ANTERIOR', 'ANTERIOR', 'SALVO'])
clock = [0.]
x.aguardar = Mock(side_effect=lambda n: clock.__setitem__(0, clock[0] + n))
with patch.object(m.time, 'monotonic', side_effect=lambda: clock[0]):
    x.aguardar_protocolo_salvo('SALVO')
assert x.protocolo.call_count == 3 and clock[0] < .5
