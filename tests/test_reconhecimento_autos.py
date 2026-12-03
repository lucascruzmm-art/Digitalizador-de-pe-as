"""F12 abriu a página, mas título nativo/rótulo PNG não estão disponíveis."""
import importlib.machinery,importlib.util,sys
from pathlib import Path
from collections import namedtuple
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from PIL import Image
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_autos_visuais',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
m.MotorIntegrado.aguardar_autos_prontos=Mock() # Espera nativa validada em teste próprio; aqui preserva o escopo da simulação.

m.MotorIntegrado.ha_pecas_sigilosas=Mock(return_value=True) # Pré-condição presente; filtro exercitado em teste próprio.

Box=namedtuple('Box','left top width height')
numero='0000001-00.0000.8.26.0000';r={'processo':numero}
def linha(texto,x,y,w,h=10):return dict(text=texto,left=x,top=y,width=w,height=h)
linhas=[linha('Visualização de Autos',18,12,145),linha('Processo Outro nº',7,64,250),
        linha('0000001-00.0000',6,84,90),linha('8.26.0000',104,84,55),linha(numero,50,205,170)]
with patch.dict(sys.modules,{'pyscreeze':NS(Box=Box)}):
    box=m.reconhecer_autos_visiveis(linhas,numero)
    assert box==Box(7,144,40,10),box
    assert m.reconhecer_autos_visiveis(linhas,'0000002-00.0000.8.26.0000') is None
    sem_raiz=linhas[:-1]
    assert m.reconhecer_autos_visiveis(sem_raiz,numero)==box,'Caixas de número e foro podem ser lidas separadamente'
    digital=[dict(linhas[0],text='Digitalização de Peças Processuais')]+linhas[1:]
    assert m.reconhecer_autos_visiveis(digital,numero) is None
    assert m.reconhecer_autos_visiveis(linhas[1:],numero) is None
    abas=[linha('Documentos Pesquisar Anotações Visualização do Processo',10,160,480)]+linhas[1:]
    assert m.reconhecer_autos_visiveis(abas,numero)==box

for mdi in (True,False):
    x=object.__new__(m.MotorIntegrado)
    x.verificar=x.log=x.etapa=Mock();x.fase='teste';x.tela_atual='fluxo'
    x.acoes_integradas=('peticoes','sigilo');x.concluidas=[];x.pendencias_vistas=0
    x.autos_iniciados=False;x.autos_hwnd=None;x.autos_rotulo_relativo=None
    x.pg=NS(size=lambda:(1366,768),screenshot=Mock(return_value=Image.new('RGB',(600,300),'white')),click=Mock())
    x.garantir_fluxo=Mock();x.tecla=Mock();x.aguardar=Mock()
    x.observador=NS(pid_saj=42,consultar_processo=Mock(),verificar_foco_consulta=Mock())
    x.localizar_rotulo_processo=Mock(return_value=None)  # Reproduz a imagem antiga que não coincide.
    x.saj_disponivel=Mock(return_value=True);x.localizar=Mock(return_value=None)
    pais={4:7,7:3,6:3,3:2,2:1,1:0}
    def filho(p,c):
        while c:
            c=pais[c]
            if p==c:return True
        return False
    def ret(h):return (18,92,163,103) if h==6 else (0,90,1360,720)
    gui=NS(GetForegroundWindow=lambda:1,IsWindowVisible=lambda h:True,IsWindow=lambda h:True,IsWindowEnabled=lambda h:True,
           GetWindowText=lambda h:'Visualização de Autos' if h==6 else 'Sistema de Automação da Justiça' if h==1 else '',
           EnumWindows=lambda cb,e:cb(1,e),EnumChildWindows=lambda h,cb,e:[cb(v,e) for v in (2,3,6,4)],
           GetWindowRect=ret,GetAncestor=lambda h,f:1,WindowFromPoint=lambda p:6 if p[1]<120 else 4,
           GetParent=lambda h:pais[h],GetClassName=lambda h:'MDIClient' if h==2 and mdi else 'TPanel',
           GetWindowLong=lambda h,i:0,IsChild=filho)
    mods={'win32gui':gui,'win32process':NS(GetWindowThreadProcessId=lambda h:(1,42)),'pyscreeze':NS(Box=Box)}
    with patch.dict(sys.modules,mods),patch.object(m,'ler_arvore_com_ocr_windows',return_value=linhas) as ocr:
        assert x.localizar_janela_autos() is None,'Uma legenda não é a janela inteira'
        x.consultar_fluxo_e_abrir_autos(r)
        assert x.autos_iniciados and x.autos_hwnd==3
        assert x.autos_rotulo_relativo==(7,54,40,10)
        assert x.tela_atual=='autos'
        x.tecla.assert_called_once_with('f12',pausa=0)
        x.observador.consultar_processo.assert_called_once_with(r)
        ocr.assert_called_once()
        # Futuras consultas usam o rótulo aprendido, sem nova pesquisa/F12/OCR.
        assert m.MotorIntegrado.localizar_rotulo_processo(x)==Box(7,144,40,10)
        assert ocr.call_count==1
        # O reconhecimento deve destravar a etapa de petições, não apenas terminar a consulta.
        x.autos_iniciados=False;x.autos_hwnd=None;x.autos_rotulo_relativo=None
        x.primeiro_processo=True;x.abrir_tela_inicial=True;x.tela_atual='fluxo'
        x.retirar_sigilo_peticoes=Mock(return_value='Petições conferidas')
        x.tratar_sigilo=Mock(return_value=False);x.limpar_para_proximo=Mock()
        with patch.object(m.principal,'gravar_historico'):
            resultado=x.processo_integrado(r,('peticoes','sigilo'))
        x.retirar_sigilo_peticoes.assert_called_once_with(r)
        x.tratar_sigilo.assert_called_once()
        assert 'Concluído' in resultado
        mods['win32process'].GetWindowThreadProcessId=lambda h:(1,999 if h==4 else 42)
        assert x.reconhecer_autos_na_tela(r) is None,'Campo encoberto: aguardar, não aceitar nem repetir F12'
print('PASSOU: F12 bem-sucedido sem título nativo nem PNG, legenda descartada, CNJ completo conferido, contêiner MDI/comum identificado e rótulo reutilizado sem nova consulta.')
