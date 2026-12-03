"""TVirtualStringTree: expansão visual/OCR local e prazo inicial de pendências."""
import base64
import importlib.machinery
import importlib.util
import json
import copy
import sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from PIL import Image, ImageDraw

base=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('integrado_virtual_teste',str(base/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
registro={'processo':'0000001-00.0000.8.26.0000'}

def linha(texto,x=90,y=240):return dict(text=texto,left=x,top=y,width=120,height=12)
def ocr_local(linhas):
    linhas=copy.deepcopy(linhas)
    for l in linhas:l['top']-=198
    return linhas

def motor_virtual(linhas,grupo=True):
    x=object.__new__(m.MotorIntegrado)
    x.verificar=x.log=x.etapa=x.aguardar=Mock()
    x.pg=NS(size=lambda:(1366,768),click=Mock(),moveTo=Mock(),scroll=Mock(),screenshot=Mock(return_value=Image.new('RGB',(250,500),'white')))
    cab=NS(left=0,top=180,width=200,height=20)
    grp=NS(left=70,top=400,width=80,height=14)
    ctl=NS(handle=3,class_name=lambda:'TVirtualStringTree',rectangle=lambda:NS(left=0,top=200,right=250,bottom=700),is_visible=lambda:True,is_enabled=lambda:True,has_style=lambda s:False)
    x.saj_disponivel=Mock(return_value=True);x.localizar_unico=Mock(return_value=cab)
    x.arrastar_documentos_ate_fim=Mock(return_value=(0,200,250,700))
    x.localizar_grupo_sigilo=Mock(return_value=grp if grupo else None);x.tecla=Mock()
    gui=NS(GetForegroundWindow=lambda:1,GetAncestor=lambda h,f:1,SendMessage=Mock(side_effect=AssertionError('TVirtualStringTree não aceita mensagens TreeView')))
    mods={'win32gui':gui,'win32process':NS(GetWindowThreadProcessId=lambda h:(1,42)),
          'pywinauto':NS(Desktop=lambda **kw:NS(from_point=lambda *a:ctl))}
    return x,mods,gui

for linhas,esperado in (([linha('Decisão')],['Decisão']),
                        ([linha('Decisão'),linha('Página: 1',108,260)],['Decisão']),
                        ([linha('Decisão'),linha('Pedido de Penhora On-Line',90,270)],['Decisão','Pedido de Penhora On-Line']),
                        ([linha('Peças sigilosas',70,200)],[])):
    x,mods,gui=motor_virtual(linhas)
    with patch.dict(sys.modules,mods),patch.object(m,'ler_arvore_com_ocr_windows',return_value=ocr_local(linhas)),patch.object(m.principal,'ler_barra_vertical',return_value=None):
        assert x.ler_grupo_sigiloso_nativo(registro)==esperado
    x.pg.click.assert_called_once_with(110,407)
    x.tecla.assert_called_once_with('right',pausa=.25)
    gui.SendMessage.assert_not_called()

x,mods,gui=motor_virtual([])
with patch.dict(sys.modules,mods),patch.object(m,'ler_arvore_com_ocr_windows',return_value=[]):
    try:x.ler_grupo_sigiloso_nativo(registro)
    except RuntimeError as exc:assert 'Windows não leu' in str(exc)
    else:raise AssertionError('Falha de OCR não pode ser ausência de sigilo')

x,mods,gui=motor_virtual([],grupo=False)
with patch.dict(sys.modules,mods),patch.object(m,'ler_arvore_com_ocr_windows') as ocr:
    assert x.ler_grupo_sigiloso_nativo(registro)==[]
    ocr.assert_not_called();x.pg.click.assert_not_called()

# Uma segunda área visível pode conter a petição depois das decisões.
x,mods,gui=motor_virtual([])
ctl=mods['pywinauto'].Desktop().from_point(0,0);ctl.has_style=lambda s:True
with patch.dict(sys.modules,mods),patch.object(m,'ler_arvore_com_ocr_windows',side_effect=[ocr_local([linha('Decisão')]),ocr_local([linha('Pedido de Penhora On-Line')])]),patch.object(m.principal,'ler_barra_vertical',side_effect=[{'posicao':0,'limite':3,'sem_rolagem':False},{'posicao':3,'limite':3,'sem_rolagem':False}]):
    assert 'Pedido de Penhora On-Line' in x.ler_grupo_sigiloso_nativo(registro)
x.pg.scroll.assert_called_once_with(-1)

# Filhos chegam depois da primeira captura: confirmar o quadro atual antes de declarar vazio.
x,mods,gui=motor_virtual([])
branca=Image.new('RGB',(250,500),'white');preenchida=branca.copy()
ImageDraw.Draw(preenchida).rectangle((90,240,160,252),fill='black')
x.pg.screenshot.side_effect=[branca,preenchida,preenchida]
with patch.dict(sys.modules,mods),patch.object(m,'ler_arvore_com_ocr_windows',side_effect=[ocr_local([linha('Peças sigilosas',70,200)]),ocr_local([linha('Pedido de Penhora On-Line')])]),patch.object(m.principal,'ler_barra_vertical',return_value=None):
    assert x.ler_grupo_sigiloso_nativo(registro)==['Pedido de Penhora On-Line']
assert x.pg.screenshot.call_count==3

# Falha durante a classificação não limpa a tela para seguir à próxima linha.
x=object.__new__(m.MotorIntegrado);x.tela_atual='verificando_peticoes';x.log=Mock()
try:x.recuperar_apos_erro()
except RuntimeError as exc:assert 'Lote interrompido' in str(exc)
else:raise AssertionError('Falha da verificação deve interromper o lote neste processo')

# Executável de OCR recebe apenas a captura local temporária; coordenadas voltam à escala original.
proc=NS(returncode=0,poll=lambda:0,communicate=lambda **kwargs:(json.dumps([linha('Decisão',180,480)]).encode(),b''),kill=Mock())
with patch.object(m.sys,'platform','win32'),patch('subprocess.Popen',return_value=proc) as abrir:
    saida=m.ler_arvore_com_ocr_windows(Image.new('RGB',(250,500),'white'),Mock())
    assert saida[0]['left']==90 and saida[0]['top']==240
    comando=abrir.call_args.args[0]
    assert comando[:3]==['powershell.exe','-NoProfile','-NonInteractive']
    script=base64.b64decode(comando[-1]).decode('utf-16-le')
    assert 'Windows.Media.Ocr.OcrEngine' in script and 'SAJ_OCR_IMAGEM' in script
    arquivo=Path(abrir.call_args.kwargs['env']['SAJ_OCR_IMAGEM'])
assert not arquivo.exists(), 'Captura temporária deve ser removida'

# Parada durante OCR encerra o processo auxiliar, sem deixar captura/processo pendente.
proc=NS(returncode=None,poll=Mock(side_effect=[None,None]),communicate=Mock(return_value=(b'',b'')),kill=Mock())
verificar=Mock(side_effect=[None,m.principal.ParadaSolicitada('Parar')])
with patch.object(m.sys,'platform','win32'),patch('subprocess.Popen',return_value=proc):
    try:m.ler_arvore_com_ocr_windows(Image.new('RGB',(250,500),'white'),verificar)
    except m.principal.ParadaSolicitada:pass
    else:raise AssertionError('Parada deve interromper OCR')
proc.kill.assert_called_once();proc.communicate.assert_called_once()

# Os 2 s contam a partir do Tab, incluindo a pausa de carregamento.
for chegada in (None,1.5,2.2):
    x=object.__new__(m.MotorIntegrado)
    x.acoes_integradas=('transicao',);x.pendencias_vistas=0
    x.pg=NS(write=Mock());x.verificar=x.clicar_campo_processo=x.etapa=Mock()
    x.executar_acao=Mock()
    clock=[0.];tab=[None]
    x.aguardar=lambda n:clock.__setitem__(0,clock[0]+n)
    def tecla(nome,pausa=0):
        if nome=='tab':tab[0]=clock[0]
        clock[0]+=pausa
    x.tecla=tecla
    def conferir(**kw):
        if chegada is not None and clock[0]-tab[0]>=chegada:
            x.pendencias_vistas=1
            return True
        return False
    x.conferir_pendencia=conferir
    with patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):x.carregar_processo(registro)
    assert clock[0]-tab[0]<=2.00001
    assert bool(x.pendencias_vistas)==(chegada==1.5)
    if chegada!=1.5:x.executar_acao.assert_called_once()
assert m.principal.TEMPO_BUSCA_PENDENCIAS==2
assert m.transicao.TEMPO_PENDENCIAS==15, 'Robô avulso não deve ser alterado'
print('PASSOU: TVirtualStringTree sem TVM, clique/expansão, decisão/páginas/petições, OCR local e parada, rolagem e pendências ausentes/antes/depois do prazo de 2 s.')
