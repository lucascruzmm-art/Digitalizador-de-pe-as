"""Integração simulada: escolha independente, filtro, sequência, lote e falha parcial."""
import importlib.machinery
import importlib.util
import sys
import threading
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch
from tempfile import TemporaryDirectory

base=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('integrado_peticoes_teste',str(base/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader)
m=importlib.util.module_from_spec(spec);loader.exec_module(m)
m.MotorIntegrado.aguardar_autos_prontos=Mock() # Espera nativa validada em teste próprio; aqui preserva o escopo da simulação.

m.MotorIntegrado.ha_pecas_sigilosas=Mock(return_value=True) # Pré-condição presente; filtro exercitado em teste próprio.

CNJ='0000001-00.0000.8.26.0000'
registro={'processo':CNJ,'status':'PARCIAL','observacao':'PARCIAL','codigo':'939','linha':2,'erro':''}

# A calibração aprovada é reaproveitada, e é exigida apenas para a etapa selecionada.
m.validar_calibracao_peticoes()
with TemporaryDirectory() as temp,patch.object(m.peticoes,'IMAGENS',Path(temp)):
    try:m.validar_calibracao_peticoes()
    except ValueError as exc:assert 'Calibragem' in str(exc)
    else:raise AssertionError('Referências ausentes devem bloquear antes de executar')
assert 'sigilo_lista' in m.imagens_necessarias(('peticoes',))
assert 'sigilo_cadeado' not in m.imagens_necessarias(('peticoes',))
assert 'sigilo_cadeado' in m.imagens_necessarias(('sigilo',))

# Entrada protegida sem alteração dos tempos globais; parada compartilhada.
pg=NS(PAUSE=.25,FAILSAFE=True,press=Mock(),failSafeCheck=Mock())
i=NS(pg=m.TecladoProtegido(pg),parar=threading.Event(),evento=Mock(),fase='peticoes',acoes_integradas=('peticoes',))
p=m.PeticoesIntegradas(i,registro)
assert pg.PAUSE==.25 and pg.FAILSAFE
p.pg.press('down');pg.press.assert_called_once_with('down',_pause=False)
try:p.pg.hotkey('ctrl','a')
except RuntimeError:pass
else:raise AssertionError('Ctrl+A deve continuar proibido')
with patch.object(m.principal,'gravar_historico') as historico:
    p.registrar(1,'peticao:80000','retirada salva')
    assert historico.call_args.args[0] is registro
    assert historico.call_args.args[4:] == ('peticoes','item')
i.parar.set()
try:p.verificar()
except m.principal.ParadaSolicitada:pass
else:raise AssertionError('O botão Parar deve interromper o motor de petições')

# Leitura nativa de todo o grupo, mesmo com nomes repetidos/páginas descendentes.
def item(nome,filhos=()):
    return NS(text=lambda:nome,children=lambda:list(filhos),is_expanded=lambda:True)
def ler(nomes,numero=CNJ,sem_grupo=False,vazia=False,generico=False,recolhido=False,quantidade=5):
    x=object.__new__(m.MotorIntegrado)
    x.verificar=x.etapa=x.log=Mock()
    x.pg=NS(size=lambda:(1366,768))
    cab=NS(left=0,top=180,width=200,height=20)
    x.localizar_unico=Mock(return_value=cab);x.saj_disponivel=Mock(return_value=True)
    grupo=item('Peças sigilosas',[item(n,[item('Página: 1')]) for n in nomes])
    estado={'expandido':not recolhido}
    grupo.is_expanded=lambda:estado['expandido']
    grupo.expand=Mock(side_effect=lambda:estado.__setitem__('expandido',True))
    grupo.ensure_visible=Mock()
    raiz=item(numero,[] if sem_grupo else [grupo])
    ctl=NS(handle=3,roots=lambda:[] if vazia else [raiz],rectangle=lambda:NS(left=0,top=200,right=250,bottom=700),is_visible=lambda:True,is_enabled=lambda:True)
    bruto=NS(handle=3,class_name=lambda:'TSAJTree',rectangle=ctl.rectangle,is_visible=ctl.is_visible,is_enabled=ctl.is_enabled)
    wrapper=Mock(return_value=ctl)
    mods={'pywinauto':NS(Desktop=lambda **kw:NS(from_point=lambda *a:bruto if generico else ctl)),
          'pywinauto.controls.common_controls':NS(TreeViewWrapper=wrapper),
          'win32gui':NS(GetForegroundWindow=lambda:1,GetAncestor=lambda h,f:1,SendMessage=lambda *args:quantidade),
          'win32process':NS(GetWindowThreadProcessId=lambda h:(1,42))}
    clock=[0.];x.aguardar=Mock(side_effect=lambda n:clock.__setitem__(0,clock[0]+n))
    with patch.dict(sys.modules,mods),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):
        resultado=x.ler_grupo_sigiloso_nativo(registro)
        if recolhido and not sem_grupo:
            grupo.expand.assert_called_once()
            grupo.ensure_visible.assert_called_once()
            assert estado['expandido']
        if generico:wrapper.assert_called_once_with(3)
        return resultado
assert ler(['Decisão'])==['Decisão']
assert ler(['Decisão','Petição Intermediária','Petição Intermediária'])==['Decisão','Petição Intermediária','Petição Intermediária']
assert ler([],sem_grupo=True)==[]
assert ler([])==[]
assert ler(['Decisão'],generico=True,recolhido=True)==['Decisão']
assert ler(['Decisão','Pedido de Penhora On-Line'],generico=True,recolhido=True)==['Decisão','Pedido de Penhora On-Line']
for kwargs in ({'vazia':True},{'numero':'0000002-00.0000.8.26.0000'},{'generico':True,'quantidade':0}):
    try:ler([],**kwargs)
    except RuntimeError:pass
    else:raise AssertionError('Árvore vazia/divergente não pode ser interpretada como ausência de sigilo')

