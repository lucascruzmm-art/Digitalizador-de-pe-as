"""Trava do Windows e diário persistente não permitem reenvio ou identidade alterada."""
import json,sys,tempfile
from pathlib import Path
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b))
from desdobramento_sem_transferencia.desbloqueio import diario_exclusivo,Diario,assinatura,ConferenciaNecessaria
with tempfile.TemporaryDirectory() as temp:
 plano=dict(processo='1500001-00.2026.8.26.0090',protocolo='20260080000001',juiz='MARIA HELENA EXEMPLO',bloqueado='1.30',contas=[dict(id='b1',executado='EMPRESA EXEMPLO 00.000.000/0001-00',banco='BANCO EXEMPLO')]);plano['assinatura']=assinatura(plano)
 with diario_exclusivo(temp) as d:
  bloqueado=False
  try:
   with diario_exclusivo(temp):pass
  except ConferenciaNecessaria:bloqueado=True
  assert bloqueado
  d.gravar(plano,'PROTOCOLO_SOLICITADO')
 with diario_exclusivo(temp) as d:
  assert d.obter(plano['processo'],plano['protocolo'])['estado']=='PROTOCOLO_SOLICITADO'
  d.dados[plano['processo']+'|'+plano['protocolo']]['plano']['juiz']='OUTRO JUIZ'
  bloqueado=False
  try:d.obter(plano['processo'],plano['protocolo'])
  except ConferenciaNecessaria:bloqueado=True
  assert bloqueado
print('PASSOU: trava nativa, diário após reinício, etapa incerta preservada e plano alterado bloqueado.')
