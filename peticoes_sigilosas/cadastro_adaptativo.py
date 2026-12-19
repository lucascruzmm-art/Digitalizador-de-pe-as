"""Leitura do Cadastro por controles nativos, inclusive rodapé fora da tela."""
import re,time,unicodedata

def normalizar(s):
 return ' '.join(''.join(c for c in unicodedata.normalize('NFD',str(s)) if not unicodedata.combining(c)).replace('&','').upper().split())

def mensagem(h,msg,wparam=0,lparam=0):
 import ctypes
 from ctypes import wintypes
 f=ctypes.WinDLL('user32',use_last_error=True).SendMessageTimeoutW
 f.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM,wintypes.UINT,wintypes.UINT,ctypes.POINTER(ctypes.c_size_t)];f.restype=wintypes.LPARAM
 resultado=ctypes.c_size_t()
 return resultado.value if f(h,msg,wparam,lparam,2,250,ctypes.byref(resultado)) else None

def texto_controle(h):
 import ctypes
 b=ctypes.create_unicode_buffer(1024)
 r=mensagem(h,0x000D,len(b),ctypes.addressof(b))
 return b.value if r is not None else None

def controles(pagina,pid):
 import win32gui as w,win32process as p
 itens=[]
 def ler(h,_):
  if w.IsWindowVisible(h) and p.GetWindowThreadProcessId(h)[1]==pid:itens.append((h,normalizar(w.GetWindowText(h)),w.GetClassName(h).upper(),w.GetWindowRect(h)))
 w.EnumChildWindows(pagina,ler,None)
 return itens

def formulario(motor):
 pid=getattr(motor,'pid',None)
 if pid is None:return None
 import win32gui as w,win32process as p
 ativos=[];titulos=[]
 def ler(h,_):
  if w.IsWindowVisible(h) and p.GetWindowThreadProcessId(h)[1]==pid:
   ativos.append(h)
   n=normalizar(w.GetWindowText(h))
   if 'CADASTRO DE PETICOES INTERMEDIARIAS' in n and 'INCIDENTES PROCESSUAIS' in n:titulos.append(h)
 def raiz(h,_):
  if p.GetWindowThreadProcessId(h)[1]==pid:ler(h,None);w.EnumChildWindows(h,ler,None)
 w.EnumWindows(raiz,None)
 candidatos=set()
 for h in titulos:
  vistos=set()
  while h and h not in vistos:
   vistos.add(h);e,t,d,b=w.GetWindowRect(h)
   if d-e>=400 and b-t>=250 and 'MDICLIENT' not in w.GetClassName(h).upper():candidatos.add(h);break
   h=w.GetParent(h)
 if not candidatos:
  for h in ativos:
   if normalizar(w.GetWindowText(h))!='SIGILO EXTERNO':continue
   atual=w.GetParent(h);escolhido=None;vistos=set()
   while atual and atual not in vistos:
    vistos.add(atual)
    if 'MDICLIENT' in w.GetClassName(atual).upper():break
    nome=normalizar(w.GetWindowText(atual))
    if 'SISTEMA DE AUTOMACAO DA JUSTICA' in nome or nome.startswith('SAJPG'):break
    e,t,d,b=w.GetWindowRect(atual)
    if d-e>=400 and b-t>=250:
     cs=controles(atual,pid)
     if any('PROTOCOLO' in n for _,n,_,_ in cs) and any('TREE' in c for _,_,c,_ in cs):escolhido=atual
    atual=w.GetParent(atual)
   if escolhido:candidatos.add(escolhido)
 if len(candidatos)>1:raise RuntimeError('Mais de um cadastro de petições confirmado; nenhum atalho enviado.')
 if not candidatos:return None
 pagina=candidatos.pop()
 if not w.IsWindowEnabled(pagina):raise RuntimeError('Cadastro bloqueado por outra janela; nenhum atalho enviado.')
 return pagina

def area_util(pagina):
 import win32api
 return tuple(win32api.GetMonitorInfo(win32api.MonitorFromWindow(pagina,2))['Work'])

