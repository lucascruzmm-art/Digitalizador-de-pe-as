"""Erros reais separados da anotação; fila de repetição preservada."""
import importlib.machinery,importlib.util,sys,threading
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_ignorar',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
p=m.LoteRetomavel(['1','2','3','4'],('assinatura',),('liberacao',))
p.registrar('linha',('1','Concluído: OK'));p.registrar('linha',('2','Erro na decisão'))
p.registrar('checkpoint_acao',('2','peticoes',True));p.registrar('linha',('3','Interrompido pelo usuário'))
assert p.somente_erros(['1','2','3','4'])==['2']
assert p.pendentes(['1','2','3','4'])==['2','3','4']
p.registrar('linha',('2','Em execução'));p.registrar('linha',('2','Interrompido pelo usuário'))
assert p.somente_erros(['1','2','3','4'])==['2'] # Continua passível de retentar.
p.registrar('linha',('2','Concluído: OK'));assert not p.somente_erros(['1','2','3','4'])
p.registrar('linha',('4','Erro na etapa liberar'));assert not p.somente_erros(['1','2','3'])
# A preparação filtra somente erros, não o conteúdo editável de Resultado.
a=object.__new__(m.AplicativoVersao11);a.lote_retomavel=p;a.conferencia=('assinatura',);a.assinatura_conferencia=Mock(return_value=('assinatura',))
a.registros={iid:dict(processo=iid*20,linha=int(iid)+1,erro='',resultado='Erro escrito manualmente') for iid in ('1','2','3','4')}
tarefas,_=a.preparar_tarefas_interface(True,'erros',('liberacao',));assert [i for i,_ in tarefas]==['4']
print('PASSOU: somente erros reais, sucessos e linhas não iniciadas excluídos; checkpoints preservados. Recuperação limitada exercitada em test_saj_continuidade.py.')
