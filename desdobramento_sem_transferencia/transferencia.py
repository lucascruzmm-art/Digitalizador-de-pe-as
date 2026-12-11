"""Conta judicial de transferência: preenchimento pelo rótulo e prova antes do envio."""
import re,time
CONTA_JUDICIAL='1897'
ROTULO=re.compile(r'^(?:(?:N[uú]mero|N[º°.]?)\s*(?:da\s*)?)?Conta\s+judicial\s*[:*]?$',re.I)

def campos_conta(page):
 alvos=[]
 for busca in (page.get_by_label(ROTULO),page.get_by_placeholder(ROTULO)):
  for el in busca.all():
   if el.is_visible() and not any(el.evaluate('(a,b)=>a===b',v.element_handle()) for v in alvos):alvos.append(el)
 return alvos

def valor_campo(el):
 if el.evaluate('e=>e.tagName.toLowerCase()')=='select':return el.locator('option:checked').inner_text().strip()
 return el.input_value().strip()

def conferir_conta_salva(page,plano):
 if __package__:from .desbloqueio import ConferenciaNecessaria
 else:from desbloqueio import ConferenciaNecessaria
 if plano.get('conta_judicial')!=CONTA_JUDICIAL:raise ConferenciaNecessaria('Conta judicial divergente de 1897.')
 campos=campos_conta(page)
 if campos:
  if all(valor_campo(el)==CONTA_JUDICIAL for el in campos):return
  raise ConferenciaNecessaria('Conta judicial não confirmada em todos os campos.')
 texto=page.locator('body').inner_text()
 valores=re.findall(r'(?:N[uú]mero\s+da\s+)?Conta\s+judicial\s*[:*]?\s*(\d[\d. -]*)',texto,re.I)
 if valores and all(re.sub(r'\s','',v).strip()==CONTA_JUDICIAL for v in valores):return
 raise ConferenciaNecessaria('Resumo salvo não confirma conta judicial 1897; conferir a ordem.')

def preparar_conta_judicial(page,plano,cancelar,etapa):
 if __package__:from . import motor as consulta;from .desbloqueio import ConferenciaNecessaria
 else:import motor as consulta;from desbloqueio import ConferenciaNecessaria
 if plano.get('conta_judicial')!=CONTA_JUDICIAL:raise ConferenciaNecessaria('Conta judicial de transferência inválida.')
 consulta.conferir_parada(cancelar);campos=campos_conta(page);modal=None
 if not campos:
  botoes=page.get_by_role('button',name=re.compile(r'^Informar\s+Dep[oó]sito\s+Judicial$',re.I))
  ativos=[el for el in botoes.all() if el.is_visible() and el.is_enabled()]
  if len(ativos)!=1:raise ConferenciaNecessaria('Campo da conta judicial não localizado; transferência não será enviada.')
  ativos[0].click(timeout=10000)
  modais=page.locator('mat-dialog-container,[role="dialog"]')
  fim=time.monotonic()+5
  while time.monotonic()<fim:
   consulta.conferir_parada(cancelar)
   visiveis=[m for m in modais.all() if m.is_visible() and m.get_by_label(ROTULO).count()]
   # Componentes Material podem ter role dialog no próprio host: deduplicar identidade.
   if visiveis:modal=visiveis[0];break
   page.wait_for_timeout(100)
  if modal is None:raise ConferenciaNecessaria('Janela da conta judicial não identificada.')
  campos=campos_conta(page)
 if not campos:raise ConferenciaNecessaria('Conta judicial sem campo acessível.')
 for el in campos:
  consulta.conferir_parada(cancelar)
  if valor_campo(el)==CONTA_JUDICIAL:continue
  if not el.is_enabled() or el.evaluate('e=>!!e.readOnly'):
   if valor_campo(el)!=CONTA_JUDICIAL:raise ConferenciaNecessaria('Conta judicial bloqueada com valor diferente de 1897.')
   continue
  if el.evaluate('e=>e.tagName.toLowerCase()')=='select':
   op=el.locator('option').filter(has_text=re.compile('^'+CONTA_JUDICIAL+'$'))
   if op.count()!=1:raise ConferenciaNecessaria('Conta judicial 1897 não disponível de forma única.')
   el.select_option(value=op.get_attribute('value'))
  else:
   el.fill(CONTA_JUDICIAL);el.press('Tab')
  if valor_campo(el)!=CONTA_JUDICIAL:raise ConferenciaNecessaria('Conta judicial não permaneceu em 1897.')
 if modal is not None:
  salvar=modal.get_by_role('button',name=re.compile(r'^(Confirmar|Salvar|Aplicar|Incluir)$',re.I))
  consulta.unico(salvar,'Confirmar conta judicial').click(timeout=10000)
  modal.wait_for(state='hidden',timeout=10000)
 conferir_conta_salva(page,plano)
 etapa('Conta judicial confirmada: '+CONTA_JUDICIAL)
