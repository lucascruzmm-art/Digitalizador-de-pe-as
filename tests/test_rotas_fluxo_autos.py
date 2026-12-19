"""Só a primeira consulta usa Fluxo/Alt+C/F12; Digitalização também recebe ações documentais quando há PDF."""
import importlib.machinery,importlib.util,sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from collections import namedtuple
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('integrado_rotas_teste',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
m.MotorIntegrado.reconhecer_autos_pelo_cabecalho=Mock(return_value=None) # Geometria nativa exercitada em teste próprio; aqui usa a rota já simulada.

m.MotorIntegrado.ha_pecas_sigilosas=lambda self:getattr(self,'acao_atual','')!='liberacao' # Pré-condição presente; filtro exercitado em teste próprio.

Box=namedtuple('Box','left top width height')
r1=dict(processo='0000001-00.0000.8.26.0000',linha=2,erro='',status='PARCIAL',codigo='939')
r2=dict(r1,processo='0000002-00.0000.8.26.0000',linha=3)

def executar(acoes):
    x=object.__new__(m.MotorIntegrado);clock=[0.];passos=[]
    x.tela_atual='desconhecida';x.autos_iniciados=False;x.autos_hwnd=None
    x.primeiro_processo=True;x.abrir_tela_inicial=True;x.acoes_integradas=acoes
    x.fase='teste';x.monitorar_pendencias=False;x.pendencias_vistas=0
    x.verificar=x.log=Mock();x.conferir_pendencia=Mock(return_value=False)
    x.etapa=lambda t:setattr(x,'fase',t)
    x.aguardar=lambda t:clock.__setitem__(0,clock[0]+t)
    def gravar(nome):passos.append((nome,x.registro_corrente['processo'],x.tela_atual))
    def tela(nome,estado):
        gravar(nome);x.tela_atual=estado
    x.pg=NS(click=Mock(),size=lambda:(1366,768))
    x.tecla=lambda t,pausa=0:(gravar(t),clock.__setitem__(0,clock[0]+pausa))
    x.observador=NS(pid_saj=42,clicar=Mock(side_effect=lambda k:gravar('fluxo')),garantir_pesquisar=Mock(),consultar_processo=Mock(side_effect=lambda r:gravar('alt+c')),verificar_foco_consulta=Mock(),selecionar_processo=Mock())
    x.abrir_digitalizacao=Mock(side_effect=lambda:tela('abrir_digital','digitalizacao'))
    x.fechar_digitalizacao=Mock(side_effect=lambda:tela('fechar_digital','principal'))
    def carregar(r):
        gravar('digitar_proximo' if x.tela_atual=='autos' else 'digitar_pdf')
        if 'transicao' in x.acoes_integradas and 'transicao' not in x.concluidas:x.executar_acao(r,x.acoes_integradas,'transicao',lambda:'sem janela de Pendências e Prazos')
    x.carregar_processo=Mock(side_effect=carregar)
    def documentos(r):
        gravar('documentos_digital');x._origem_documentos='digitalizacao';x.autos_hwnd=3;x.autos_iniciados=True;x.tela_atual='autos'
    x.preparar_documentos_na_digitalizacao=Mock(side_effect=documentos)
    x.juntar_pdf=Mock(side_effect=lambda r:gravar('pdf') or 'PDF juntado')
    x.reconhecer_pagina_autos_aberta=Mock(return_value=(3,Box(5,135,60,12))) # Reconhecimento nativo exercitado em test_pagina_autos_1421.
    x.retirar_sigilo_peticoes=Mock(side_effect=lambda r:gravar('peticoes') or 'Petições conferidas')
    x.tratar_sigilo=Mock(side_effect=lambda:gravar('decisao') or True)
    x.liberar_pecas=Mock(side_effect=lambda:gravar('liberar') or 'Peças liberadas')
    x.limpar_para_proximo=Mock(side_effect=lambda:gravar('limpar'))
    def fechar_autos():
        gravar('fechar_autos');x.autos_hwnd=None;x.autos_iniciados=False;x.autos_rotulo_relativo=None;x.tela_atual='principal'
    x.fechar_autos_para_observacao=Mock(side_effect=fechar_autos)
    def observacao(r):
        if getattr(x,'_origem_documentos',None)=='digitalizacao':
            x.fechar_digitalizacao();x.esquecer_pagina_documentos()
        elif x.autos_hwnd:x.fechar_autos_para_observacao()
        tela('observacao','fluxo');return 'Observação atualizada'
    x.mudar_observacao=Mock(side_effect=observacao)
    x.localizar=Mock(return_value=None)
    x.localizar_rotulo_processo=Mock(return_value=Box(5,135,60,12));x.saj_disponivel=Mock(return_value=True)
    gui=NS(GetForegroundWindow=lambda:1,IsWindow=lambda h:True,IsWindowVisible=lambda h:True,IsWindowEnabled=lambda h:True,
           GetWindowText=lambda h:'Visualização de Autos' if h==3 else 'Sistema de Automação da Justiça',
           EnumWindows=lambda cb,e:cb(1,e),EnumChildWindows=lambda h,cb,e:cb(3,e),
           GetParent=lambda h:2,GetClassName=lambda h:'MDIClient' if h==2 else 'TFrmAutos',
           GetAncestor=lambda h,f:1,GetWindowRect=lambda h:(0,100,1200,800),
           WindowFromPoint=lambda p:4 if p[1]>120 else 3,IsChild=lambda p,c:p==3 and c==4,
           SendMessage=Mock(),BringWindowToTop=Mock())
    mods={'win32gui':gui,'win32process':NS(GetWindowThreadProcessId=lambda h:(1,42))}
    with patch.dict(sys.modules,mods),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]),patch.object(m.principal,'gravar_historico'):
        x.processo(r1,acoes)
        x.processo(r2,acoes)
    return x,passos

