"""Regressão: pedidos liberados acima do grupo; dentro só decisão e páginas."""
import importlib.machinery,importlib.util,sys,copy,json
from pathlib import Path
from collections import namedtuple
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from PIL import Image,ImageDraw
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_escopo_sigilo',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
Box=namedtuple('Box','left top width height')
registro={'processo':'0000001-00.0000.8.26.0000'}
def palavra(texto,x,y,w=45,h=11):return dict(text=texto,left=x,top=y,width=w,height=h)
def linha(texto,x,y,words=None):
    d=palavra(texto,x,y,140,14)
    if words is not None:d['words']=words
    return d
liberados=[linha('Primeiro Pedido de Bloqueio',95,164),linha('Primeiro Pedido de Bloqueio',95,182)]
so_decisao=[linha('Peças sigilosas',73,200),
 linha('Q Decisão',85,220,[palavra('Q',85,220,10,14),palavra('Decisão',95,222)]),
 linha('O Página:1',95,238,[palavra('O',95,238,10,14),palavra('Página:1',110,240)]),
 linha('□□ Página:2',95,256,[palavra('□□',95,256,10,14),palavra('Página:2',110,258)])]
assert m.nomes_filhos_sigilosos(liberados+so_decisao,73,215,15)==['Decisão']
peticao=linha('OOO Primeiro Pedido',85,274,[palavra('OOO',85,274,10,14),palavra('Primeiro',95,276,40),palavra('Pedido',140,276)])
assert m.nomes_filhos_sigilosos(liberados+so_decisao+[peticao],73,215,15)==['Decisão','Primeiro Pedido']
for nome in ('O Decisão','QDecisão','□ Decisao','D DeclsaO','O1 Decisão'):
    assert m.limpar_rotulo_sigilo(nome)=='Decisão',nome
for nome in ('O Página:1','QPagina:2','□ Página: 3','Peças sigilosas','O1 Página: 1'):
    assert m.limpar_rotulo_sigilo(nome) is None,nome

# Executar a captura e o classificador reais; apenas o OCR e a UI são simulados.
x=object.__new__(m.MotorIntegrado)
x.verificar=x.log=x.etapa=x.aguardar=Mock();x.fase='teste';x.monitorar_pendencias=False
x.preparar_tela=x.preparar_autos_do_processo=x.limpar_para_proximo=Mock()
x.tela_atual='autos';x.acoes_integradas=('peticoes','sigilo')
x.arrastar_documentos_ate_fim=Mock(return_value=(0,200,250,700))
x.localizar_grupo_sigilo=Mock(return_value=Box(73,400,81,15));x.saj_disponivel=Mock(return_value=True)
x.tecla=Mock();x.tratar_sigilo=Mock(return_value=True)
tela=Image.new('RGB',(250,500),'white')
ImageDraw.Draw(tela).rectangle((20,160,220,190),fill='black') # Pedidos acima do grupo.
x.pg=NS(screenshot=Mock(return_value=tela),click=Mock(),size=lambda:(1366,768))
controle=NS(handle=3,has_style=lambda s:False)
x.ler_grupo_sigiloso_nativo=lambda r:x.ler_grupo_sigiloso_virtual(r,controle)
def ocr(imagem,verificar):
    assert imagem.size==(250,302), 'A captura deve começar no grupo, não no topo da lista'
    assert imagem.getbbox() is not None
    assert imagem.getpixel((20,10))==(255,255,255), 'Pedidos acima não podem chegar ao OCR'
    dados=copy.deepcopy(so_decisao)
    for l in dados:
        l['top']-=198
        for p in l.get('words',[]):p['top']-=198
    return dados
mods={'win32gui':NS(GetForegroundWindow=lambda:1,GetAncestor=lambda h,f:1),
      'win32process':NS(GetWindowThreadProcessId=lambda h:(1,42))}
with patch.dict(sys.modules,mods),patch.object(m,'ler_arvore_com_ocr_windows',side_effect=ocr),patch.object(m.principal,'ler_barra_vertical',return_value=None),patch.object(m.principal,'gravar_historico'),patch.object(m,'PeticoesIntegradas',side_effect=AssertionError('Não pode abrir Cadastro quando só há decisão')) as cadastrar:
    resultado=x.processo_integrado(registro,('peticoes','sigilo'))
    cadastrar.assert_not_called()
