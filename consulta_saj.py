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


def dentro(caixa, area):
    x, y, w, h = map(int, area)
    return (x <= caixa.left and y <= caixa.top and
            caixa.left + caixa.width <= x + w and caixa.top + caixa.height <= y + h)


@dataclass(frozen=True)
class Alvo:
    hwnd: int
    texto: str
    classe: str
    caixa: object


class ConsultaIndisponivel(RuntimeError):
    """O próprio SAJ desabilitou a pesquisa enquanto carrega."""


class LeitorConsultaWindows:
    def __init__(self, motor):
        self.motor = motor

    def conferir(self, janela):
        import win32gui as w
        import win32process as p
        hwnd = int(janela.handle)
        if not w.IsWindow(hwnd) or not w.IsWindowVisible(hwnd):
            raise RuntimeError('A janela da pesquisa foi fechada ou não está visível.')
        if not w.IsWindowEnabled(hwnd):
            raise ConsultaIndisponivel('O SAJ ainda está carregando a pesquisa.')
        if w.GetForegroundWindow() != hwnd:
            raise RuntimeError('Outra janela está ativa; aguardar retorno ao SAJ.')
        pid = p.GetWindowThreadProcessId(hwnd)[1]
        esperado = getattr(self.motor, 'pid_saj', None)
        if esperado is not None and esperado != pid:
            raise RuntimeError('A pesquisa mudou para outro processo do Windows.')
        return hwnd, pid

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
        self.leitor_consulta().conferir(janela)
        return janela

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
        if atual.size != captura.size or hashlib.sha256(atual.tobytes()).digest() != assinatura[2]:
            return None
        from pyscreeze import Box
        alvos = []
        for l in linhas:
            caixa = Box(int(area[0]+l['left']),int(area[1]+l['top']),int(l['width']),int(l['height']))
            if dentro(caixa,area) and self.leitor_consulta().visivel(caixa,janela):
                alvos.append(Alvo(0,l['text'],'OCR',caixa))
        caixa = self.rodape_textual(alvos)
        resultado = None if caixa is False else caixa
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

    def caixa_resultado_visivel(self):
        caixa, estado, fundo = super().caixa_resultado_visivel()
        self._ultima_caixa_resultado = caixa
        return caixa, estado, fundo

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
