"""Cabeçalho filho não é a janela principal; seguir até cadeado/Remover sigilo."""
import importlib.machinery,importlib.util,sys
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock,patch
from PIL import Image
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_disponibilidade',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
m.MotorIntegrado.ha_pecas_sigilosas=Mock(return_value=True) # Pré-condição presente; filtro exercitado em teste próprio.

Box=namedtuple('Box','left top width height')
x=object.__new__(m.MotorIntegrado)
x.fase='teste';x.autos_hwnd=3;x.autos_iniciados=True;x.tela_atual='autos'
x.verificar=x.log=x.etapa=x.aguardar=Mock();x.monitorar_pendencias=False
x.preparar_tela=x.preparar_autos_do_processo=x.limpar_para_proximo=Mock()
x.pg=NS(size=lambda:(1366,768),click=Mock(),press=Mock(),screenshot=Mock(return_value=Image.new('RGB',(250,390),'white')))
x.tecla=Mock();x.arrastar_documentos_ate_fim=Mock(return_value=(0,260,250,650))
cab=Box(10,235,200,20);grp=Box(73,465,80,14);dec=Box(90,485,45,14)
cadeado=Box(230,510,18,18);remover=Box(250,510,100,20)
x.localizar_grupo_sigilo=Mock(return_value=grp)
x.confirmar_grupo_sem_decisao=Mock(return_value=False)
x.contexto_decisao_sigilo=Mock(return_value=('selecionada',dec))
x.faixa_primeira_decisao=Mock(return_value=(0,479,220,22));x.conferir_azul_decisao=Mock(return_value=True)
remocoes=[]
def localizar(chave,**kw):
    if chave=='sigilo_lista':return cab
    if chave=='sigilo_decisao_azul':return dec
    if chave=='sigilo_cadeado':return cadeado
    if chave=='sigilo_remover':
        remocoes.append(chave)
        return remover if len(remocoes)==1 else None
    raise AssertionError(chave)
x.localizar_unico=Mock(side_effect=localizar)
raiz=NS(handle=3,window_text=lambda:'Visualização de Autos',is_enabled=lambda:True)
ctl=NS(handle=5,class_name=lambda:'TVirtualStringTree',rectangle=lambda:NS(left=0,top=260,right=250,bottom=650),is_visible=lambda:True,is_enabled=lambda:True,has_style=lambda s:False,top_level_parent=lambda:raiz)
estado={'ativo':1,'ponto':None,'pagina':True,'arvore':True,'pid':42}
def sobre(p):return estado['ponto'] or (4 if p[1]<260 else 5)
gui=NS(IsWindow=lambda h:True,GetForegroundWindow=lambda:estado['ativo'],GetAncestor=lambda h,f:99 if h==99 else 1,
       IsWindowVisible=lambda h:True,IsWindowEnabled=lambda h:estado['pagina'] if h==3 else estado['arvore'] if h==5 else h!=4,
       WindowFromPoint=sobre,IsChild=lambda p,c:p==3 and c in (4,5),GetClassName=lambda h:'TLabel' if h==4 else 'TVirtualStringTree')
mods={'win32gui':gui,'win32process':NS(GetWindowThreadProcessId=lambda h:(1,99 if h==99 else estado['pid'] if h==5 else 42)),
      'pywinauto':NS(Desktop=lambda **kw:NS(from_point=lambda *p:ctl))}
def ocr(imagem,verificar):
    return [dict(text='Peças sigilosas',left=73,top=2,width=80,height=14),dict(text='Decisão',left=90,top=22,width=45,height=14),dict(text='Página: 1',left=110,top=40,width=50,height=14)]
class Cadastro:
    def __init__(self,integrador,registro):self.ativar_saj=Mock()
    def executar_no_processo_atual(self):pass
    def resumo(self):return 'Cadastro conferido; F5 enviado'
x.localizar_rotulo_processo=Mock()
with patch.dict(sys.modules,mods),patch.object(m,'ler_arvore_com_ocr_windows',side_effect=ocr),patch.object(m.principal,'ler_barra_vertical',return_value=None),patch.object(m.principal,'gravar_historico'),patch.object(m.principal,'regiao_cadeado_sigilo',return_value=(220,260,30,300)),patch.object(m.principal,'carregar_referencia',return_value=NS(width=18,height=18)),patch.object(m,'PeticoesIntegradas',Cadastro):
    # Reproduz a diferença MDI: top_level_parent do controle é 3; foreground é 1.
    assert not super(m.MotorIntegrado,x).saj_disponivel(cab)
    assert x.saj_disponivel(cab),'Legenda desabilitada não invalida os autos ativos'
    resultado=x.processo_integrado({'processo':'0000001-00.0000.8.26.0000'},('peticoes','sigilo'))
    assert 'Concluído' in resultado
    assert 'sigilo' in x.concluidas
    assert (239,519) in [c.args for c in x.pg.click.call_args_list]
    assert (300,520) in [c.args for c in x.pg.click.call_args_list]
    assert len(remocoes)==2
    # Cada bloqueio continua fechando a porta antes de cliques nos documentos.
    for mudanca in ({'ativo':99},{'ponto':99},{'pagina':False},{'arvore':False},{'pid':99}):
        original=dict(estado);estado.update(mudanca)
        assert not x.saj_disponivel(Box(90,300,40,14)),mudanca
        estado.clear();estado.update(original)
print('PASSOU: autos MDI/legenda desabilitada, Cadastro concluído e sequência para decisão, rotina real da decisão clica cadeado e Remover; janela alheia, sobreposição e árvore desabilitada bloqueadas.')
