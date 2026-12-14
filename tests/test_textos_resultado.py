"""Textos pedidos, quantidades reais, ausências, plurais e retomadas parciais."""
import importlib.machinery,importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('textos_resultado',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
acoes=('transicao','juntada','peticoes','sigilo','liberacao')
def motor(registro, escolhidas, detalhes=None, salvas=2, desconhecidas=0, falhar_peticoes=False):
 x=object.__new__(m.MotorIntegrado);eventos=[];chamadas=[];x.peticoes_correntes=None;x.fase='teste'
 x.verificar=x.log=x.etapa=Mock();x.evento=lambda tipo,dados:eventos.append((tipo,dados))
 fontes={'transicao':'Transição de fila de trabalho encerrada — 1 pendência(s)',
         'juntada':'PDF juntado e salvo; código 939 informado',
         'peticoes':'Petições: 7 conferidas; 99 retiradas salvas; 0 sem estado identificado',
         'sigilo':'Sigilo da Decisão removido','liberacao':'Peças liberadas; gravação automática aguardada',
         'observacao':'Observação atualizada com o Status; nova pesquisa preparada'}
 fontes.update(detalhes or {})
 def fluxo(reg, selecionadas):
  x.tentadas=[];x.concluidas=[];x.resultados_acoes=[]
  for acao in acoes+('observacao',):
   if acao not in selecionadas:continue
   def executar(a=acao):
    chamadas.append(a)
    if a=='peticoes' and not fontes[a].startswith('Sem peças'):
     x.peticoes_correntes=NS(registro=reg,salvas=salvas,nao_identificadas=desconhecidas)
     if falhar_peticoes:raise RuntimeError('falha depois de salvar algumas petições')
    return fontes[a]
   x.executar_acao(reg,selecionadas,acao,executar)
  return 'Concluído: detalhe técnico | Tela limpa'
 x.processo_integrado=Mock(side_effect=fluxo)
 with patch.object(m.principal,'gravar_historico') as historico:
  try:resultado=x.processo(registro,escolhidas)
  except RuntimeError:
   if not falhar_peticoes:raise
   resultado=None
 return x,resultado,eventos,chamadas
reg={'_iid_lote':'1','processo':'1500001-00.2026.8.26.0090'}
x,r,eventos,chamadas=motor(reg,acoes)
assert r=='Concluído: 1 documento juntado | 1 Pendência de Transição de Fila fechada | 2 petições com sigilo removido | 1 decisão com sigilo removido | Todas as peças liberadas',r
assert chamadas==list(acoes),'A apresentação não muda a ordem de execução'
assert 'Tela limpa' not in r and '939' not in r
for acao,texto in [('juntada','1 documento juntado'),('transicao','1 Pendência de Transição de Fila fechada'),('peticoes','1 petição com sigilo removido'),('sigilo','1 decisão com sigilo removido'),('liberacao','todas as peças liberadas')]:
 assert motor(reg,(acao,),salvas=1)[1]=='Concluído: '+texto
assert motor(reg,('transicao',),{'transicao':'Transição de fila de trabalho encerrada — 3 pendência(s)'})[1]=='Concluído: 3 Pendências de Transição de Fila fechadas'
assert motor(reg,('peticoes',),salvas=12)[1]=='Concluído: 12 petições com sigilo removido'
for acao,detalhe,esperado in [('transicao','sem janela de Pendências e Prazos','Não havia pendência de transição de fila'),('transicao','sem pendência de alteração de fila','Não havia pendência de transição de fila'),('peticoes','Sem peças sigilosas; Cadastro dispensado','sem petições sigilosas'),('sigilo','sem decisão sigilosa','sem decisão sigilosa'),('liberacao','sem peças ag. liberação','sem peças aguardando liberação')]:
 assert motor(reg,(acao,),{acao:detalhe},salvas=0)[1]=='Concluído: '+esperado
assert motor(reg,('peticoes',),salvas=0)[1]=='Concluído: sem petições sigilosas'
r=motor(reg,('peticoes',),salvas=0,desconhecidas=3)[1]
assert r=='Concluído: 0 petições com sigilo removido',r
# Uma falha após duas retiradas salvas não perde nem duplica a quantidade.
p=m.LoteRetomavel(['1'],('sessao',),('peticoes',))
x,r,eventos,_=motor(reg,('peticoes',),salvas=2,falhar_peticoes=True)
assert r is None
for tipo,dados in eventos:p.registrar(tipo,dados)
assert p.resumos['1']['peticoes']['quantidade']==2 and not p.concluidas.get('1')
retomada=dict(reg,_retomada_resumos=p.resumos['1'])
x,r,eventos,_=motor(retomada,('peticoes',),salvas=3)
assert r=='Concluído: 5 petições com sigilo removido',r
for tipo,dados in eventos:p.registrar(tipo,dados)
assert p.resumos['1']['peticoes']['quantidade']==5
retomada=dict(reg,_retomada_resumos=p.resumos['1'],_retomada_concluidas=('peticoes',))
x,r,eventos,chamadas=motor(retomada,('peticoes',),salvas=99)
assert r=='Concluído: 5 petições com sigilo removido' and not chamadas
# Zero novas retiradas numa retomada conserva as anteriores já salvas.
x,r,_,_=motor(dict(reg,_retomada_resumos={'peticoes':{'quantidade':2,'nao_identificadas':0}}),('peticoes',),{'peticoes':'Sem peças sigilosas; Cadastro dispensado'})
assert r=='Concluído: 2 petições com sigilo removido'
print('PASSOU: exemplo completo, singular/plural, pendências reais, petições salvas sem contar conferidas, ausências, indeterminação e 2+3 retiradas em retomadas sem duplicação.')

assert motor(reg,('peticoes',),salvas=2,desconhecidas=5)[1]=='Concluído: 2 petições com sigilo removido'

assert m.resultado_erro(('peticoes','sigilo','liberacao'),[])=='Erro! Ações concluídas: nenhuma | Não concluídas: Retirar sigilo: Petição, Retirar sigilo: Decisão, Liberar peças'
assert m.resultado_erro(('peticoes','sigilo','liberacao'),['peticoes'])=='Erro! Ações concluídas: Retirar sigilo: Petição | Não concluídas: Retirar sigilo: Decisão, Liberar peças'
assert m.resultado_erro(('liberacao',),['liberacao'])=='Erro! Ações concluídas: Liberar peças | Não concluídas: nenhuma'
