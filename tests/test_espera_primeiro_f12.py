"""1.3.9 + espera mínima após F12; reler campo ainda encoberto sem reconsultar."""
import ast,importlib.machinery,importlib.util,sys
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock,patch
from PIL import Image
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_espera_f12',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
Box=namedtuple('Box','left top width height')
for caso in ('pronta','campo_carregando','janela_temporaria','outro_programa','nunca_pronta'):
    x=object.__new__(m.MotorIntegrado);clock=[0.];estado={'campo':4,'ativo':1};leituras=[];f12=[]
    x.verificar=x.log=x.etapa=x.garantir_fluxo=Mock();x.aguardar=lambda t:clock.__setitem__(0,clock[0]+t)
    def tecla(t,pausa=0):
        assert t=='f12'
        x.observador.selecionar_processo.assert_called_once()
        f12.append(clock[0]);clock[0]+=pausa
    x.tecla=tecla;x.acoes_integradas=('peticoes','sigilo');x.concluidas=[];x.pendencias_vistas=0
    x.autos_iniciados=False;x.autos_hwnd=None;x.autos_rotulo_relativo=None
    x.reconhecer_autos_pelo_cabecalho=Mock(return_value=None) # Este teste exercita a alternativa OCR.
    x.localizar=Mock(return_value=None);x.localizar_janela_autos=Mock(return_value=None)
    x.observador=NS(pid_saj=42,consultar_processo=Mock(),verificar_foco_consulta=Mock(),selecionar_processo=Mock())
    x.pg=NS(size=lambda:(1366,768),screenshot=lambda **kw:Image.new('RGB',(600,300),'white'),click=Mock())
    pais={4:3,3:2,2:1,1:0}
    gui=NS(GetForegroundWindow=lambda:estado['ativo'],WindowFromPoint=lambda p:estado['campo'],
           GetAncestor=lambda h,f:99 if h==99 else 9 if h==9 else 1,GetParent=lambda h:pais[h],
           GetClassName=lambda h:'MDIClient' if h==2 else 'TPanel',GetWindowLong=lambda h,i:0,
           IsChild=lambda p,c:p==3 and c==4,GetWindowRect=lambda h:(0,90,1360,720))
    pids=NS(GetWindowThreadProcessId=lambda h:(1,999 if h==99 else 42))
    def ocr(imagem,verificar):
        leituras.append(clock[0]);assert clock[0]-f12[0]>=1.999
        if caso=='campo_carregando':estado['campo']=99 if len(leituras)==1 else 4
        if caso=='janela_temporaria':estado['ativo']=9 if len(leituras)==1 else 1
        if caso=='outro_programa':estado['ativo']=99
        if caso=='nunca_pronta':estado['campo']=99
        return []
    with patch.dict(sys.modules,{'win32gui':gui,'win32process':pids}),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]),patch.object(m,'ler_arvore_com_ocr_windows',side_effect=ocr),patch.object(m,'reconhecer_autos_visiveis',return_value=Box(7,144,40,10)):
        if caso in ('outro_programa','nunca_pronta'):
            try:x.consultar_fluxo_e_abrir_autos({'processo':'0000001-00.0000.8.26.0000'})
            except RuntimeError as exc:
                assert 'Outro programa' in str(exc) if caso=='outro_programa' else 'Não foi possível confirmar' in str(exc)
            else:raise AssertionError(caso)
            assert not x.autos_iniciados
        else:
            x.consultar_fluxo_e_abrir_autos({'processo':'0000001-00.0000.8.26.0000'})
            assert x.autos_iniciados and x.autos_hwnd==3
            assert len(leituras)==(1 if caso=='pronta' else 2)
    assert len(f12)==1
    x.pg.click.assert_not_called();x.observador.consultar_processo.assert_called_once()
    assert clock[0]<=20.2
print('PASSOU: OCR só após 2 s; campo/janela temporários provocam releitura; F12 e pesquisa únicos; outro programa/prazo bloqueiam; nenhum clique em campo não confirmado.')
