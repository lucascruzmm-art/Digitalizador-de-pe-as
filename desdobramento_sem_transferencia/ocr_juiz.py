"""Identificação na própria ordem com cadastro local e OCR como alternativa."""
import hashlib,io,re,unicodedata
from PIL import Image,ImageDraw

_CACHE={}

def palavras(texto):
 texto=unicodedata.normalize('NFKD',str(texto)).upper()
 return re.findall(r'[^\W\d_]+',''.join(c for c in texto if not unicodedata.combining(c)))

class NomeNaoIdentificado(RuntimeError):pass
class NomeAmbiguo(RuntimeError):pass


def identificar_juiz(linhas,nomes):
 if not nomes:raise ValueError('Informe os nomes completos dos juízes antes de habilitar o OCR.')
 permitidos={}
 for nome in nomes:
  nome=' '.join(str(nome).split());tokens=palavras(nome);chave=''.join(tokens)
  if len(tokens)<2:raise ValueError('Cada juiz deve ter um nome completo.')
  if chave in permitidos:raise ValueError('Há nomes repetidos na lista de juízes.')
  permitidos[chave]=nome
 # Tolera espaços/quebras/acentos, inclusive palavras unidas pelo OCR; não troca letras.
 texto=' '.join(l['text'] for l in linhas)
 texto=re.sub(r'\(?\s*protocol(?:ad[oa]|izad[oa])\s+por\b.*?(?:\)|$)',' ',texto,flags=re.I|re.S)
 leitura=''.join(palavras(texto))
 achados={nome for chave,nome in permitidos.items() if chave in leitura}
 if len(achados)>1:raise NomeAmbiguo('A leitura contém '+str(len(achados))+' nomes cadastrados; nenhuma seleção automática.')
 if not achados:raise NomeNaoIdentificado('Nenhum nome cadastrado foi reconhecido integralmente; nenhuma seleção automática.')
 return achados.pop()


def metadados_cabecalho(page):
 return page.evaluate(r'''()=>{
  const n=s=>(s||'').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toUpperCase().replace(/[^A-Z0-9]/g,'');
  const titulo=/^DADOSDAORDEMJUDICIALDE(?:DESDOBRAMENTODE)?BLOQUEIODEVALORES$/;
  for(const e of document.querySelectorAll('h1,h2,h3,h4,legend,mat-card-title,div,span,p')){
   if(!e.getClientRects().length||getComputedStyle(e).visibility==='hidden'||!titulo.test(n(e.textContent)))continue;
   for(let p=e.parentElement;p&&p!==document.body;p=p.parentElement){
    if(p.querySelector('input,textarea,select,mat-expansion-panel,.mat-expansion-panel'))continue;
    const texto=p.innerText||'',t=n(texto);
    if(t.includes('NUMERODOPROCESSO')&&t.includes('NUMERODOPROTOCOLO')){p.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'});const r=p.getBoundingClientRect();if(r.width>0&&r.height>0)return {texto,x:r.x,y:r.y,w:r.width,h:r.height};}
   }
  }
  return null;
 }''')


def chave_nome(texto):return ''.join(palavras(texto))


def nome_exato(texto):return ' '.join(unicodedata.normalize('NFC',str(texto)).split()).upper()


