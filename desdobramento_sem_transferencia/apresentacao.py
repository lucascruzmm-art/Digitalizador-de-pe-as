"""Textos operacionais e cores compartilhados pela tela e pelo Excel."""
from decimal import Decimal

CORES={
 'NEGATIVO':('#991b1b','#fee2e2'),
 'IRRISÓRIO':('#9a3412','#ffedd5'),
 'PARCIAL':('#854d0e','#fef9c3'),
 'INTEGRAL':('#166534','#dcfce7'),
 'INTEGRAL COM EXCESSO':('#1e40af','#dbeafe'),
}
PRIORIDADE=tuple(CORES)

def categoria(ordem):
 c=ordem.get('classificacao','')
 if c=='INTEGRAL':
  try:
   if Decimal(ordem['bloqueado'])>Decimal(ordem['divida']):return 'INTEGRAL COM EXCESSO'
  except (KeyError,ValueError,ArithmeticError):pass
 return c

def cor_classificacao(texto):
 partes=[p.strip() for p in str(texto).split('/')]
 k=next((c for c in reversed(PRIORIDADE) if c in partes),None)
 return CORES.get(k)

def pendencia_curta(ordem):
 t=str(ordem.get('detalhe','')).lower()
 if 'incert' in t or 'nenhum reenvio' in t:return 'Pendente | Conferir protocolo anterior'
 if 'juiz' in t or 'ocr' in t:return 'Pendente | Juiz não identificado'
 if 'recibo' in t or 'pdf' in t:return 'Pendente | Recibo não salvo' if ordem.get('recibo_encaminhamento_confirmado') or ordem.get('operacao') else 'Pendente | PDF não salvo'
 if any(p in t for p in ('agência','agencia','depósito','deposito')):return 'Pendente | Depósito não confirmado'
 if 'conta judicial' in t:return 'Pendente | Conta judicial não confirmada'
 if ordem.get('estado')=='ERRO':return 'Pendente | Falha na execução'
 return 'Pendente | Conferir ordem'

def texto_ordem(o):
 if o.get('texto_resultado'):return o['texto_resultado']
 if o.get('cancelamentos_sem_valor') and o.get('recibo_encaminhamento_confirmado') and o.get('pdf'):
  c=categoria(o)
  return 'Resultado Salvo' if c=='NEGATIVO' else 'Resultado Salvo | Sem Desbloqueio' if c=='IRRISÓRIO' else 'Resultado Salvo | Sem Transferência'
 if o.get('recibo_recuperado') and o.get('pdf'):return 'Recibo Salvo | Pendente de conferência'
 if o.get('recibo_encaminhamento_confirmado') and o.get('pdf'):
  verbo='transferido' if o.get('operacao')=='transferencia' else 'desbloqueado'
  return 'Valor '+verbo+' | Recibo Salvo | Pendente de conferência'
 salvo=bool(o.get('pdf') or o.get('pdf_resultado'))
 if salvo and o.get('estado')=='CONCLUIDO':
  c=categoria(o)
  if c=='NEGATIVO':return 'Resultado Salvo'
  if c=='IRRISÓRIO':return 'Resultado Salvo | Sem Desbloqueio'
  if c in ('PARCIAL','INTEGRAL'):return 'Resultado Salvo | Sem Transferência'
  if c=='INTEGRAL COM EXCESSO':return 'Valor excedente | Resultado Salvo | Pendente de conferência'
 return pendencia_curta(o)

def resumir(registro):
 ordens=registro.get('ordens',[])
 registro['observacao']='/'.join(categoria(o) for o in ordens if categoria(o))
 if not ordens:
  registro.update(estado='SEM ORDENS',resultado='Nenhuma ordem encontrada');return
 concluidas=sum(o.get('estado')=='CONCLUIDO' or bool(o.get('recibo_encaminhamento_confirmado') and o.get('pdf')) for o in ordens)
 registro['estado']='ERRO' if any(o.get('estado')=='ERRO' for o in ordens) else 'CONCLUIDO' if concluidas==len(ordens) else 'AGUARDANDO'
 textos=list(dict.fromkeys(texto_ordem(o) for o in ordens))
 registro['resultado']=' / '.join(textos)
 if len(ordens)>1:registro['resultado']+=' | Concluído '+str(concluidas)+'/'+str(len(ordens))
