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
 def adicionar(el):
  if el.is_visible() and not any(el.evaluate('(a,b)=>a===b',v.element_handle()) for v in alvos):alvos.append(el)
 # O rótulo Material e o input do mesmo campo têm uma relação estrutural mesmo
 # quando aria-labelledby/for apontam para IDs reutilizados na página/overlay.
 for label in escopo.get_by_text(rotulo).all():
  if not label.is_visible():continue
  hosts=label.locator('xpath=ancestor-or-self::*[self::mat-form-field or contains(concat(" ",normalize-space(@class)," ")," mat-form-field ") or contains(concat(" ",normalize-space(@class)," ")," mat-mdc-form-field ")][1]')
  for host in hosts.all():
   for el in host.locator('input:not([type="password"]),select,textarea').all():adicionar(el)
 if alvos:return alvos
 for busca in (escopo.get_by_label(rotulo),escopo.get_by_placeholder(rotulo)):
  for el in busca.all():adicionar(el)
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

def estado_campo(el):
 return el.evaluate('e=>({tag:e.tagName,id:e.id,tipo:e.type,nome:e.name,placeholder:e.getAttribute("placeholder"),maximo:e.maxLength,valor:e.type==="password"?null:e.value,readonly:e.readOnly,desabilitado:e.disabled,classes_campo:e.closest("mat-form-field,.mat-form-field,.mat-mdc-form-field")?.className,classes_formulario:e.closest("form")?.className})')

def vincular_minuta_salva(page,plano,url_origem):
 prova=plano.get('confirmacao_deposito')
 if not prova:return
 if __package__:from . import motor as consulta
 else:import motor as consulta
 consulta.conferir_identidade(page,plano['processo'],plano['protocolo'])
 u=urlsplit(page.url);v=urlsplit(url_origem)
 if (prova.get('url')!=url_origem or prova.get('assinatura')!=plano.get('assinatura') or prova.get('processo')!=plano.get('processo') or prova.get('protocolo')!=plano.get('protocolo') or prova.get('agencia')!=AGENCIA_DEPOSITO or prova.get('modal_confirmado') is not True or u.scheme!=v.scheme or u.scheme!='https' or u.hostname!=v.hostname or u.hostname!='sisbajud.cnj.jus.br' or not re.fullmatch(r'/ordem-judicial/[^/]+/(?:desdobrar|detalhar)/?',u.path)):
  raise erro('Confirmação do depósito não corresponde à minuta salva.')
 prova.setdefault('url_deposito',url_origem);prova['url']=page.url


