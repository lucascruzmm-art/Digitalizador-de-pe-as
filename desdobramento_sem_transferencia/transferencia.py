"""Depósito judicial: agência 1897, confirmação no modal e retomada do protocolo."""
import re,time
from urllib.parse import urlsplit
AGENCIA_DEPOSITO='1897'
# Chave anterior mantida para ler os planos/diários já existentes.
CONTA_JUDICIAL=AGENCIA_DEPOSITO
ROTULO_CONTA=re.compile(r'^(?:(?:N[uú]mero|N[º°.]?)\s*(?:da\s*)?)?Conta\s+judicial\s*[:*]?$',re.I)
ROTULO_AGENCIA=re.compile(r'^Ag[eê]ncia\s+para\s+dep[oó]sito\s*[:*]?$',re.I)
ROTULO=ROTULO_CONTA
TITULO=re.compile(r'Dados\s+para\s+Dep[oó]sito\s+Judicial(?:\s*\(Transfer[eê]ncia\))?',re.I)

def erro(texto):
 if __package__:from .desbloqueio import ConferenciaNecessaria
 else:from desbloqueio import ConferenciaNecessaria
 return ConferenciaNecessaria(texto)

def campos_rotulados(escopo,rotulo):
 alvos=[]
 for busca in (escopo.get_by_label(rotulo),escopo.get_by_placeholder(rotulo)):
  for el in busca.all():
   if el.is_visible() and not any(el.evaluate('(a,b)=>a===b',v.element_handle()) for v in alvos):alvos.append(el)
 return alvos

def modal_deposito(page):
 candidatos=[]
 for el in page.locator('mat-dialog-container,[role="dialog"]').all():
  if el.is_visible() and (TITULO.search(el.inner_text()) or campos_rotulados(el,ROTULO_CONTA)):
   candidatos.append(el)
 # Um mat-dialog-container pode estar dentro de um wrapper role=dialog.
 folhas=[e for e in candidatos if not any(e.evaluate('(a,b)=>a!==b&&a.contains(b)',outro.element_handle()) for outro in candidatos)]
 if len(folhas)>1:raise erro('Mais de uma janela de depósito judicial; nenhum clique realizado.')
 return folhas[0] if folhas else None

def campos_conta(page):
 modal=modal_deposito(page)
 return campos_rotulados(modal,ROTULO_AGENCIA)+campos_rotulados(modal,ROTULO_CONTA) if modal else campos_rotulados(page,ROTULO_CONTA)

def valor_campo(el):
 if el.evaluate('e=>e.tagName.toLowerCase()')=='select':return el.locator('option:checked').inner_text().strip()
 return el.input_value().strip()

def validar_plano(plano):
 if plano.get('conta_judicial')!=AGENCIA_DEPOSITO or plano.get('agencia_deposito',AGENCIA_DEPOSITO)!=AGENCIA_DEPOSITO:raise erro('Agência para depósito divergente de 1897.')

def prova_valida(page,plano):
 prova=plano.get('confirmacao_deposito') or {}
 if not all(plano.get(k) for k in ('processo','protocolo','assinatura')):return False
 u=urlsplit(page.url);v=urlsplit(prova.get('url',''))
 return (prova.get('agencia')==AGENCIA_DEPOSITO and prova.get('assinatura')==plano['assinatura'] and
         prova.get('processo')==plano['processo'] and prova.get('protocolo')==plano['protocolo'] and
         u.scheme==v.scheme=='https' and u.hostname==v.hostname=='sisbajud.cnj.jus.br' and
         u.path.split('/')[:3]==v.path.split('/')[:3] and prova.get('modal_confirmado') is True)

def conferir_conta_salva(page,plano):
 validar_plano(plano)
 campos=campos_conta(page)
 if campos:
  if all(valor_campo(el)==AGENCIA_DEPOSITO for el in campos):return
  raise erro('Dados para depósito não confirmados em todos os campos.')
 texto=page.locator('body').inner_text()
 valores=re.findall(r'(?:Ag[eê]ncia\s+para\s+dep[oó]sito|(?:N[uú]mero\s+da\s+)?Conta\s+judicial)\s*[:*]?\s*(\d[\d. -]*)',texto,re.I)
 if valores:
  if all(re.sub(r'\s','',v).strip()==AGENCIA_DEPOSITO for v in valores):return
  raise erro('Resumo salvo apresenta dados de depósito diferentes de 1897.')
 # A tela após Confirmar pode não repetir a agência. Usa a confirmação efetivamente
 # observada nesta mesma ordem, vinculada à assinatura e preservada no diário.
 if prova_valida(page,plano):return
 raise erro('Dados para depósito judicial 1897 não confirmados; conferir a ordem.')

