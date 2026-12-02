"""Início atualizado para a Beta 10: janela do SAJ e processo na raiz do cadastro."""
import importlib.util
import os
import sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

p = Path(__file__).resolve().parents[1] / 'robo_retira_sigilo_peticao_v1.py'
spec = importlib.util.spec_from_file_location('pet_inicio_atual', p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
CNJ = '0000001-00.0000.8.26.0000'
NUMERO = m.digitos(CNJ)
x = object.__new__(m.Motor)
x.processo = NUMERO
x.processo_confirmado = False
x.verificar = Mock(); x.log = Mock(); x.contexto = Mock()
x.area = Mock(side_effect=AssertionError('Não consultar coordenadas do campo dos autos'))
x.aguardar = Mock()

janelas = {
    10: {'titulo': 'Sistema de Automação da Justiça - Primeiro Grau', 'pid': os.getpid()+100, 'visivel': True, 'habilitada': True},
    20: {'titulo': 'SAJ - robô de petições', 'pid': os.getpid(), 'visivel': True, 'habilitada': True},
    30: {'titulo': 'SAJ - portal em navegador', 'pid': os.getpid()+200, 'visivel': True, 'habilitada': True},
}
estado = {'ativo': 30}
def enumerar(funcao, extra):
    for hwnd in list(janelas): funcao(hwnd, extra)
foco = Mock(side_effect=lambda: estado.__setitem__('ativo', 10))
desktop = lambda **kw: NS(window=lambda **opcoes: NS(set_focus=foco))
gui = NS(EnumWindows=enumerar, IsWindowVisible=lambda h:janelas[h]['visivel'],
         GetWindowText=lambda h:janelas[h]['titulo'], GetForegroundWindow=lambda:estado['ativo'],
         GetClassName=lambda h:'Chrome_WidgetWin_1' if h == 30 else 'TFrmSAJ',
         GetAncestor=lambda h,m:h, IsWindowEnabled=lambda h:janelas[h]['habilitada'])
proc = NS(GetWindowThreadProcessId=lambda h:(1,janelas[h]['pid']))
with patch.dict(sys.modules, win32gui=gui, win32process=proc, pywinauto=NS(Desktop=desktop)):
    x.ativar_saj()
    foco.assert_called_once()
    x.area.assert_not_called()
    # Não escolhe arbitrariamente entre duas instâncias do SAJ.
    janelas[40] = dict(janelas[10])
    estado['ativo'] = 30
    foco.reset_mock()
    try:x.ativar_saj()
    except RuntimeError as exc:assert 'mais de uma' in str(exc)
    else:raise AssertionError('Deve pedir SAJ desejado em primeiro plano')
    foco.assert_not_called()
    del janelas[40]

# Número completo: inclui ramo, tribunal e foro. Aceita texto ao redor da máscara.
for texto in (CNJ, NUMERO, 'Processo: '+CNJ+' (10 petições)', 'Processo: '+NUMERO):
    assert x.conferir_raiz_processo(texto) == NUMERO
    assert x.processo_confirmado
for texto in ('0000001-00.0000', '', 'Processo pendente'):
    assert x.numero_da_raiz(texto) is None
try:x.conferir_raiz_processo('0000001-00.0000.8.26.0001')
except RuntimeError as exc:assert 'diferente' in str(exc)
else:raise AssertionError('Mesmo prefixo com foro diferente deve bloquear')
assert not x.processo_confirmado

# Abrir pelo menu/seta sem ler/copiar o campo antigo.
x.localizar = Mock(side_effect=[None, NS(left=100,top=100)])
x.clicar = Mock(); x.aguardar_lista_carregada = Mock()
x.abrir_cadastro()
assert [c.args for c in x.clicar.call_args_list] == [('cadastro',),('menu_peticoes',),('carregar_processo_atual',)]
x.aguardar_lista_carregada.assert_called_once()
x.area.assert_not_called()

# Aguarda o carregamento da raiz, sem digitar nem clicar em uma petição.
x.aguardar_lista_carregada = m.Motor.aguardar_lista_carregada.__get__(x)
x.localizar = Mock(return_value=NS(left=100,top=100))
x.descobrir_arvore_nativa = Mock(side_effect=[False,True,True])
x.ler_raiz_cadastro = Mock(side_effect=['Processo pendente', CNJ])
x.pg = Mock(); x.clicar_ponto = Mock()
clock = [0.]
x.aguardar = Mock(side_effect=lambda n: clock.__setitem__(0, clock[0]+n))
with patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):
    x.aguardar_lista_carregada(3)
assert x.processo_confirmado
x.pg.press.assert_not_called();x.pg.hotkey.assert_not_called();x.clicar_ponto.assert_not_called()

# Um número anterior pode persistir durante o carregamento da nova consulta.
x.descobrir_arvore_nativa = Mock(return_value=True)
x.ler_raiz_cadastro = Mock(side_effect=['0000002-00.0000.8.26.0000', CNJ])
with patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):
    x.aguardar_lista_carregada(3)
assert x.processo_confirmado

# Um processo divergente não pode chegar às alterações de sigilo.
x.processo_confirmado = False
x.descobrir_arvore_nativa = Mock(return_value=True)
x.ler_raiz_cadastro = Mock(return_value='0000002-00.0000.8.26.0000')
with patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):
    try:x.aguardar_lista_carregada(3)
    except RuntimeError as exc:assert 'diferente' in str(exc)
    else:raise AssertionError('Deve bloquear processo divergente')
x.esperar_dados=Mock();x.salvar=Mock()
try:x.processar_item(1,'peticao:80000')
except RuntimeError as exc:assert 'ainda não foi conferido' in str(exc)
else:raise AssertionError('Não pode alterar antes de confirmar a raiz')
x.esperar_dados.assert_not_called();x.salvar.assert_not_called()
compile(p.read_text(),str(p),'exec')
print('PASSOU: ativa SAJ sem coordenadas, ignora navegador/robô, distingue instâncias, confere CNJ completo na raiz, aguarda carregamento sem copiar campos e bloqueia alterações em processo divergente.')