def preencher(campos,cancelar,consulta):
 if not campos:raise erro('Campo Agência para depósito não localizado na janela.')
 if len(campos)!=1:raise erro('Mais de um campo de agência na janela; nenhum preenchimento realizado.')
 el=campos[0];consulta.conferir_parada(cancelar);passos=[]
 def registrar(etapa):passos.append(dict(etapa=etapa,campo=estado_campo(el)))
 def conferir_estavel(prazo=2):
  fim=time.monotonic()+prazo;desde=None
  while time.monotonic()<fim:
   consulta.conferir_parada(cancelar)
   if valor_campo(el)==AGENCIA_DEPOSITO:
    if desde is None:desde=time.monotonic()
    if time.monotonic()-desde>=.25:return True
   else:desde=None
   el.page.wait_for_timeout(75)
  return False
 try:
  registrar('antes')
  if not el.is_enabled() or el.evaluate('e=>!!e.readOnly'):
   if valor_campo(el)!=AGENCIA_DEPOSITO:raise erro('Dados para depósito bloqueados com valor diferente de 1897.')
   return
  if el.evaluate('e=>e.tagName.toLowerCase()')=='select':
   op=el.locator('option').filter(has_text=re.compile('^'+AGENCIA_DEPOSITO+'$'))
   if op.count()!=1:raise erro('Depósito 1897 não disponível de forma única.')
   el.select_option(value=op.get_attribute('value'))
   if valor_campo(el)!=AGENCIA_DEPOSITO:raise erro('Agência para depósito não permaneceu em 1897.')
   return
  for tentativa in range(2):
   consulta.conferir_parada(cancelar)
   consulta.clicar_estavel(el.page,el,'Campo Agência para depósito',cancelar)
   atual=el.input_value()
   if len(atual)>32:raise erro('Conteúdo inesperado no campo de agência; nenhum texto foi apagado.')
   el.press('End')
   for _ in range(len(atual)):consulta.conferir_parada(cancelar);el.press('Backspace')
   if el.input_value():raise erro('Não foi possível limpar o campo de agência pelo teclado.')
   for digito in AGENCIA_DEPOSITO:
    consulta.conferir_parada(cancelar);el.press_sequentially(digito,delay=80)
   registrar('digitado_'+str(tentativa+1))
   if not conferir_estavel():continue
   el.press('Tab');registrar('apos_tab_'+str(tentativa+1))
   if conferir_estavel():return
  raise erro('Agência para depósito não permaneceu em 1897 após digitação e saída do campo.')
 except Exception as exc:
  exc.detalhes_deposito=dict(etapa='preencher_agencia',passos=passos)
  raise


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
  if time.monotonic()>=fim:
   falha=erro('Confirmar dados para depósito permanece desabilitado pelo Sisbajud.')
   falha.detalhes_deposito=dict(etapa='aguardar_confirmar',campos=[estado_campo(c) for c in (agencias or contas)])
   raise falha
  page.wait_for_timeout(100)
 consulta.conferir_parada(cancelar);antes_confirmar();confirmar.click(timeout=10000)
 modal.wait_for(state='hidden',timeout=20000)
 if tipo_agencia:
  if not all(plano.get(k) for k in ('processo','protocolo','assinatura')):raise erro('Ordem não identificada para confirmar agência de depósito.')
  consulta.conferir_identidade(page,plano['processo'],plano['protocolo'])
  # Confirmar pode salvar a minuta ou apenas registrar o depósito. Neste último
  # caso Salvar permanece ativo e será acionado uma única vez pelo fluxo normal.
  limite=time.monotonic()+10
  while time.monotonic()<limite:
   consulta.conferir_parada(cancelar)
   ativos=[e for e in page.get_by_role('button',name='Protocolar',exact=True).all() if e.is_visible() and e.is_enabled()]
   if len(ativos)==1:break
   salvar=[e for e in page.get_by_role('button',name='Salvar',exact=True).all() if e.is_visible() and e.is_enabled()]
   if time.monotonic()>=limite-5 and len(salvar)==1 and not consulta.carregando(page):break
   page.wait_for_timeout(100)
  else:raise erro('Nem Salvar nem Protocolar ficou disponível após confirmar a agência.')
  plano['confirmacao_deposito']=dict(agencia=AGENCIA_DEPOSITO,processo=plano['processo'],protocolo=plano['protocolo'],assinatura=plano['assinatura'],url=page.url,modal_confirmado=True)
 conferir_conta_salva(page,plano)
 etapa('Agência para depósito confirmada: 1897' if tipo_agencia else 'Dados para depósito confirmados: 1897')


