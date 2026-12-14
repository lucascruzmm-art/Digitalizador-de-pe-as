import sys,tempfile,threading
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
from contextlib import contextmanager
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import servico as s
from openpyxl import load_workbook
from dados import Diario,chave
from motor import Conferencia
class Portal:
 def __init__(self,*args,**kw):self.fase='Preencher documento'
 def mapear(self,*args):pass
@contextmanager
def playwright():yield NS(chromium=NS(connect_over_cdp=Mock(return_value=object())))
registros=[dict(linha=i+2,values=['Juiz Exemplo','150000'+str(i+1)+'-00.2026.8.26.0090','Exequente','Executado','52998224725','100,00'],erro='inválido' if i==1 else '',resultado='Pronto') for i in range(4)]
with tempfile.TemporaryDirectory() as d:
 eventos=[];page=NS(goto=Mock())
 def processar(p,r,c,diario):
  if r['linha']==4:raise Conferencia('erro contornável senha-exemplo')
  return dict(resultado='Concluído: teste de lote',protocolo='1234567',pdf='')
 config=dict(pasta=d,endereco='http://127.0.0.1:9223',vara='76834',natureza='Execução fiscal')
 with patch.object(s,'sync_playwright',playwright),patch.object(s,'verificar_conexao',side_effect=lambda e:e),patch.object(s,'escolher_pagina',return_value=page),patch.object(s,'Portal',Portal),patch.object(s,'processar',processar):
  modo,dados,m=s.executar(registros,config,'senha-exemplo',lambda:False,lambda:False,lambda t,d:eventos.append((t,d)))
  assert modo=='CONCLUIDO' and dados[-1]['resultado'].startswith('Concluído')
  assert dados[1]['resultado'].startswith('Erro') and dados[2]['resultado'].startswith('Erro')
  assert 'senha-exemplo' not in str(eventos)
  w=load_workbook(Path(d)/'RESULTADO.xlsx');assert dict(w['Resumo da execução'].values)['Processos finalizados']==4;w.close()
  modo,dados,m=s.executar(registros,config,'',lambda:False,lambda:True,lambda *a:None)
  assert modo=='PAUSADO'
  modo,dados,m=s.executar(dados,config,'',lambda:False,lambda:False,lambda *a:None,True,m)
  assert modo=='CONCLUIDO'
 assert not list(Path(d).glob('*.csv'))
 # Documento e processo com/sem pontuação identificam a mesma entrada.
 a=registros[0];b=dict(a,values=list(a['values']));b['values'][1]=''.join(x for x in b['values'][1] if x.isdigit());b['values'][5]='100.00'
 assert chave(a,config)==chave(b,config)
 diario=Diario(Path(d)/'journal');diario.registrar('a','MINUTA_SALVA',processo='exemplo');assert Diario(Path(d)/'journal').atual['a']['estado']=='MINUTA_SALVA'
print('PASSOU: lote segue após erro/não apto, senha removida dos resultados, relatório XLSX e métricas, pausa/continuação, chave estável e histórico durável.')