for acoes in (('peticoes',),('sigilo',),('liberacao',),('transicao',),('observacao',),('juntada',),m.ACOES):
    x,passos=executar(acoes);nomes=[p[0] for p in passos]
    precisa_autos='juntada' not in acoes and (any(a in acoes for a in m.ACOES_AUTOS) or 'transicao' in acoes)
    if 'juntada' not in acoes:
        assert 'abrir_digital' not in nomes and 'digitar_pdf' not in nomes and 'pdf' not in nomes
        assert 'digitalizacao' not in m.imagens_necessarias(acoes,True)
    else:
        assert nomes.count('abrir_digital')==(2 if precisa_autos or 'observacao' in acoes else 1)
        assert nomes.count('pdf')==2 and nomes.count('digitar_pdf')==2
        assert 'digitalizacao' in m.imagens_necessarias(acoes,True)
    if precisa_autos:
        aberturas=2 if 'observacao' in acoes else 1
        assert nomes.count('fluxo')==nomes.count('alt+c')==nomes.count('f12')==aberturas
        assert nomes.index('alt+c')<nomes.index('f12')
        assert [p[1] for p in passos if p[0]=='digitar_proximo']==([] if 'observacao' in acoes else [r2['processo']])
        if 'observacao' in acoes:assert x.autos_hwnd is None and not x.autos_iniciados
        else:assert x.autos_hwnd==3 and x.autos_iniciados
    else:
        assert 'f12' not in nomes
    for nome,processo,tela in passos:
        if nome in ('peticoes','decisao','liberar','digitar_proximo'):assert tela=='autos'
        if nome in ('pdf','digitar_pdf'):assert tela=='digitalizacao'
    if acoes==m.ACOES:
        for r in (r1,r2):
            ordem=[p[0] for p in passos if p[1]==r['processo']]
            assert ordem.index('pdf')<ordem.index('peticoes')<ordem.index('decisao')<ordem.index('liberar')<ordem.index('observacao')
            assert ordem.count('limpar')==0
            assert ordem.index('liberar')<ordem.index('fechar_digital')<ordem.index('observacao')
            assert 'f12' not in ordem and 'alt+c' not in ordem
    if 'juntada' not in acoes and precisa_autos:
        assert [p[2] for p in passos if p[0]=='limpar']==['autos','autos']
    assert [p[1] for p in passos]==sorted([p[1] for p in passos]),'Concluir toda a primeira linha antes da segunda'

# O F5 pós-petições não procura mais o título da Digitalização.
assert 'obs_titulo_digital' not in m.imagens_necessarias(('peticoes',),True)
assert m.CONSULTA_FLUXO.issubset(m.imagens_necessarias(('peticoes',),True))
assert m.TEMPO_BUSCA_PENDENCIAS_INTEGRADO==2
print('PASSOU: primeira consulta Fluxo/Alt+C/F12, segunda direto em autos, PDF isolado e combinado, ordem por processo, nenhuma Digitalização sem juntada e prazo de pendências preservado.')
