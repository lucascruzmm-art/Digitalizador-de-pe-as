"""Encaminhamento de irrisórios para aprovação final humana e diário contra reenvio."""
from playwright.sync_api import TimeoutError as PlaywrightTimeout
import base64,copy,hashlib,io,json,os,re,time
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from decimal import Decimal
from datetime import datetime
from urllib.parse import urlsplit
from pypdf import PdfReader
if __package__:
 from . import motor as consulta
 from .regras import dinheiro,normalizar,periodo_valido,validar_filtro_periodo
 from .ocr_juiz import chave_nome,nome_exato
 from .planilhas import exportar_excel,salvar_estado
else:
 import motor as consulta
 from regras import dinheiro,normalizar,periodo_valido,validar_filtro_periodo
 from ocr_juiz import chave_nome,nome_exato
 from planilhas import exportar_excel,salvar_estado

_OPCOES=ContextVar('desdobramento_opcoes',default=None)

def opcoes():
 return _OPCOES.get() or dict(desbloquear=True,transferir=False,juizes=None)

def escopo(valores):
 if __package__:from .funcoes import decidir
 else:from funcoes import decidir
 return decidir(valores,resultado=opcoes().get('resultado',False),desbloquear=opcoes()['desbloquear'],transferir=opcoes()['transferir'])


def valores_do_plano(plano):
 """Históricos antigos de irrisórios não gravavam a classificação."""
 valores={k:plano.get(k,'') for k in ('classificacao','bloqueado','divida')}
 if not valores['classificacao']:
  total=Decimal(valores['bloqueado'])
  if total==0:valores['classificacao']='NEGATIVO'
  elif 0<total<Decimal('150'):valores['classificacao']='IRRISÓRIO'
  elif valores['divida']:valores['classificacao']='PARCIAL' if total<Decimal(valores['divida']) else 'INTEGRAL'
 return valores


def operacao_elegivel(valores):
 decisao=escopo(valores)
 return decisao if decisao in ('desbloqueio','transferencia') else None


class ConferenciaNecessaria(RuntimeError):pass
class DiarioInconsistente(ConferenciaNecessaria):pass


def diretorio_estado():
 return Path(os.environ.get('LOCALAPPDATA',str(Path.home()/'.config')))/'RoboSisbajudDesbloqueio'


@contextmanager
def trava_exclusiva(pasta):
 pasta=Path(pasta);pasta.mkdir(parents=True,exist_ok=True)
 with (pasta/'execucao.lock').open('a+b') as f:
  f.seek(0,2)
  if f.tell()==0:f.write(b'0');f.flush()
  f.seek(0)
  if os.name=='nt':
   import msvcrt
   try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
   except OSError as exc:raise ConferenciaNecessaria('Já existe um desbloqueio em execução neste perfil.') from exc
  else:
   import fcntl
   try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
   except OSError as exc:raise ConferenciaNecessaria('Já existe um desbloqueio em execução neste perfil.') from exc
  try:yield
  finally:
   if os.name=='nt':
    f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
   else:fcntl.flock(f,fcntl.LOCK_UN)


@contextmanager
def diario_exclusivo(pasta,nome_arquivo='ordens.json'):
 with trava_exclusiva(pasta):yield Diario(Path(pasta)/nome_arquivo)


HISTORICO_CONTROLE='HISTORICO_DESDOBRAMENTO.json'

@contextmanager
def historico_execucao(pasta_base,estado_base=None):
 if estado_base is not None:
  # Caminho explícito preservado para integrações que já o utilizam.
  with diario_exclusivo(estado_base) as diario:yield diario
 else:
  # Mantém a trava global do perfil. O arquivo antigo não é usado como fonte
  # de conclusão nesta nova rodada de testes autorizada pelo operador.
  with trava_exclusiva(diretorio_estado()):
   with diario_exclusivo(Path(pasta_base),HISTORICO_CONTROLE) as diario:
    if not diario.caminho.exists():
     try:salvar_estado(diario.caminho,{})
     except OSError as exc:raise DiarioInconsistente('Não foi possível criar o histórico de controle na pasta de resultados.') from exc
    yield diario


class Diario:
 def __init__(self,caminho):
  self.caminho=Path(caminho)
  try:self.dados=json.loads(self.caminho.read_text(encoding='utf-8'))
  except FileNotFoundError:self.dados={}
  except (ValueError,OSError) as exc:raise DiarioInconsistente('Diário de desbloqueios ilegível; confira antes de continuar.') from exc
  if not isinstance(self.dados,dict):raise DiarioInconsistente('Formato do diário de desbloqueios não reconhecido.')
 def obter(self,processo,protocolo):
  registro=self.dados.get(processo+'|'+protocolo)
  if registro:
   try:
    plano=registro['plano']
    if plano['processo']!=processo or plano['protocolo']!=protocolo or plano['assinatura']!=assinatura(plano):raise ValueError('Identidade ou assinatura divergente')
   except (KeyError,TypeError,ValueError) as exc:raise DiarioInconsistente('Registro de desbloqueio inconsistente; conferir manualmente.') from exc
  return registro
 def gravar(self,plano,estado,**extra):
  chave=plano['processo']+'|'+plano['protocolo']
  valor=dict(self.dados.get(chave,{}));valor.update(plano=copy.deepcopy(plano),estado=estado,data_hora=datetime.now().isoformat(timespec='seconds'),**extra)
  self.dados[chave]=valor
  try:salvar_estado(self.caminho,self.dados)
  except OSError as exc:raise DiarioInconsistente('Não foi possível gravar o diário antes de continuar.') from exc


