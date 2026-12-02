"""Testes simulados de itens distintos com nomes repetidos; não acessam o SAJ."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch
from PIL import Image, ImageDraw

p = Path(__file__).resolve().parents[1] / 'robo_retira_sigilo_peticao_v1.py'
spec = importlib.util.spec_from_file_location('pet_beta7', p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

# Texto azul-escuro também distingue o prefixo de petições com o mesmo nome.
def imagem(texto):
    im = Image.new('RGB', (350, 80), 'white')
    d = ImageDraw.Draw(im)
    d.rectangle((10, 20, 330, 39), fill=(154, 201, 234))
    d.text((13, 23), texto, fill=(0, 0, 80))
    return im
assert m.identificar_linha(imagem('80000 - Pedido repetido')) != m.identificar_linha(imagem('80002 - Pedido repetido'))

# Três itens independentes, mesmo nome e dois marcados: salvar cada um.
x = object.__new__(m.Motor)
x.processo_confirmado = True
x.arvore_nativa = 555
x.itens_nativos = []
x.salvas = x.conferidas = x.nao_identificadas = 0
x.ancora = NS(left=10, top=10)
state = {'caret': 100, 'closed': False}
marcadas = {200: True, 201: False, 202: True}
nomes = {200: 'Pedido repetido', 201: 'Pedido repetido', 202: 'Pedido repetido'}
def mensagem(msg, param=0, item=0):
    if msg == 0x1105: return 4
    if msg == 0x110A:
        if param == 0: return 100
        if param == 4: return 200 if item == 100 else 0
        if param == 1: return {200: 201, 201: 202, 202: 0}[item]
        if param == 9: return state['caret']
    if msg == 0x110B: state['caret'] = item; return 1
    if msg == 0x1114: return 1
    raise AssertionError((msg, param, item))
x.mensagem_arvore = Mock(side_effect=mensagem)
x.descobrir_arvore_nativa = Mock(return_value=True)
x.ler_rotulos_arvore = Mock(return_value={200: '80000 - Pedido repetido', 201: '80001 - Pedido repetido', 202: '80002 - Pedido repetido'})
x.focar_lista_nativa = Mock()
x.preparar_retomada_cadastro = Mock(return_value=False)
for nome in ('verificar', 'contexto', 'log', 'aguardar', 'ativar_saj', 'abrir_cadastro',
             'conferir_autos', 'tecla', 'registrar', 'esperar_desmarcado', 'salvar'):
    setattr(x, nome, Mock())
x.protocolo = Mock(side_effect=lambda: 'PROTO' + str(state['caret']))
x.esperar_dados = Mock(side_effect=lambda **kw: (marcadas[state['caret']], NS(left=20, top=20, width=14, height=14), x.protocolo()))
x.clicar_ponto = Mock(side_effect=lambda *a: marcadas.__setitem__(state['caret'], False))
x.clicar = Mock(side_effect=lambda chave, **kw: state.__setitem__('closed', True))
x.localizar = Mock(side_effect=lambda *a, **kw: None if state['closed'] else x.ancora)
x.ponto_peticao_selecionada = Mock(side_effect=AssertionError('Modo nativo não depende da aparência da seleção'))
x.executar()
assert x.conferidas == 3 and x.salvas == 2
assert [c.args for c in x.salvar.call_args_list] == [('PROTO200',), ('PROTO202',)]
assert [c.args[0] for c in x.registrar.call_args_list] == [1, 2, 3]
x.clicar.assert_called_once_with('fechar', pausa=.25)
x.tecla.assert_called_once_with('f5')

# Sem árvore nativa, nomes iguais em posições diferentes não encerram a lista.
x = object.__new__(m.Motor)
x.processo_confirmado = True
x.descobrir_arvore_nativa = Mock(return_value=False)
x.log = Mock(); x.inicio_lista = Mock(); x.tecla = Mock(); x.aguardar = Mock()
x.estado_linha_visual = Mock(side_effect=[('raiz', 10), ('nome igual', 70), ('raiz', 10)])
x.aguardar_avanco_visual = Mock(side_effect=[('nome igual', 30), ('nome igual', 50), ('nome igual', 70)])
x.vista_lista = Mock(side_effect=AssertionError('Não depender de igualdade da imagem inteira'))
assert len(x.inventario()) == 3
assert [c.args for c in x.tecla.call_args_list].count(('down',)) == 3

# A seleção pode demorar a atualizar: aguarda sem enviar outra seta.
x = object.__new__(m.Motor)
x.processo_confirmado = True
x.verificar = Mock()
x.estado_linha_visual = Mock(side_effect=[('antiga', 10), ('antiga', 10), ('nova', 30), ('nova', 30)])
clock = [0.]
x.aguardar = Mock(side_effect=lambda n: clock.__setitem__(0, clock[0] + n))
with patch.object(m.time, 'monotonic', side_effect=lambda: clock[0]):
    assert x.aguardar_avanco_visual(('antiga', 10)) == ('nova', 30)
compile(p.read_text(), str(p), 'exec')
print('PASSOU: três petições com mesmo nome, dois sigilos salvos individualmente, navegação nativa, nomes repetidos por posição no modo visual, texto azul-escuro, seleção lenta e Fechar/F5.')