def preencher(campos,cancelar,consulta):
 if not campos:raise erro('Campo Agência para depósito não localizado na janela.')
 if len(campos)!=1:raise erro('Mais de um campo de agência na janela; nenhum preenchimento realizado.')
 el=campos[0];consulta.conferir_parada(cancelar)
 if valor_campo(el)!=AGENCIA_DEPOSITO:
  if not el.is_enabled() or el.evaluate('e=>!!e.readOnly'):raise erro('Dados para depósito bloqueados com valor diferente de 1897.')
  if el.evaluate('e=>e.tagName.toLowerCase()')=='select':
   op=el.locator('option').filter(has_text=re.compile('^'+AGENCIA_DEPOSITO+'$'))
   if op.count()!=1:raise erro('Depósito 1897 não disponível de forma única.')
   el.select_option(value=op.get_attribute('value'))
  else:el.fill(AGENCIA_DEPOSITO);el.press('Tab')
 if valor_campo(el)!=AGENCIA_DEPOSITO:raise erro('Agência para depósito não permaneceu em 1897.')

def preparar_conta_judicial(page,plano,cancelar,etapa,antes_confirmar=lambda:None):
 if __package__:from . import motor as consulta
 else:import motor as consulta
 validar_plano(plano);consulta.conferir_parada(cancelar);modal=modal_deposito(page)
 # Compatibilidade com os campos diretos já suportados; não interpreta agência
 # de outras partes da página como sendo o destino da transferência.
 diretos=campos_rotulados(page,ROTULO_CONTA) if modal is None else []
 if diretos:
  for el in diretos:preencher([el],cancelar,consulta)
  conferir_conta_salva(page,plano);etapa('Dados para depósito confirmados: 1897');return
 if modal is None:
  ativos=[el for el in page.get_by_role('button',name=re.compile(r'^Informar\s+Dep[oó]sito\s+Judicial$',re.I)).all() if el.is_visible() and el.is_enabled()]
  if len(ativos)!=1:raise erro('Campo da conta judicial não localizado; transferência não será enviada.')
  ativos[0].click(timeout=10000);fim=time.monotonic()+5
  while time.monotonic()<fim:
   consulta.conferir_parada(cancelar);modal=modal_deposito(page)
   if modal is not None:break
   page.wait_for_timeout(100)
 if modal is None:raise erro('Janela Dados para Depósito Judicial não identificada.')
 agencias=[];contas=[];fim=time.monotonic()+5
 while time.monotonic()<fim:
  consulta.conferir_parada(cancelar);agencias=campos_rotulados(modal,ROTULO_AGENCIA);contas=campos_rotulados(modal,ROTULO_CONTA)
  if agencias or contas:break
  page.wait_for_timeout(100)
 tipo_agencia=bool(agencias)
 preencher(agencias or contas,cancelar,consulta)
 confirmar=consulta.unico(modal.get_by_role('button',name='Confirmar',exact=True),'Confirmar dados para depósito')
 fim=time.monotonic()+10
 while not confirmar.is_enabled():
  consulta.conferir_parada(cancelar)
  if time.monotonic()>=fim:raise erro('Confirmar dados para depósito permanece desabilitado pelo Sisbajud.')
  page.wait_for_timeout(100)
 consulta.conferir_parada(cancelar);antes_confirmar();confirmar.click(timeout=10000)
 modal.wait_for(state='hidden',timeout=20000)
 if tipo_agencia:
  if not all(plano.get(k) for k in ('processo','protocolo','assinatura')):raise erro('Ordem não identificada para confirmar agência de depósito.')
  consulta.conferir_identidade(page,plano['processo'],plano['protocolo'])
  protocolo=page.get_by_role('button',name='Protocolar',exact=True)
  protocolo.wait_for(state='visible',timeout=20000)
  protocolo=consulta.unico(protocolo,'Protocolar após depósito')
  fim=time.monotonic()+10
  while not protocolo.is_enabled():
   consulta.conferir_parada(cancelar)
   if time.monotonic()>=fim:raise erro('Protocolar não foi habilitado após confirmar a agência.')
   page.wait_for_timeout(100)
  plano['confirmacao_deposito']=dict(agencia=AGENCIA_DEPOSITO,processo=plano['processo'],protocolo=plano['protocolo'],assinatura=plano['assinatura'],url=page.url,modal_confirmado=True)
 conferir_conta_salva(page,plano)
 etapa('Agência para depósito confirmada: 1897' if tipo_agencia else 'Dados para depósito confirmados: 1897')