def extrair_juiz(texto):
 nome=re.split(r'\(?\s*protocol(?:ad[oa]|izad[oa])\s+por\b',texto,flags=re.I)[0].strip(' \n\t:()')
 nome=re.split(r'\n\s*(?:Ordem sigilosa|Tribunal|Vara\s*/\s*Ju[ií]zo|Tipo\s*/\s*Natureza|N[uú]mero do|Data\s*/\s*hora|Protocolo de bloqueio|Repeti[cç][aã]o programada)\s*[:?]',nome,flags=re.I)[0]
 nome=' '.join(nome.split());partes=nome.split()
 if len(partes)<2 or len(nome)>180 or any(not re.fullmatch(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*\.?",parte,re.UNICODE) for parte in partes):
  raise ConferenciaNecessaria('Nome completo do juiz não foi identificado no cabeçalho.')
 return nome


def juiz_texto_cabecalho(texto):
 """Alternativa por texto renderizado: independe de tags/tabelas usadas no cabeçalho."""
 titulo=re.search(r'Dados da Ordem Judicial de (?:Desdobramento de )?Bloqueio de Valores',texto,re.I)
 if not titulo:return []
 cabecalho=texto[titulo.end():]
 cabecalho=re.split(r'Juiz\s+Solicitante\s*\*|Valor bloqueado\s*\(',cabecalho,maxsplit=1,flags=re.I)[0]
 rotulos=r'(?:Situa[cç][aã]o da Solicita[cç][aã]o|N[uú]mero do Protocolo|Data\s*/\s*hora|N[uú]mero do Processo|Tribunal|Vara\s*/\s*Ju[ií]zo|Tipo\s*/\s*Natureza|CPF\s*/\s*CNPJ|Nome do Autor|Ordem sigilosa|Protocolo de bloqueio|Repeti[cç][aã]o programada|Juiz Solicitante)'
 nomes=[]
 for m in re.finditer(r'Juiz\s+Solicitante\s*:',cabecalho,re.I):
  valor=re.split(rotulos,cabecalho[m.end():],maxsplit=1,flags=re.I)[0].strip()
  if valor:nomes.append(valor)
 return nomes


def juiz_cabecalho(page):
 """Lê o rótulo nos metadados, sem confundir a tabela ou o campo editável."""
 fim=time.monotonic()+3
 while True:
  valores=page.evaluate(r'''()=>{
   const norm=s=>(s||'').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toUpperCase().replace(/[^A-Z0-9]/g,'');
   const visivel=e=>e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden';
   const titulos=[...document.querySelectorAll('h1,h2,h3,h4,legend,mat-card-title,span,div')].filter(e=>visivel(e)&&/^DADOSDAORDEMJUDICIALDE(?:DESDOBRAMENTODE)?BLOQUEIODEVALORES$/.test(norm(e.innerText)));
   const grupos=[];
   for(const titulo of titulos){
    let p=titulo.parentElement;
    for(let i=0;p&&i<8;i++,p=p.parentElement){
     const t=norm(p.innerText);
     if(t.includes('JUIZSOLICITANTE')&&t.includes('NUMERODOPROTOCOLO')&&t.includes('NUMERODOPROCESSO')){grupos.push(p);break;}
    }
   }
   const escopos=[...new Set(grupos.length?grupos:[document.body])];
   const ignorar=e=>e.closest('table,mat-table,[role="table"],mat-expansion-panel,.mat-expansion-panel,mat-form-field,.mat-form-field,.mat-mdc-form-field');
   const outros=['TRIBUNAL','VARAJUIZO','JUIZSOLICITANTE','NUMERODOPROCESSO','NUMERODOPROTOCOLO','DATAHORADOPROTOCOLAMENTO','TIPONATUREZADAACAO','NOMEDOAUTOREXEQUENTEDAACAO','ORDEMSIGILOSA','PROTOCOLODEBLOQUEIOAGENDADO','REPETICAOPROGRAMADA','CPFCNPJDOAUTOREXEQUENTEDAACAO'];
   const achados=[];
   for(const grupo of escopos){
    for(const e of grupo.querySelectorAll('label,b,strong,span,div,p,small,h4,h5,h6,dt,dd')){
     if(!visivel(e)||ignorar(e))continue;
     const proprio=e.innerText||'';
     if(norm(proprio)!=='JUIZSOLICITANTE'){
      // Há versões do site com rótulo e nome como texto do mesmo DIV.
      if(/^\s*Juiz\s+Solicitante\s*:\s*\S/i.test(proprio)&&!e.querySelector('input,textarea,select'))achados.push(proprio.replace(/^\s*Juiz\s+Solicitante\s*:\s*/i,''));
      continue;
     }
     if(proprio.includes('*'))continue;
     const vinculado=e.getAttribute('for')&&document.getElementById(e.getAttribute('for'));
     if(vinculado&&vinculado.matches('input,textarea,select')){
      if(vinculado.readOnly&&vinculado.type!=='password')achados.push(vinculado.value||'');
      continue;
     }
     if(e.parentElement&&[...e.parentElement.children].some(x=>x.matches('input:not([readonly]):not([disabled]),textarea,select')))continue;
     const partes=[];
     // nextSibling inclui texto solto e BR; nextElementSibling sozinho os perdia.
     for(let no=e.nextSibling,i=0;no&&i<16;no=no.nextSibling,i++){
      if(no.nodeType===Node.ELEMENT_NODE){
       if(!visivel(no)||no.matches('input,textarea,select')||ignorar(no))continue;
       const t=no.innerText||'';
       if(outros.some(rotulo=>norm(t).startsWith(rotulo)))break;
       partes.push(no.tagName==='BR'?'\n':t);
      }else if(no.nodeType===Node.TEXT_NODE)partes.push(no.textContent||'');
     }
     if(partes.join('').trim())achados.push(partes.join(' ').trim());
     // Fallback local para label/valor dentro do mesmo bloco, sem tabelas/campos.
     const pai=e.parentElement;
     if(pai&&!pai.querySelector('input,textarea,select,table,mat-table,[role="table"]')){
      const t=pai.innerText||'',pos=t.indexOf(e.innerText);
      if(pos>=0){const valor=t.slice(pos+e.innerText.length).trim();if(valor)achados.push(valor);}
     }
    }
   }
   return [...new Set(achados)];}''')
  # O cabeçalho pode usar tags ou tabelas distintas das fixtures de navegador.
  valores+=juiz_texto_cabecalho(page.locator('body').inner_text())
  nomes=set()
  for valor in valores:
   try:nomes.add(extrair_juiz(valor))
   except ConferenciaNecessaria:continue  # Um candidato vazio/colateral não invalida o cabeçalho correto.
  if len(nomes)==1:return nomes.pop()
  if len(nomes)>1:raise ConferenciaNecessaria('Há nomes de juiz divergentes nos metadados; confira o cabeçalho.')
  if time.monotonic()>=fim:raise ConferenciaNecessaria('Juiz solicitante do cabeçalho não identificado; nenhum desbloqueio foi enviado.')
  page.wait_for_timeout(100)


def abrir_respostas(page,cancelar,incluir_nao_respostas=False):
 # Examina o conteúdo já presente, inclusive o de painéis recolhidos; cinza não é clicado.
 for _ in range(300):
  consulta.conferir_parada(cancelar)
  estado=page.evaluate(r'''incluir=>{
   const painel='mat-expansion-panel,.mat-expansion-panel';
   const verde=linha=>{
 const limite=linha.closest('mat-expansion-panel,.mat-expansion-panel');
 const celulas=[...linha.querySelectorAll('td,mat-cell,[role="cell"]')];
 return (celulas.length?celulas:[linha]).some(celula=>{
  const camadas=[];
  for(let e=celula;e&&e!==limite;e=e.parentElement){
   const m=getComputedStyle(e).backgroundColor.match(/^rgba?\(([^)]+)\)$/);
   if(!m)continue;
   const v=m[1].trim().split(/[,\s/]+/).filter(Boolean).map(x=>x.endsWith('%')?parseFloat(x)/100:parseFloat(x));
   const [r,g,b,a=1]=v;if([r,g,b,a].every(Number.isFinite)&&a>0)camadas.push([r,g,b,a]);
  }
  let cor=[255,255,255];
  for(const [r,g,b,a] of camadas.reverse())cor=[r*a+cor[0]*(1-a),g*a+cor[1]*(1-a),b*a+cor[2]*(1-a)];
  return cor[1]>150&&cor[1]>cor[0]+6&&cor[1]>cor[2]+6;
 });
 };
   for(const h of document.querySelectorAll('mat-expansion-panel-header[aria-expanded="false"],.mat-expansion-panel-header[aria-expanded="false"]')){
    if(!h.getClientRects().length)continue;
    const p=h.closest(painel);if(!p)continue;
    const id=p.id||h.getAttribute('aria-controls')||p.querySelector(':scope > .mat-expansion-panel-content[id],:scope > [role="region"][id]')?.id;
    const partes=[...p.querySelectorAll(painel)].filter(e=>e!==p);
    const linhas=[...p.querySelectorAll('tbody tr,mat-row,[role="row"]')].filter(e=>e.closest(painel)===p&&e.querySelector('td,mat-cell,[role="cell"]'));
    const abrir=partes.length>0||(/Valor bloqueado/i.test(h.innerText))||(linhas.length&&(verde(linhas.at(-1))||(incluir&&/\(98\)\s*N[aã]o[\s-]*Resposta/i.test(linhas.at(-1).textContent))));
    if(abrir)return {abrir:id||'',sem_id:!id};
    if(!linhas.length)return {desconhecido:true};
   }
   return {};
  }''',incluir_nao_respostas)
  if estado.get('desconhecido'):raise ConferenciaNecessaria('Painel recolhido sem resposta disponível para conferir a cor; abra-o manualmente e retome. Nenhum desbloqueio enviado.')
  if estado.get('sem_id'):raise ConferenciaNecessaria('Painel de respostas sem identidade estável.')
  if not estado.get('abrir'):return
  p=painel_por_id(page,estado['abrir'])
  cabecalho=p.locator(':scope > mat-expansion-panel-header,:scope > .mat-expansion-panel-header')
  consulta.clicar_estavel(page,consulta.unico(cabecalho,'Cabeçalho de resposta verde'),'Painel de respostas com bloqueio',cancelar)
  page.wait_for_timeout(100)
 raise ConferenciaNecessaria('Não foi possível conferir todos os painéis bancários.')


def painel_por_id(page,ident):
 alvos=page.locator('[id="'+ident.replace('"','\\"')+'"]').all()
 if len(alvos)!=1:raise ConferenciaNecessaria('Painel da instituição sem identidade única; nenhum clique realizado.')
 # O ID pode pertencer ao corpo recolhido do Material. Resolve seu painel
 # antes de exigir visibilidade; somente o cabeçalho/painel será clicado.
 alvo=alvos[0]
 if alvo.evaluate('el=>el.matches("mat-expansion-panel,.mat-expansion-panel")'):return consulta.unico(alvo,'Painel da instituição')
 pai=alvo.locator('xpath=ancestor::*[self::mat-expansion-panel or contains(concat(" ",normalize-space(@class)," ")," mat-expansion-panel ")][1]')
 return consulta.unico(pai,'Painel da instituição pelo conteúdo')


def campo_acao(painel):
 """Suporta Material antigo (listbox) e atual, dentro do painel verde revisado."""
 host=painel.element_handle()
 nome=re.compile(r'^A[cç][aã]o\s*:?\s*$',re.I)
 estrategias=[painel.get_by_role('combobox',name=nome),painel.get_by_role('listbox',name=nome)]
 campos=painel.locator('mat-form-field,.mat-form-field,.mat-mdc-form-field').filter(has=painel.get_by_text(nome))
 estrategias.append(campos.locator('mat-select,select,[role="combobox"],[role="listbox"]'))
 for alvo in estrategias:
  visiveis=[el for el in alvo.all() if el.is_visible() and el.evaluate('(e,p)=>e.closest("mat-expansion-panel,.mat-expansion-panel")===p',host)]
  if len(visiveis)>1:raise ConferenciaNecessaria('Mais de um campo Ação no painel da conta; nenhum clique realizado.')
  if len(visiveis)==1:return visiveis[0]
 # Aceita apenas um host de seleção no próprio painel, sem escolher pela posição.
 seletores='mat-select,select,[role="combobox"],[role="listbox"],button[aria-haspopup="listbox"]'
 candidatos=[]
 for el in painel.locator(seletores).all():
  if not el.is_visible():continue
  pertence=el.evaluate(r'''(e,p)=>{
   if(e.closest('mat-expansion-panel,.mat-expansion-panel')!==p)return false;
   const pai=e.parentElement?.closest('mat-select,select,[role="combobox"],[role="listbox"],button[aria-haspopup="listbox"]');
   if(pai&&p.contains(pai))return false;
   const rotulo=(e.getAttribute('aria-label')||e.getAttribute('placeholder')||'').trim();
   return !rotulo||/^A[cç][aã]o\s*:?$/i.test(rotulo);
  }''',host)
  if pertence:candidatos.append(el)
 if len(candidatos)!=1:raise ConferenciaNecessaria('Ação da conta bancária: encontrados '+str(len(candidatos))+' controles compatíveis no painel verde. Nenhum clique realizado.')
 return candidatos[0]


def contas_da_ordem(page):
 """Localiza os painéis verdes com Ação; a classificação usa somente o total do cabeçalho."""
 brutos=page.evaluate(r'''()=>{
 const saida=[];
 const verde=linha=>{
 const limite=linha.closest('mat-expansion-panel,.mat-expansion-panel');
 const celulas=[...linha.querySelectorAll('td,mat-cell,[role="cell"]')];
 return (celulas.length?celulas:[linha]).some(celula=>{
  const camadas=[];
  for(let e=celula;e&&e!==limite;e=e.parentElement){
   const m=getComputedStyle(e).backgroundColor.match(/^rgba?\(([^)]+)\)$/);
   if(!m)continue;
   const v=m[1].trim().split(/[,\s/]+/).filter(Boolean).map(x=>x.endsWith('%')?parseFloat(x)/100:parseFloat(x));
   const [r,g,b,a=1]=v;if([r,g,b,a].every(Number.isFinite)&&a>0)camadas.push([r,g,b,a]);
  }
  let cor=[255,255,255];
  for(const [r,g,b,a] of camadas.reverse())cor=[r*a+cor[0]*(1-a),g*a+cor[1]*(1-a),b*a+cor[2]*(1-a)];
  return cor[1]>150&&cor[1]>cor[0]+6&&cor[1]>cor[2]+6;
 });
 };
 for(const t of document.querySelectorAll('table,mat-table,[role="table"]')){
  if(!t.getClientRects().length)continue;
  const linhas=Array.from(t.querySelectorAll('tbody tr,mat-row,[role="row"]')).filter(e=>e.querySelectorAll('td,mat-cell,[role="cell"]').length);
  if(!linhas.length||!verde(linhas.at(-1)))continue;
  const p=t.closest('mat-expansion-panel,.mat-expansion-panel');if(!p)throw Error('Painel bancário não identificado');
  let header=Array.from(p.children).find(e=>e.matches('mat-expansion-panel-header,.mat-expansion-panel-header'));
  if(!header)throw Error('Cabeçalho bancário não identificado');
  const id=p.id||header.getAttribute('aria-controls')||p.querySelector(':scope > .mat-expansion-panel-content[id],:scope > [role="region"][id]')?.id;if(!id)throw Error('Painel bancário sem identidade estável');
  let dono=p.parentElement;let executado='';
  while(dono){
   if(dono.matches('mat-expansion-panel,.mat-expansion-panel')){let eh=Array.from(dono.children).find(e=>e.matches('mat-expansion-panel-header,.mat-expansion-panel-header'));if(eh){executado=eh.innerText.trim();break;}}
   dono=dono.parentElement;
  }
  saida.push({id,banco:header.innerText.trim(),executado});
 }
 return saida;}''')
 vistos=set();contas=[]
 for c in brutos:
  if c['id'] in vistos:raise ConferenciaNecessaria('Mais de uma tabela verde no mesmo painel; conferir manualmente.')
  vistos.add(c['id'])
  if not c['executado'] or not re.search(r'\d',c['executado']):raise ConferenciaNecessaria('Executado da instituição não identificado.')
  painel=painel_por_id(page,c['id'])
  acao=campo_acao(painel)
  if not acao.is_enabled():raise ConferenciaNecessaria('Ação indisponível em instituição com bloqueio verde.')
  contas.append(dict(id=c['id'],banco=' '.join(c['banco'].split()),executado=' '.join(c['executado'].split())))
 return contas


def assinatura(plano):
 # IDs Angular podem mudar ao navegar; o consentimento corresponde às partes, contas e valores.
 dados={k:plano[k] for k in ('processo','protocolo','juiz','bloqueado')}
 if plano.get('assinatura_juiz_normalizada'):dados['juiz']=chave_nome(plano['juiz'])
 if plano.get('operacao')=='transferencia':dados.update(operacao='transferencia',conta_judicial=plano['conta_judicial'],divida=plano['divida'])
 if plano.get('operacao')=='cancelamento_nao_respostas':dados['operacao']='cancelamento_nao_respostas'
 if plano.get('nao_respostas'):dados['nao_respostas']=[{k:c[k] for k in ('banco','executado')} for c in plano['nao_respostas']]
 dados['contas']=[{k:c[k] for k in ('banco','executado')} for c in plano['contas']]
 return hashlib.sha256(json.dumps(dados,ensure_ascii=False,sort_keys=True).encode()).hexdigest()


def planos_equivalentes(a,b):
 a=copy.deepcopy(a);b=copy.deepcopy(b);a['assinatura_juiz_normalizada']=True;b['assinatura_juiz_normalizada']=True
 return assinatura(a)==assinatura(b)


def valores_do_cabecalho(page,cancelar):
 """Somente o total superior; não consulta a coluna Valor nem saldos individuais."""
 fim=time.monotonic()+15;anterior=None;desde=None
 while time.monotonic()<fim:
  consulta.conferir_parada(cancelar);consulta.aviso_limite(page)
  if consulta.carregando(page):page.wait_for_timeout(100);continue
  texto=page.locator('body').inner_text()
  totais=re.findall(r'Valor bloqueado\s*\(bloqueio original e reitera[cç][oõ]es\)\s*:?\s*(?:R\$\s*)?(-?'+consulta.MOEDA+r')',texto,re.I)
  if len(totais)>1:raise ConferenciaNecessaria('Mais de um total de cabeçalho na ordem; conferir os executados manualmente antes de desbloquear.')
  if totais:
   total=dinheiro(totais[0])
   if total<0:raise ConferenciaNecessaria('Total do cabeçalho negativo; conferir manualmente.')
   if total!=anterior:anterior=total;desde=time.monotonic()
   elif desde is not None and time.monotonic()-desde>=.6:
    categoria='NEGATIVO' if total==0 else 'IRRISÓRIO' if total<Decimal('150') else ''
    return dict(bloqueado=str(total),divida='',classificacao=categoria,detalhe='')
  page.wait_for_timeout(100)
 raise ConferenciaNecessaria('O total do cabeçalho não foi identificado e estabilizado; nada será desbloqueado.')


def juiz_da_ordem(page,contas,cancelar=lambda:False,etapa=lambda t:None):
 """Identifica na ordem um nome completo do cadastro local."""
 if __package__:from .ocr_juiz import ler_juiz_ocr
 else:from ocr_juiz import ler_juiz_ocr
 try:return ler_juiz_ocr(page,nomes=opcoes()['juizes'],cancelar=cancelar,relatar=etapa)
 except RuntimeError as exc:
  erro=ConferenciaNecessaria('Leitura OCR do juiz: '+str(exc));erro.detalhes_ocr=getattr(exc,'detalhes_ocr',None);raise erro from exc


def criar_plano(page,processo,protocolo,cancelar,etapa=lambda t:None):
 consulta.conferir_identidade(page,processo,protocolo)
 valores=valores_do_cabecalho(page,cancelar) if opcoes()['desbloquear'] or opcoes()['transferir'] else consulta.ler_valores_da_ordem(page,cancelar,etapa)
 etapa('Total do cabeçalho: R$ '+valores['bloqueado']+' | Classificação: '+(valores['classificacao'] or 'NÃO IRRISÓRIO'))
 if not valores['classificacao']:
  try:
   abrir_respostas(page,cancelar)
   valores=consulta.aguardar_valores(page,cancelar,segundos=3)
  except Exception as exc:exc.valores_ordem=copy.deepcopy(valores);raise
 decisao=escopo(valores)
 if decisao in ('excesso','ignorar','resultado'):return None,valores
 if __package__:from . import nao_respostas
 else:import nao_respostas
 nao_respondidas=nao_respostas.listar(page)
 operacao=operacao_elegivel(valores)
 if decisao=='negativo' and nao_respondidas:operacao=nao_respostas.OPERACAO
 if not operacao:return None,valores
 try:
  abrir_respostas(page,cancelar,incluir_nao_respostas=True)
  contas=contas_da_ordem(page) if operacao!=nao_respostas.OPERACAO else []
  nao_respondidas=nao_respostas.listar(page)
  etapa('Contas verdes identificadas: '+str(len(contas)))
  if not contas and operacao!=nao_respostas.OPERACAO:raise ConferenciaNecessaria('Total positivo elegível, mas nenhuma conta verde selecionável foi identificada. Conferir a página; o robô não avançará como concluído.')
  etapa('Identificar juiz da ordem com o cadastro local e OCR.')
  plano=dict(assinatura_juiz_normalizada=True,processo=processo,protocolo=protocolo,juiz=juiz_da_ordem(page,contas,cancelar,etapa),bloqueado=valores['bloqueado'],contas=contas,url=page.url)
  if nao_respondidas:plano['nao_respostas']=nao_respondidas
  plano.update(operacao=operacao,divida=valores.get('divida',''),classificacao=valores['classificacao'])
  if operacao=='transferencia':plano['conta_judicial']='1897'
  plano['assinatura']=assinatura(plano)
  return plano,valores
 except Exception as exc:
  exc.valores_ordem=copy.deepcopy(valores);raise


def selecionar_desbloqueios(page,plano,cancelar,etapa=lambda t:None,diario=None):
 transferencia=plano.get('operacao')=='transferencia'
 rotulo='Transferir valor' if transferencia else 'Desbloquear valor'
 campo_rotulo='Valor a transferir' if transferencia else 'Valor a desbloquear'
 juiz=page.get_by_label(re.compile(r'^Juiz Solicitante\s*\*?$',re.I))
 if not juiz.count():juiz=page.get_by_placeholder(re.compile(r'^Juiz Solicitante\s*\*?$',re.I))
 juiz=consulta.unico(juiz,'Campo Juiz Solicitante')
 etapa('Selecionar juiz solicitante: '+plano['juiz'])
 # Confirma o nome no campo como no fluxo manual; Salvar continua sendo um clique separado.
 juiz.fill(plano['juiz'])
 # Autocomplete do Sisbajud: selecionar o nome exato quando a opção aparecer.
 limite=time.monotonic()+3;opcoes=[]
 while time.monotonic()<limite:
  consulta.conferir_parada(cancelar)
  opcoes=[e for e in page.get_by_role('option').all() if e.is_visible() and chave_nome(e.inner_text())==chave_nome(plano['juiz'])]
  if opcoes:
   exatas=[e for e in opcoes if nome_exato(e.inner_text())==nome_exato(plano['juiz'])]
   if exatas:opcoes=exatas
   break
  page.wait_for_timeout(100)
 if len(opcoes)>1:raise ConferenciaNecessaria('Mais de uma sugestão corresponde ao nome do juiz; conferir antes de selecionar.')
 if not opcoes:raise ConferenciaNecessaria('Sisbajud não apresentou sugestão única com o nome completo lido na ordem; registrar para conferência.')
 opcoes[0].click(timeout=10000)
 juiz.press('Tab')
 if chave_nome(juiz.input_value())!=chave_nome(plano['juiz']):raise ConferenciaNecessaria('Juiz não confirmado no campo.')
 etapa('Juiz selecionado. Preparando cancelamento das não-respostas.' if plano.get('operacao')=='cancelamento_nao_respostas' else 'Juiz selecionado. Preparando '+rotulo+' nas contas verdes.')
 for conta in plano['contas']:
  consulta.conferir_parada(cancelar)
  etapa('Selecionar '+rotulo+' no campo Ação: '+conta['banco'])
  painel=painel_por_id(page,conta['id']);acao=campo_acao(painel)
  acao.scroll_into_view_if_needed(timeout=10000)
  if acao.evaluate('el=>el.tagName.toLowerCase()')=='select':acao.select_option(label=rotulo,timeout=10000)
  else:
   acao.click(timeout=10000)
   consulta.unico(page.get_by_role('option',name=rotulo,exact=True),'Opção '+rotulo).click(timeout=10000)
  if normalizar(acao.input_value() if acao.evaluate('el=>el.tagName.toLowerCase()')=='select' else acao.inner_text()) !=normalizar(rotulo):
   # Em select nativo, o value pode ser uma chave; conferir também a opção selecionada.
   if acao.evaluate('el=>el.tagName.toLowerCase()')!='select' or normalizar(acao.locator('option:checked').inner_text())!=normalizar(rotulo):raise ConferenciaNecessaria('Ação escolhida não confirmada.')
  campo=painel.get_by_label(re.compile('^'+campo_rotulo,re.I))
  if not campo.count():campo=painel.get_by_placeholder(re.compile('^'+campo_rotulo,re.I))
  campo=consulta.unico(campo,campo_rotulo+' da conta')
  if not campo.evaluate('el=>el.value.trim().length>0'):raise ConferenciaNecessaria('Sisbajud não preencheu automaticamente o valor a desbloquear.')
 if plano.get('nao_respostas'):
  if __package__:from . import nao_respostas
  else:import nao_respostas
  nao_respostas.selecionar(page,plano,cancelar,etapa)
 # Só permite a ação escolhida nas instituições revisadas.
 for acao in page.locator(':is(mat-expansion-panel,.mat-expansion-panel) :is(mat-select,select,[role="combobox"],[role="listbox"],button[aria-haspopup="listbox"])').all():
  if not acao.is_visible():continue
  if acao.evaluate('e=>!!e.parentElement?.closest("mat-select,select,[role=combobox],[role=listbox],button[aria-haspopup=listbox]")'):continue
  ident=acao.evaluate('el=>{const p=el.closest("mat-expansion-panel,.mat-expansion-panel");if(!p)return "";const h=Array.from(p.children).find(e=>e.matches("mat-expansion-panel-header,.mat-expansion-panel-header"));return p.id||h?.getAttribute("aria-controls")||p.querySelector(":scope > .mat-expansion-panel-content[id],:scope > [role=region][id]")?.id||""}')
  nativo=acao.evaluate('el=>el.tagName.toLowerCase()')=='select'
  texto=acao.locator('option:checked').inner_text() if nativo else acao.inner_text()
  texto=normalizar(texto)
  esperado=normalizar(rotulo) if ident in {c['id'] for c in plano['contas']} else 'CANCELAR' if ident in {c['id'] for c in plano.get('nao_respostas',[])} else None
  if esperado and texto!=esperado or not esperado and texto not in ('','ACAO'):
   raise ConferenciaNecessaria('Ação não revisada identificada; nenhuma ordem será enviada.')

 novo,_=criar_plano(page,plano['processo'],plano['protocolo'],cancelar)
 if not novo or novo['assinatura']!=plano['assinatura']:raise ConferenciaNecessaria('Dados da ordem mudaram após a revisão. Revise novamente.')
 if transferencia:
  if __package__:from .transferencia import preparar_conta_judicial
  else:from transferencia import preparar_conta_judicial
  # Confirmar o depósito pode salvar a minuta no próprio Sisbajud.
  preparar_conta_judicial(page,plano,cancelar,etapa,antes_confirmar=(lambda:diario.gravar(plano,'SALVAMENTO_SOLICITADO')) if diario else (lambda:None))


def salvar_e_protocolar(page,plano,diario,cancelar,log=lambda t:None,encaminhar_aprovacao=False):
 consulta.conferir_parada(cancelar);consulta.conferir_identidade(page,plano['processo'],plano['protocolo'])
 if plano.get('operacao')=='transferencia':
  if __package__:from .transferencia import salvar_ate_protocolar
  else:from transferencia import salvar_ate_protocolar
  salvar_ate_protocolar(page,plano,diario,cancelar,log)
 else:
  diario.gravar(plano,'SALVAMENTO_SOLICITADO')
  consulta.unico(page.get_by_role('button',name='Salvar',exact=True),'Salvar desdobramento').click(timeout=10000)
  protocolo=page.get_by_role('button',name='Protocolar',exact=True)
  protocolo.wait_for(state='visible',timeout=20000)
  consulta.unico(protocolo,'Protocolar desdobramento')
 diario.gravar(plano,'RASCUNHO_SALVO',url_rascunho=page.url)
 return protocolar_salvo(page,plano,diario,cancelar,log,encaminhar_aprovacao)


def protocolar_salvo(page,plano,diario,cancelar,log=lambda t:None,encaminhar_aprovacao=False):
 consulta.conferir_identidade(page,plano['processo'],plano['protocolo'])
 if plano.get('operacao')=='transferencia':
  if __package__:from .transferencia import conferir_conta_salva
  else:from transferencia import conferir_conta_salva
  conferir_conta_salva(page,plano)
 protocolo=consulta.unico(page.get_by_role('button',name='Protocolar',exact=True),'Protocolar rascunho existente')
 consulta.conferir_parada(cancelar);protocolo.click(timeout=10000)
 page.locator('mat-dialog-container,[role="dialog"]').filter(has=page.get_by_text('Protocolar',exact=True)).first.wait_for(state='visible',timeout=15000)
 modal=page.get_by_role('dialog').filter(has=page.get_by_text('Protocolar',exact=True))
 if not modal.count():modal=page.locator('mat-dialog-container').filter(has=page.get_by_text('Protocolar',exact=True))
 modal=consulta.unico(modal,'Janela Protocolar')
 confirmar=consulta.unico(modal.get_by_role('button',name='Confirmar',exact=True),'Confirmar encaminhamento')
 # O Sisbajud decide se a confirmação está disponível; não acessar o campo de senha.
 limite=time.monotonic()+10
 while not confirmar.is_enabled():
  consulta.conferir_parada(cancelar)
  if time.monotonic()>=limite:raise ConferenciaNecessaria('Confirmar permanece desabilitado pelo Sisbajud. Confira a janela no site; nenhum clique de confirmação foi enviado.')
  page.wait_for_timeout(100)
 consulta.conferir_parada(cancelar)
 log('Confirmar habilitado pelo Sisbajud; prosseguindo sem acessar a senha.')
 diario.gravar(plano,'PROTOCOLO_SOLICITADO')
 confirmar.click(timeout=10000)
 page.wait_for_url(re.compile(r'^https://sisbajud\.cnj\.jus\.br/ordem-judicial/[^/]+/detalhar/?(?:\?.*)?$'),timeout=30000)
 consulta.aguardar_identidade(page,plano['processo'],plano['protocolo'],cancelar)
 page.get_by_role('button',name='Gerar Recibo',exact=True).wait_for(state='visible',timeout=20000)
 consulta.unico(page.get_by_role('button',name='Gerar Recibo',exact=True),'Gerar Recibo')
 if encaminhar_aprovacao:
  # Apenas inspeciona a etapa humana. Nunca clica em Aprovar Protocolo.
  pendente=etapa_aprovacao_visivel(page)
  diario.gravar(plano,'PROTOCOLADO_PENDENTE_APROVACAO' if pendente else 'PROTOCOLADO_APROVACAO_NAO_IDENTIFICADA',url_recibo=page.url,encaminhar_aprovacao=True,aprovacao_final_pendente=pendente)
  log('Etapa Aprovar Protocolo identificada; aprovação final reservada ao escrevente.' if pendente else 'Etapa Aprovar Protocolo não identificada. Salvando o recibo antes da conferência.')
  return pendente
 diario.gravar(plano,'PROTOCOLADO',url_recibo=page.url)
 log('Protocolo confirmado. Próxima etapa: salvar o recibo, sem reenviar a ordem.')
 return False


def validar_recibo(dados,processo,protocolo,operacao=None):
 if not dados.startswith(b'%PDF-'):raise ConferenciaNecessaria('O recibo recebido não é PDF.')
 reader=PdfReader(io.BytesIO(dados))
 if reader.is_encrypted or not reader.pages:raise ConferenciaNecessaria('Recibo vazio ou protegido.')
 texto=normalizar('\n'.join(p.extract_text() or '' for p in reader.pages))
 acao='CANCEL' if operacao=='cancelamento_nao_respostas' else 'TRANSFER' if operacao=='transferencia' else 'DESBLOQUE' if operacao=='desbloqueio' else None
 if not any(t in texto for t in ('RECIBO','COMPROVANTE')) or (acao not in texto if acao else not any(t in texto for t in ('DESBLOQUE','TRANSFER'))):raise ConferenciaNecessaria('Título/ação do recibo não identificado; conferir o PDF preservado.')
 if normalizar(processo) not in texto or normalizar(protocolo) not in texto:raise ConferenciaNecessaria('Recibo não corresponde ao processo/protocolo.')


def salvar_recibo(page,plano,destino,cancelar):
 aba=None
 try:
  consulta.conferir_parada(cancelar)
  with page.context.expect_page(timeout=20000) as evento:consulta.unico(page.get_by_role('button',name='Gerar Recibo',exact=True),'Gerar Recibo').click(timeout=10000)
  aba=evento.value;aba.wait_for_url('blob:https://sisbajud.cnj.jus.br/**',timeout=20000)
  codigo="""async url=>{const r=await fetch(url);if(!r.ok)throw Error('Falha no recibo');const a=new Uint8Array(await r.arrayBuffer());let s='';for(let i=0;i<a.length;i+=8192)s+=String.fromCharCode(...a.subarray(i,i+8192));return btoa(s)}"""
  dados=None;erros=[]
  for origem in (page,aba):
   try:dados=base64.b64decode(origem.evaluate(codigo,aba.url),validate=True);break
   except Exception as exc:erros.append(str(exc))
  if dados is None:raise ConferenciaNecessaria('Ordem já protocolada; falha ao obter recibo: '+' | '.join(erros))
  try:validar_recibo(dados,plano['processo'],plano['protocolo'],plano.get('operacao'))
  except Exception as exc:
   caminho=consulta.preservar_pdf_rejeitado(dados,plano['processo'],plano['protocolo'],destino,exc)
   raise ConferenciaNecessaria('Ordem já protocolada; recibo não validado. Não repetir protocolo. Diagnóstico: '+str(caminho)+' | '+str(exc)) from exc
  destino=Path(destino);destino.parent.mkdir(parents=True,exist_ok=True)
  if destino.exists():
   if destino.read_bytes()!=dados:raise ConferenciaNecessaria('Recibo existente diferente; não será sobrescrito.')
  else:
   temporario=destino.with_suffix('.parcial.pdf')
   try:
    with temporario.open('xb') as f:f.write(dados);f.flush();os.fsync(f.fileno())
    os.replace(temporario,destino)
   finally:temporario.unlink(missing_ok=True)
  return str(destino.resolve())
 finally:
  if aba is not None:aba.close()
  if not page.is_closed():page.bring_to_front()


def retomar_recibo(page,entrada,destino,diario,cancelar):
 plano=entrada['plano'];estado=entrada['estado']
 if estado not in ('PROTOCOLADO','RECIBO_SALVO','PROTOCOLADO_PENDENTE_APROVACAO','RECIBO_SALVO_PENDENTE_APROVACAO','PROTOCOLADO_APROVACAO_NAO_IDENTIFICADA','RECIBO_SALVO_APROVACAO_NAO_IDENTIFICADA'):
  raise ConferenciaNecessaria('Ordem com etapa anterior '+estado+'. Confira-a no Sisbajud antes de continuar; o robô não repetirá Salvar/Protocolar/Confirmar.')
 anterior=Path(entrada.get('recibo',''))
 if estado.startswith('RECIBO_SALVO') and anterior.is_file():
  dados=anterior.read_bytes();validar_recibo(dados,plano['processo'],plano['protocolo'],plano.get('operacao'))
  destino=Path(destino);destino.parent.mkdir(parents=True,exist_ok=True)
  if destino.resolve()!=anterior.resolve():
   if destino.exists():
    if destino.read_bytes()!=dados:raise ConferenciaNecessaria('Recibo de destino existente difere do arquivo validado; não sobrescrever.')
   else:
    tmp=destino.with_suffix('.copiando.pdf')
    try:
     with tmp.open('xb') as arquivo:arquivo.write(dados);arquivo.flush();os.fsync(arquivo.fileno())
     os.replace(tmp,destino)
    finally:tmp.unlink(missing_ok=True)
   diario.gravar(plano,estado,recibo=str(destino.resolve()))
  return str(destino.resolve())
 url=entrada.get('url_recibo','');u=urlsplit(url)
 if u.scheme!='https' or u.hostname!='sisbajud.cnj.jus.br' or not re.fullmatch(r'/ordem-judicial/[^/]+/detalhar/?',u.path):raise ConferenciaNecessaria('Endereço do recibo não confirmado no diário.')
 consulta.conferir_parada(cancelar);page.goto(url,wait_until='domcontentloaded',timeout=30000)
 consulta.aguardar_identidade(page,plano['processo'],plano['protocolo'],cancelar)
 recibo=salvar_recibo(page,plano,destino,cancelar)
 estado_recibo=('RECIBO_SALVO_PENDENTE_APROVACAO' if entrada.get('aprovacao_final_pendente') else 'RECIBO_SALVO_APROVACAO_NAO_IDENTIFICADA') if entrada.get('encaminhar_aprovacao') else 'RECIBO_SALVO'
 diario.gravar(plano,estado_recibo,recibo=recibo);return recibo


OBS_ENCAMINHADO='Valor desbloqueado | Recibo Salvo | Pendente de conferência'


def resumir_desbloqueio(reg):
 if __package__:from .apresentacao import resumir
 else:from apresentacao import resumir
 resumir(reg)


def etapa_aprovacao_visivel(page):
 # Inspeção, nunca aprovação. O controle também pode ser link/texto de Material antigo.
 return any(e.is_visible() for e in page.get_by_text('Aprovar Protocolo',exact=True).all())


def concluir_recibo(page,plano,ordem,destino,diario,cancelar,etapa,encaminhar_aprovacao,pendente):
 if __package__:from . import nao_respostas
 else:import nao_respostas
 admin=plano.get('operacao')==nao_respostas.OPERACAO
 recibo=salvar_recibo(page,plano,nao_respostas.destino_recibo(destino) if admin and plano.get('pdf_resultado') else destino,cancelar)
 estado=('RECIBO_SALVO_PENDENTE_APROVACAO' if pendente else 'RECIBO_SALVO_APROVACAO_NAO_IDENTIFICADA') if encaminhar_aprovacao else 'RECIBO_SALVO'
 diario.gravar(plano,estado,recibo=recibo,encaminhar_aprovacao=bool(encaminhar_aprovacao),aprovacao_final_pendente=bool(pendente))
 ordem.update(pdf=recibo,operacao=plano.get('operacao','desbloqueio'),recibo_encaminhamento_confirmado=True,estado='AGUARDANDO' if encaminhar_aprovacao else 'CONCLUIDO',detalhe='Pendente de aprovação humana. '+('Etapa identificada no perfil atual.' if pendente else 'Etapa de aprovação não identificada neste perfil; recibo preservado.') if encaminhar_aprovacao else 'Recibo salvo e validado.')
 if admin:
  nao_respostas.aplicar_resultado(ordem,plano,recibo,destino)
  diario.gravar(plano,estado,recibo=recibo)
 etapa(('Não-respostas canceladas | Resultado Salvo' if admin else 'Valor transferido | Recibo Salvo | Pendente de conferência' if plano.get('operacao')=='transferencia' else OBS_ENCAMINHADO)+' | '+plano['processo'])


def abrir_existente_na_lista(page,processo,ordem,cancelar):
 linha,_=consulta.localizar_ordem(page,processo,ordem['protocolo'],cancelar)
 menu=linha.get_by_role('button',name=re.compile(r'a[cç][oõ]es|mais|more',re.I))
 if not any(e.is_visible() for e in menu.all()):menu=linha.locator('td,mat-cell,[role="cell"]').last.locator('button')
 consulta.unico(menu,'Ações da ordem existente').click(timeout=10000)
 alvo=page.get_by_role('menuitem',name='Detalhar',exact=True)
 if not any(e.is_visible() for e in alvo.all()):alvo=page.get_by_text('Detalhar',exact=True)
 consulta.unico(alvo,'Detalhar ordem existente').click(timeout=10000)
 page.wait_for_url(re.compile(r'^https://sisbajud\.cnj\.jus\.br/ordem-judicial/[^/]+/(?:desdobrar|detalhar)/?(?:\?.*)?$'),timeout=20000)
 consulta.aguardar_identidade(page,processo,ordem['protocolo'],cancelar)


def rascunho_ou_existente(page,entrada,processo,ordem,destino,diario,cancelar,etapa,encaminhar_aprovacao,exportar_resultado):
 """Reavalia comandos; só RASCUNHO_SALVO confirmado pode ser novamente encaminhado."""
 consulta.conferir_identidade(page,processo,ordem['protocolo'])
 if entrada:valores=valores_do_plano(entrada['plano'])
 else:
  valores=valores_do_cabecalho(page,cancelar)
  if not valores['classificacao']:valores=consulta.ler_valores_da_ordem(page,cancelar,etapa)
 ordem.update({k:v for k,v in valores.items() if k in ('classificacao','bloqueado','divida')})
 decisao=escopo(valores)
 if decisao=='excesso':
  ordem.update(estado='AGUARDANDO',texto_resultado='Valor excedente | Pendente de desbloqueio',detalhe='Excesso; nenhuma ação ou PDF.');return
 if decisao=='ignorar':
  ordem.update(estado='AGUARDANDO',detalhe='Função não selecionada; nenhuma ação ou PDF.');return
 recibos=[e for e in page.get_by_role('button',name='Gerar Recibo',exact=True).all() if e.is_visible()]
 if recibos:
  if entrada:plano=entrada['plano']
  else:
   valores=valores_do_cabecalho(page,cancelar)
   plano=dict(processo=processo,protocolo=ordem['protocolo'],juiz='',bloqueado=valores['bloqueado'],contas=[],url=page.url);plano['assinatura']=assinatura(plano)
   ordem.update(valores)
  pendente=etapa_aprovacao_visivel(page)
  diario.gravar(plano,'PROTOCOLADO_PENDENTE_APROVACAO' if pendente else 'PROTOCOLADO_APROVACAO_NAO_IDENTIFICADA',url_recibo=page.url,encaminhar_aprovacao=True,aprovacao_final_pendente=pendente)
  concluir_recibo(page,plano,ordem,destino,diario,cancelar,etapa,True,pendente);ordem['recibo_recuperado']=True;return
 if entrada and entrada['estado'] not in ('RASCUNHO_SALVO','PREPARACAO_VALIDADA','REVISAO_APROVADA'):
  ordem.update(estado='AGUARDANDO',detalhe='Etapa anterior '+entrada['estado']+' sem recibo disponível; nenhum reenvio.');return
 if entrada:
  acao=entrada['plano'].get('operacao','desbloqueio')
  habilitada=decisao=='negativo' if acao=='cancelamento_nao_respostas' else decisao==acao
  if not habilitada:
   ordem.update(estado='AGUARDANDO',detalhe='Função do rascunho não selecionada; nenhum reenvio.');return
 if not encaminhar_aprovacao:
  ordem.update(estado='AGUARDANDO',detalhe='Retomada automática exige encaminhamento para a aprovação humana final.');return
 salvar=[e for e in page.get_by_role('button',name='Salvar',exact=True).all() if e.is_visible()]
 protocolar=[e for e in page.get_by_role('button',name='Protocolar',exact=True).all() if e.is_visible()]
 if len(salvar)==1 and not salvar[0].is_enabled() and not protocolar:
  plano,valores=criar_plano(page,processo,ordem['protocolo'],cancelar,etapa);ordem.update(valores)
  if plano is None:
   preparar_ordem_aberta(page,processo,ordem,destino,diario,cancelar,etapa,None,exportar_resultado,True);return
  if entrada and not planos_equivalentes(plano,entrada['plano']):raise ConferenciaNecessaria('Dados atuais do rascunho divergem do registro anterior; conferir antes de prosseguir.')
  etapa('Campos de desbloqueio ativos e dados revalidados; retomando a mesma ordem.')
  preparar_ordem_aberta(page,processo,ordem,destino,diario,cancelar,etapa,None,exportar_resultado,True,plano=plano);return
 if len(protocolar)==1 and protocolar[0].is_enabled() and not salvar and entrada and entrada['estado']=='RASCUNHO_SALVO':
  plano=entrada['plano'];valores=valores_do_cabecalho(page,cancelar)
  if plano.get('operacao') not in ('transferencia','cancelamento_nao_respostas') and valores['classificacao']!='IRRISÓRIO':raise ConferenciaNecessaria('Total atual fora da faixa irrisória.')
  if Decimal(valores['bloqueado'])!=Decimal(plano['bloqueado']):raise ConferenciaNecessaria('Total atual não confirma o rascunho irrisório registrado.')
  if chave_nome(juiz_da_ordem(page,[],cancelar,etapa))!=chave_nome(plano['juiz']):raise ConferenciaNecessaria('Juiz atual difere do rascunho registrado.')
  for conta in plano['contas']+plano.get('nao_respostas',[]):
   cabecalhos=[h for h in page.locator('mat-expansion-panel-header,.mat-expansion-panel-header').all() if h.is_visible() and normalizar(h.inner_text())==normalizar(conta['banco'])]
   if len(cabecalhos)!=1:raise ConferenciaNecessaria('Instituição do rascunho não localizada de forma única para conferir.')
   if cabecalhos[0].get_attribute('aria-expanded')=='false':consulta.clicar_estavel(page,cabecalhos[0],'Conferir instituição registrada',cancelar)
   operacoes=cabecalhos[0].evaluate(r'''h=>{
    const p=h.closest('mat-expansion-panel,.mat-expansion-panel');const textos=[];
    for(const e of p.querySelectorAll('mat-select,select,[role="combobox"]'))textos.push(e.tagName==='SELECT'?e.selectedOptions[0]?.textContent||'':e.innerText||'');
    for(const t of p.querySelectorAll('table,mat-table,[role="table"]')){
     const nomes=[...t.querySelectorAll('thead th,thead td,mat-header-cell,[role="columnheader"]')].map(e=>(e.innerText||'').toLowerCase().replace(/[^a-z]/g,''));const i=nomes.indexOf('tipodeordem');
     const linhas=[...t.querySelectorAll('tbody tr,mat-row,[role="row"]')];if(i>=0&&linhas.length){const c=linhas.at(-1).querySelectorAll('td,mat-cell,[role="cell"]')[i];if(c)textos.push(c.innerText||'');}
    }
    return textos;
   }''')
   if conta in plano.get('nao_respostas',[]):
    if not any('CANCEL' in normalizar(t) for t in operacoes):raise ConferenciaNecessaria('Rascunho não comprova Cancelar na instituição com Não-Resposta.')
   elif any(('DESBLOQUE' if plano.get('operacao')=='transferencia' else 'TRANSFER') in normalizar(t) for t in operacoes):raise ConferenciaNecessaria('Rascunho contém operação de transferência; não será protocolado pelo desbloqueio de irrisórios.')
  if plano.get('operacao')=='transferencia':
   # Os painéis registrados já foram abertos acima; não presume a dívida de tabelas ocultas.
   valores=consulta.aguardar_valores(page,cancelar,segundos=3)
   if operacao_elegivel(valores)!='transferencia' or valores['divida']!=plano['divida']:raise ConferenciaNecessaria('Dívida/total atual não confirma transferência registrada.')
  texto=page.locator('body').evaluate('e=>{const c=e.cloneNode(true);c.querySelectorAll("script,style,input,textarea,select,mat-select,[role=option]").forEach(x=>x.remove());return c.textContent||""}')
  if ('CANCEL' if plano.get('operacao')=='cancelamento_nao_respostas' else 'TRANSFER' if plano.get('operacao')=='transferencia' else 'DESBLOQUE') not in normalizar(texto):raise ConferenciaNecessaria('Resumo salvo não comprova as ações registradas; conferir rascunho.')
  for conta in plano['contas']+plano.get('nao_respostas',[]):
   if normalizar(conta['banco']) not in normalizar(texto):raise ConferenciaNecessaria('Instituição do rascunho não confirmada na página atual.')
  if not (plano['contas'] or plano.get('nao_respostas')):raise ConferenciaNecessaria('Rascunho sem instituições registradas para conferir.')
  etapa('Protocolar ativo no rascunho existente; retomando sem clicar Salvar novamente.')
  pendente=protocolar_salvo(page,plano,diario,cancelar,etapa,True)
  ordem.update(classificacao=plano.get('classificacao','IRRISÓRIO'),bloqueado=plano['bloqueado'],divida=plano.get('divida',''),operacao=plano.get('operacao','desbloqueio'))
  concluir_recibo(page,plano,ordem,destino,diario,cancelar,etapa,True,pendente);return
 ordem.update(estado='AGUARDANDO',detalhe='Ordem existente sem comandos de desbloqueio/protocolo disponíveis ou com alterações não verificadas.');etapa(ordem['detalhe'])


def preparar_ordem_aberta(page,processo,ordem,destino,diario,cancelar,etapa,revisar,exportar_resultado,encaminhar_aprovacao,plano=None):
 if plano is None:plano,valores=criar_plano(page,processo,ordem['protocolo'],cancelar,etapa)
 else:valores=dict(valores_do_plano(plano),detalhe='')
 if exportar_resultado and valores['classificacao']=='':valores=consulta.ler_valores_da_ordem(page,cancelar,etapa)
 ordem.update(valores)
 decisao=escopo(valores)
 if decisao=='excesso':
  ordem.update(estado='AGUARDANDO',texto_resultado='Valor excedente | Pendente de desbloqueio',detalhe='Valor excedente; desbloqueio manual pendente. Nenhuma alteração ou PDF.');return
 if decisao=='ignorar':
  ordem.update(estado='AGUARDANDO',detalhe='Função não selecionada; nenhuma ação ou PDF.');return
 if plano is None and exportar_resultado:
  ordem['pdf']=consulta.exportar_pdf(page,processo,ordem['protocolo'],destino,cancelar)
  ordem['pdf_resultado']=ordem['pdf']
 if plano and plano.get('operacao')=='cancelamento_nao_respostas':ordem['cancelamentos_sem_valor']=True
 if plano is None:
  if not ordem.get('pdf'):
   ordem.update(estado='AGUARDANDO',detalhe='Função não selecionada; resultado não exportado.');return
  ordem.update(estado='CONCLUIDO',detalhe='Resultado salvo; operação financeira não aplicável ou não selecionada.');etapa('Ordem '+ordem['protocolo']+' fora da faixa irrisória.');return
 salvar=consulta.unico(page.get_by_role('button',name='Salvar',exact=True),'Salvar')
 if salvar.is_enabled() or page.get_by_role('button',name='Protocolar',exact=True).count():raise ConferenciaNecessaria('Alterações ou protocolo preexistente: conferir o estado atual.')
 etapa('Juiz identificado: '+plano['juiz']+' | Contas verdes: '+str(len(plano['contas'])))
 escolha=plano['assinatura'] if encaminhar_aprovacao else revisar(copy.deepcopy(plano))
 if escolha=='parar' or cancelar():raise consulta.Interrompido('Parada solicitada na revisão do desbloqueio.')
 if escolha!=plano['assinatura']:ordem.update(estado='AGUARDANDO',detalhe='Desbloqueio não aprovado pelo operador.');return
 novo,_=criar_plano(page,processo,ordem['protocolo'],cancelar)
 if not novo or novo['assinatura']!=plano['assinatura'] or salvar.is_enabled() or page.get_by_role('button',name='Protocolar',exact=True).count():raise ConferenciaNecessaria('Dados/alterações mudaram antes da preparação; conferir ordem.')
 diario.gravar(plano,'PREPARACAO_VALIDADA' if encaminhar_aprovacao else 'REVISAO_APROVADA',encaminhar_aprovacao=bool(encaminhar_aprovacao))
 ordem['operacao']=plano.get('operacao','desbloqueio')
 selecionar_desbloqueios(page,plano,cancelar,etapa,diario=diario)
 pendente=salvar_e_protocolar(page,plano,diario,cancelar,etapa,encaminhar_aprovacao=encaminhar_aprovacao)
 ordem.update(estado='PROTOCOLADO',detalhe='Encaminhamento confirmado; salvando recibo.')
 concluir_recibo(page,plano,ordem,destino,diario,cancelar,etapa,encaminhar_aprovacao,pendente)


def abrir_registro(page,entrada,cancelar):
 url=entrada.get('url_rascunho') or entrada.get('url_recibo') or entrada['plano'].get('url','');u=urlsplit(url)
 if u.scheme!='https' or u.hostname!='sisbajud.cnj.jus.br' or u.username or u.password or u.query or u.fragment or not re.fullmatch(r'/ordem-judicial/[^/]+/(?:desdobrar|detalhar)/?',u.path):raise ConferenciaNecessaria('Endereço específico da ordem não está disponível no registro para retomar com segurança.')
 consulta.conferir_parada(cancelar);page.goto(url,wait_until='domcontentloaded',timeout=30000)
 atual=urlsplit(page.url)
 if atual.hostname!='sisbajud.cnj.jus.br' or atual.scheme!='https':raise consulta.RecuperacaoInsegura('A sessão saiu do Sisbajud.')
 if atual.path.split('/')[:3]!=u.path.split('/')[:3]:raise ConferenciaNecessaria('A navegação não confirmou o mesmo identificador da ordem.')
 consulta.aguardar_identidade(page,entrada['plano']['processo'],entrada['plano']['protocolo'],cancelar)


def _executar_com_pagina(page,registros,pasta_base,*,periodo,processos=None,cancelar=lambda:False,evento=lambda t,d:None,revisar=None,exportar_resultado=False,estado_base=None,encaminhar_aprovacao=False):
 if revisar is None and not encaminhar_aprovacao:raise ValueError('O desbloqueio exige revisão humana por ordem antes do protocolo.')
 validar_filtro_periodo(periodo);consulta.preparar_pagina(page);page.set_default_timeout(10000)
 dados=copy.deepcopy(registros);escolhidos=set(processos) if processos is not None else {r['processo'] for r in dados}
 lista=list(dict.fromkeys(r['processo'] for r in dados if r['processo'] in escolhidos))
 if not lista:raise ValueError('Nenhum processo selecionado.')
 pasta=consulta.criar_pasta(Path(pasta_base));evento('pasta',str(pasta.resolve()));motivo='CONCLUIDO';pesquisados=0
 def etapa(t):evento('log',t);evento('fase',t)
 etapa('Motor de desdobramento 1.3.59 | Resultado, desbloqueio e transferência | Cadastro local de juízes | '+str(Path(__file__).resolve()))
 def salvar():
  exportar_excel(pasta/'RESULTADO.xlsx',dados);salvar_estado(pasta/'estado_execucao.json',dados);evento('linhas',copy.deepcopy(dados))
 def atualizar(reg):
  for r in dados:
   if r is not reg and r['processo']==reg['processo']:r.update({k:copy.deepcopy(v) for k,v in reg.items() if k!='linha'})
  salvar()
 def ocorrencia(reg,ordem,exc):
  if isinstance(exc,(consulta.Interrompido,DiarioInconsistente)) or cancelar():raise exc
  if ordem is not None:
   if isinstance(getattr(exc,'valores_ordem',None),dict):ordem.update(exc.valores_ordem)
   ordem.update(estado='ERRO',detalhe=str(exc))
  if urlsplit(page.url).hostname=='sisbajud.cnj.jus.br':
   try:
    if __package__:from .diagnostico_juiz import salvar_diagnostico
    else:from diagnostico_juiz import salvar_diagnostico
    nome=re.sub(r'[^0-9A-Za-z_-]','_',ordem['protocolo'] if ordem else reg['processo'])
    etapa('Diagnóstico da ocorrência: '+str(salvar_diagnostico(page,pasta/'ocorrencias'/nome,exc,__file__)))
   except Exception as diag:etapa('Diagnóstico indisponível: '+str(diag))
  consulta.atualizar_arquivos(reg);resumir_desbloqueio(reg)
  if ordem is None:reg.update(estado='ERRO',resultado='Pendente | Falha na consulta')
  etapa('Ocorrência registrada; tentando continuar o lote: '+str(exc));atualizar(reg)
  try:consulta.recuperar(page,cancelar,etapa)
  except consulta.Interrompido:raise
  except Exception as falha:raise consulta.RecuperacaoInsegura('Não foi possível recuperar navegador/sessão para continuar: '+str(falha)) from falha
 exportar_excel(pasta/'ENTRADA_CONSULTADA.xlsx',[r for r in dados if r['processo'] in escolhidos])
 salvar_estado(pasta/'PARAMETROS.json',dict(rotina='desdobramento_integrado',desbloquear_irrisorios=opcoes()['desbloquear'],transferir=opcoes()['transferir'],conta_judicial='1897',juizes=list(opcoes()['juizes'] or ()),data_inicial=periodo[0],data_final=periodo[1],sem_restricao_periodo=not any(periodo),limite_exclusivo='150.00',revisao_humana_por_ordem=not encaminhar_aprovacao,aprovacao_final_humana=True,encaminhar_aprovacao=bool(encaminhar_aprovacao),exportar_resultado=bool(exportar_resultado)))
 with historico_execucao(pasta_base,estado_base) as diario:
  etapa('Histórico de controle: '+str(diario.caminho.resolve()))
  em_processo=False
  try:
   for processo in lista:
    gancho=getattr(getattr(cancelar,'__self__',None),'antes_processo',None)
    if gancho:gancho(processo)
    consulta.conferir_parada(cancelar);reg=next(r for r in dados if r['processo']==processo)
    em_processo=True
    reg.update(estado='EM EXECUCAO',observacao='',resultado='Consultando para desbloqueio...',ordens=[],pdf='',pdfs=[],data_inicial=periodo[0],data_final=periodo[1]);atualizar(reg)
    try:
     primeiras=consulta.consultar(page,processo,cancelar,periodo,etapa);ordens=consulta.coletar_ordens(page,processo,primeiras,cancelar);consulta.conferir_periodo_ordens(ordens,periodo);reg['ordens']=ordens
    except Exception as exc:
     ocorrencia(reg,None,exc);pesquisados+=1;em_processo=False;continue
    for indice,ordem in enumerate(ordens):
     consulta.conferir_parada(cancelar);ordem.update(sequencia=indice+1,arquivo=consulta.nome_pdf_ordem(processo,indice));destino=pasta/ordem['arquivo']
     try:
      anterior=diario.obter(processo,ordem['protocolo'])
      if anterior:
       ordem.update(valores_do_plano(anterior['plano']),operacao=anterior['plano'].get('operacao','desbloqueio'))
       decisao=escopo(ordem)
       acao=anterior['plano'].get('operacao','desbloqueio')
       permitida=decisao==acao or decisao=='negativo' and acao=='cancelamento_nao_respostas'
       if decisao=='excesso':
        ordem.update(estado='AGUARDANDO',texto_resultado='Valor excedente | Pendente de desbloqueio',detalhe='Excesso; histórico preservado sem recuperar PDF.');resumir_desbloqueio(reg);atualizar(reg);continue
       if not permitida and not opcoes().get('resultado'):
        ordem.update(estado='AGUARDANDO',detalhe='Função não selecionada; histórico preservado sem ações ou PDF.');resumir_desbloqueio(reg);atualizar(reg);continue
       if anterior['estado'].startswith(('PROTOCOLADO','RECIBO_SALVO')) and anterior.get('url_recibo'):
        if __package__:from . import nao_respostas
        else:import nao_respostas
        admin=anterior['plano'].get('operacao')==nao_respostas.OPERACAO
        ordem['pdf']=retomar_recibo(page,anterior,nao_respostas.destino_recibo(destino) if admin and anterior['plano'].get('pdf_resultado') else destino,diario,cancelar);ordem.update(recibo_recuperado=True,recibo_encaminhamento_confirmado=True,estado='AGUARDANDO' if anterior.get('encaminhar_aprovacao') else 'CONCLUIDO',detalhe='Recibo existente preservado; pendente de conferência humana. Nenhum novo protocolo.')
        if admin:
         nao_respostas.aplicar_resultado(ordem,anterior['plano'],ordem['pdf'],destino)
         diario.gravar(anterior['plano'],anterior['estado'],recibo=ordem['pdf_cancelamento'])
       else:
        abrir_registro(page,anterior,cancelar)
        rascunho_ou_existente(page,anterior,processo,ordem,destino,diario,cancelar,etapa,encaminhar_aprovacao,exportar_resultado)
      else:
       if indice:consulta.reconsultar_para_ordem(page,processo,ordem,periodo,cancelar,etapa)
       if normalizar(ordem['situacao'])=='RESPONDIDA':
        if consulta.abrir_ordem(page,processo,ordem,cancelar,etapa):preparar_ordem_aberta(page,processo,ordem,destino,diario,cancelar,etapa,revisar,exportar_resultado,encaminhar_aprovacao)
        else:ordem.update(estado='AGUARDANDO',detalhe=ordem['situacao'])
       elif normalizar(ordem['situacao']) in ('NAOENVIADA','NAOENVIADO'):
        abrir_existente_na_lista(page,processo,ordem,cancelar)
        rascunho_ou_existente(page,None,processo,ordem,destino,diario,cancelar,etapa,encaminhar_aprovacao,exportar_resultado)
       else:ordem.update(estado='AGUARDANDO',detalhe=ordem['situacao']);etapa('Ordem aguardando: '+ordem['situacao'])
      consulta.atualizar_arquivos(reg);resumir_desbloqueio(reg);atualizar(reg)
     except Exception as exc:ocorrencia(reg,ordem,exc)
     if indice+1<len(ordens):
      try:consulta.recuperar(page,cancelar,etapa)
      except consulta.Interrompido:raise
      except Exception as exc:raise consulta.RecuperacaoInsegura('Consulta indisponível para continuar: '+str(exc)) from exc
    consulta.atualizar_arquivos(reg);resumir_desbloqueio(reg);atualizar(reg);pesquisados+=1;em_processo=False
    if processo!=lista[-1]:consulta.recuperar(page,cancelar,etapa)
  except Exception as exc:
   pausado=getattr(getattr(cancelar,'__self__',None),'motivo','')=='PAUSA'
   motivo=('PAUSADO' if pausado else 'INTERROMPIDO' if isinstance(exc,consulta.Interrompido) or cancelar() else 'ERRO GLOBAL')+': '+str(exc);etapa(motivo)
   if 'reg' in locals() and em_processo:
    if not pausado and 'ordem' in locals() and ordem in reg['ordens']:ordem.update(estado='ERRO',detalhe=str(exc))
    resumir_desbloqueio(reg);reg.update(estado='PAUSADO' if pausado else 'INTERROMPIDO' if isinstance(exc,consulta.Interrompido) or cancelar() else 'ERRO',resultado=motivo);atualizar(reg)
  finally:salvar()
 estados={r['processo']:r['estado'] for r in dados if r['processo'] in escolhidos}
 resumo=dict(concluidos=sum(v=='CONCLUIDO' for v in estados.values()),erros=sum(v=='ERRO' for v in estados.values()),aguardando=sum(v=='AGUARDANDO' for v in estados.values()),sem_ordens=sum(v=='SEM ORDENS' for v in estados.values()))
 if motivo=='CONCLUIDO':motivo='FINALIZADO COM ERROS' if resumo['erros'] else 'FINALIZADO COM PENDENCIAS' if resumo['aguardando'] else 'CONCLUIDO'
 return dict(motivo=motivo,resumo=resumo,pasta=pasta,resultado_excel=pasta/'RESULTADO.xlsx',total=len(lista),pesquisados=pesquisados)


def executar_com_pagina(page,registros,pasta_base,*,desbloquear=True,transferir=False,juizes=None,**kwargs):
 if not (desbloquear or transferir or kwargs.get('exportar_resultado',False)):raise ValueError('Selecione pelo menos uma função do desdobramento.')
 if juizes is not None and (desbloquear or transferir) and not juizes:raise ValueError('Cadastre pelo menos um juiz em Configurações.')
 token=_OPCOES.set(dict(desbloquear=bool(desbloquear),transferir=bool(transferir),juizes=tuple(juizes) if juizes is not None else None,resultado=bool(kwargs.get('exportar_resultado',False))))
 try:return _executar_com_pagina(page,registros,pasta_base,**kwargs)
 finally:_OPCOES.reset(token)
