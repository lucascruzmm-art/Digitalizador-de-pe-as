"""Alvos da consulta do Fluxo: contexto nativo e texto do rodapé, sem rede."""
from dataclasses import dataclass
import hashlib
import re
import time
import unicodedata


def normalizar(texto):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFD', str(texto))
                            if unicodedata.category(c) != 'Mn').upper().replace('&', '').split())


def estado_rodape(texto):
    m = re.fullmatch(r'MOSTRANDO\s*(\d+)(?:\s*[-–]\s*(\d+))?\s*DE\s*(\d+)(?:\s+REGISTROS?)?\.?', normalizar(texto))
    if not m:
        return None
    inicio, fim, total = int(m[1]), int(m[2] or m[1]), int(m[3])
    if inicio == fim == total == 1:
        return 'unico'
    return 'vazio' if total == 0 else 'multiplo'


def caixa_por_numero(imagem, linhas, processo):
    """Alternativa sem modelo: CNJ completo e uma única caixa ao lado da linha."""
    import cv2
    import numpy as np
    from pyscreeze import Box
    numero=re.sub(r'\D','',str(processo))
    if len(numero)!=20:return None
    # Aceita apenas o CNJ completo, nunca prefixos nem números de outro processo.
    padrao=r'(?<!\d)'+r'[\s.\-/]*'.join(numero)+r'(?!\d)'
    certas=[l for l in linhas if re.search(padrao,l.get('text',''))]
    if len(certas)!=1:return None
    linha=certas[0];lx=int(linha['left']);ly=int(linha['top']);lh=int(linha['height'])
    cinza=np.asarray(imagem.convert('L'))
    bordas=cv2.Canny(cinza,20,65)
    contornos,_=cv2.findContours(bordas,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    candidatos=[]
    for contorno in contornos:
        x,y,w,h=cv2.boundingRect(contorno)
        if not (9<=w<=42 and 9<=h<=42 and .8<=w/h<=1.25):continue
        if not (lx-110<=x and x+w<=lx+3 and abs(y+h/2-(ly+lh/2))<=max(lh,h)*.6):continue
        box=Box(x,y,w,h)
        if marca_de_expansao(imagem,box):continue
        leitura=checkbox_ancorado(imagem,box)
        if leitura is None:continue
        if any(abs(x-c[0].left)<=3 and abs(y-c[0].top)<=3 for c in candidatos):continue
        candidatos.append(leitura)
    return candidatos[0] if len(candidatos)==1 else None


def dentro(caixa, area):
    x, y, w, h = map(int, area)
    return (x <= caixa.left and y <= caixa.top and
            caixa.left + caixa.width <= x + w and caixa.top + caixa.height <= y + h)


def marca_de_expansao(imagem, caixa):
    """Distingue o +/− ortogonal da árvore dos traços de um checkbox."""
    import numpy as np
    x,y,w,h = map(int,caixa)
    margem = max(2,int(round(min(w,h)*.18)))
    miolo = np.asarray(imagem.crop((x+margem,y+margem,x+w-margem,y+h-margem)).convert('L'))
    if not miolo.size:
        return False
    yy,xx = np.nonzero(miolo < 155)
    if len(xx)<3:
        return False
    largura,altura = int(xx.max()-xx.min()+1),int(yy.max()-yy.min()+1)
    if largura>=3 and altura<=max(2,int(miolo.shape[0]*.25)):
        return True
    if altura>=3 and largura<=max(2,int(miolo.shape[1]*.25)):
        return True
    if min(largura,altura)<4:
        return False
    mascara = miolo < 155
    linha = int(mascara.sum(axis=1).argmax())
    coluna = int(mascara.sum(axis=0).argmax())
    faixa = max(1,int(round(min(largura,altura)*.10)))
    cruz = (abs(yy-linha)<=faixa) | (abs(xx-coluna)<=faixa)
    return bool(mascara[linha,:].sum()>=largura*.8
                and mascara[:,coluna].sum()>=altura*.8 and float(cruz.mean())>=.94)


def caixas_de_processo(imagem, candidatos, ancora=None):
    validas = [(caixa,estado,fundo) for caixa,estado,fundo in candidatos
               if not marca_de_expansao(imagem,caixa)]
    if ancora is not None:
        validas = [(caixa,estado,fundo) for caixa,estado,fundo in validas
                   if abs(caixa.left-ancora.left)<=3 and abs(caixa.top-ancora.top)<=3]
    return validas


def checkbox_ancorado(imagem,esperada):
    """Lê a mesma caixa por borda/contraste, inclusive tique branco em azul."""
    import cv2
    import numpy as np
    from pyscreeze import Box
    rgb=np.asarray(imagem.convert('RGB'),dtype=np.uint8)
    x,y,w,h=map(int,esperada)
    e=max(0,x-4);t=max(0,y-4);d=min(rgb.shape[1],x+w+4);b=min(rgb.shape[0],y+h+4)
    rec=rgb[t:b,e:d]
    if rec.size==0:return None
    cinza=cv2.cvtColor(rec,cv2.COLOR_RGB2GRAY)
    bordas=cv2.Canny(cinza,20,65)
    contornos,_=cv2.findContours(bordas,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    caixas=[]
    for contorno in contornos:
        l,c,a,z=cv2.boundingRect(contorno)
        if not (abs(e+l-x)<=3 and abs(t+c-y)<=3 and abs(a-w)<=4 and abs(z-h)<=4 and min(a,z)>=8):continue
        hull=cv2.convexHull(contorno)
        poligono=cv2.approxPolyDP(hull,.04*cv2.arcLength(hull,True),True)
        if not 4<=len(poligono)<=8 or cv2.contourArea(hull)<.75*a*z:continue
        caixas.append((l,c,a,z))
    if not caixas:
        # Borda colorida pode se ligar ao tique no Canny. Conferir os quatro
        # lados do quadrado na vizinhança ancorada, sem buscar outra linha.
        exterior=np.concatenate((rec[0,:,:],rec[-1,:,:],rec[:,0,:],rec[:,-1,:]),axis=0)
        base=np.median(exterior.astype('int16'),axis=0)
        contraste=np.max(np.abs(rec.astype('int16')-base),axis=2)>35
        candidatos=[]
        for dx in range(-2,3):
            for dy in range(-2,3):
                for dw in range(-2,3):
                    for dh in range(-2,3):
                        l=x-e+dx;c=y-t+dy;a=w+dw;z=h+dh
                        if l<0 or c<0 or l+a>rec.shape[1] or c+z>rec.shape[0] or min(a,z)<8:continue
                        lados=[contraste[c,l+2:l+a-2],contraste[c+z-1,l+2:l+a-2],contraste[c+2:c+z-2,l],contraste[c+2:c+z-2,l+a-1]]
                        if all(f.size and float(f.mean())>=.65 for f in lados):
                            candidatos.append((sum(float(f.mean()) for f in lados)-.01*(abs(dx)+abs(dy)+abs(dw)+abs(dh)),(l,c,a,z)))
        if candidatos:caixas=[max(candidatos,key=lambda q:q[0])[1]]
    if not caixas:return None
    l,c,a,z=min(caixas,key=lambda q:abs(q[0]+e-x)+abs(q[1]+t-y)+abs(q[2]-w)+abs(q[3]-h))
    margem=max(2,int(round(min(a,z)*.20)))
    miolo=cinza[c+margem:c+z-margem,l+margem:l+a-margem]
    if min(miolo.shape,default=0)<4:return None
    miolo_rgb=rec[c+margem:c+z-margem,l+margem:l+a-margem].astype('int16')
    colorido=miolo_rgb.max(axis=2)-miolo_rgb.min(axis=2)>55
    fundo=float(np.median(miolo[colorido])) if float(colorido.mean())>.15 else float(np.median(miolo))
    mascara=miolo<min(160,fundo-45) if fundo>=180 else (miolo>max(180,fundo+50))|(miolo<max(0,fundo-60))
    yy,xx=np.nonzero(mascara)
    if len(xx)<=max(1,int(miolo.size*.035)):
        estado=False if fundo>=210 else None
    else:
        estado=None
        largura=int(xx.max()-xx.min()+1);altura=int(yy.max()-yy.min()+1)
        if largura>=3 and altura>=3:
            linha=int(mascara.sum(axis=1).argmax());coluna=int(mascara.sum(axis=0).argmax())
            cruz=(abs(yy-linha)<=1)|(abs(xx-coluna)<=1)
            if (mascara[linha,:].sum()>=largura*.8 and mascara[:,coluna].sum()>=altura*.8 and float(cruz.mean())>=.94):return None
            # Tique: vértice inferior entre os braços, com diagonal direita longa.
            for ponta in range(int(xx.min())+1,int(xx.max())):
                centro=yy[abs(xx-ponta)<=1];esquerda=yy[xx<ponta-1];direita=yy[xx>ponta+1]
                if len(centro) and len(esquerda) and len(direita):
                    base=float(np.percentile(centro,75))
                    if base-float(np.median(esquerda))>=1 and base-float(np.median(direita))>=1:
                        estado=True;break
    if estado is None:return None
    # A caixa é ancorada na linha já conferida; fundo da linha não determina o estado.
    return Box(e+l,t+c,a,z),estado,'contraste'


@dataclass(frozen=True)
class Alvo:
    hwnd: int
    texto: str
    classe: str
    caixa: object


class ConsultaIndisponivel(RuntimeError):
    """O próprio SAJ desabilitou a pesquisa enquanto carrega."""


def fluxo_vinculado(janela, raiz, gui):
    """Fluxo independente só é aceito quando está ligado ao mesmo SAJ."""
    if (not normalizar(gui.GetWindowText(janela)).startswith('FLUXO DE TRABALHO')
            or gui.GetClassName(janela) == '#32770'):
        return False
    atual, vistos = janela, set()
    while atual and atual not in vistos:
        if atual == raiz:
            return True
        vistos.add(atual)
        atual = gui.GetWindow(atual,4) or gui.GetParent(atual)
    return False


class LeitorConsultaWindows:
    def __init__(self, motor):
        self.motor = motor

    def conferir(self, janela):
        import win32gui as w
        import win32process as p
        hwnd = int(janela.handle)
        if not w.IsWindow(hwnd) or not w.IsWindowVisible(hwnd):
            raise RuntimeError('A janela da pesquisa foi fechada ou não está visível.')
        raiz = int(w.GetAncestor(hwnd, 2) or hwnd)
        pid = p.GetWindowThreadProcessId(raiz)[1]
        esperado = getattr(self.motor, 'pid_saj', None)
        pid_consulta = p.GetWindowThreadProcessId(hwnd)[1]
        if esperado is not None and esperado not in (pid,pid_consulta):
            raise RuntimeError('O processo da janela de consulta mudou; contexto não confirmado: PID esperado '
                               +str(esperado)+', PID da janela '+str(pid_consulta)+', raiz '+str(pid)+'.')
        ativo = int(w.GetForegroundWindow() or 0)
        if not ativo or not w.IsWindow(ativo):
            raise ConsultaIndisponivel('Aguardando o SAJ recuperar o foco da consulta.')
        raiz_ativa = int(w.GetAncestor(ativo, 2) or ativo)
        pid_ativo = p.GetWindowThreadProcessId(ativo)[1]
        if (raiz_ativa != raiz and pid_ativo == pid and w.IsWindowEnabled(raiz)
                and fluxo_vinculado(raiz_ativa,raiz,w)):
            raiz = raiz_ativa
        if raiz_ativa != raiz or pid_ativo != pid:
            titulo = w.GetWindowText(ativo)
            raise ConsultaIndisponivel('Aguardando retorno à consulta do SAJ; janela ativa: '
                                      + repr(titulo) + ' (PID ' + str(pid_ativo) + ').')
        if (not w.IsWindowEnabled(hwnd) or not w.IsWindowEnabled(raiz)
                or not w.IsWindowEnabled(ativo)):
            raise ConsultaIndisponivel('O SAJ ainda está carregando a pesquisa.')
        if w.GetClassName(ativo) == '#32770':
            raise ConsultaIndisponivel('Aguardando fechamento da caixa de diálogo do SAJ.')
        return raiz, pid

    def visivel(self, caixa, janela, controle=None):
        import win32gui as w
        import win32process as p
        hwnd, pid = self.conferir(janela)
        ponto = (int(caixa.left + caixa.width // 2), int(caixa.top + caixa.height // 2))
        sobre = w.WindowFromPoint(ponto)
        if (not sobre or p.GetWindowThreadProcessId(sobre)[1] != pid or
                w.GetAncestor(sobre, 2) != w.GetAncestor(hwnd, 2)):
            return False
        if controle and sobre != controle and not w.IsChild(controle, sobre):
            return False
        return True

    def alvos(self, janela, area, botoes=False):
        import win32gui as w
        from pyscreeze import Box
        hwnd, pid = self.conferir(janela)
        alvos = []
        def ler(h, extra):
            self.motor.verificar()
            if not w.IsWindowVisible(h):
                return
            classe = normalizar(w.GetClassName(h))
            # Campos de entrada não comprovam o resultado da consulta.
            if any(t in classe for t in ('EDIT', 'MEMO', 'COMBO')):
                return
            if botoes and ('BUTTON' not in classe or not w.IsWindowEnabled(h)):
                return
            texto = w.GetWindowText(h).strip()
            if not texto:
                return
            l, t, r, b = w.GetWindowRect(h)
            caixa = Box(l, t, r-l, b-t)
            if r > l and b > t and dentro(caixa, area) and self.visivel(caixa, janela, h):
                alvos.append(Alvo(int(h), texto, classe, caixa))
        w.EnumChildWindows(hwnd, ler, None)
        return alvos


class ConsultaConferida:
    """Complementa o motor aprovado; seleção e gravação mantêm o fluxo próprio."""
    def leitor_consulta(self):
        if not hasattr(self, '_leitor_consulta'):
            self._leitor_consulta = LeitorConsultaWindows(self)
        return self._leitor_consulta

    def janela_pesquisa_conferida(self):
        janela = getattr(self, 'janela_consulta', None)
        if janela is None:
            aba = getattr(self, 'aba_pesquisa', None) or self.garantir_pesquisar()
            self.aba_pesquisa = aba
            janela = self.api_consulta.janela_saj_no_ponto(aba)
        raiz,pid = self.leitor_consulta().conferir(janela)
        if int(janela.handle) != int(raiz):
            from pywinauto import Desktop
            janela = Desktop(backend='win32').window(handle=raiz).wrapper_object()
        self.janela_consulta = janela
        self.pid_saj = pid
        return janela

    def retornar_foco_do_robo(self):
        # Retoma apenas quando o próprio aplicativo tomou foco, nunca de outro programa.
        import os
        try:
            import win32gui as w
            import win32process as p
        except ImportError:return False
        janela=getattr(self,'janela_consulta',None)
        base=int(getattr(janela,'handle',0) or 0)
        ativo=w.GetForegroundWindow()
        if not base or not ativo or not w.IsWindow(base):return False
        if p.GetWindowThreadProcessId(ativo)[1]!=os.getpid():return False
        raiz=w.GetAncestor(base,2) or base
        esperado=getattr(self,'pid_saj',None)
        if esperado is None or p.GetWindowThreadProcessId(raiz)[1]!=esperado:return False
        if not w.IsWindowEnabled(raiz) or not w.IsWindowVisible(raiz):return False
        self.verificar()
        try:w.SetForegroundWindow(raiz)
        except Exception:return False
        self.log('Foco devolvido da janela do robô à consulta SAJ conhecida; nenhum comando de documentos enviado.')
        return True

    def verificar_foco_consulta(self):
        # Uma troca transitória de foco após Alt+C não é falha imediata da linha.
        # Aguarda sem ativar outro programa nem enviar teclas enquanto encoberto.
        prazo=20 if getattr(self,'_consulta_abertura_autos',False) else 5
        limite = time.monotonic()+prazo
        avisou = False
        while True:
            self.verificar()
            try:
                return self.janela_pesquisa_conferida()
            except ConsultaIndisponivel as exc:
                self.retornar_foco_do_robo()
                if time.monotonic() >= limite:
                    raise RuntimeError('O SAJ não recuperou o foco da pesquisa em '+str(prazo)+' segundos. '
                                       + str(exc)) from None
                if not avisou:
                    self.log('Aguardando o foco voltar à consulta do SAJ, sem enviar teclas.')
                    avisou = True
                self.aguardar(min(.2,max(0,limite-time.monotonic())))

    def conferir_caixa_da_linha(self, caixa):
        self.verificar_foco_consulta()
        janela = self.api_consulta.janela_saj_no_ponto(caixa)
        raiz_linha,_ = self.leitor_consulta().conferir(janela)
        raiz_consulta,_ = self.leitor_consulta().conferir(self.janela_consulta)
        if raiz_linha != raiz_consulta:
            raise RuntimeError('A caixa do resultado não pertence à janela da consulta.')

    def selecionar_processo(self, registro):
        self._ancora_selecao = None
        try:
            return self.selecionar_e_conferir_processo(registro)
        finally:
            self._ancora_selecao = None

    def selecionar_e_conferir_processo(self, registro):
        self.verificar_foco_consulta()
        caixa, marcada, fundo = self.caixa_resultado_visivel()
        rodape = self.localizar('obs_rodape',tempo=0,opcional=True)
        if caixa is None or rodape is None:
            raise RuntimeError('Linha e resultado único precisam estar confirmados antes da seleção.')
        self.conferir_caixa_da_linha(caixa)
        if marcada is True:
            self.log('A caixa do processo já está marcada. Seguir sem enviar Espaço.')
            return
        if marcada is not False:
            raise RuntimeError('Estado da caixa não identificado; nenhum Espaço foi enviado.')
        self._ancora_selecao = caixa
        for tentativa in (1,2):
            self.conferir_caixa_da_linha(caixa)
            self.log('Seleção: Espaço '+str(tentativa)+'/2; conferir se a caixa ficou marcada.')
            self.pg.press('space')
            self.aguardar(.5)
            if self.aguardar_caixa_marcada(caixa,tempo=1.5):
                self.log('Caixa marcada e conferida após '+str(tentativa)+' Espaço(s).')
                return
            atual,estado,_ = self.caixa_resultado_visivel()
            mesma_linha = (atual is not None and abs(atual.left-caixa.left)<=3
                           and abs(atual.top-caixa.top)<=3)
            if mesma_linha and estado is True:
                self.log('Caixa marcada na reconferência; nenhuma tecla adicional enviada.')
                return
            if not mesma_linha or estado is not False:
                self.log('Seleção não confirmada: caixa esperada '+str(tuple(caixa))+'; caixa atual '+str(tuple(atual) if atual is not None else None)+'; estado '+str(estado)+'. Nenhuma tecla adicional enviada.')
                raise RuntimeError('A caixa não permaneceu desmarcada na mesma linha; nenhuma tecla adicional enviada.')
            caixa = atual
        # Recurso já existente: um único clique, somente com estado desmarcado
        # reconfirmado depois dos dois Espaços, nunca sobre caixa já marcada.
        self.conferir_caixa_da_linha(caixa)
        self.log('Dois Espaços não marcaram a caixa. Tentar um clique no centro e conferir.')
        self.pg.click(int(caixa.left+caixa.width//2),int(caixa.top+caixa.height//2))
        self.aguardar(.5)
        if self.aguardar_caixa_marcada(caixa,tempo=5):
            self.log('Caixa marcada e conferida após o clique.')
            return
        raise RuntimeError('Caixa não marcada após dois Espaços e um clique; Limpar/Editar não acionados.')

    def area_consulta(self, janela, rodape=False):
        area = self.regiao_janela(janela)
        if rodape:
            # Rodapé pode estar acima da antiga faixa inferior de 65%. Preserva
            # toda a largura do SAJ e procura abaixo da linha reconhecida.
            linha = getattr(self, '_ultima_caixa_resultado', None)
            if linha is not None and dentro(linha,area):
                x,y,w,h = area
                topo = linha.top + linha.height
                if topo < y+h:
                    area = (x,topo,w,y+h-topo)
        return self.api_consulta.normalizar_regiao(area, self.pg.size())

    def alvos_imagem_consulta(self, chave, area, janela):
        import pyscreeze
        api = self.api_consulta
        ref = api.carregar_referencia(chave)
        if ref.width > area[2] or ref.height > area[3]:
            return []
        try:
            caixas = self.pg.locateAllOnScreen(ref, confidence=.94, region=area, grayscale=False)
            caixas = list(caixas)
        except (self.pg.ImageNotFoundException, pyscreeze.ImageNotFoundException):
            caixas = []
        unicos = []
        for caixa in caixas:
            self.verificar()
            if not dentro(caixa, area) or not self.leitor_consulta().visivel(caixa, janela):
                continue
            captura = self.pg.screenshot(region=tuple(map(int, caixa)))
            confere = api.conferir_rodape if chave == 'obs_rodape' else api.conferir_aparencia_botao
            if not confere(ref, captura):
                continue
            if not any(abs(caixa.left-c.left) < max(6,caixa.width//2) and
                       abs(caixa.top-c.top) < max(6,caixa.height//2) for c in unicos):
                unicos.append(caixa)
        return unicos

    def avisar_consulta(self, texto):
        if texto != getattr(self, '_aviso_consulta', None):
            self.log(texto)
            self._aviso_consulta = texto

    def rodape_textual(self, alvos):
        rodapes = [(a, estado_rodape(a.texto)) for a in alvos if estado_rodape(a.texto)]
        # Não selecionar o primeiro de vários rodapés/contagens conflitantes.
        if len(rodapes) == 1 and rodapes[0][1] == 'unico':
            return rodapes[0][0].caixa
        if rodapes:
            self.avisar_consulta('Rodapé da consulta não confirma resultado único: ' + ' / '.join(a.texto for a,e in rodapes))
            return False
        return None

    def rodape_visual_completo(self, caixa, area):
        # Não aceitar "Mostrando 1 de 1" recortado do início de "1 de 10".
        inicio = int(caixa.left+caixa.width)
        largura = min(20,int(area[0]+area[2])-inicio)
        if largura < 8:
            return False
        margem = self.pg.screenshot(region=(inicio,int(caixa.top),largura,int(caixa.height))).convert('L')
        faixa = margem.crop((0,2,margem.width,max(3,margem.height-2)))
        return sum(v < 150 for v in faixa.getdata()) < 2

    def localizar_rodape_consulta(self, janela, area):
        # Texto nativo é independente de fonte/DPI e identifica também 0 ou >1.
        nativos = self.leitor_consulta().alvos(janela, area)
        nativo = self.rodape_textual(nativos)
        if nativo is False:
            return None
        if nativo is not None:
            self.avisar_consulta('Rodapé: resultado único confirmado pelo texto do Windows.')
            return nativo
        imagens = self.alvos_imagem_consulta('obs_rodape', area, janela)
        if len(imagens) == 1 and self.rodape_visual_completo(imagens[0],area):
            return imagens[0]
        if len(imagens) > 1:
            self.avisar_consulta('Mais de um rodapé visual; conferir o texto completo por OCR local.')
        self.verificar_foco_consulta()
        captura = self.pg.screenshot(region=area)
        assinatura = (tuple(area), captura.size, hashlib.sha256(captura.tobytes()).digest())
        cache = getattr(self, '_cache_ocr_consulta', None)
        if cache is not None and cache[0] == assinatura:
            return cache[1]
        agora = time.monotonic()
        if agora - getattr(self, '_ultimo_ocr_consulta', -100) < 2:
            return None
        self._ultimo_ocr_consulta = agora
        try:
            linhas = self.ler_ocr_consulta(captura)
        except self.api_consulta.ParadaSolicitada:
            raise
        except Exception as exc:
            self.avisar_consulta('Leitura local do rodapé indisponível: ' + str(exc))
            return None
        self.verificar_foco_consulta()
        # O OCR pode demorar. Não reutilizar sua resposta se a janela/tela mudou.
        self.leitor_consulta().conferir(janela)
        atual = self.pg.screenshot(region=area)
        if atual.size != captura.size:return None
        from pyscreeze import Box
        alvos = []
        for l in linhas:
            caixa = Box(int(area[0]+l['left']),int(area[1]+l['top']),int(l['width']),int(l['height']))
            if dentro(caixa,area) and self.leitor_consulta().visivel(caixa,janela):
                alvos.append(Alvo(0,l['text'],'OCR',caixa))
        caixa = self.rodape_textual(alvos)
        resultado = None if caixa is False else caixa
        if resultado is not None:
            # Animação ou relógio em outra parte do SAJ não invalida o rodapé.
            e=max(0,int(resultado.left-area[0])-3);t=max(0,int(resultado.top-area[1])-3)
            d=min(captura.width,int(resultado.left-area[0]+resultado.width)+3)
            b=min(captura.height,int(resultado.top-area[1]+resultado.height)+3)
            if atual.crop((e,t,d,b)).tobytes()!=captura.crop((e,t,d,b)).tobytes():return None
        self._cache_ocr_consulta = (assinatura,resultado)
        if resultado is not None:
            self.avisar_consulta('Rodapé: resultado único confirmado por OCR local.')
        return resultado

    def localizar_nova_consulta(self, janela, area):
        nativos = [a for a in self.leitor_consulta().alvos(janela,area,botoes=True)
                   if normalizar(a.texto).replace(' ', '') == 'NOVAPESQUISA']
        # Se houver painéis distintos, usa o painel Pesquisar reconhecido pelo SAJ.
        painel = None
        if len(nativos) > 1:
            painel = self.area_painel_consulta()
        if len(nativos) > 1 and painel:
            no_painel = [a for a in nativos if dentro(a.caixa,painel)]
            if no_painel:
                nativos = no_painel
        if len(nativos) == 1:
            self.avisar_consulta('Nova pesquisa localizada no botão ativo da janela do SAJ.')
            return nativos[0].caixa
        if len(nativos) > 1:
            raise RuntimeError('Mais de um botão Nova pesquisa ativo no contexto da consulta.')
        imagens = self.alvos_imagem_consulta('obs_nova',area,janela)
        if len(imagens) > 1 and painel is None:
            painel = self.area_painel_consulta()
        if len(imagens) > 1 and painel:
            no_painel = [c for c in imagens if dentro(c,painel)]
            if no_painel:
                imagens = no_painel
        if len(imagens) > 1:
            raise RuntimeError('Mais de um alvo Nova pesquisa visível na janela/painel ativos.')
        return imagens[0] if imagens else None

    def area_painel_consulta(self):
        aba = getattr(self,'aba_pesquisa',None)
        if aba is None:
            return None
        try:
            controle, dados = self.painel_pesquisa(aba)
            if controle is not None:
                r = controle.rectangle()
                return (r.left,r.top,r.right-r.left,r.bottom-r.top)
        except self.api_consulta.ParadaSolicitada:
            raise
        except (OSError,RuntimeError):
            pass
        return None

    def preparar_regiao_resultado(self):
        self._ancora_selecao = None
        self._ultima_caixa_resultado = None
        self._ultimo_estado_contraste = None
        self._ancora_numero_consulta=None
        self._ultimo_ocr_linha=-100
        return super().preparar_regiao_resultado()

    def consultar_processo(self,registro):
        self._processo_consulta=registro['processo']
        return super().consultar_processo(registro)

    def caixa_resultado_por_numero(self):
        from pyscreeze import Box
        numero=getattr(self,'_processo_consulta',None)
        if not numero:return None
        self.verificar_foco_consulta()
        area=self.area_linha_resultado
        captura=self.pg.screenshot(region=area)
        ancora=getattr(self,'_ancora_numero_consulta',None)
        if ancora is not None:
            return checkbox_ancorado(captura,ancora)
        agora=time.monotonic()
        if agora-getattr(self,'_ultimo_ocr_linha',-100)<3:return None
        self._ultimo_ocr_linha=agora
        try:
            linhas=self.ler_ocr_consulta(captura)
        except self.api_consulta.ParadaSolicitada:
            raise
        except Exception as exc:
            self.avisar_consulta('Alternativa de leitura da linha indisponível: '+str(exc))
            return None
        self.verificar_foco_consulta()
        leitura=caixa_por_numero(captura,linhas,numero)
        if leitura is None:return None
        # Reconferir a região da caixa e do CNJ, sem exigir que todo o SAJ fique imóvel.
        box=leitura[0]
        linha=next(l for l in linhas if re.sub(r'\D','',str(numero)) in re.sub(r'\D','',l.get('text','')))
        e=min(box.left,int(linha['left']));t=min(box.top,int(linha['top']))
        d=max(box.left+box.width,int(linha['left']+linha['width']));b=max(box.top+box.height,int(linha['top']+linha['height']))
        atual=self.pg.screenshot(region=area)
        if atual.crop((e,t,d,b)).tobytes()!=captura.crop((e,t,d,b)).tobytes():return None
        self._ancora_numero_consulta=box
        self.log('Linha reconhecida pelo número completo do processo e caixa por contraste; conferir resultado único antes de F12.')
        return leitura

    def caixa_resultado_visivel(self):
        from pyscreeze import Box
        self.verificar()
        x,y,w,h = self.area_linha_resultado
        captura = self.pg.screenshot(region=self.area_linha_resultado)
        referencia = self.api_consulta.carregar_referencia('obs_linha_resultado')
        candidatos = self.api_consulta.detectar_caixas_resultado(captura,referencia.width)
        ancora = getattr(self,'_ancora_selecao',None)
        local = None if ancora is None else Box(int(ancora.left-x),int(ancora.top-y),int(ancora.width),int(ancora.height))
        candidatos = caixas_de_processo(captura,candidatos,local)
        if len(candidatos)>1:
            raise RuntimeError('Mais de uma caixa de processo foi encontrada na área do resultado. Nenhuma caixa foi escolhida.')
        if not candidatos:
            if local is not None:
                leitura=checkbox_ancorado(captura,local)
                if leitura is not None:
                    c,estado,fundo=leitura
                    absoluto=Box(int(x+c.left),int(y+c.top),int(c.width),int(c.height))
                    self._ultima_caixa_resultado=absoluto
                    assinatura=(tuple(absoluto),estado)
                    if getattr(self,'_ultimo_estado_contraste',None)!=assinatura:
                        self.log('Caixa da mesma linha reconhecida por borda/contraste: '+('marcada' if estado else 'desmarcada')+'.')
                        self._ultimo_estado_contraste=assinatura
                    return absoluto,estado,fundo
            leitura=self.caixa_resultado_por_numero()
            if leitura is not None:
                c,estado,fundo=leitura
                absoluto=Box(int(x+c.left),int(y+c.top),int(c.width),int(c.height))
                self._ultima_caixa_resultado=absoluto
                return absoluto,estado,fundo
            self._ultima_caixa_resultado = None
            return None,None,None
        caixa,estado,fundo = candidatos[0]
        absoluto = Box(int(x+caixa.left),int(y+caixa.top),int(caixa.width),int(caixa.height))
        self._ultima_caixa_resultado = absoluto
        return absoluto,estado,fundo

    def localizar(self, chave, regiao=None, tempo=20, opcional=False):
        if chave not in ('obs_rodape','obs_nova'):
            return super().localizar(chave,regiao=regiao,tempo=tempo,opcional=opcional)
        try:
            return self.localizar_alvo_consulta(chave,tempo,opcional)
        except ConsultaIndisponivel:
            if opcional:
                return None
            raise

    def localizar_alvo_consulta(self,chave,tempo,opcional):
        janela = self.janela_pesquisa_conferida()
        area = self.area_consulta(janela,rodape=chave=='obs_rodape')
        limite = time.monotonic()+tempo
        while True:
            self.verificar()
            self.leitor_consulta().conferir(janela)
            caixa = (self.localizar_rodape_consulta(janela,area) if chave=='obs_rodape' else
                     self.localizar_nova_consulta(janela,area))
            if caixa is not None:
                return caixa
            if time.monotonic() >= limite:
                break
            self.aguardar(min(.2,max(0,limite-time.monotonic())))
        if not opcional:
            raise RuntimeError('Não localizado na janela ativa do SAJ: '+self.api_consulta.ALVOS[chave])
        return None
