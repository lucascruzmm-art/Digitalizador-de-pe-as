"""Leitura visual local; usa uma lista explícita de nomes permitidos, sem aproximações."""
import hashlib,io,re,unicodedata
from PIL import Image,ImageDraw

JUIZES=(
 'FERNANDA CHUEIRI WEINGRILL',
 'LUCAS GIACOMINI PRIULE',
 'MARIANA FALAVIGNA BRANDAO',
 'MARCO ANTONIO CHAZAINE PEREIRA',
 'ISABELLA DE SOUZA CIASCA NORCIA',
 'TAIANA JOSVIAK D AVILA',
)
_CACHE={}

def palavras(texto):
 texto=unicodedata.normalize('NFKD',str(texto)).upper()
 return re.findall(r'[A-Z]+',''.join(c for c in texto if not unicodedata.combining(c)))

def identificar_juiz(linhas,nomes):
 if not nomes:raise ValueError('Informe os nomes completos dos juízes antes de habilitar o OCR.')
 permitidos={}
 for nome in nomes:
  nome=' '.join(str(nome).split());chave=tuple(palavras(nome))
  if len(chave)<2:raise ValueError('Cada juiz deve ter um nome completo.')
  if chave in permitidos:raise ValueError('Há nomes repetidos na lista de juízes.')
  permitidos[chave]=nome
 leitura=palavras(' '.join(l['text'] for l in linhas));achados=set()
 for chave,nome in permitidos.items():
  if any(tuple(leitura[i:i+len(chave)])==chave for i in range(len(leitura)-len(chave)+1)):achados.add(nome)
 if len(achados)!=1:raise RuntimeError('OCR não identificou um único juiz da lista na página. Nenhuma ação foi selecionada.')
 return achados.pop()

def ler_juiz_ocr(page,nomes=JUIZES,cancelar=lambda:False,leitor=None):
 if not nomes:raise ValueError('A lista de juízes ainda não foi configurada.')
 if page.locator('input[type="password"]:visible').count():raise RuntimeError('Feche a janela de senha antes de ler o juiz por OCR.')
 def verificar():
  if cancelar():raise RuntimeError('Leitura OCR interrompida pelo operador.')
 leitor_padrao=leitor is None
 if leitor is None:
  from desdobrar_ordens.ocr_windows import ler_arvore_com_ocr_windows
  leitor=ler_arvore_com_ocr_windows
 verificar();pos=page.evaluate('()=>({x:scrollX,y:scrollY})')
 try:
  # O cabeçalho que mostra o juiz fica no início da página. Nenhum campo é alterado.
  page.evaluate('()=>window.scrollTo(0,0)');page.wait_for_timeout(150)
  verificar();captura=page.screenshot(animations='disabled')
  controles=page.locator('input,textarea,select,[role="listbox"]').evaluate_all('els=>els.filter(e=>e.getClientRects().length).map(e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}})')
  with Image.open(io.BytesIO(captura)) as original:
   # Faixa superior que contém os dados da ordem. Oculta controles para não reler o próprio preenchimento.
   imagem=original.convert('RGB').crop((0,0,original.width,min(original.height,600)))
   d=ImageDraw.Draw(imagem)
   viewport=page.evaluate('()=>({w:innerWidth,h:innerHeight})');sx=original.width/viewport['w'];sy=original.height/viewport['h']
   for r in controles:d.rectangle((r['x']*sx,r['y']*sy,(r['x']+r['w'])*sx,(r['y']+r['h'])*sy),fill='white')
   chave=(tuple(nomes),hashlib.sha256(imagem.tobytes()).hexdigest(),imagem.size)
   if leitor_padrao and chave in _CACHE:return _CACHE[chave]
   # Recortes sobrepostos permitem ampliação pelo OCR do Windows, mesmo em telas largas.
   linhas=[];largura=min(imagem.width,900);posicoes=list(range(0,max(1,imagem.width-largura+1),600))
   if imagem.width-largura not in posicoes:posicoes.append(imagem.width-largura)
   for x in posicoes:
    verificar();linhas+=leitor(imagem.crop((x,0,x+largura,imagem.height)),verificar)
   verificar();nome=identificar_juiz(linhas,nomes)
   if leitor_padrao:
    if len(_CACHE)>=8:_CACHE.clear()
    _CACHE[chave]=nome
   return nome
 finally:
  if not page.is_closed():page.evaluate('p=>window.scrollTo(p.x,p.y)',pos)
