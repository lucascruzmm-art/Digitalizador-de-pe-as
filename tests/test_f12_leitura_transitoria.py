"""Não reutilizar coordenadas de uma captura anterior a mudança do SAJ."""
import importlib.machinery,importlib.util,sys
from pathlib import Path
from collections import namedtuple
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from PIL import Image,ImageDraw
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_f12_transitorio',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
Box=namedtuple('Box','left top width height')
numero='0000001-00.0000.8.26.0000'
def linha(t,x,y,w):return dict(text=t,left=x,top=y,width=w,height=10)
linhas=[linha('Visualização de Autos',18,12,145),linha('Processo',7,64,40),linha(numero,50,205,170)]

def cenario(tipo):
    x=object.__new__(m.MotorIntegrado);clock=[0.];estado={'ativo':1,'campo':4,'mudou':False,'movida':False};n=[0]
    x.verificar=x.log=x.etapa=Mock();x.garantir_fluxo=Mock();x.tecla=Mock()
    x.acoes_integradas=('peticoes','sigilo');x.concluidas=[];x.pendencias_vistas=0
    x.autos_hwnd=None;x.autos_iniciados=False;x.autos_rotulo_relativo=None
    x.observador=NS(pid_saj=42,consultar_processo=Mock(),verificar_foco_consulta=Mock())
    x.localizar_janela_autos=Mock(return_value=None)
    x.localizar=Mock(return_value=None);x.aguardar=lambda s:clock.__setitem__(0,clock[0]+s)
    original=Image.new('RGB',(600,300),'white');mudada=original.copy()
    ImageDraw.Draw(mudada).rectangle((0,60,200,95),fill='black')
    x.pg=NS(size=lambda:(1366,768),click=Mock(),screenshot=lambda **kw:mudada.copy() if estado['mudou'] else original.copy())
    pais={4:3,3:2,2:1,1:0,99:0,9:0}
    def rect(h):return (0,100 if estado['movida'] else 90,1360,720)
    gui=NS(GetForegroundWindow=lambda:estado['ativo'],GetAncestor=lambda h,f:9 if h==9 else 99 if h==99 else 1,
           GetWindowRect=rect,WindowFromPoint=lambda p:estado['campo'],GetParent=lambda h:pais[h],GetWindowLong=lambda h,i:0,
           GetClassName=lambda h:'MDIClient' if h==2 else 'TPanel',IsChild=lambda p,c:p==3 and c==4)
    pids=NS(GetWindowThreadProcessId=lambda h:(1,999 if h==99 else 42))
    def ocr(imagem,verificar,tempo=15):
        assert tempo<=15
        n[0]+=1;clock[0]+=1
        if tipo=='campo':estado['campo']=99 if n[0]==1 else 4
        if tipo=='popup':estado['ativo']=9 if n[0]==1 else 1
        if tipo=='conteudo':estado['mudou']=True
        if tipo=='movimento':estado['movida']=True
        if tipo=='programa':estado['ativo']=99
        if tipo=='numero_errado':return [dict(l,text=l['text'].replace(numero,'0000002-00.0000.8.26.0000')) for l in linhas]
        return linhas
    mods={'win32gui':gui,'win32process':pids,'pyscreeze':NS(Box=Box)}
    with patch.dict(sys.modules,mods),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]),patch.object(m,'ler_arvore_com_ocr_windows',side_effect=ocr):
        if tipo in ('programa','numero_errado'):
            try:x.consultar_fluxo_e_abrir_autos({'processo':numero})
            except RuntimeError as exc:
                assert ('Outro programa' in str(exc)) if tipo=='programa' else ('Não foi possível confirmar' in str(exc))
            else:raise AssertionError(tipo)
            assert not x.autos_iniciados
        else:
            x.consultar_fluxo_e_abrir_autos({'processo':numero})
            assert x.autos_iniciados and x.autos_hwnd==3
            assert n[0]>=2,'A captura desatualizada deve ser descartada'
    x.tecla.assert_called_once_with('f12',pausa=0)
    x.observador.consultar_processo.assert_called_once()
    x.pg.click.assert_not_called() # Confirmação não clica nem digita usando a captura antiga.
    assert clock[0]<=22
for tipo in ('campo','popup','conteudo','movimento','programa','numero_errado'):cenario(tipo)
print('PASSOU: campo encoberto, popup do SAJ, movimento e repintura provocam nova leitura sem repetir F12; outro programa e CNJ errado não são aceitos; prazo limitado.')