# Só abre o cadastro quando há algo além de decisão. Falha não dispara etapas seguintes.
def motor(nomes,erro=False):
    x=object.__new__(m.MotorIntegrado)
    x.parar=threading.Event();x.pg=NS(FailSafeException=type('FalhaMouse',(Exception,),{}));x.evento=Mock();x.log=Mock();x.verificar=Mock()
    x.monitorar_pendencias=False;x.tela_atual='autos';x.primeiro_processo=True
    x.autos_iniciados=True;x.ativar_autos=Mock()
    x.fechar_digitalizacao=Mock(side_effect=lambda:setattr(x,'tela_atual','principal'))
    x.fase='teste';x.acoes_integradas=();x.abrir_tela_inicial=False
    passos=[]
    x.etapa=lambda t:setattr(x,'fase',t)
    x.aguardar=Mock()
    x.preparar_tela=Mock()
    x.carregar_processo=Mock(side_effect=lambda r:passos.append(('carregar',r['processo'])))
    def primeira_consulta(r):
        x.autos_iniciados=True;x.tela_atual='autos'
        x.carregar_processo(r)
    x.consultar_fluxo_e_abrir_autos=Mock(side_effect=primeira_consulta)
    x.juntar_pdf=Mock(side_effect=lambda r:passos.append(('pdf',r['processo'])) or 'PDF juntado')
    x.ler_grupo_sigiloso_nativo=Mock(return_value=nomes)
    x.localizar_rotulo_processo=Mock()
    x.tratar_sigilo=Mock(side_effect=lambda:passos.append(('decisao',x.registro_corrente['processo'])) or True)
    x.liberar_pecas=Mock(side_effect=lambda:passos.append(('liberar',x.registro_corrente['processo'])) or 'Peças liberadas')
    x.limpar_para_proximo=Mock(side_effect=lambda:passos.append(('limpar',x.registro_corrente['processo'])))
    x.mudar_observacao=Mock(side_effect=lambda r:passos.append(('observacao',r['processo'])) or 'Observação atualizada')
    class PeticaoFalsa:
        def __init__(self,integrador,r):self.registro=r;self.ativar_saj=Mock()
        def executar_no_processo_atual(self):
            passos.append(('peticoes',self.registro['processo']))
            if erro:raise RuntimeError('Falha após salvar')
        def resumo(self):return 'Petições: 4 conferidas; 2 retiradas salvas'
    return x,passos,PeticaoFalsa

for nomes in ([],['Decisão'],['Decisão - SISBAJUD','Decisão']):
    x,passos,fake=motor(nomes);x.acoes_integradas=('peticoes',)
    with patch.object(m,'PeticoesIntegradas',fake),patch.object(m.principal,'gravar_historico'):
        resultado=x.processo(registro,('peticoes',))
    assert any(p[0]=='peticoes' for p in passos)
    assert not any(p[0]=='decisao' for p in passos)
    x.ler_grupo_sigiloso_nativo.assert_not_called()

for acoes,esperados in [(('peticoes',),['carregar','peticoes','limpar']),
                         (('sigilo',),['carregar','decisao','limpar']),
                         (('peticoes','sigilo'),['carregar','peticoes','decisao','limpar']),
                         (m.ACOES,['carregar','pdf','limpar','carregar','peticoes','decisao','liberar','limpar','observacao'])]:
    x,passos,fake=motor(['Decisão','Pedido de penhora']);x.acoes_integradas=acoes
    with patch.object(m,'PeticoesIntegradas',fake),patch.object(m.principal,'gravar_historico'):
        x.processo(registro,acoes)
    assert [p[0] for p in passos]==esperados
    assert all(p[1]==CNJ for p in passos)
    if 'peticoes' not in acoes:x.ler_grupo_sigiloso_nativo.assert_not_called()

x,passos,fake=motor(['Petição'])
r2=dict(registro,processo='0000002-00.0000.8.26.0000',linha=3)
acoes=('juntada','peticoes','sigilo','liberacao','observacao')
with patch.object(m,'PeticoesIntegradas',fake),patch.object(m.principal,'gravar_historico'):
    x.executar([('a',registro),('b',r2)],acoes,False)
assert [p[1] for p in passos]==[CNJ]*9+[r2['processo']]*9
assert x.aguardar.call_args_list[0].args==(5,)
assert sum(c.args==(5,) for c in x.aguardar.call_args_list)==1,'Contagem inicial apenas uma vez por execução'

x,passos,fake=motor(['Petição'],erro=True)
with patch.object(m,'PeticoesIntegradas',fake),patch.object(m.principal,'gravar_historico'):
    try:x.executar([('a',registro),('b',r2)],acoes,False)
    except RuntimeError as exc:assert 'Lote interrompido' in str(exc)
    else:raise AssertionError('Falha da etapa deve encerrar o lote')
assert [p[0] for p in passos]==['carregar','pdf','limpar','carregar','peticoes']
assert x.concluidas==['juntada']
assert any('2 retiradas salvas' in str(c) for c in x.evento.call_args_list)
assert x.tela_atual=='cadastro_peticoes'
print('PASSOU: Cadastro sempre quando Petição marcada, escolhas independentes, ordem e mesma linha, duas linhas sem contagem extra, entrada protegida sem pausa global, histórico e falha parcial interrompem sem repetir juntada.')
