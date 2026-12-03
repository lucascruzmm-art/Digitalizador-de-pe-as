"""Clicar antes de buscar ordenação: barra se houver; primeira linha se não houver."""
import importlib.machinery,importlib.util,sys
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock,patch
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_clique_arvore',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
Box=namedtuple('Box','left top width height')
for barra in (False,True):
    for azul in (False,True):
        estado={'azul':azul,'fim':False};passos=[]
        x=object.__new__(m.MotorIntegrado);x.autos_hwnd=3;x.tela_atual='autos';x.fase='teste'
        x.verificar=x.log=x.etapa=x.aguardar=x.preparar_tela=x.preparar_autos_do_processo=Mock()
        x.localizar_grupo_sigilo=Mock(return_value=None)
        x.retirar_sigilo_peticoes=Mock(side_effect=AssertionError('Sem sigilo: Cadastro dispensado'))
        x.tratar_sigilo=Mock(side_effect=AssertionError('Sem sigilo: cadeado dispensado'))
        x.selecionar_todas=Mock(return_value=(0,510,250,100));x.clicar=Mock();x.limpar_para_proximo=Mock()
        def clicar(*p):
            assert all(type(v) is int for v in p),p
            assert p[0] in (110,219),p # Texto da primeira linha ou polegar da barra superior.
            estado['azul']=False;passos.append(('clique',p))
        def drag(*p,**kw):estado['fim']=True;passos.append(('arrastar',p))
        def screenshot(*args,**kwargs):raise AssertionError('A imagem da barra cronológica não deve ser necessária para esta rota')
        x.pg=NS(size=lambda:(1366,768),click=Mock(side_effect=clicar),moveTo=Mock(),dragTo=Mock(side_effect=drag),
                hotkey=Mock(side_effect=lambda *p:passos.append(('atalho',p))),screenshot=screenshot)
        ret={3:(0,90,1366,720),20:(0,281,228,494),21:(0,518,228,620)}
        gui=NS(IsWindow=lambda h:True,GetForegroundWindow=lambda:1,GetAncestor=lambda h,f:1,
               IsWindowVisible=lambda h:True,IsWindowEnabled=lambda h:True,
               GetWindowRect=lambda h:ret[h],GetClassName=lambda h:'TVirtualStringTree' if h in (20,21) else 'TPanel',
               EnumChildWindows=lambda h,cb,e:[cb(v,e) for v in (20,21)],IsChild=lambda p,c:p==3 and c in (20,21),
               GetWindowLong=lambda h,i:0x00200000 if barra and h==20 else 0,WindowFromPoint=lambda p:20)
        pids=NS(GetWindowThreadProcessId=lambda h:(1,42))
        ctl=NS(handle=20,class_name=lambda:'TVirtualStringTree',rectangle=lambda:NS(left=0,top=281,right=228,bottom=494),
               is_visible=lambda:True,is_enabled=lambda:True,has_style=lambda s:barra,parent=lambda:None)
        def dados(h):
            assert h==20,'Não consultar a barra do painel inferior'
            return dict(posicao=100 if estado['fim'] else 0,limite=100,minimo=0,sem_rolagem=False,
                        rect=(211,281,228,494),seta=17,thumb_top=140 if estado['fim'] else 40,thumb_bottom=170 if estado['fim'] else 70,estado=0)
        mods={'win32gui':gui,'win32process':pids,'pyscreeze':NS(Box=Box),'pywinauto':NS(Desktop=lambda **kw:NS(from_point=lambda *p:ctl))}
        with patch.dict(sys.modules,mods),patch.object(m.principal,'carregar_referencia',return_value=NS(height=17)),patch.object(m.principal,'ler_barra_vertical',side_effect=dados),patch.object(m.principal,'gravar_historico'):
            resultado=x.processo_integrado({'processo':'0000001-00.0000.8.26.0000'},('peticoes','sigilo','liberacao'))
            assert 'Peças liberadas' in resultado
            assert passos[0][0]=='clique'
            assert passos[0][1][0]==(219 if barra else 110)
            assert estado['azul'] is False
            assert any(p==('atalho',('alt','l')) for p in passos)
            assert not x._arvore_pendente
            cab=x.localizar_unico('sigilo_lista',tempo=0)
            assert all(type(v) is int for v in cab),'Âncora não pode conter numpy.int64'
            assert x.localizar('sigilo_lista',tempo=0)==cab
        x.clicar.assert_called_once_with('liberar',pausa=2,regiao=(0,510,250,100))
        x.retirar_sigilo_peticoes.assert_not_called();x.tratar_sigilo.assert_not_called()
# Uma falha de identificação não limpa a tela nem espalha o erro ao próximo processo.
x=object.__new__(m.MotorIntegrado);x.identificar_arvore_superior=Mock(return_value=None);x.log=Mock()
with patch.dict(sys.modules,{'win32gui':NS(),'win32process':NS()}):
    try:x.preparar_foco_arvore()
    except RuntimeError:pass
    else:raise AssertionError('Não clicar sem confirmar árvore')
x.limpar_para_proximo=Mock();x.garantir_fluxo=Mock()
try:x.recuperar_apos_erro()
except RuntimeError as exc:assert 'neste processo' in str(exc)
else:raise AssertionError('Falha deve interromper o lote')
x.limpar_para_proximo.assert_not_called();x.garantir_fluxo.assert_not_called()
print('PASSOU: azul/branco × com/sem barra; clique físico primeiro, árvore superior nativa sem imagem da ordenação, arraste quando preciso, ausência de sigilo → liberação Alt+L, coordenadas int e erro interrompe sem avançar.')