def confirmar_deposito_reaberto(page,plano,cancelar,log,antes_confirmar):
 if __package__:from . import motor as consulta
 else:import motor as consulta
 validar_plano(plano);modal=modal_deposito(page)
 if modal is None:raise erro('Janela de depósito reaberta não localizada.')
 limite=time.monotonic()+5;campos=[]
 while time.monotonic()<limite:
  consulta.conferir_parada(cancelar);campos=campos_rotulados(modal,ROTULO_AGENCIA)
  if len(campos)==1 and valor_campo(campos[0])==AGENCIA_DEPOSITO:break
  page.wait_for_timeout(100)
 if len(campos)!=1 or valor_campo(campos[0])!=AGENCIA_DEPOSITO:raise erro('Janela de depósito reaberta sem agência 1897 confirmada; nenhum clique enviado.')
 consulta.conferir_identidade(page,plano['processo'],plano['protocolo'])
 confirmar=consulta.unico(modal.get_by_role('button',name='Confirmar',exact=True),'Confirmar depósito reaberto')
 limite=time.monotonic()+10
 while not confirmar.is_enabled():
  consulta.conferir_parada(cancelar)
  if time.monotonic()>=limite:raise erro('Confirmar depósito reaberto permanece desabilitado pelo Sisbajud.')
  page.wait_for_timeout(100)
 consulta.conferir_parada(cancelar);antes_confirmar()
 log('Janela de depósito reaberta com agência 1897; confirmando sem redigitar.')
 confirmar.click(timeout=10000);modal.wait_for(state='hidden',timeout=20000)
 consulta.conferir_identidade(page,plano['processo'],plano['protocolo'])
 anterior=plano.get('confirmacao_deposito') or {}
 plano['confirmacao_deposito']=dict(agencia=AGENCIA_DEPOSITO,processo=plano['processo'],protocolo=plano['protocolo'],assinatura=plano['assinatura'],url=page.url,modal_confirmado=True,confirmacoes=int(anterior.get('confirmacoes',1))+1)


def aguardar_apos_salvar(page,cancelar):
 if __package__:from . import motor as consulta
 else:import motor as consulta
 limite=time.monotonic()+20;desde_salvar=None
 while time.monotonic()<limite:
  consulta.conferir_parada(cancelar)
  if modal_deposito(page) is not None:return 'deposito'
  protocolo=[b for b in page.get_by_role('button',name='Protocolar',exact=True).all() if b.is_visible() and b.is_enabled()]
  if len(protocolo)==1:return 'protocolar'
  if len(protocolo)>1:raise erro('Mais de um Protocolar habilitado; nenhum clique realizado.')
  salvar=[b for b in page.get_by_role('button',name='Salvar',exact=True).all() if b.is_visible() and b.is_enabled()]
  if len(salvar)==1 and not consulta.carregando(page):
   if desde_salvar is None:desde_salvar=time.monotonic()
   if time.monotonic()-desde_salvar>=3:return 'salvar'
  else:desde_salvar=None
  page.wait_for_timeout(100)
 raise erro('Protocolar não ficou ativo após salvar/confirmar o depósito.')


def salvar_ate_protocolar(page,plano,diario,cancelar,log):
 if __package__:from . import motor as consulta
 else:import motor as consulta
 validar_plano(plano);tentativas=0;url_antes_salvar=page.url;estado=None
 def registrar():diario.gravar(plano,'SALVAMENTO_SOLICITADO')
 while True:
  consulta.conferir_parada(cancelar);consulta.conferir_identidade(page,plano['processo'],plano['protocolo'])
  if modal_deposito(page) is not None:
   confirmar_deposito_reaberto(page,plano,cancelar,log,registrar)
   estado=aguardar_apos_salvar(page,cancelar)
   if estado=='protocolar':continue
   if estado=='deposito':raise erro('Depósito reabriu inesperadamente após confirmar; nenhum clique repetido.')
  ativos=[b for b in page.get_by_role('button',name='Protocolar',exact=True).all() if b.is_visible() and b.is_enabled()]
  if len(ativos)==1:
   if plano.get('confirmacao_deposito') and not prova_valida(page,plano):vincular_minuta_salva(page,plano,url_antes_salvar)
   conferir_conta_salva(page,plano);return
  if len(ativos)>1:raise erro('Mais de um Protocolar habilitado; nenhum clique realizado.')
  if tentativas>=2:raise erro('Protocolar continua indisponível após os dois passos de Salvar; conferir a ordem.')
  salvar=consulta.unico(page.get_by_role('button',name='Salvar',exact=True),'Salvar transferência')
  if not salvar.is_enabled():raise erro('Salvar e Protocolar indisponíveis; transferência não será reenviada.')
  conferir_conta_salva(page,plano)
  url_antes_salvar=page.url;consulta.conferir_parada(cancelar);registrar()
  tentativas+=1;log('Salvar transferência'+(' novamente, pois Protocolar não está ativo.' if tentativas==2 else '.'))
  salvar.click(timeout=10000);estado=aguardar_apos_salvar(page,cancelar)
