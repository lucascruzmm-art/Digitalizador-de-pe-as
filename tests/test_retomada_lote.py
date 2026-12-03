"""Retomada preserva checkpoints, ignora sucesso e exclui tempo parado."""
import importlib.machinery, importlib.util
from pathlib import Path
from unittest.mock import Mock, patch
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('retomada_teste',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
p=m.LoteRetomavel(['a','b','c'],('assinatura',),('juntada','liberacao'))
p.registrar('linha',('a','Concluído: OK'))
p.registrar('checkpoint_acao',('b','juntada',False))
p.registrar('checkpoint_acao',('b','juntada',True))
p.registrar('linha',('b','Erro na etapa liberar'))
assert p.pendentes(['a','b','c'])==['b','c']
assert p.pendentes(['a','c'])==['c']
assert p.concluidas['b']=={'juntada'}
x=m.MetricasExecucao();x.iniciar(100)
x.registrar('linha',('a','Concluído: OK'),110)
x.registrar('linha',('b','Erro na etapa liberar'),120)
x.encerrar(140);assert x.valores(300)==(40,1,1,40)
x.retomar(300);x.registrar('linha',('b','Em execução'),301)
x.registrar('linha',('b','Concluído: OK'),310);x.encerrar(320)
assert x.valores(999)==(60,2,0,30)
x.retomar(1000);x.encerrar(1010);assert x.valores(2000)==(70,2,0,35)
x.iniciar(2000);assert x.valores(2001)==(1,0,0,None)
# A juntada já concluída não chama o procedimento ou grava outra tentativa.
a=object.__new__(m.MotorIntegrado);a.verificar=Mock();a.log=Mock();a.concluidas=[];a.resultados_acoes=[]
f=Mock();r={'_iid_lote':'b','_retomada_concluidas':('juntada',)}
with patch.object(m.MotorPrincipalAprovado,'executar_acao') as aprovado:
 a.executar_acao(r,('juntada','liberacao'),'juntada',f)
 aprovado.assert_not_called();f.assert_not_called()
assert a.concluidas==['juntada']
# Se a ação terminou mas o histórico falhou, ainda publica o checkpoint.
a.evento=Mock();r={'_iid_lote':'b'}
def historico_falha(*args):
 a.concluidas.append('liberacao')
 raise OSError('histórico indisponível')
with patch.object(m.MotorPrincipalAprovado,'executar_acao',side_effect=historico_falha):
 try:a.executar_acao(r,('liberacao',),'liberacao',f)
 except OSError:pass
 else:raise AssertionError('Erro precisa chegar ao motor')
a.evento.assert_any_call('checkpoint_acao',('b','liberacao',True))
print('PASSOU: ordem, exclusão, checkpoints de ação, juntada preservada, erro de histórico, tempo acumulado sem pausa e reinício separado.')
# Preparação da retomada: histórico de PDF concluído não exclui a linha.
from types import SimpleNamespace as NS
a=object.__new__(m.AplicativoVersao11)
a.lote_retomavel=p;a.conferencia=('assinatura',);a.assinatura_conferencia=Mock(return_value=('assinatura',));a.root=None
a.registros={iid:dict(linha=i,processo=str(i)*20,status='PARCIAL',codigo='939',erro='') for i,iid in enumerate(('a','b','c'),1)}
a.tabela=NS(get_children=lambda:('a','b','c'),selection=lambda:('b',),set=Mock())
with patch.object(m.principal,'ler_historico',return_value={'2'*20}),patch.object(m.principal.messagebox,'askyesno') as confirmar:
 tarefas,_=a.preparar_tarefas_interface(True,True,('juntada','liberacao'))
 assert [iid for iid,_ in tarefas]==['b','c']
 assert tarefas[0][1]['_retomada_concluidas']==('juntada',)
 confirmar.assert_not_called()
p.concluidas['b'].clear()
with patch.object(m.principal,'ler_historico',return_value={'2'*20}),patch.object(m.principal.messagebox,'askyesno',return_value=False) as confirmar:
 assert a.preparar_tarefas_interface(True,True,('juntada','liberacao')) is None
 confirmar.assert_called_once()
a.assinatura_conferencia.return_value=('alterada',)
try:a.preparar_tarefas_interface(True,True,('juntada','liberacao'))
except ValueError:pass
else:raise AssertionError('Configuração alterada não pode retomar outro lote')
print('PASSOU: retomada inclui PDF concluído sem duplicar, tentativa incerta mantém proteção e assinatura divergente bloqueia.')
