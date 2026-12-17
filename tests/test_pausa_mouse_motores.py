"""Pausa na consulta de dois motores de desdobramento; guarda a linha concluída."""
from pathlib import Path
from unittest.mock import Mock,patch
from contextlib import ExitStack
import sys,tempfile,copy,itertools
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b/'desdobramento_sem_transferencia/tests'))
import test_pausa_entre_processos as f
from controle_execucao import SinalExecucao
for flags in itertools.product((False,True),repeat=3):
 if not any(flags):continue
 resultado,transferir,desbloquear=flags
 for financeiro in (False,True):
  if not financeiro and (transferir or desbloquear):continue
  rows=[f.registro(f.P1,2),f.registro(f.P2,3)];s=SinalExecucao();s.iniciar([(r['processo'],r['processo']) for r in rows]);chamadas=[];eventos=[]
  def consultar(*args):
   chamadas.append(args[1])
   if len(chamadas)==2:s.interromper('EMERGENCIA');f.m.conferir_parada(s.is_set)
   return []
  with tempfile.TemporaryDirectory() as tmp,ExitStack() as stack:
   for nome,kw in [('preparar_pagina',{}),('consultar',{'side_effect':consultar}),('coletar_ordens',{'return_value':[]}),('conferir_periodo_ordens',{}),('recuperar',{}),('limpar',{})]:stack.enter_context(patch.object(f.m,nome,**kw))
   kwargs=dict(periodo=('',''),cancelar=s.is_set,evento=lambda k,v:eventos.append((k,copy.deepcopy(v))))
   if financeiro:
    r=f.d.executar_com_pagina(Mock(),rows,tmp,estado_base=Path(tmp)/'diario',desbloquear=desbloquear,transferir=transferir,exportar_resultado=resultado,encaminhar_aprovacao=True,**kwargs)
   else:r=f.m.executar_com_pagina(Mock(),rows,tmp,**kwargs)
   dados=[v for k,v in eventos if k=='linhas'][-1]
   assert r['motivo'].startswith('PAUSADO') and r['pesquisados']==1,(flags,financeiro,r)
   assert dados[0]['estado']=='SEM ORDENS' and dados[1]['estado']=='PAUSADO'
   assert s.finalizar(False)=='PAUSADO' and s.pendentes()==((f.P2,f.P2),)
   chamadas.clear();s.iniciar([(f.P2,f.P2)])
   kwargs.update(processos={f.P2})
   if financeiro:
    r=f.d.executar_com_pagina(Mock(),dados,tmp,estado_base=Path(tmp)/'diario',desbloquear=desbloquear,transferir=transferir,exportar_resultado=resultado,encaminhar_aprovacao=True,**kwargs)
   else:r=f.m.executar_com_pagina(Mock(),dados,tmp,**kwargs)
   assert chamadas==[f.P2] and r['motivo']=='CONCLUIDO'
print('PASSOU: emergência pausa durante a segunda consulta em sete combinações de desdobramento e no resultado avulso; preserva primeira linha, não marca pausa como erro e retoma só a segunda.')