def validar_nome(texto):
 texto=re.split(r'\(?\s*protocol(?:ad[oa]|izad[oa])\s+por\b',str(texto),maxsplit=1,flags=re.I)[0]
 texto=re.sub(r"\s*(['’])\s*",r'\1',texto)
 nome=' '.join(texto.strip(' \n\t:()').split());tokens=nome.split()
 if len(tokens)<2 or len(nome)>180 or any(not re.fullmatch(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*\.?",t,re.UNICODE) for t in tokens):raise NomeNaoIdentificado('O campo Juiz Solicitante não contém um nome completo legível.')
 if any(v in chave_nome(nome) for v in ('JUIZSOLICITANTE','NUMERODOPROCESSO','NUMERODOPROTOCOLO','TRIBUNALDEJUSTICA','EXECUCAOFISCAL','ORDEMSIGILOSA','VALORBLOQUEADO','BLOQUEIODEVALORES')):raise NomeNaoIdentificado('A leitura do juiz inclui outros campos da ordem.')
 return nome


def unico_nome(nomes):
 dados={chave_nome(n):n for n in nomes}
 if len(dados)>1:raise NomeAmbiguo('Foram encontrados nomes diferentes para Juiz Solicitante; conferir a ordem.')
 if not dados:raise NomeNaoIdentificado('Não foi possível ler o nome completo em Juiz Solicitante.')
 return next(iter(dados.values()))


def extrair_nome_texto(texto):
 # Campo sem dependência de nomes conhecidos ou da presença visual de dois-pontos.
 papel=r'Ju[ií]z\s*Solicitante\s*:?\s*'
 proximo=r'(?:Ordem\s*sigilosa|Protocolo\s*d[eo]\s*bloqueio|Repeti[cç][aã]o\s*programada|Tipo\s*/?\s*Natureza|Tribunal\s*:|Vara\s*/\s*Ju[ií]zo|CPF\s*/\s*CNPJ|Nome\s*do\s*Autor|N[uú]mero\s*do|Data\s*/\s*hora|Ju[ií]z\s*Solicitante)'
 nomes=[]
 for m in re.finditer(papel,texto,re.I):
  valor=re.split(proximo,texto[m.end():],maxsplit=1,flags=re.I)[0]
  try:nomes.append(validar_nome(valor))
  except NomeNaoIdentificado:pass
 return unico_nome(nomes)


def nome_no_cabecalho(meta,nomes=None):
 if not meta:return None
 try:
  if nomes is not None:return identificar_juiz([dict(text=extrair_nome_texto(meta['texto']))],nomes)
  return extrair_nome_texto(meta['texto'])
 except NomeNaoIdentificado:return None


def extrair_nome_ocr(linhas):
 candidatos=[]
 try:candidatos.append(extrair_nome_texto('\n'.join(l['text'] for l in linhas)))
 except NomeNaoIdentificado:pass
 # OCR pode juntar as quatro colunas na mesma linha: separa pelo campo/posição.
 for linha in linhas:
  if any(t in chave_nome(linha.get('text','')) for t in ('TIPODEORDEM','SALDOBLOQUEADO','DATAHORAPROTOCOLO')):continue
  words=linha.get('words',[])
  for i,w in enumerate(words):
   k=chave_nome(w.get('text',''))
   if k=='JUIZSOLICITANTE':fim=i
   elif k=='JUIZ' and i+1<len(words) and chave_nome(words[i+1].get('text',''))=='SOLICITANTE':fim=i+1
   else:continue
   esq=w['left'];top=w['top'];altura=max(w['height'],words[fim]['height']);rotulo_fim=words[fim]['left']+words[fim]['width']
   direita=min([q['left']-3 for q in words[fim+1:] if q['left']>rotulo_fim+15 and chave_nome(q.get('text','')).startswith(('TIPO','NUMERO','CPF','TRIBUNAL','VARA','NOME'))] or [float('inf')])
   abaixo=[]
   for l in linhas:
    for q in l.get('words',[]):
     y=q['top'];x=q['left']
     if esq-3<=x<direita and top+altura*.6<=y<=top+altura*6:
      abaixo.append(q)
   abaixo.sort(key=lambda q:(round(q['top']/max(1,altura*.7)),q['left']))
   # Próximo rótulo da mesma coluna encerra o valor.
   texto=' '.join(q['text'] for q in abaixo)
   texto=re.split(r'Ordem\s*sigilosa|Protocolo\s*d[eo]\s*bloqueio|Repeti[cç][aã]o\s*programada',texto,maxsplit=1,flags=re.I)[0]
   try:candidatos.append(validar_nome(texto))
   except NomeNaoIdentificado:pass
 return unico_nome(candidatos)


def identificar_trechos_ocr(trechos,nomes=None):
 # Cada captura tem sua própria ordem de leitura. Não concatenar recortes sobrepostos.
 encontrados=[]
 for trecho in trechos:
  try:encontrados.append(identificar_juiz(trecho,nomes) if nomes is not None else extrair_nome_ocr(trecho))
  except NomeNaoIdentificado:continue
 return unico_nome(encontrados)


def ler_juiz_ocr(page,nomes=None,cancelar=lambda:False,leitor=None,relatar=lambda t:None):
 if page.locator('input[type="password"]:visible').count():raise RuntimeError('Feche a janela de senha antes de ler o juiz por OCR.')
 def verificar():
  if cancelar():raise RuntimeError('Leitura OCR interrompida pelo operador.')
 leitor_padrao=leitor is None
 if leitor is None:
  from desdobrar_ordens.ocr_windows import ler_arvore_com_ocr_windows
  leitor=ler_arvore_com_ocr_windows
 verificar();pos=page.evaluate_handle('()=>({win:{x:scrollX,y:scrollY},internas:[...document.querySelectorAll("*")].filter(e=>e.scrollTop||e.scrollLeft).map(e=>({e,x:e.scrollLeft,y:e.scrollTop}))})')
 try:
  # O cabeçalho que mostra o juiz fica no início da página. Nenhum campo é alterado.
  page.evaluate('()=>window.scrollTo(0,0)');page.wait_for_timeout(150)
  verificar();meta=metadados_cabecalho(page);nativo=nome_no_cabecalho(meta,nomes)
  if nativo:
   relatar('Juiz lido no campo da própria ordem: '+nativo+(' | Conferido no cadastro local' if nomes is not None else ' | Texto nativo'));return nativo
  captura=page.screenshot(animations='disabled')
  controles=page.locator('input,textarea,select,[role="listbox"]').evaluate_all('els=>els.filter(e=>e.getClientRects().length).map(e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}})')
  with Image.open(io.BytesIO(captura)) as original:
   imagem=original.convert('RGB');d=ImageDraw.Draw(imagem)
   viewport=page.evaluate('()=>({w:innerWidth,h:innerHeight})');sx=original.width/viewport['w'];sy=original.height/viewport['h']
   for r in controles:d.rectangle((r['x']*sx,r['y']*sy,(r['x']+r['w'])*sx,(r['y']+r['h'])*sy),fill='white')
   faixa_superior=imagem.crop((0,0,imagem.width,min(imagem.height,600)))
   if meta:
    caixa=(max(0,int(meta['x']*sx)),max(0,int(meta['y']*sy)),min(imagem.width,int((meta['x']+meta['w'])*sx)),min(imagem.height,int((meta['y']+meta['h'])*sy)))
    imagem=imagem.crop(caixa)
   else:imagem=imagem.crop((0,0,imagem.width,min(imagem.height,600)))
   chave=(tuple(nomes or ()),hashlib.sha256(imagem.tobytes()).hexdigest(),imagem.size,nativo)
   if leitor_padrao and chave in _CACHE:
    nome,fonte=_CACHE[chave];relatar('Juiz conferido (cache da mesma imagem): '+nome+' | '+fonte);return nome
   linhas=[];trechos=[];largura=min(imagem.width,900);posicoes=list(range(0,max(1,imagem.width-largura+1),600))
   if imagem.width-largura not in posicoes:posicoes.append(imagem.width-largura)
   falha_motor=None
   try:
    for x in posicoes:
     verificar();trecho=leitor(imagem.crop((x,0,x+largura,imagem.height)),verificar);trechos.append(trecho);linhas+=trecho
   except RuntimeError as exc:
    verificar();falha_motor=str(exc)
   verificar();visual=None;falha_nome=None
   try:
    visual=identificar_trechos_ocr(trechos,nomes)
   except (NomeNaoIdentificado,NomeAmbiguo) as exc:
    falha_nome=str(exc)
    if isinstance(exc,NomeAmbiguo):raise
   if not visual and meta and not falha_motor and faixa_superior.tobytes()!=imagem.tobytes():
    relatar('Nome não localizado no recorte; repetindo OCR na faixa superior, como na leitura anterior.')
    largos=min(faixa_superior.width,900);xs=list(range(0,max(1,faixa_superior.width-largos+1),600))
    if faixa_superior.width-largos not in xs:xs.append(faixa_superior.width-largos)
    adicionais=[]
    try:
     for x in xs:
      verificar();trecho=leitor(faixa_superior.crop((x,0,x+largos,faixa_superior.height)),verificar);adicionais.append(trecho);linhas+=trecho
     visual=identificar_trechos_ocr(adicionais,nomes)
    except NomeNaoIdentificado as exc:falha_nome=str(exc)
    except NomeAmbiguo:raise
    except RuntimeError as exc:verificar();falha_motor=str(exc)
   if visual and nativo and visual!=nativo:
    erro=RuntimeError('Imagem e texto do cabeçalho indicam juízes diferentes; conferir a ordem.')
   elif visual or nativo:
    nome=visual or nativo;fonte='OCR do campo Juiz Solicitante' if visual else 'Texto do campo na própria ordem'
    relatar('Juiz conferido: '+nome+' | '+fonte)
    if leitor_padrao:
     if len(_CACHE)>=8:_CACHE.clear()
     _CACHE[chave]=(nome,fonte)
    return nome
   else:erro=RuntimeError(falha_motor or falha_nome or 'Juiz não identificado.')
   erro.detalhes_ocr=dict(cabecalho_localizado=bool(meta),linhas=linhas,falha_motor=falha_motor,falha_identificacao=falha_nome)
   raise erro

 finally:
  try:
   if not page.is_closed():page.evaluate('p=>{for(const r of p.internas)if(r.e.isConnected)r.e.scrollTo({left:r.x,top:r.y,behavior:"instant"});window.scrollTo(p.win.x,p.win.y)}',pos)
  finally:pos.dispose()