def acessivel(pagina,h,ret):
 import win32gui as w
 l,t,r,b=ret;e,c,d,f=area_util(pagina)
 if not(e<=l<r<=d and c<=t<b<=f):return False
 sobre=w.WindowFromPoint(((l+r)//2,(t+b)//2))
 return sobre==h or bool(sobre and w.IsChild(h,sobre))

def botao(motor,pagina,nome):
 import win32gui as w
 from pyscreeze import Box
 alvos=[(h,r) for h,n,c,r in controles(pagina,motor.pid) if n==normalizar(nome) and ('BUTTON' in c or 'BITBTN' in c)]
 if len(alvos)>1:raise RuntimeError('Mais de um botão '+nome+' no cadastro.')
 if not alvos:return None
 h,r=alvos[0];e,t,d,b=r
 return h,Box(e,t,d-e,b-t),bool(w.IsWindowEnabled(h)),acessivel(pagina,h,r)

class CadastroAdaptativo:
 def localizar_cadastro_nativo(self):
  self.contexto()
  return formulario(self)
 def localizar(self,chave,tempo=10,opcional=False):
  if chave not in ('titulo','carregar_processo_atual'):return super().localizar(chave,tempo=tempo,opcional=opcional)
  try:caixa=super().localizar(chave,tempo=0,opcional=True)
  except ValueError:caixa=None # Área calibrada pode ter saído da tela.
  if caixa is not None:return caixa
  pagina=self.localizar_cadastro_nativo()
  if pagina is None:return super().localizar(chave,tempo=tempo,opcional=opcional)
  # Em janela normal, respeitar a busca/âncora calibrada do fluxo aprovado.
  # O primeiro frame pode ainda estar pintando; não trocar a origem pela
  # borda nativa antes de dar à imagem o prazo que ela tinha anteriormente.
  if not self.cadastro_cortado(pagina) and self.api_peticoes.calibragem_pronta(chave,getattr(self,'layout',{})):
   original=super().localizar(chave,tempo=tempo,opcional=True)
   if original is not None:return original
  import win32gui as w
  from pyscreeze import Box
  e,t,d,b=w.GetWindowRect(pagina)
  if chave=='titulo':
   self.log('Título do cadastro não visível por imagem; formulário confirmado pelos controles do Windows.')
   return Box(e,t,min(300,d-e),min(24,b-t))
  # A seta de carregar continua sendo reconhecida pela imagem aprovada,
  # agora na parte visível do formulário, sem depender do título cortado.
  l,c,r,f=area_util(pagina);l=max(l,e);c=max(c,t);r=min(r,d);f=min(f,b,t+250)
  if l>=r or c>=f:return None if opcional else super().localizar(chave,tempo=tempo,opcional=opcional)
  limite=time.monotonic()+tempo
  while True:
   self.contexto()
   try:alvos=list(self.pg.locateAllOnScreen(self.ref(chave),confidence=.95,region=(l,c,r-l,f-c)))
   except Exception as exc:
    if type(exc).__name__!='ImageNotFoundException':raise
    alvos=[]
   unicos=[]
   for caixa in alvos:
    if not any(abs(caixa.left-a.left)<6 and abs(caixa.top-a.top)<6 for a in unicos):unicos.append(caixa)
   if len(unicos)>1:raise RuntimeError('Mais de uma seta de carregar processo no cadastro; nenhum clique enviado.')
   if unicos:return unicos[0]
   if time.monotonic()>=limite:
    if opcional:return None
    raise RuntimeError('Seta de carregar processo não localizada na área visível do cadastro.')
   self.aguardar(.1)
 def cadastro_cortado(self,pagina):
  import win32gui as w
  e,t,d,b=w.GetWindowRect(pagina);l,c,r,f=area_util(pagina)
  return e<l or t<c or d>r or b>f
 def leitura_visual_original(self,pagina,chaves):
  if pagina is None or self.cadastro_cortado(pagina) or getattr(self,'ancora',None) is None:return False
  layout=getattr(self,'layout',{})
  return all(self.api_peticoes.calibragem_pronta(chave,layout) for chave in chaves)
 def estado_sigilo(self,captura=None):
  import win32gui as w
  from pyscreeze import Box
  pagina=self.localizar_cadastro_nativo()
  if self.leitura_visual_original(pagina,('sigilo_marcado','sigilo_desmarcado')):
   resultado=super().estado_sigilo(captura)
   if resultado[0] is not None:
    self._motivo_leitura=None
    return resultado
  if pagina is not None:
   alvos=[(h,r) for h,n,c,r in controles(pagina,self.pid) if n=='SIGILO EXTERNO' and ('BUTTON' in c or 'CHECKBOX' in c)]
   if len(alvos)>1:raise RuntimeError('Mais de uma caixa Sigilo externo no cadastro.')
   if alvos:
    h,r=alvos[0]
    if not w.IsWindowEnabled(h):
     # Uma caixa desabilitada só informa ausência quando seu estado nativo
     # é explicitamente desmarcado e há petição selecionada.
     if (getattr(self,'arvore_nativa',None) and
         self.linha() in getattr(self,'itens_nativos',()) and
         w.GetWindowLong(h,-16)&15 in (2,3,5,6) and mensagem(h,0x00F0)==0):
      self._motivo_leitura=None
      e,t,d,b=r
      return False,Box(e,t,d-e,b-t)
     self._motivo_leitura='Sigilo externo realmente desabilitado pelo Windows'
     return None,None
    if not acessivel(pagina,h,r):self._motivo_leitura='Caixa Sigilo externo fora da área acessível';return None,None
    if w.GetWindowLong(h,-16)&15 in (2,3,5,6):
     valor=mensagem(h,0x00F0)
     if valor in (0,1):
      self._motivo_leitura=None;e,t,d,b=r
      return bool(valor),Box(e,t,d-e,b-t)
  resultado=super().estado_sigilo(captura)
  if resultado[0] is None:self._motivo_leitura='Sigilo externo não identificado; não presumir ausência de sigilo'
  return resultado
 def protocolo_pelo_valor_nativo(self,pagina,cs):
  """TLabel do Delphi pode ser desenhado sem HWND. Ler o valor do Edit
  sem depender da enumeração do rótulo Nº do protocolo.
  """
  if not getattr(self,'processo_confirmado',False):return None
  import win32gui as w
  e,t,d,b=w.GetWindowRect(pagina)
  esquerda=e+int((d-e)*.38);topo=t;fim=t+int((b-t)*.40)
  arvore=getattr(self,'arvore_nativa',None)
  if arvore and w.IsWindow(arvore):
   l,c,r,f=w.GetWindowRect(arvore);esquerda=max(e,r-5);topo=max(t,c-20);fim=min(b,c+65)
  encontrados=set()
  padrao=r'[A-Z]{3,6}\s*\.\s*\d{2}\s*\.\s*\d{6,12}\s*-\s*\d{1,2}'
  for h,n,classe,ret in cs:
   l,c,r,f=ret
   if not any(k in classe for k in ('EDIT','TEXT','MASK','STATIC','LABEL')):continue
   if not(esquerda<=l<r<=d and topo<=c<f<=fim and 45<=r-l<=600 and 10<=f-c<=50):continue
   texto=n if re.fullmatch(padrao,n) else texto_controle(h)
   if not texto:continue
   texto=normalizar(texto)
   if re.fullmatch(padrao,texto):encontrados.add(texto)
  if len(encontrados)>1:raise RuntimeError('Mais de um protocolo distinto no painel de dados da petição; nenhuma alteração enviada.')
  if encontrados:
   if not getattr(self,'_protocolo_por_valor_registrado',False):
    self.log('Protocolo identificado pelo valor do campo nativo, sem depender do rótulo desenhado pelo SAJ.')
    self._protocolo_por_valor_registrado=True
   return 'nativo:'+next(iter(encontrados))
  return None
 def protocolo_visual_do_campo(self,pagina,cs,captura=None):
  """Assinatura visual do Edit real quando o SAJ não expõe seu texto.
  Mantém a conferência visual aprovada, sem depender do rótulo TLabel.
  """
  if not getattr(self,'processo_confirmado',False):return None
  arvore=getattr(self,'arvore_nativa',None)
  if not arvore or self.linha() not in getattr(self,'itens_nativos',()):return None
  import win32gui as w
  e,t,d,b=w.GetWindowRect(pagina);l,c,r,f=w.GetWindowRect(arvore)
  candidatos=[]
  for h,n,classe,ret in cs:
   x,y,z,fim=ret
   if not any(k in classe for k in ('EDIT','TEXT','MASK')):continue
   if not(max(e,r-5)<=x<z<=d and max(t,c-20)<=y<fim<=min(b,c+65)):continue
   # O campo protocolo é largo; Volumes e cabeçalhos ficam excluídos.
   if not(120<=z-x<=500 and 10<=fim-y<=40):continue
   # Uma legenda/valor não reconhecido também pode pertencer ao Edit.
   # A conferência por imagem independe da disponibilidade do WM_GETTEXT.
   if not acessivel(pagina,h,ret):continue
   candidatos.append((h,ret))
  # Controles compostos podem expor duas camadas do mesmo Edit.
  retangulos={ret for _,ret in candidatos}
  # Delphi pode expor o contêiner e o Edit interno, ambos sem texto.
  # Escolher a camada interna somente quando houver contenção completa.
  retangulos={a for a in retangulos if not any(
   a!=b and a[0]<=b[0]<b[2]<=a[2] and a[1]<=b[1]<b[3]<=a[3]
   for b in retangulos)}
  if len(retangulos)!=1:
   self._motivo_protocolo_visual='campo visual não único: '+str(len(retangulos))+' candidato(s)'
   return None
  x,y,z,fim=retangulos.pop()
  imagem=(captura.crop((x,y,z,fim)) if captura is not None else
          self.pg.screenshot(region=(x,y,z-x,fim-y)))
  assinatura=self.api_peticoes.assinatura_protocolo(imagem)
  if assinatura is None:
   self._motivo_protocolo_visual='campo visual localizado, mas sem caracteres reconhecidos'
   return None
  self._motivo_protocolo_visual=None
  if not getattr(self,'_protocolo_visual_campo_registrado',False):
   self.log('Protocolo conferido pela imagem do campo nativo; texto não exposto pelo SAJ.')
   self._protocolo_visual_campo_registrado=True
  return 'visual-campo:'+assinatura
 def protocolo_pela_tela(self,pagina,captura=None):
  """Última alternativa para campos desenhados sem um controle do Windows."""
  import win32gui as w
  if not getattr(self,'processo_confirmado',False):return None
  arvore=getattr(self,'arvore_nativa',None)
  if not arvore or not w.IsWindow(arvore):return None
  identidade=self.linha()
  if identidade not in getattr(self,'itens_nativos',()):return None
  e,t,d,b=w.GetWindowRect(pagina)
  _,topo,direita,_=w.GetWindowRect(arvore)
  l,c,r,f=area_util(pagina)
  x,y=max(e,l,direita),max(t,c,topo-45)
  z,fim=min(d,r),min(b,f,topo+85)
  if z-x<100 or fim-y<40:return None
  # Uma janela por cima não pode fornecer o texto usado na conferência.
  for ponto in ((x+5,y+5),((x+z)//2,(y+fim)//2),(z-5,fim-5)):
   h=w.WindowFromPoint(ponto)
   if h!=pagina and not (h and w.IsChild(pagina,h)):return None
  im=(captura.crop((x,y,z,fim)) if captura is not None else
      self.pg.screenshot(region=(x,y,z-x,fim-y)))
  chave=(pagina,identidade,(x,y,z,fim),im.tobytes())
  anterior=getattr(self,'_ocr_protocolo',None)
  if anterior is not None and anterior[0]==chave:return anterior[1]
  linhas=self.ler_protocolo_ocr(im)
  if self.linha()!=identidade:return None
  rotulos=[]
  for linha in linhas:
   palavras=linha.get('words') or [linha]
   for i,palavra in enumerate(palavras):
    if normalizar(palavra['text']).rstrip(':')!='PROTOCOLO':continue
    inicio=i
    if i and normalizar(palavras[i-1]['text'])=='DO':inicio-=1
    if inicio and re.fullmatch(r'N[º°O.]?',normalizar(palavras[inicio-1]['text'])):inicio-=1
    rotulos.append((palavras[inicio]['left'],palavra['top']))
  valores=set()
  if len(rotulos)==1:
   esquerda,altura=rotulos[0]
   for linha in linhas:
    palavras=linha.get('words') or [linha]
    partes=[p for p in palavras if 3<p['top']-altura<=45 and
            esquerda-12<=p['left']<=esquerda+170]
    for i,palavra in enumerate(partes):
     if abs(palavra['left']-esquerda)>24:continue
     for j in range(i+1,len(partes)+1):
      texto=normalizar(''.join(p['text'] for p in partes[i:j])).replace(' ','')
      if re.fullmatch(r'[A-Z]{3,6}\.\d{2}\.\d{6,12}-\d{1,2}',texto):
       valores.add(texto)
  valor='ocr:'+next(iter(valores)) if len(valores)==1 else None
  if valor is None and len(rotulos)==1:
   # O rótulo localiza o campo. A assinatura visual aprovada compara seus
   # caracteres mesmo quando o OCR não transcreve a pontuação do protocolo.
   esquerda,altura=rotulos[0]
   abaixo=[p for linha in linhas for p in (linha.get('words') or [linha])
           if 3<p['top']-altura<=35 and abs(p['left']-esquerda)<=24
           and re.search(r'[0-9]',p['text'])]
   if len(abaixo)==1:
    p=abaixo[0]
    l=max(0,int(p['left'])-2)
    c=max(0,int(p['top'])-2)
    r=min(im.width,int(p['left']+p['width'])+2)
    f=min(im.height,int(p['top']+p['height'])+2)
    assinatura=self.api_peticoes.assinatura_protocolo(im.crop((l,c,r,f)))
    if assinatura is not None:valor='imagem-protocolo:'+assinatura

  self._ocr_protocolo=(chave,valor)
  if valor:self.log('Protocolo conferido pelo rótulo e valor na imagem do cadastro.')
  return valor

 def protocolo(self,captura=None):
  pagina=self.localizar_cadastro_nativo()
  if self.leitura_visual_original(pagina,('protocolo',)):
   original=super().protocolo(captura)
   if original is not None:return original
  if pagina is not None:
   cs=controles(pagina,self.pid);rotulos=[r for _,n,_,r in cs if 'PROTOCOLO' in n and len(n)<60]
   campos=[]
   for l,t,r,b in rotulos:
    campos.extend((h,ret) for h,_,c,ret in cs if 'EDIT' in c and abs(ret[0]-l)<=30 and b-4<=ret[1]<=b+35 and 60<=ret[2]-ret[0]<=500)
   campos=list(dict.fromkeys(campos))
   if len(campos)==1:
    h,r=campos[0];texto=texto_controle(h)
    if texto and re.search(r'\d',texto):return 'nativo:'+normalizar(texto)
    if acessivel(pagina,h,r):
     e,t,d,b=r;imagem=self.pg.screenshot(region=(e,t,d-e,b-t))
     assinatura=self.api_peticoes.assinatura_protocolo(imagem)
     if assinatura is not None:return assinatura
   valor=self.protocolo_pelo_valor_nativo(pagina,cs)
   if valor is not None:return valor
   visual=self.protocolo_visual_do_campo(pagina,cs,captura)
   if visual is not None:return visual
   if getattr(self,'arvore_nativa',None) and getattr(self,'itens_nativos',()):
    ocr=self.protocolo_pela_tela(pagina,captura)
    if ocr is not None:return ocr
   if self.cadastro_cortado(pagina):return None
  return super().protocolo(captura)
 def diagnosticar_dados(self):
  estado,_=self.estado_sigilo();motivo=getattr(self,'_motivo_leitura',None)
  protocolo=self.protocolo();motivos=[]
  if estado is None:motivos.append(motivo or 'caixa Sigilo externo não identificada')
  if protocolo is None:
   motivos.append('protocolo da petição não identificado')
   if getattr(self,'_motivo_protocolo_visual',None):motivos.append(self._motivo_protocolo_visual)
  if not motivos:motivos.append('caixa/protocolo não estabilizados em duas leituras')
  self._motivo_leitura='; '.join(motivos)
  self.log('Conferência pendente: '+self._motivo_leitura+'. Nenhuma alteração enviada.')
 def esperar_dados(self,tempo=None):
  tempo=self.api_peticoes.TEMPO_CONFERENCIA if tempo is None else tempo
  resultado=super().esperar_dados(tempo=tempo)
  if resultado[0] is not None:return resultado
  self.log('Dados da petição ainda não confirmados; reler a mesma seleção por até 3 segundos, sem alterar sigilo.')
  resultado=super().esperar_dados(tempo=3)
  if resultado[0] is None:self.diagnosticar_dados()
  return resultado
 def preparar_retomada_cadastro(self,reabrir=False):
  pagina=self.localizar_cadastro_nativo()
  if pagina is not None and getattr(self,'arvore_nativa',None) and self.cadastro_cortado(pagina):
   self.ativar_cadastro_nativo(pagina)
   self.log('Cadastro parcialmente fora da tela: retomar pela árvore nativa, sem exigir título visível.')
   return False
  return super().preparar_retomada_cadastro(reabrir=reabrir)
 def confirmar_fechamento_cadastro(self,pagina,tempo=5):
  import win32gui as w
  limite=time.monotonic()+tempo
  while w.IsWindow(pagina) and w.IsWindowVisible(pagina):
   self.verificar()
   if time.monotonic()>=limite:raise RuntimeError('Alt+F/Fechar enviado, mas o cadastro continua aberto. F5 não enviado.')
   self.aguardar(.1)
  self.log('Fechamento real do cadastro confirmado pelo Windows; F5 liberado somente nos autos.')
 def executar_no_processo_atual(self):
  resultado=super().executar_no_processo_atual()
  if self.nao_identificadas:
   raise RuntimeError(f'Conferência incompleta: {self.nao_identificadas} petição(ões) com dados não confirmados; {self.salvas} retirada(s) já salva(s) preservada(s).')
  return resultado
