import csv
import hashlib
import json
import os
import queue
import re
import threading
import time
import unicodedata
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

BASE = Path(__file__).resolve().parent
IMAGENS = BASE / 'imagens_peticoes'
LAYOUT = BASE / 'calibracao_peticoes.json'
HISTORICO = BASE / 'historico_sigilo_peticoes.csv'
TITULO = 'SAJ — Retira sigilo de petição — Beta 14'
MAX_ITENS = 1000
TEMPO_CONFERENCIA = .5
PAUSA_CLIQUE = .25
INTERVALO_LEITURA = .02
IMAGENS_ALVOS = {
    'cadastro': 'Menu Cadastro da barra superior do SAJ',
    'menu_peticoes': 'Petições Intermediárias e Incidentes Processuais (sem Excepcionais)',
    'titulo': 'Somente o texto do título Cadastro de Petições Intermediárias e Incidentes Processuais',
    'carregar_processo_atual': 'Seta de retorno ao lado de Processo: carregar o processo já aberto nos autos',
    'sigilo_marcado': 'Quadradinho MARCADO e texto Sigilo externo, habilitados',
    'sigilo_desmarcado': 'Quadradinho DESMARCADO e texto Sigilo externo, habilitados',
    'salvar': 'Salvar HABILITADO no rodapé do cadastro',
    'fechar': 'Fechar no rodapé do cadastro',
}
AREAS_ALVOS = {
    'autos_processo': 'LEGADO/OPCIONAL: área do campo dos autos; não é usada na conferência da Beta 14',
    'lista': 'PAINEL ESQUERDO DO CADASTRO: processo + petições + espaço vazio; sem título e barras (não é a lista de documentos dos autos)',
    'protocolo': 'CAIXA Nº do protocolo à direita: somente o interior preenchido (ex.: WEFM...), com uma petição selecionada',
}
GLOBAIS = {'cadastro', 'menu_peticoes', 'titulo', 'autos_processo'}

BASE_TITULO = '_base_titulo'
PREFIXO_CAPTURA = '_captura_'
RELATIVOS = (set(IMAGENS_ALVOS) | set(AREAS_ALVOS)) - GLOBAIS


def registrar_calibragem(layout, chave, retangulo):
    dados = {k: list(v) for k, v in layout.items()}
    retangulo = [int(v) for v in retangulo]
    if chave == 'titulo':
        anterior = dados.get(BASE_TITULO)
        if anterior != retangulo:
            for item in RELATIVOS:
                if item in dados:
                    dados['_anterior_' + item] = dados.pop(item)
                if anterior is not None:
                    dados.pop(PREFIXO_CAPTURA + item, None)
        dados[BASE_TITULO] = retangulo
        for item in RELATIVOS:
            absoluto = dados.get(PREFIXO_CAPTURA + item)
            if absoluto is not None:
                dados[item] = [
                    int(absoluto[0] - retangulo[0]),
                    int(absoluto[1] - retangulo[1]),
                    int(absoluto[2]), int(absoluto[3])
                ]
    else:
        dados[PREFIXO_CAPTURA + chave] = retangulo
        if chave in GLOBAIS:
            dados[chave] = retangulo
        elif BASE_TITULO in dados:
            origem = dados[BASE_TITULO]
            dados[chave] = [
                int(retangulo[0] - origem[0]),
                int(retangulo[1] - origem[1]),
                int(retangulo[2]), int(retangulo[3])
            ]
        else:
            dados.pop(chave, None)
    return dados


def calibragem_pronta(chave, layout):
    if chave == 'titulo':
        return (IMAGENS / 'titulo.png').is_file() and BASE_TITULO in layout
    if chave in IMAGENS_ALVOS and not (IMAGENS / (chave + '.png')).is_file():
        return False
    if chave in GLOBAIS:
        return chave in layout if chave in AREAS_ALVOS else True
    return chave in layout and BASE_TITULO in layout