x.tratar_sigilo.assert_called_once()
assert 'Somente decisão' in resultado
assert x.grupo_apos_peticoes==['Decisão']

# Recuos variam com fonte/DPI/ícones. Nenhum documento abaixo do grupo pode
# ser perdido por um máximo calculado a partir da altura do PNG do cabeçalho.
for recuo in (4,17,28,38,52):
    filhos=[linha('Peças sigilosas',73,200),linha('Decisão',73+recuo,220),
            linha('Página: 1',73+recuo+18,238),linha('Página: 2',73+recuo+18,256)]
    assert m.nomes_filhos_sigilosos(liberados+filhos,73,215,8)==['Decisão'],recuo
    filhos.append(linha('Pedido de Penhora',73+recuo,274))
    assert m.nomes_filhos_sigilosos(liberados+filhos,73,215,8)==['Decisão','Pedido de Penhora']

# Expansão ainda carregando: manter a mesma faixa, reler e seguir para decisão,
# sem abrir cadastro e sem seguir ao processo seguinte por ausência presumida.
x.tratar_sigilo.reset_mock()
tela_tardia=tela.copy()
ImageDraw.Draw(tela_tardia).rectangle((111,220,164,232),fill='black')
x.pg.screenshot.return_value=tela_tardia
chamadas=[0]
def ocr_tardio(imagem,verificar):
    chamadas[0]+=1
    resultado=[linha('Peças sigilosas',73,2)]
    if chamadas[0]>=3:
        resultado += [linha('Decisão',111,22),linha('Página: 1',130,40),linha('Página: 2',130,58)]
    return resultado
with patch.dict(sys.modules,mods),patch.object(m,'ler_arvore_com_ocr_windows',side_effect=ocr_tardio),patch.object(m.principal,'ler_barra_vertical',return_value=None),patch.object(m.principal,'gravar_historico'),patch.object(m,'PeticoesIntegradas',side_effect=AssertionError('Só decisão: cadastro deve ser dispensado')):
    resultado=x.processo_integrado(registro,('peticoes','sigilo'))
assert chamadas[0]==3
x.tratar_sigilo.assert_called_once()
assert 'Somente decisão' in resultado

# Página válida com rótulo/campo somente leitura: não confundir com falta de foco.
x=object.__new__(m.MotorIntegrado)
x.autos_hwnd=3;x.autos_rotulo_relativo=(7,54,40,10);x.tela_atual='cadastro_peticoes'
x.verificar=Mock();clock=[0.];x.aguardar=lambda t:clock.__setitem__(0,clock[0]+t)
consultados=[]
def habilitado(h):consultados.append(h);return clock[0]>=.3 if h==3 else False
mods={'win32gui':NS(IsWindow=lambda h:True,IsWindowVisible=lambda h:True,IsWindowEnabled=habilitado,
      GetForegroundWindow=lambda:1,GetAncestor=lambda h,f:1,GetWindowRect=lambda h:(0,90,1360,720),WindowFromPoint=lambda p:4,IsChild=lambda p,c:p==3 and c==4),
      'win32process':NS(GetWindowThreadProcessId=lambda h:(1,42)),'pyscreeze':NS(Box=Box)}
with patch.dict(sys.modules,mods),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):
    assert x.localizar_rotulo_processo(tempo=1)==Box(7,144,40,10)
assert clock[0]>=.3 and 4 not in consultados,'Somente leitura do campo não invalida a página'

# Metadados por palavra preservam as posições após ampliação do OCR.
dados=[linha('Q Decisão',170,440,[palavra('Q',170,440,20,28),palavra('Decisão',190,444,90,22)])]
proc=NS(returncode=0,poll=lambda:0,communicate=lambda **kwargs:(json.dumps(dados).encode(),b''),kill=Mock())
with patch.object(m.sys,'platform','win32'),patch('subprocess.Popen',return_value=proc):
    l=m.ler_arvore_com_ocr_windows(Image.new('RGB',(250,500),'white'),Mock())[0]
assert l['words'][1]['left']==95 and l['words'][1]['top']==222
print('PASSOU: pedidos liberados fora da captura; decisão + páginas com ícones OCR não abrem cadastro; petição interna detectada; ação decisão continua; rótulo somente leitura e espera pós-F5 preservados.')
