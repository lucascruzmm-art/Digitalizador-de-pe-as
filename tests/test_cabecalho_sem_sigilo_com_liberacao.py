"""Raiz da árvore rolada fora da tela; cabeçalho confirma CNJ e liberação segue."""
import importlib.machinery,importlib.util,sys
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock,patch
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_cabecalho_liberacao',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
m.MotorIntegrado.aguardar_autos_prontos=Mock() # Prontidão exercitada em test_espera_autos_apos_pendencias.py.

Box=namedtuple('Box','left top width height');numero='1540352-20.2018.8.26.0090'
x=object.__new__(m.MotorIntegrado);x.fase='teste';x.acoes_integradas=('peticoes','sigilo','liberacao');x.tela_atual='fluxo';x.autos_iniciados=False;x.autos_hwnd=None
x.verificar=x.log=x.etapa=x.preparar_tela=x.garantir_fluxo=x.aguardar=Mock()
x.tecla=Mock();x.localizar=Mock(return_value=None)
x.observador=NS(pid_saj=42,consultar_processo=Mock(),verificar_foco_consulta=Mock())
x.pg=NS(click=Mock(),hotkey=Mock())
x.arrastar_documentos_ate_fim=Mock(return_value=(0,280,228,494))
x.localizar_grupo_sigilo=Mock(return_value=None)
x.retirar_sigilo_peticoes=Mock(side_effect=AssertionError('Sem grupo não abrir Cadastro'))
x.tratar_sigilo=Mock(side_effect=AssertionError('Sem grupo não buscar cadeado'))
x.selecionar_todas=Mock(return_value=(0,510,250,100))
x.clicar=Mock();x.limpar_para_proximo=Mock();x.preparar_foco_arvore=Mock() # Foco físico exercitado em teste próprio.
estado={'foro':'8.26.0090','ativo':1,'encoberto':False,'titulo':'Visualização de Autos'}
pais={4:7,5:7,6:7,7:3,8:3,3:2,2:1,1:0,99:0}
ret={1:(0,0,1366,768),2:(0,90,1366,720),3:(0,90,1366,720),7:(0,115,1360,230),
     8:(18,95,165,108),4:(5,155,98,176),5:(100,155,155,176),6:(156,155,195,176)}
def texto(h):return {1:'Sistema de Automação da Justiça',8:estado['titulo'],4:'1540352-20.2018',5:estado['foro'],6:'00000'}.get(h,'')
def filho(p,c):
    while c:
        c=pais[c]
        if c==p:return True
    return False
def no_ponto(p):return 99 if estado['encoberto'] else 4 if p[0]<100 else 5
gui=NS(GetForegroundWindow=lambda:estado['ativo'],GetAncestor=lambda h,f:99 if h==99 else 1,
       IsWindowVisible=lambda h:True,IsWindowEnabled=lambda h:True,
       GetWindowText=texto,GetWindowRect=lambda h:ret[h],GetParent=lambda h:pais[h],IsChild=filho,
       EnumChildWindows=lambda r,cb,e:[cb(h,e) for h in (2,3,7,4,5,6,8)],WindowFromPoint=no_ponto)
pids=NS(GetWindowThreadProcessId=lambda h:(1,999 if h==99 else 42))
with patch.dict(sys.modules,{'win32gui':gui,'win32process':pids,'pyscreeze':NS(Box=Box)}),patch.object(m,'ler_arvore_com_ocr_windows',side_effect=AssertionError('Cabeçalho nativo não precisa do OCR nem da raiz visível')),patch.object(m.principal,'gravar_historico'):
    resultado=x.processo_integrado({'processo':numero},('peticoes','sigilo','liberacao'))
    assert 'Peças liberadas' in resultado
    assert x.autos_hwnd==3 and x.autos_iniciados
    x.retirar_sigilo_peticoes.assert_not_called();x.tratar_sigilo.assert_not_called()
    x.selecionar_todas.assert_called_once()
    x.clicar.assert_called_once_with('liberar',pausa=2,regiao=(0,510,250,100))
    x.pg.hotkey.assert_called_once_with('alt','l')
    assert any(c.args==(8,) for c in x.aguardar.call_args_list),'Gravação automática continua com 8 s'
    assert 'liberacao' in x.concluidas
    x.tecla.assert_called_once_with('f12',pausa=0)
    x.limpar_para_proximo.assert_called_once()
    for mudanca in ({'foro':'8.26.0001'},{'titulo':'Digitalização de Peças Processuais'},{'encoberto':True},{'ativo':99}):
        anterior=dict(estado);estado.update(mudanca)
        assert x.reconhecer_autos_pelo_cabecalho({'processo':numero}) is None,mudanca
        estado.clear();estado.update(anterior)
# OCR alternativo usa palavras: foro pode ter baseline seis pixels diferente.
def item(t,x,y,w,h=10):return dict(text=t,left=x,top=y,width=w,height=h)
linhas=[item('Visualização de Autos',18,12,150),item('Processo Outro n°',5,64,200),
        dict(item('1540352-20.2018 8.26.0090 00000',5,84,190),words=[item('1540352-20.2018',5,84,93),item('8.26.0090',100,90,55),item('00000',156,85,39)])]
with patch.dict(sys.modules,{'pyscreeze':NS(Box=Box)}):
    assert m.reconhecer_autos_visiveis(linhas,numero) is not None
    assert m.reconhecer_autos_visiveis(linhas,'1540352-20.2018.8.26.0001') is None
print('PASSOU: CNJ no cabeçalho sem raiz visível/OCR → sem sigilo → rotina real Liberar peças/Alt+L → limpar; foro errado, outra tela, obstrução e outro programa rejeitados; OCR por palavra tolera baseline diferente.')