def titulo_por_contornos(referencia, captura):
    import cv2
    import numpy as np
    from collections import namedtuple
    Caixa = namedtuple('Caixa', 'left top width height')
    ref = cv2.cvtColor(np.asarray(referencia.convert('RGB')), cv2.COLOR_RGB2GRAY)
    tela = cv2.cvtColor(np.asarray(captura.convert('RGB')), cv2.COLOR_RGB2GRAY)
    h, w = ref.shape
    if h > tela.shape[0] or w > tela.shape[1]:
        return []
    ref = cv2.Canny(ref, 30, 90)
    margem = 2 if min(h, w) >= 12 else 1
    ref = ref[margem:h - margem, margem:w - margem]
    tela = cv2.Canny(tela, 30, 90)
    if int(np.count_nonzero(ref)) < 30:
        return []
    resultado = cv2.matchTemplate(tela, ref, cv2.TM_CCOEFF_NORMED)
    ys, xs = np.where(resultado >= .90)
    pontos = sorted(zip(xs, ys), key=lambda p: float(resultado[p[1], p[0]]), reverse=True)
    caixas = []
    for x, y in pontos:
        x, y = int(x) - margem, int(y) - margem
        if x < 0 or y < 0:
            continue
        if not any(abs(int(x) - c.left) < max(8, w // 2)
                   and abs(int(y) - c.top) < max(6, h // 2) for c in caixas):
            caixas.append(Caixa(int(x), int(y), int(w), int(h)))
    return caixas



class ArvoreEmAtualizacao(RuntimeError):
    """Leitura incompleta enquanto o SAJ recria os itens após salvar."""


class ContextoIndisponivel(RuntimeError):
    pass


class Parada(RuntimeError):
    pass


def digitos(texto):
    return re.sub(r'\D', '', str(texto))


def carregar_layout():
    return json.loads(LAYOUT.read_text(encoding='utf-8')) if LAYOUT.exists() else {}


def coordenadas_calibradas(x1, y1, x2, y2, ancora=None):
    x1, y1, x2, y2 = (int(v) for v in (x1, y1, x2, y2))
    x, y = x1, y1
    if ancora is not None:
        x -= int(ancora.left)
        y -= int(ancora.top)
    return [int(x), int(y), int(x2 - x1), int(y2 - y1)]


def gravar_layout(layout):
    dados = {}
    for chave, valores in layout.items():
        retangulo = [int(valor) for valor in valores]
        if len(retangulo) != 4 or retangulo[2] <= 0 or retangulo[3] <= 0:
            raise ValueError('Área de calibragem inválida: ' + str(chave))
        dados[str(chave)] = retangulo
    texto = json.dumps(dados, ensure_ascii=False, indent=2)
    temporario = LAYOUT.with_name(LAYOUT.name + '.tmp')
    temporario.write_text(texto, encoding='utf-8')
    temporario.replace(LAYOUT)


def area_valida(area, tamanho):
    x, y, w, h = map(int, area)
    direita, baixo = min(tamanho[0], x + w), min(tamanho[1], y + h)
    x, y = max(0, x), max(0, y)
    if direita <= x or baixo <= y:
        raise RuntimeError('Área calibrada fora da tela. Refaça a calibragem com a janela na posição de uso.')
    return (x, y, direita - x, baixo - y)


def aparencia_confere(ref, atual):
    import numpy as np
    if ref.size != atual.size:
        return False
    a = np.asarray(ref.convert('RGB'), dtype=np.int16)
    b = np.asarray(atual.convert('RGB'), dtype=np.int16)
    cores, contagens = np.unique(a.reshape(-1, 3), axis=0, return_counts=True)
    fundo = cores[contagens.argmax()]
    tracos = abs(a - fundo).mean(axis=2) > 30
    if tracos.sum() < 5:
        return False
    diferenca = abs(a - b).mean(axis=2)
    return (float(diferenca.mean()) <= 5
            and float(diferenca[tracos].mean()) <= 12
            and float((diferenca[tracos] <= 30).mean()) >= .95)


def identificar_linha(imagem):
    import cv2
    import numpy as np
    rgb = np.asarray(imagem.convert('RGB'), dtype=np.int16)
    mascara = ((rgb[:, :, 2] - rgb[:, :, 0] > 35)
               & (rgb[:, :, 2] > 90) & (rgb[:, :, 1] > 30)).astype('uint8') * 255
    contornos, _ = cv2.findContours(mascara, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    candidatos = []
    for contorno in contornos:
        x, y, w, h = cv2.boundingRect(contorno)
        if w >= 30 and 8 <= h <= 36:
            candidatos.append((x, y, w, h))
    if len(candidatos) != 1:
        raise RuntimeError('Seleção da lista não identificada de forma única. Confira a área Lista e mantenha o foco nela.')
    x, y, w, h = candidatos[0]
    miolo = rgb[y + 2:y + h - 2, x + 2:x + w - 2]
    # O texto selecionado também pode ser azul-escuro, não apenas preto/branco.
    cores, contagens = np.unique(miolo.reshape(-1, 3), axis=0, return_counts=True)
    fundo = cores[contagens.argmax()]
    letras = abs(miolo - fundo).mean(axis=2) > 45
    dados = str(letras.shape).encode() + np.packbits(letras).tobytes()
    return hashlib.sha256(dados).hexdigest()


def assinatura_protocolo(imagem):
    import numpy as np
    rgb = np.asarray(imagem.convert('RGB'), dtype=np.int16)
    if min(rgb.shape[:2]) < 5:
        return None
    miolo = rgb[2:-2, 2:-2]
    letras = miolo.mean(axis=2) < 170
    if int(letras.sum()) < 20:
        return None
    return hashlib.sha256(np.packbits(letras).tobytes()).hexdigest()


class Motor:
    def __init__(self, processo, parar, evento, entrada=None):
        if entrada is None:
            import pyautogui as pg
            pg.FAILSAFE, pg.PAUSE = True, 0
            entrada = pg
        self.pg = entrada
        self.processo = digitos(processo)
        self.parar, self.evento = parar, evento
        self.layout = carregar_layout()
        self.ancora = None
        self.pid = None
        self.janela_saj = None
        self.cadastro_nativo = None
        self.processo_confirmado = False
        self.arvore_nativa = None
        self.itens_nativos = []
        self.mapa_itens = {}
        self.modo_identidade = None
        self.rotulos_iniciais = None
        self.referencias = {}
        self.salvas = self.conferidas = self.nao_identificadas = 0

    def verificar(self):
        if self.parar.is_set():
            raise Parada('Parada solicitada')
        try:
            self.pg.failSafeCheck()
        except self.pg.FailSafeException as exc:
            raise Parada('Parada de emergência pelo mouse') from exc

    def log(self, texto):
        self.evento('log', texto)

    def aguardar(self, segundos):
        limite = time.monotonic() + segundos
        while time.monotonic() < limite:
            self.verificar()
            time.sleep(min(.1, max(0, limite - time.monotonic())))

    def contexto(self, ponto=None):
        import win32gui
        import win32process
        self.verificar()
        ativo = win32gui.GetForegroundWindow()
        if not ativo or not win32gui.IsWindowVisible(ativo) or not win32gui.IsWindowEnabled(ativo):
            raise ContextoIndisponivel('A janela ativa do SAJ não está disponível.')
        pid = win32process.GetWindowThreadProcessId(ativo)[1]
        if pid == os.getpid() or (self.pid is not None and pid != self.pid):
            raise ContextoIndisponivel('O SAJ não está em primeiro plano. Nenhum comando foi enviado.')
        if self.pid is None:
            hwnd, vistos, pertence = ativo, set(), False
            while hwnd and hwnd not in vistos:
                vistos.add(hwnd)
                nome = win32gui.GetWindowText(hwnd).upper()
                if 'SAJ' in nome or 'SISTEMA DE AUTOMA' in nome:
                    pertence = True
                    break
                hwnd = win32gui.GetWindow(hwnd, 4) or win32gui.GetParent(hwnd)
            if not pertence:
                raise ContextoIndisponivel('A janela ativa não foi reconhecida como SAJ.')
            self.pid = pid
        if ponto is not None:
            hwnd = win32gui.WindowFromPoint(tuple(map(int, ponto)))
            if not hwnd or win32process.GetWindowThreadProcessId(hwnd)[1] != self.pid:
                raise ContextoIndisponivel('O ponto de clique está fora do SAJ.')
            if win32gui.GetClassName(hwnd) != '#32768':
                if win32gui.GetAncestor(hwnd, 2) != win32gui.GetAncestor(ativo, 2):
                    raise ContextoIndisponivel('Há outra janela sobre o local esperado. Nenhum clique foi enviado.')
        return ativo

    def tecla(self, tecla, vezes=1):
        self.contexto()
        self.pg.press(tecla, presses=vezes, interval=.12)

    def atalho(self, *teclas):
        if 'a' in [t.lower() for t in teclas] and any(t.lower().startswith('ctrl') for t in teclas):
            raise RuntimeError('Ctrl+A é proibido neste robô.')
        self.contexto()
        self.pg.hotkey(*teclas)

    def selecionar_campo(self):
        self.tecla('home')
        self.contexto()
        self.pg.keyDown('shift')
        try:
            self.pg.press('end')
        finally:
            self.pg.keyUp('shift')
        self.contexto()

    def clicar_ponto(self, x, y):
        self.contexto((x, y))
        self.pg.click(int(x), int(y))

    def ref(self, chave):
        from PIL import Image
        if not hasattr(self, 'referencias'):
            self.referencias = {}
        if chave not in self.referencias:
            with Image.open(IMAGENS / (chave + '.png')) as im:
                self.referencias[chave] = im.convert('RGB').copy()
        return self.referencias[chave]

    def area(self, chave, margem=0):
        x, y, w, h = self.layout[chave]
        if chave not in GLOBAIS:
            if self.ancora is None:
                raise RuntimeError('Janela de cadastro ainda não localizada.')
            x, y = x + self.ancora.left, y + self.ancora.top
        return area_valida((x - margem, y - margem, w + 2 * margem, h + 2 * margem), self.pg.size())

    def localizar(self, chave, tempo=10, opcional=False):
        import pyscreeze
        ref = self.ref(chave)
        regiao = None if chave in ('cadastro', 'menu_peticoes', 'titulo') else self.area(chave, 10)
        limite = time.monotonic() + tempo
        while True:
            self.verificar()
            try:
                caixas = list(self.pg.locateAllOnScreen(
                    ref, confidence=.95, grayscale=chave in ('cadastro', 'menu_peticoes'), region=regiao
                ))
            except (self.pg.ImageNotFoundException, pyscreeze.ImageNotFoundException):
                caixas = []
            if chave == 'titulo' and not caixas:
                caixas = titulo_por_contornos(ref, self.pg.screenshot())
            unicos = []
            for caixa in caixas:
                if chave in ('salvar', 'sigilo_marcado', 'sigilo_desmarcado'):
                    if not aparencia_confere(ref, self.pg.screenshot(region=tuple(map(int, caixa)))):
                        continue
                if not any(abs(caixa.left - c.left) < 6 and abs(caixa.top - c.top) < 6 for c in unicos):
                    unicos.append(caixa)
            if len(unicos) > 1:
                raise RuntimeError('Mais de um alvo encontrado: ' + chave)
            if unicos:
                return unicos[0]
            if time.monotonic() >= limite:
                if opcional:
                    return None
                raise RuntimeError('Imagem não localizada: ' + IMAGENS_ALVOS[chave])
            self.aguardar(.2)

    def clicar(self, chave, pausa=.5):
        caixa = self.localizar(chave)
        self.clicar_ponto(caixa.left + caixa.width // 2, caixa.top + caixa.height // 2)
        self.aguardar(pausa)

    def ativar_saj(self):
        import win32gui
        import win32process
        from pywinauto import Desktop
        self.verificar()
        candidatos = []

        def examinar(hwnd, extra):
            self.verificar()
            if not win32gui.IsWindowVisible(hwnd):
                return
            pid = win32process.GetWindowThreadProcessId(hwnd)[1]
            if pid == os.getpid():
                return
            classe = win32gui.GetClassName(hwnd).upper()
            if classe.startswith(('CHROME_', 'MOZILLA', 'APPLICATIONFRAMEWINDOW')):
                return
            nome = win32gui.GetWindowText(hwnd).upper()
            if 'SISTEMA DE AUTOMA' in nome:
                candidatos.append(int(hwnd))

        win32gui.EnumWindows(examinar, None)
        ativo = win32gui.GetForegroundWindow()
        raiz_ativa = win32gui.GetAncestor(ativo, 2) if ativo else 0
        if raiz_ativa in candidatos:
            raiz = raiz_ativa
        elif len(candidatos) == 1:
            raiz = candidatos[0]
        elif not candidatos:
            raise RuntimeError('Não encontrei uma janela visível do SAJ. Abra o SAJ com o processo desejado antes de iniciar.')
        else:
            raise RuntimeError('Há mais de uma janela do SAJ. Coloque a janela desejada em primeiro plano antes de iniciar.')
        if not win32gui.IsWindowEnabled(raiz):
            raise RuntimeError('O SAJ está bloqueado por uma caixa aberta. Feche essa caixa antes de iniciar.')
        self.janela_saj = raiz
        self.log('Ativar o SAJ pela janela do programa, sem coordenadas do campo Processo.')
        try:
            Desktop(backend='win32').window(handle=raiz).set_focus()
        except (OSError, RuntimeError) as exc:
            raise RuntimeError('Não foi possível ativar o SAJ. Execute o iniciador como administrador e deixe o SAJ visível.') from exc
        self.aguardar(.25)
        self.contexto()

    def numero_da_raiz(self, texto):
        texto = str(texto or '')
        padrao = r'(?<!\d)\d{7}\s*-\s*\d{2}\s*\.\s*\d{4}\s*\.\s*\d\s*\.\s*\d{2}\s*\.\s*\d{4}(?!\d)'
        encontrados = {digitos(m.group(0)) for m in re.finditer(padrao, texto)}
        encontrados.update(m.group(0) for m in re.finditer(r'(?<!\d)\d{20}(?!\d)', texto))
        return next(iter(encontrados)) if len(encontrados) == 1 else None

    def conferir_raiz_processo(self, texto):
        self.processo_confirmado = False
        numero = self.numero_da_raiz(texto)
        if numero is None:
            raise RuntimeError('A raiz do cadastro ainda não apresentou um número completo de processo. Nenhum sigilo foi alterado.')
        if numero != self.processo:
            self.processo_confirmado = False
            raise RuntimeError('O processo carregado no cadastro é diferente do informado no robô. Nenhum novo sigilo foi alterado.')
        self.processo_confirmado = True
        return numero

    def ler_raiz_cadastro(self):
        from pywinauto.controls.common_controls import TreeViewWrapper
        self.contexto()
        try:
            raizes = TreeViewWrapper(self.arvore_nativa).roots()
            return raizes[0].text() if len(raizes) == 1 else None
        except (OSError, RuntimeError):
            return None

    def abrir_cadastro(self):
        self.log('Abrir Cadastro → Petições Intermediárias e Incidentes Processuais.')
        if self.localizar('titulo', tempo=0, opcional=True):
            raise RuntimeError('Feche o cadastro de petições e deixe o processo aberto nos autos antes de iniciar.')
        self.processo_confirmado = False
        self.log('O número será conferido na raiz do cadastro, após carregar o processo pela seta.')
        self.clicar('cadastro')
        self.clicar('menu_peticoes')
        self.ancora = self.localizar('titulo', tempo=15)
        self.log('Clicar na seta para carregar o processo já aberto nos autos.')
        self.clicar('carregar_processo_atual')
        self.aguardar_lista_carregada()

    def aguardar_lista_carregada(self, tempo=60):
        limite = time.monotonic() + tempo
        aviso = time.monotonic() + 10
        divergente = None
        self.processo_confirmado = False
        self.log('Aguardar a lista e conferir o número completo diretamente na raiz do cadastro.')
        while time.monotonic() < limite:
            self.verificar()
            try:
                self.contexto()
                ancora = self.localizar('titulo', tempo=0, opcional=True)
                if ancora is not None:
                    self.ancora = ancora
                    if self.descobrir_arvore_nativa():
                        texto = self.ler_raiz_cadastro()
                        numero = self.numero_da_raiz(texto)
                        if numero == self.processo:
                            self.conferir_raiz_processo(texto)
                            self.log('Processo completo conferido na raiz do cadastro. Lista liberada para conferência das petições.')
                            return
                        if numero is not None:
                            if texto != divergente:
                                self.log('O cadastro ainda exibe outro número. Aguardar atualização após a seta, sem alterar sigilo.')
                            divergente = texto
            except ContextoIndisponivel:
                pass
            if time.monotonic() >= aviso:
                self.log('Ainda aguardando o cadastro apresentar a árvore com o número completo do processo.')
                aviso = time.monotonic() + 10
            self.aguardar(.1)
        if divergente is not None:
            self.conferir_raiz_processo(divergente)
        raise RuntimeError('O cadastro não apresentou uma raiz de processo legível. Nenhum sigilo foi alterado. Confira se a seta carregou o processo e se a área Lista corresponde ao painel de petições do cadastro.')

    def linha(self):
        self.contexto()
        if getattr(self, 'arvore_nativa', None):
            atual = self.mensagem_arvore(0x110A, 9, 0)
            for chave, item in getattr(self, 'mapa_itens', {}).items():
                if item == atual:
                    return chave
            return 'nativo:' + str(atual)
        return identificar_linha(self.pg.screenshot(region=self.area('lista')))

    def vista_lista(self):
        self.contexto()
        imagem = self.pg.screenshot(region=self.area('lista')).convert('RGB')
        return hashlib.sha256(imagem.tobytes()).hexdigest()

    def inicio_lista(self):
        x, y, w, h = self.area('lista')
        self.clicar_ponto(x + min(35, w // 4), y + 12)
        self.tecla('home')
        self.tecla('right')
        self.tecla('home')
        self.contexto()
        self.pg.moveTo(int(self.ancora.left + 20), int(self.ancora.top + 2), duration=.1)
        self.aguardar(.4)
        limite = time.monotonic() + 8
        while self.protocolo() is not None:
            self.contexto()
            if time.monotonic() >= limite:
                raise RuntimeError('Os dados da petição anterior não limparam ao selecionar a raiz do processo. Confira a área Nº do protocolo.')
            self.aguardar(.3)

    def localizar_cadastro_nativo(self):
        import win32gui
        import win32process
        self.contexto()
        encontrados = set()

        def examinar(hwnd, extra):
            self.verificar()
            if not win32gui.IsWindowVisible(hwnd):
                return
            if win32process.GetWindowThreadProcessId(hwnd)[1] != self.pid:
                return
            nome = unicodedata.normalize('NFKD', win32gui.GetWindowText(hwnd)).encode('ascii', 'ignore').decode().upper()
            if 'CADASTRO DE PETICOES INTERMEDIARIAS' in nome and 'INCIDENTES PROCESSUAIS' in nome:
                encontrados.add(int(hwnd))

        def principal(hwnd, extra):
            if win32process.GetWindowThreadProcessId(hwnd)[1] == self.pid:
                examinar(hwnd, None)
                win32gui.EnumChildWindows(hwnd, examinar, None)

        win32gui.EnumWindows(principal, None)
        if len(encontrados) > 1:
            raise RuntimeError('Há mais de um cadastro de petições aberto. Nenhuma nova alteração foi feita.')
        if not encontrados:
            return None
        hwnd = encontrados.pop()
        if not win32gui.IsWindowEnabled(hwnd):
            raise ContextoIndisponivel('O cadastro está bloqueado por outra caixa do SAJ. Nenhum comando foi enviado.')
        return hwnd

    def ativar_cadastro_nativo(self, hwnd):
        import win32gui
        from pywinauto import Desktop
        ativo = self.contexto()
        raiz = win32gui.GetAncestor(hwnd, 2)
        raiz_ativa = win32gui.GetAncestor(ativo, 2)
        if raiz != raiz_ativa:
            # Só recupera foco devolvido ao SAJ principal; nunca atravessa outro diálogo.
            if raiz_ativa != getattr(self, 'janela_saj', None):
                raise ContextoIndisponivel('Outra janela está ativa sobre o cadastro. Nenhum comando foi enviado.')
            Desktop(backend='win32').window(handle=raiz).set_focus()
            ativo = self.contexto()
            if win32gui.GetAncestor(ativo, 2) != raiz:
                raise ContextoIndisponivel('Não foi possível devolver o foco ao cadastro de petições.')
        self.cadastro_nativo = hwnd

    def preparar_retomada_cadastro(self, reabrir=False):
        import win32gui
        hwnd = self.localizar_cadastro_nativo()
        if hwnd is None:
            if not reabrir or getattr(self, '_reabertura_tentada', False):
                raise ArvoreEmAtualizacao('O cadastro ainda não reapareceu após a reabertura.')
            ativo = self.contexto()
            if win32gui.GetAncestor(ativo, 2) != getattr(self, 'janela_saj', None):
                raise ContextoIndisponivel('O cadastro não está aberto e há outra janela ativa. Nenhum menu foi acionado.')
            self.log('O cadastro foi fechado após salvar. Reabrir uma vez e conferir novamente o mesmo processo.')
            self._reabertura_tentada = True
            self.ancora = None
            self.abrir_cadastro()
            hwnd = self.localizar_cadastro_nativo()
            if hwnd is None:
                raise ArvoreEmAtualizacao('O cadastro reaberto ainda não está disponível.')
            reaberto = True
        else:
            reaberto = False
        self.ativar_cadastro_nativo(hwnd)
        # A janela pode mudar de posição após salvar/reabrir. Atualizar somente a âncora,
        # preservando todas as imagens e áreas calibradas relativas ao título.
        ancora = self.localizar('titulo', tempo=0, opcional=True)
        if ancora is None:
            raise ArvoreEmAtualizacao('O título do cadastro ainda não está visível para a conferência.')
        self.ancora = ancora
        return reaberto

    def descobrir_arvore_nativa(self):
        import win32gui
        import win32process
        # Não usa WindowFromPoint nem a posição antiga da janela para localizar a árvore.
        cadastro = self.localizar_cadastro_nativo()
        if cadastro is None:
            return False
        self.ativar_cadastro_nativo(cadastro)
        candidatos = []

        def examinar(hwnd, extra):
            if (win32gui.IsWindowVisible(hwnd) and win32gui.IsWindowEnabled(hwnd)
                    and win32process.GetWindowThreadProcessId(hwnd)[1] == self.pid
                    and 'TREEVIEW' in win32gui.GetClassName(hwnd).upper()):
                candidatos.append(int(hwnd))

        win32gui.EnumChildWindows(cadastro, examinar, None)
        if len(candidatos) > 1:
            raise RuntimeError('Há mais de uma árvore no cadastro. Não é seguro escolher uma delas.')
        if not candidatos:
            return False
        hwnd = candidatos[0]
        quantidade = int(win32gui.SendMessage(hwnd, 0x1105, 0, 0))
        if not 0 < quantidade <= MAX_ITENS + 1:
            return False
        if getattr(self, 'arvore_nativa', None) != hwnd:
            self.log('Árvore de petições identificada dentro da janela de cadastro, sem coordenadas da tela.')
        self.arvore_nativa = hwnd
        return True

    def mensagem_arvore(self, mensagem, parametro=0, item=0):
        import win32gui
        ativo = self.contexto()
        hwnd = self.arvore_nativa
        if not hwnd or not win32gui.IsWindow(hwnd) or not win32gui.IsWindowVisible(hwnd) or not win32gui.IsWindowEnabled(hwnd):
            raise ArvoreEmAtualizacao('A árvore de petições ainda não está disponível.')
        if win32gui.GetAncestor(hwnd, 2) != win32gui.GetAncestor(ativo, 2):
            raise ContextoIndisponivel('Outra janela do SAJ está sobre o cadastro. Nenhum comando foi enviado à árvore.')
        return int(win32gui.SendMessage(hwnd, mensagem, parametro, item))

    def ler_rotulos_arvore(self):
        from pywinauto.controls.common_controls import TreeViewWrapper
        self.contexto()
        try:
            raizes = TreeViewWrapper(self.arvore_nativa).roots()
            if not raizes:
                raise ArvoreEmAtualizacao('A árvore ainda não apresentou a raiz.')
            if len(raizes) != 1:
                raise ValueError('O cadastro deve conter uma única raiz de processo.')
            texto = raizes[0].text()
            rotulos = {int(item.elem): item.text() for item in raizes[0].children()}
        except (OSError, RuntimeError) as exc:
            raise ArvoreEmAtualizacao('O Windows ainda está atualizando os itens da árvore.') from exc
        if self.numero_da_raiz(texto) is None:
            raise ArvoreEmAtualizacao('A raiz ainda não apresentou o número completo do processo.')
        # Divergência de processo é definitiva: não pode ser escondida como espera.
        self.conferir_raiz_processo(texto)
        return rotulos

    def focar_lista_nativa(self):
        import win32api
        import win32gui
        import win32process
        from pywinauto.controls.common_controls import TreeViewWrapper
        self.contexto()
        thread = win32process.GetWindowThreadProcessId(self.arvore_nativa)[0]
        if thread == win32api.GetCurrentThreadId():
            win32gui.SetFocus(self.arvore_nativa)
        else:
            TreeViewWrapper(self.arvore_nativa).set_keyboard_focus()
        self.contexto()

    def inventario_nativo(self):
        # TVM_GETNEXTITEM: raiz, primeiro filho e próximos irmãos.
        raiz = self.mensagem_arvore(0x110A, 0, 0)
        if not raiz:
            raise ArvoreEmAtualizacao('A árvore não informou a raiz do processo.')
        atual = self.mensagem_arvore(0x110A, 4, raiz)
        itens, vistos = [], set()
        while atual:
            self.verificar()
            if atual in vistos or len(itens) >= MAX_ITENS:
                raise RuntimeError('A árvore retornou um ciclo ou excedeu o limite de petições.')
            vistos.add(atual)
            itens.append('nativo:' + str(atual))
            if self.mensagem_arvore(0x110A, 4, atual):
                raise RuntimeError('Há subitens dentro de uma petição. Confira a organização da árvore antes de continuar.')
            atual = self.mensagem_arvore(0x110A, 1, atual)
        total = self.mensagem_arvore(0x1105)
        if total != len(itens) + 1:
            raise ArvoreEmAtualizacao('A quantidade de itens da árvore mudou durante a leitura. Nenhuma petição foi alterada.')
        rotulos = self.ler_rotulos_arvore()
        handles = [int(item.split(':', 1)[1]) for item in itens]
        if set(rotulos) != set(handles):
            raise ArvoreEmAtualizacao('A árvore mudou enquanto seus itens eram identificados. Nenhuma outra petição foi alterada.')
        textos = [str(rotulos[item]) for item in handles]
        codigos = [re.match(r'^\s*(\d+)\s*[-–—]', texto) for texto in textos]
        por_codigo = all(codigos) and len({m.group(1) for m in codigos}) == len(codigos)
        if not por_codigo and len(set(textos)) != len(textos):
            raise RuntimeError('Há itens integralmente iguais sem código individual legível. Não é seguro distingui-los após salvar; nenhuma nova petição foi alterada.')
        modo = 'codigo' if por_codigo else 'texto'
        anterior = getattr(self, 'modo_identidade', None)
        if anterior is not None and anterior != modo:
            raise RuntimeError('A identificação das petições mudou após salvar. Confira o cadastro.')
        if modo == 'codigo':
            chaves = ['peticao:' + m.group(1) for m in codigos]
        else:
            # Rótulos completos únicos também sobrevivem à mudança de ordem.
            chaves = ['texto:' + hashlib.sha256(texto.encode()).hexdigest() for texto in textos]
        self.modo_identidade = modo
        if getattr(self, 'rotulos_iniciais', None) is None:
            self.rotulos_iniciais = textos
        self.mapa_itens = dict(zip(chaves, handles))
        self.itens_nativos = chaves
        return list(chaves)

    def atualizar_lista_apos_salvar(self, identidade, tempo=15):
        esperadas = set(self.itens_nativos)
        self.log('Aguardar a árvore ficar pronta após salvar e retomar a petição pelo seu código.')
        limite = time.monotonic() + tempo
        motivo = 'Árvore ainda não reencontrada.'
        reaberto = False
        self._reabertura_tentada = False
        while True:
            self.verificar()
            try:
                self.contexto()
                reaberto = self.preparar_retomada_cadastro(reabrir=not reaberto) or reaberto
                # O HWND e os handles dos itens podem mudar em momentos distintos.
                if not self.descobrir_arvore_nativa():
                    raise ArvoreEmAtualizacao('A árvore ainda não foi reencontrada.')
                atuais = self.inventario_nativo()
                if set(atuais) != esperadas:
                    raise ArvoreEmAtualizacao('A lista ainda não contém todas as petições anteriores.')
                self.focar_lista_nativa()
                self.selecionar_item_nativo(identidade, estabilizar=0)
                self.log('Lista de petições retomada e seleção confirmada; continuar a sequência original.')
                return
            except (ArvoreEmAtualizacao, ContextoIndisponivel) as exc:
                if isinstance(exc, ContextoIndisponivel) and not self.saj_em_primeiro_plano():
                    raise
                # Diálogo temporário do próprio SAJ: só esperar, sem clicar/ativar/reabrir.
                motivo = str(exc)
            restante = limite - time.monotonic()
            if restante <= 0:
                raise RuntimeError('A árvore não ficou pronta após salvar: ' + motivo +
                                   ' A retirada já salva foi registrada; nenhum novo sigilo foi alterado.')
            self.aguardar(min(.05, restante))

    def selecionar_item_nativo(self, identidade, estabilizar=.1):
        if identidade not in self.itens_nativos:
            raise RuntimeError('O item solicitado não pertence ao inventário deste processo.')
        item = self.mapa_itens[identidade]
        self.mensagem_arvore(0x1114, 0, item)  # TVM_ENSUREVISIBLE
        self.mensagem_arvore(0x110B, 9, item)  # TVM_SELECTITEM / TVGN_CARET
        limite = time.monotonic() + TEMPO_CONFERENCIA
        # SendMessage aguarda o SAJ: seu tempo não consome a confirmação.
        # Sempre ler o caret após a seleção, mesmo com resposta lenta do SAJ.
        while True:
            if self.mensagem_arvore(0x110A, 9, 0) == item:
                self.aguardar(min(estabilizar, max(0, limite - time.monotonic())))
                return
            restante = limite - time.monotonic()
            if restante <= 0:
                break
            self.aguardar(min(INTERVALO_LEITURA, restante))
        raise RuntimeError('O Windows não confirmou a seleção da petição solicitada.')

    def estado_linha_visual(self):
        return self.linha(), self.ponto_peticao_selecionada()[1]

    def aguardar_avanco_visual(self, anterior, tempo=TEMPO_CONFERENCIA):
        limite = time.monotonic() + tempo
        ultimo, repeticoes = None, 0
        while time.monotonic() < limite:
            self.verificar()
            atual = self.estado_linha_visual()
            if atual != anterior:
                repeticoes = repeticoes + 1 if atual == ultimo else 1
                if repeticoes >= 2:
                    return atual
            else:
                repeticoes = 0
            ultimo = atual
            self.aguardar(INTERVALO_LEITURA)
        raise RuntimeError('A seleção não mudou após a seta. Aguardou-se a atualização sem pular outra petição.')

    def inventario(self):
        if self.descobrir_arvore_nativa():
            return self.inventario_nativo()
        self.log('Árvore sem acesso nativo; navegar por posição da linha e aguardar cada avanço. Nomes repetidos são permitidos.')
        self.inicio_lista()
        raiz = self.estado_linha_visual()
        self.tecla('end')
        self.aguardar(.8)
        ultima = self.estado_linha_visual()
        if ultima == raiz:
            return []
        self.tecla('home')
        self.aguardar(.5)
        anterior = self.estado_linha_visual()
        itens = []
        for numero in range(MAX_ITENS):
            self.tecla('down')
            atual = self.aguardar_avanco_visual(anterior)
            itens.append('visual:' + str(numero + 1))
            if atual == ultima:
                return itens
            anterior = atual
        raise RuntimeError('Limite de navegação atingido sem confirmar o fim da lista.')

    def ponto_peticao_selecionada(self):
        import cv2
        import numpy as np
        self.contexto()
        x, y, w, h = self.area('lista')
        rgb = np.asarray(self.pg.screenshot(region=(x, y, w, h)).convert('RGB'), dtype=np.int16)
        mascara = ((rgb[:, :, 2] - rgb[:, :, 0] > 35)
                   & (rgb[:, :, 2] > 90) & (rgb[:, :, 1] > 30)).astype('uint8') * 255
        contornos, _ = cv2.findContours(mascara, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        caixas = [cv2.boundingRect(c) for c in contornos]
        caixas = [c for c in caixas if c[2] >= 30 and 8 <= c[3] <= 36]
        if len(caixas) != 1:
            raise RuntimeError('A posição da petição selecionada não foi identificada. Nenhuma alteração foi iniciada.')
        cx, cy, cw, ch = caixas[0]
        return int(x + cx + cw // 2), int(y + cy + ch // 2)

    def avancar_peticao(self):
        antes = self.estado_linha_visual()
        self.tecla('down')
        self.aguardar_avanco_visual(antes)
        self.aguardar(.05)

    def recorte_captura(self, captura, chave, margem=0):
        x, y, w, h = self.area(chave, margem)
        return captura.crop((x, y, x + w, y + h))

    def localizar_em_captura(self, chave, captura):
        import pyscreeze
        from pyscreeze import Box
        referencia = self.ref(chave)
        x, y, w, h = self.area(chave, 10)
        regiao = captura.crop((x, y, x + w, y + h))
        try:
            caixas = list(self.pg.locateAll(referencia, regiao, confidence=.95, grayscale=False))
        except (self.pg.ImageNotFoundException, pyscreeze.ImageNotFoundException):
            caixas = []
        unicas = []
        for caixa in caixas:
            atual = regiao.crop((caixa.left, caixa.top,
                                 caixa.left + caixa.width, caixa.top + caixa.height))
            if not aparencia_confere(referencia, atual):
                continue
            global_ = Box(int(x + caixa.left), int(y + caixa.top), int(caixa.width), int(caixa.height))
            if not any(abs(global_.left - outra.left) < 6 and abs(global_.top - outra.top) < 6 for outra in unicas):
                unicas.append(global_)
        if len(unicas) > 1:
            raise RuntimeError('Mais de um alvo encontrado: ' + chave)
        return unicas[0] if unicas else None

    def estado_sigilo(self, captura=None):
        if captura is None:
            captura = self.pg.screenshot()
        marcada = self.localizar_em_captura('sigilo_marcado', captura)
        desmarcada = self.localizar_em_captura('sigilo_desmarcado', captura)
        if marcada is not None and desmarcada is None:
            return True, marcada
        if desmarcada is not None and marcada is None:
            return False, desmarcada
        return None, None

    def protocolo(self, captura=None):
        imagem = self.pg.screenshot(region=self.area('protocolo')) if captura is None else self.recorte_captura(captura, 'protocolo')
        return assinatura_protocolo(imagem)

    def esperar_dados(self, tempo=TEMPO_CONFERENCIA):
        limite = time.monotonic() + tempo
        anterior, repeticoes = None, 0
        while time.monotonic() < limite:
            self.contexto()
            captura = self.pg.screenshot()
            estado, caixa = self.estado_sigilo(captura)
            protocolo = self.protocolo(captura)
            atual = (estado, protocolo)
            if protocolo is not None and estado is not None:
                repeticoes = repeticoes + 1 if atual == anterior else 1
                if repeticoes >= 2:
                    return estado, caixa, protocolo
            else:
                repeticoes = 0
            anterior = atual
            restante = limite - time.monotonic()
            if restante > 0:
                self.aguardar(min(INTERVALO_LEITURA, restante))
        return None, None, None

    def esperar_desmarcado(self):
        limite = time.monotonic() + TEMPO_CONFERENCIA
        while time.monotonic() < limite:
            self.contexto()
            if self.estado_sigilo()[0] is False:
                return
            self.aguardar(INTERVALO_LEITURA)
        raise RuntimeError('A caixa não ficou desmarcada após o clique. Salvar não foi acionado.')

    def saj_em_primeiro_plano(self):
        import win32gui
        import win32process
        self.verificar()
        ativo = win32gui.GetForegroundWindow()
        return bool(ativo and getattr(self, 'pid', None) is not None
                    and win32process.GetWindowThreadProcessId(ativo)[1] == self.pid)

    def aguardar_saj_apos_salvar(self, tempo=15, minimo=3):
        import win32gui
        self.log('Aguardar pelo menos 3 segundos após Salvar e a liberação da janela pelo SAJ; sem cliques durante o processamento.')
        inicio = time.monotonic()
        limite = inicio + tempo
        estavel = 0
        while True:
            self.verificar()
            # Não toma foco de outro aplicativo nem tenta fechar caixas de processamento.
            if not self.saj_em_primeiro_plano():
                raise ContextoIndisponivel('O SAJ saiu do primeiro plano durante o salvamento. Nenhum novo comando foi enviado.')
            if time.monotonic() - inicio >= minimo:
                try:
                    ativo = self.contexto()
                    cadastro = self.localizar_cadastro_nativo()
                    raiz_ativa = win32gui.GetAncestor(ativo, 2)
                    permitidas = {getattr(self, 'janela_saj', None)}
                    if cadastro is not None:
                        permitidas.add(win32gui.GetAncestor(cadastro, 2))
                    if raiz_ativa not in permitidas:
                        raise ContextoIndisponivel('O SAJ ainda mantém uma janela de processamento sobre o cadastro.')
                    estavel += 1
                    if estavel >= 2:
                        self.log('SAJ disponível após o salvamento; conferir o resultado e retomar a lista.')
                        return
                except ContextoIndisponivel:
                    estavel = 0
            restante = limite - time.monotonic()
            if restante <= 0:
                raise RuntimeError('O SAJ não liberou o cadastro após Salvar em 15 segundos. Salvar não será repetido; confira o resultado no SAJ.')
            self.aguardar(min(.1, restante))

    def salvar(self, protocolo):
        captura = self.pg.screenshot()
        if self.protocolo(captura) != protocolo or self.estado_sigilo(captura)[0] is not False:
            raise RuntimeError('Os dados mudaram antes de salvar. Salvamento não acionado.')
        self.clicar('salvar', pausa=PAUSA_CLIQUE)
        self.aguardar_saj_apos_salvar()
        # Confirmar o botão inativo e o protocolo somente depois que o SAJ liberar a janela.
        limite = time.monotonic() + 15
        estavel = 0
        while time.monotonic() < limite:
            self.contexto()
            captura = self.pg.screenshot()
            botao = self.localizar_em_captura('salvar', captura)
            if botao is None and self.protocolo(captura) == protocolo:
                estavel += 1
                if estavel >= 2:
                    return
            else:
                estavel = 0
            self.aguardar(INTERVALO_LEITURA)
        raise RuntimeError('O botão Salvar não voltou ao estado inativo. Confira o resultado no SAJ.')

    def registrar(self, numero, identidade, resultado):
        novo = not HISTORICO.exists() or HISTORICO.stat().st_size == 0
        with HISTORICO.open('a', encoding='utf-8-sig', newline='') as arq:
            w = csv.writer(arq, delimiter=';')
            if novo:
                w.writerow(['Data', 'Processo', 'Petição', 'Identificador visual', 'Resultado'])
            w.writerow([time.strftime('%Y-%m-%d %H:%M:%S'), self.processo, numero, identidade, resultado])
        self.evento('item', (numero, resultado))
        self.log(f'Petição {numero}: {resultado}')

    def aguardar_protocolo_salvo(self, esperado):
        limite = time.monotonic() + TEMPO_CONFERENCIA
        while time.monotonic() < limite:
            self.contexto()
            if self.protocolo() == esperado:
                return
            self.aguardar(INTERVALO_LEITURA)
        raise RuntimeError('O protocolo da petição salva não reapareceu após retomar a linha. Confira o cadastro antes de continuar.')

    def processar_item(self, numero, identidade):
        if not getattr(self, 'processo_confirmado', False):
            raise RuntimeError('O processo ainda não foi conferido na raiz do cadastro. Nenhum sigilo foi alterado.')
        inicio = time.monotonic()
        # A conferência começa depois da seleção confirmada; não herda prazo vencido.
        estado, caixa, protocolo = self.esperar_dados(tempo=TEMPO_CONFERENCIA)
        self.log(f'Petição {numero}: conferência em {time.monotonic() - inicio:.3f} s.')
        if estado is None:
            self.nao_identificadas += 1
            resultado = 'Sigilo externo desabilitado ou não identificado — sem alteração'
        elif estado is False:
            resultado = 'Sem sigilo externo marcado — sem alteração'
        else:
            self.log(f'Petição {numero}: desmarcar Sigilo externo e salvar individualmente.')
            if self.linha() != identidade or self.protocolo() != protocolo:
                raise RuntimeError('A petição mudou antes da retirada do sigilo.')
            ponto_peticao = None
            if not getattr(self, 'arvore_nativa', None):
                px, py = self.ponto_peticao_selecionada()
                ponto_peticao = (px - self.ancora.left, py - self.ancora.top)
            self.clicar_ponto(caixa.left + caixa.width // 2, caixa.top + caixa.height // 2)
            self.aguardar(PAUSA_CLIQUE)
            self.esperar_desmarcado()
            self.salvar(protocolo)
            self.salvas += 1
            self.log(f'Petição {numero}: salvamento confirmado; retirada contabilizada antes da retomada.')
            try:
                if getattr(self, 'arvore_nativa', None):
                    self.atualizar_lista_apos_salvar(identidade)
                else:
                    self.clicar_ponto(self.ancora.left + ponto_peticao[0], self.ancora.top + ponto_peticao[1])
                    self.aguardar(INTERVALO_LEITURA)
                self.aguardar_protocolo_salvo(protocolo)
                self.log(f'Petição {numero}: salvamento concluído; reconferir o protocolo e a caixa na própria petição.')
                depois, _, protocolo_depois = self.esperar_dados()
                if depois is True:
                    raise RuntimeError('Sigilo externo permanece marcado após salvar a petição.')
                if depois is False and protocolo_depois != protocolo:
                    raise RuntimeError('O protocolo não corresponde à petição salva.')
            except Exception as exc:
                self.conferidas += 1
                self.registrar(numero, identidade, 'Salvamento confirmado; retomada/reconferência interrompida: ' + str(exc))
                raise
            resultado = ('Sigilo externo retirado e salvamento reconferido' if depois is False
                         else 'Salvamento concluído; caixa não identificada na reconferência — sem nova alteração')
        self.conferidas += 1
        self.registrar(numero, identidade, resultado)

    def executar(self):
        self.log('Início em 5 segundos. Conferência até 0,5 s após confirmar a seleção; pausas de clique 0,25 s. A resposta do SAJ pode acrescentar tempo à seleção e ao salvamento.')
        self.aguardar(5)
        self.ativar_saj()
        return self.executar_no_processo_atual()

    def executar_no_processo_atual(self):
        """Fluxo aprovado, sem interface avulsa ou contagem inicial de cinco segundos."""
        self.abrir_cadastro()
        itens = self.inventario()
        self.log(f'{len(itens)} petição(ões) identificada(s). A sequência será mantida; os identificadores serão atualizados após salvar.')
        if itens and not getattr(self, 'arvore_nativa', None):
            self.inicio_lista()
        for numero, item in enumerate(itens, 1):
            if getattr(self, 'arvore_nativa', None):
                self.selecionar_item_nativo(item)
            else:
                self.avancar_peticao()
            identidade = self.linha()
            self.log(f'Conferir petição {numero}/{len(itens)} individualmente.')
            self.processar_item(numero, identidade)
        self.log('Conferência da lista concluída. Fechar o cadastro e atualizar os autos.')
        self.clicar('fechar', pausa=PAUSA_CLIQUE)
        limite = time.monotonic() + 10
        while self.localizar('titulo', tempo=0, opcional=True):
            if time.monotonic() >= limite:
                raise RuntimeError('O cadastro não fechou. F5 não enviado.')
            self.aguardar(.3)
        self.ancora = None
        self.contexto()
        self.tecla('f5')
        self.log(f'Concluído: {self.conferidas} petições percorridas; {self.salvas} retiradas salvas; {self.nao_identificadas} sem estado identificado. F5 enviado. A Decisão não foi alterada.')


class Aplicativo:
    def __init__(self, root):
        self.root, self.fila, self.parar = root, queue.Queue(), threading.Event()
        self.executando = False
        self.janelas_calibragem = []
        root.title(TITULO)
        root.geometry('1040x700')
        root.minsize(800, 520)
        self.processo = tk.StringVar()
        self.estado = tk.StringVar(value='Beta para um processo já aberto nos autos.')
        ttk.Label(root, text=TITULO, font=('Tahoma', 14, 'bold'), padding=10).pack(anchor='w')
        linha = ttk.Frame(root, padding=8)
        linha.pack(fill='x')
        ttk.Label(linha, text='Processo:').pack(side='left')
        self.entrada = ttk.Entry(linha, textvariable=self.processo, width=35)
        self.entrada.pack(side='left', padx=8)
        self.btn_calibrar = ttk.Button(linha, text='Calibrar', command=self.calibrar)
        self.btn_calibrar.pack(side='left')
        self.btn_iniciar = ttk.Button(linha, text='Iniciar processo', command=self.iniciar)
        self.btn_iniciar.pack(side='left', padx=8)
        ttk.Button(linha, text='Parar', command=self.parar.set).pack(side='left')
        ttk.Label(root, text='Petições: conferir → desmarcar quando habilitado → salvar cada alteração → Fechar → F5. Sem Ctrl+A.', padding=8).pack(anchor='w')
        self.tabela = ttk.Treeview(root, columns=('peticao', 'resultado'), show='headings', height=7)
        self.tabela.heading('peticao', text='Petição')
        self.tabela.heading('resultado', text='Resultado')
        self.tabela.column('peticao', width=80, stretch=False)
        self.tabela.column('resultado', width=800)
        self.tabela.pack(fill='x', padx=8)
        quadro = ttk.Frame(root, padding=8)
        quadro.pack(fill='both', expand=True)
        self.log = tk.Text(quadro, wrap='word', state='disabled', font=('Tahoma', 9))
        sy = ttk.Scrollbar(quadro, command=self.log.yview)
        self.log.configure(yscrollcommand=sy.set)
        sy.pack(side='right', fill='y')
        self.log.pack(fill='both', expand=True)
        ttk.Label(root, textvariable=self.estado, padding=8).pack(anchor='w')
        root.protocol('WM_DELETE_WINDOW', self.fechar)
        root.after(100, self.poll)

    def evento(self, tipo, dado):
        self.fila.put((tipo, dado))

    def poll(self):
        while True:
            try:
                tipo, dado = self.fila.get_nowait()
            except queue.Empty:
                break
            if tipo == 'log':
                self.log.configure(state='normal')
                self.log.insert('end', time.strftime('%H:%M:%S') + ' > ' + dado + '\n')
                self.log.see('end')
                self.log.configure(state='disabled')
            elif tipo == 'item':
                numero, texto = dado
                self.tabela.insert('', 'end', values=(numero, texto))
            elif tipo == 'fim':
                self.estado.set(dado)
                self.executando = False
                for w in (self.entrada, self.btn_calibrar, self.btn_iniciar):
                    w.configure(state='normal')
                self.root.deiconify()
        self.root.after(100, self.poll)

    def fechar(self):
        if self.executando:
            self.parar.set()
            self.estado.set('Aguarde a parada antes de fechar. Confira eventual alteração ainda não salva no SAJ.')
        else:
            self.root.destroy()

    def iniciar(self):
        if self.executando:
            return
        try:
            if len(digitos(self.processo.get())) != 20:
                raise ValueError('Informe o número completo do processo, com 20 dígitos.')
            layout = carregar_layout()
            if BASE_TITULO not in layout:
                raise ValueError('Capture novamente o título do cadastro nesta versão e depois os itens indicados como pendentes.')
            faltas = [k for k in AREAS_ALVOS if k != 'autos_processo' and k not in layout]
            for chave in IMAGENS_ALVOS:
                if not (IMAGENS / (chave + '.png')).is_file():
                    faltas.append(chave)
                if chave not in GLOBAIS and chave not in layout:
                    faltas.append(chave + ' (posição)')
            if faltas:
                raise ValueError('Falta calibrar: ' + ', '.join(faltas))
            import pyautogui, cv2, numpy, pyperclip, win32gui, win32process
            from PIL import Image
            with Image.open(IMAGENS / 'sigilo_marcado.png') as ref:
                rgb = numpy.asarray(ref.convert('RGB'), dtype=numpy.int16)
                azuis = (rgb[:, :, 2] - rgb[:, :, 0] > 45) & (rgb[:, :, 2] > 100) & (rgb[:, :, 1] < 210)
                if int(azuis.sum()) < 10:
                    raise ValueError('Refaça Sigilo externo marcado: capture o quadradinho azul e o texto, com a petição selecionada e o controle habilitado.')
        except Exception as exc:
            messagebox.showerror('Preparação', str(exc), parent=self.root)
            return
        processo = self.processo.get()
        self.parar.clear()
        self.tabela.delete(*self.tabela.get_children())
        self.executando = True
        for w in (self.entrada, self.btn_calibrar, self.btn_iniciar):
            w.configure(state='disabled')
        self.estado.set('Em execução')
        for janela in self.janelas_calibragem:
            if janela.winfo_exists():
                janela.destroy()
        self.janelas_calibragem.clear()
        self.root.withdraw()

        def trabalhar():
            motor = None
            try:
                motor = Motor(processo, self.parar, self.evento)
                motor.executar()
                resultado = 'Concluído. Confira o histórico; a Decisão permanece para a rotina aprovada.'
            except Parada as exc:
                resultado = 'Interrompido: ' + str(exc)
                self.evento('log', resultado)
            except Exception as exc:
                resultado = 'Execução interrompida: ' + str(exc)
                self.evento('log', resultado)
            finally:
                if motor:
                    self.evento('log', f'Parcial: {motor.conferidas} percorridas; {motor.salvas} retiradas salvas.')
                self.evento('fim', resultado)
        threading.Thread(target=trabalhar, daemon=True).start()

    def calibrar(self):
        if self.executando:
            return
        top = tk.Toplevel(self.root)
        self.janelas_calibragem.append(top)
        top.title('Calibragem — Sigilo de petições')
        top.geometry('940x690')
        canvas = tk.Canvas(top, highlightthickness=0)
        barra = ttk.Scrollbar(top, orient='vertical', command=canvas.yview)
        barra.pack(side='right', fill='y')
        canvas.pack(fill='both', expand=True)
        canvas.configure(yscrollcommand=barra.set)
        conteudo = ttk.Frame(canvas, padding=12)
        item = canvas.create_window(0, 0, window=conteudo, anchor='nw')
        conteudo.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>', lambda e: canvas.itemconfigure(item, width=e.width))
        ttk.Label(conteudo, text=(
            'Mantenha os itens com ✓. Capture o título somente se estiver pendente; depois capture os outros itens pendentes. Não há busca de imagem durante a captura.\n'
            'Após CAPTURAR, há 4 segundos para voltar ao SAJ; depois arraste o retângulo. Esc cancela.\n'
            'Sigilo: capture quadradinho + texto com uma PETIÇÃO selecionada e controle habilitado.\n'
            'Salvar: capture somente o comando HABILITADO, após uma alteração manual.\n'
            'Lista: capture todo o interior, inclusive o espaço vazio, sem título nem barras.\n'
            'Protocolo: capture o interior da caixa com os dados de uma petição, sem o rótulo.\n'
            'Autos: a captura antiga é opcional e não é usada; o processo é conferido pela raiz do cadastro.\n'
            'Durante as capturas, mantenha o cadastro NA MESMA POSIÇÃO e tamanho. Se mover a janela ou mudar o recorte do título, recapture o título e os itens internos pendentes.'
        ), wraplength=850, justify='left').pack(fill='x', pady=8)
        labels = {}
        for chave, descricao in {**IMAGENS_ALVOS, **AREAS_ALVOS}.items():
            if chave == 'autos_processo':
                continue
            linha = ttk.Frame(conteudo)
            linha.pack(fill='x', pady=5)
            linha.columnconfigure(0, weight=1)
            pronto = calibragem_pronta(chave, carregar_layout())
            label = ttk.Label(linha, text=descricao + (' ✓' if pronto else ''), wraplength=690)
            label.grid(row=0, column=0, sticky='w')
            labels[chave] = label
            ttk.Button(linha, text='CAPTURAR', command=lambda k=chave: self.capturar(k, top, labels)).grid(row=0, column=1)

    def capturar(self, chave, top, labels):
        try:
            import pyautogui as pg
            from PIL import ImageTk, Image
        except Exception as exc:
            messagebox.showerror('Captura', str(exc))
            return
        top.withdraw()
        self.root.withdraw()

        def restaurar():
            self.root.deiconify()
            top.deiconify()

        def foto():
            try:
                imagem = pg.screenshot()
                overlay = tk.Toplevel(self.root)
                overlay.overrideredirect(True)
                overlay.geometry(f'{imagem.width}x{imagem.height}+0+0')
                tela = tk.Canvas(overlay, cursor='crosshair', highlightthickness=0)
                tela.pack(fill='both', expand=True)
                tela.foto = ImageTk.PhotoImage(imagem)
                tela.create_image(0, 0, image=tela.foto, anchor='nw')
            except Exception as exc:
                restaurar()
                messagebox.showerror('Calibragem', str(exc))
                return
            inicio, retangulo = [], []

            def fechar(event=None):
                overlay.destroy()
                restaurar()

            def baixo(event):
                inicio[:] = [event.x, event.y]
                retangulo[:] = [tela.create_rectangle(event.x, event.y, event.x, event.y, outline='red', width=2)]

            def mover(event):
                if retangulo:
                    tela.coords(retangulo[0], *inicio, event.x, event.y)

            def soltar(event):
                if not inicio:
                    return
                x1, x2 = sorted((inicio[0], event.x))
                y1, y2 = sorted((inicio[1], event.y))
                try:
                    if x2 - x1 < 8 or y2 - y1 < 8:
                        raise ValueError('Recorte muito pequeno.')
                    layout = carregar_layout()
                    retangulo = coordenadas_calibradas(x1, y1, x2, y2)
                    layout = registrar_calibragem(layout, chave, retangulo)
                    if chave in IMAGENS_ALVOS:
                        IMAGENS.mkdir(exist_ok=True)
                        imagem.crop((x1, y1, x2, y2)).save(IMAGENS / (chave + '.png'))
                    gravar_layout(layout)
                    for item, label in labels.items():
                        sufixo = ' ✓' if calibragem_pronta(item, layout) else ' — opcional' if item == 'autos_processo' else ' — pendente'
                        label.configure(text={**IMAGENS_ALVOS, **AREAS_ALVOS}[item] + sufixo)
                    self.evento('log', 'Captura salva: ' + chave)
                    if chave == 'titulo':
                        self.evento('log', 'Posição do título salva. Confira os itens indicados como pendentes; mantenha a janela do cadastro na mesma posição durante as capturas.')
                    elif chave in RELATIVOS and BASE_TITULO not in layout:
                        self.evento('log', 'Recorte guardado. Capture o título para associar a posição; não é preciso procurar uma imagem anterior.')
                except Exception as exc:
                    messagebox.showerror('Calibragem', str(exc))
                finally:
                    fechar()
            tela.bind('<ButtonPress-1>', baixo)
            tela.bind('<B1-Motion>', mover)
            tela.bind('<ButtonRelease-1>', soltar)
            overlay.bind('<Escape>', fechar)
            overlay.focus_force()
        self.root.after(4000, foto)


if __name__ == '__main__':
    root = tk.Tk()
    Aplicativo(root)
    root.mainloop()
