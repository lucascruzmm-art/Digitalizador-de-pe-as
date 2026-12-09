import csv
import queue
import re
import sys
import threading
import time
import unicodedata
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from openpyxl import load_workbook

TITULO = 'SAJ — Mudar observação — Beta 12'
BASE = Path(__file__).resolve().parent
IMAGENS = BASE / 'imagens_saj'
HISTORICO = BASE / 'historico_observacoes.csv'

BG, BLUE = '#e6e6e6', '#005a9e'

TEMPO_CONSULTA = 15
MAX_TENTATIVAS_CONSULTA = 3
INTERVALO_VERIFICACAO = .5

ALVOS = {
    'obs_fluxo': (
        'Botão Fluxo de Trabalho — necessário se '
        'Abrir Fluxo ao iniciar estiver marcado'
    ),
    'obs_pesquisar': (
        'Aba Pesquisar INATIVA: palavra e pequena margem da aba'
    ),
    'obs_pesquisar_ativa': (
        'Aba Pesquisar ATIVA, incluindo a borda/realce de seleção'
    ),
    'obs_processo': (
        'Somente a palavra Processo acima da PRIMEIRA caixa da pesquisa'
    ),
    'obs_limpar': 'Botão Limpar observação habilitado',
    'obs_confirmacao': (
        'Trecho fixo da confirmação de Limpar observação, '
        'sem nomes ou números'
    ),
    'obs_confirmar': (
        'Botão Sim da confirmação de Limpar observação, '
        'com a mensagem aberta'
    ),
    'obs_editar': 'Botão Editar observação habilitado',
    'obs_titulo': (
        'Somente a barra de título da janela Observação'
    ),
    'obs_salvar': 'Botão Salvar habilitado da janela Observação',
    'obs_fechar': 'Botão Fechar da janela Observação',
    'obs_nova': 'Botão Nova pesquisa habilitado',
    'obs_rodape': (
        'Rodapé: texto completo Mostrando 1 de 1, '
        'incluindo uma pequena margem'
    ),
    'obs_linha_resultado': (
        'Somente a caixa DESMARCADA da primeira linha '
        'do resultado, com pequena margem branca; '
        'usada apenas para detectar carregamento, antes dos Espaços'
    ),
    'obs_barra_pesquisa': (
        'OPCIONAL: seta PARA CIMA da barra do painel Pesquisar, '
        'com pequena margem; usada se o Windows não informar a barra'
    ),
}

BOTOES = {
    'obs_limpar',
    'obs_editar',
    'obs_salvar',
    'obs_fechar',
    'obs_nova',
}


class ParadaSolicitada(RuntimeError):
    pass


def carregar_referencia(chave):
    from PIL import Image

    caminho = IMAGENS / (chave + '.png')

    if not caminho.is_file():
        raise ValueError(
            'Falta calibrar: '
            + ALVOS[chave]
            + ' [' + caminho.name + ']'
        )

    with Image.open(caminho) as imagem:
        imagem.load()

        if imagem.format != 'PNG' or min(imagem.size) < 7:
            raise ValueError('Recorte inválido: ' + caminho.name)

        return imagem.convert('RGB').copy()


def validar_imagens(abrir_fluxo):
    erros = []

    for chave in ALVOS:
        if chave == 'obs_barra_pesquisa':
            continue

        if chave == 'obs_fluxo' and not abrir_fluxo:
            continue

        try:
            ref = carregar_referencia(chave)

            if chave in BOTOES:
                conferir_aparencia_botao(ref, ref)

        except Exception as exc:
            erros.append(str(exc))

    return erros


def ler_planilha(caminho):
    livro = load_workbook(
        caminho, read_only=True, data_only=True
    )

    try:
        linhas = iter(livro.active.values)
        nomes = [normalizar(v) for v in next(linhas, ())]

        coluna = next((
            i for i, n in enumerate(nomes)
            if n in (
                'PROCESSO',
                'NUMERO DO PROCESSO',
                'NUMERO PROCESSO',
            )
        ), None)

        if coluna is None or not any(n in nomes for n in ('OBSERVACAO', 'STATUS')):
            raise ValueError(
                'A planilha precisa das colunas Processo (ou Número do Processo) e Observação.'
            )

        status_coluna = nomes.index('OBSERVACAO') if 'OBSERVACAO' in nomes else nomes.index('STATUS')
        vistos, registros = set(), []

        for numero, linha in enumerate(linhas, 2):
            if not any(v is not None for v in linha):
                continue

            original = (
                linha[coluna] if coluna < len(linha) else None
            )
            processo = str(original or '').strip()

            valor = (
                linha[status_coluna]
                if status_coluna < len(linha)
                else None
            )
            status = '' if valor is None else str(valor)

            chave, erro = digitos(processo), ''

            if not isinstance(original, str) or len(chave) != 20:
                erro = (
                    'Processo deve estar como Texto e ter 20 dígitos'
                )
            elif chave in vistos:
                erro = 'Processo repetido na planilha'
            elif not status.strip():
                erro = 'Observação vazia'

            vistos.add(chave)

            registros.append({
                'linha': numero,
                'processo': processo,
                'status': status,
                'erro': erro,
            })

        return registros

    finally:
        livro.close()


def gravar_historico(registro, fase, resultado):
    novo = (
        not HISTORICO.exists()
        or HISTORICO.stat().st_size == 0
    )

    with HISTORICO.open(
        'a', encoding='utf-8-sig', newline=''
    ) as arquivo:
        escritor = csv.writer(arquivo, delimiter=';')

        if novo:
            escritor.writerow([
                'data',
                'processo',
                'status',
                'fase',
                'resultado',
            ])

        escritor.writerow([
            time.strftime('%Y-%m-%d %H:%M:%S'),
            registro['processo'],
            registro['status'],
            fase,
            resultado,
        ])


def conferir_aparencia_botao(referencia, captura):
    import numpy as np

    if referencia.size != captura.size:
        return False

    modelo = np.asarray(
        referencia.convert('RGB'), dtype=np.uint8
    )
    atual = np.asarray(
        captura.convert('RGB'), dtype=np.float32
    )

    cores, contagens = np.unique(
        modelo.reshape(-1, 3),
        axis=0,
        return_counts=True,
    )

    fundo = cores[int(contagens.argmax())].astype(np.float32)
    modelo = modelo.astype(np.float32)
    tracos = np.abs(modelo - fundo).mean(axis=2) >= 30

    if np.count_nonzero(tracos) < 6:
        raise ValueError(
            'A imagem do botão precisa incluir seu texto '
            'ou ícone habilitado.'
        )

    diferenca = np.abs(atual - modelo).mean(axis=2)[tracos]

    return (
        float(diferenca.mean()) <= 35
        and float(np.mean(diferenca <= 50)) >= .80
    )


def conferir_aba_ativa(referencia, captura):
    import numpy as np

    if referencia.size != captura.size:
        return False

    a = np.asarray(
        referencia.convert('RGB'), dtype=np.float32
    )
    b = np.asarray(
        captura.convert('RGB'), dtype=np.float32
    )

    diferenca = np.abs(a - b).mean(axis=2)

    return (
        float(diferenca.mean()) <= 10
        and float(np.mean(diferenca <= 25)) >= .95
    )


def conferir_rodape(referencia, captura):
    import cv2
    import numpy as np

    if referencia.size != captura.size:
        return False

    def tracos(imagem):
        cinza = cv2.cvtColor(np.asarray(imagem.convert('RGB')), cv2.COLOR_RGB2GRAY)
        _, mascara = cv2.threshold(cinza, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
        return mascara != 0

    a, b = tracos(referencia), tracos(captura)
    if int(a.sum()) < 8 or int(b.sum()) < 8:
        return False
    intersecao = int((a & b).sum())
    # Compara os traços, não a cor do fundo nem os pixels suavizados.
    # Continua exigindo o conteúdo completo, inclusive os dígitos do rodapé.
    if intersecao / int(a.sum()) < .94 or intersecao / int(b.sum()) < .94:
        return False

    def componentes(mascara):
        _, rotulos, stats, _ = cv2.connectedComponentsWithStats(mascara.astype('uint8'), 8)
        indices = [i for i in range(1, len(stats)) if stats[i, cv2.CC_STAT_AREA] >= 2]
        return rotulos, sorted(indices, key=lambda i: (int(stats[i, 0]), int(stats[i, 1]))), stats

    ra, ia, sa = componentes(a)
    rb, ib, sb = componentes(b)
    if len(ia) != len(ib):
        return False
    for ca, cb in zip(ia, ib):
        if any(abs(int(sa[ca, k]) - int(sb[cb, k])) > 1 for k in range(4)):
            return False
        comum = int(((ra == ca) & (rb == cb)).sum())
        if comum / max(int(sa[ca, 4]), int(sb[cb, 4])) < .85:
            return False
    return True


def detectar_caixas_resultado(imagem, tamanho_referencia=21):
    import cv2
    import numpy as np
    from pyscreeze import Box

    rgb = np.asarray(imagem.convert('RGB'), dtype=np.int16)
    cinza = cv2.cvtColor(rgb.astype('uint8'), cv2.COLOR_RGB2GRAY)
    mascara = (cinza < 155).astype('uint8') * 255
    contornos, _ = cv2.findContours(mascara, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    minimo = max(9, int(tamanho_referencia * .45))
    maximo = max(22, int(tamanho_referencia * 1.6))
    primeira_coluna = max(140, int(tamanho_referencia * 6))
    encontrados = []
    for contorno in contornos:
        x, y, w, h = cv2.boundingRect(contorno)
        if not (minimo <= w <= maximo and minimo <= h <= maximo
                and .8 <= w / h <= 1.25 and x < primeira_coluna):
            continue
        if cv2.contourArea(contorno) < .65 * w * h:
            continue
        # Identifica a cor do fundo da linha à direita da caixa.
        faixa = rgb[y:y + h, x + w + 3:min(rgb.shape[1], x + w + 100)]
        if faixa.size == 0:
            continue
        azul = ((faixa[:, :, 2] - faixa[:, :, 0] > 25)
                & (faixa[:, :, 2] > 130) & (faixa[:, :, 1] > 70))
        branco = (faixa.min(axis=2) > 240)
        if float(azul.mean()) >= .55:
            fundo = 'azul'
        elif float(branco.mean()) >= .75:
            fundo = 'branco'
        else:
            continue
        margem = max(3, int(round(min(w, h) * .25)))
        miolo = cinza[y + margem:y + h - margem, x + margem:x + w - margem]
        if miolo.size == 0:
            continue
        proporcao = float((miolo < 155).mean())
        estado = False if proporcao <= .04 else True if proporcao >= .10 else None
        if estado is None:
            continue
        encontrados.append((Box(int(x), int(y), int(w), int(h)), estado, fundo))
    return encontrados


def normalizar(valor):
    return ''.join(
        c
        for c in unicodedata.normalize(
            'NFD', str(valor or '').upper()
        )
        if unicodedata.category(c) != 'Mn'
    ).strip()


def digitos(valor):
    return re.sub(r'\D', '', str(valor))


def normalizar_regiao(regiao, tamanho=None):
    if regiao is None:
        return None

    if (
        not isinstance(regiao, (tuple, list))
        or len(regiao) != 4
    ):
        raise ValueError(
            'A área de busca precisa conter quatro valores: '
            'x, y, largura e altura.'
        )

    try:
        x, y, w, h = (int(v) for v in regiao)

    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            'A área de busca contém coordenadas inválidas.'
        ) from exc

    if w <= 0 or h <= 0:
        raise ValueError(
            'A área de busca está vazia: '
            'largura e altura devem ser positivas.'
        )

    direita, baixo = x + w, y + h

    if tamanho is not None:
        largura_tela, altura_tela = (int(v) for v in tamanho)
        x, y = max(0, x), max(0, y)
        direita = min(largura_tela, direita)
        baixo = min(altura_tela, baixo)

    if direita <= x or baixo <= y:
        raise ValueError(
            'A área de busca está fora da parte visível da tela.'
        )

    return (
        int(x), int(y),
        int(direita - x), int(baixo - y),
    )


def ler_barra_vertical(hwnd):
    import ctypes
    from ctypes import wintypes

    class SCROLLINFO(ctypes.Structure):
        _fields_ = [
            ('cbSize', wintypes.UINT),
            ('fMask', wintypes.UINT),
            ('nMin', wintypes.INT),
            ('nMax', wintypes.INT),
            ('nPage', wintypes.UINT),
            ('nPos', wintypes.INT),
            ('nTrackPos', wintypes.INT),
        ]

    class SCROLLBARINFO(ctypes.Structure):
        _fields_ = [
            ('cbSize', wintypes.DWORD),
            ('rcScrollBar', wintypes.RECT),
            ('dxyLineButton', wintypes.LONG),
            ('xyThumbTop', wintypes.LONG),
            ('xyThumbBottom', wintypes.LONG),
            ('reserved', wintypes.LONG),
            ('rgstate', wintypes.DWORD * 6),
        ]

    user32 = ctypes.WinDLL('user32', use_last_error=True)

    user32.GetScrollInfo.argtypes = [
        wintypes.HWND,
        ctypes.c_int,
        ctypes.POINTER(SCROLLINFO),
    ]
    user32.GetScrollInfo.restype = wintypes.BOOL

    user32.GetScrollBarInfo.argtypes = [
        wintypes.HWND,
        wintypes.LONG,
        ctypes.POINTER(SCROLLBARINFO),
    ]
    user32.GetScrollBarInfo.restype = wintypes.BOOL

    info = SCROLLINFO()
    info.cbSize, info.fMask = ctypes.sizeof(info), 0x17

    if not user32.GetScrollInfo(hwnd, 1, ctypes.byref(info)):
        return None

    if info.nPage == 0 and info.nMax <= info.nMin:
        return None

    limite = max(
        info.nMin,
        info.nMax - max(int(info.nPage) - 1, 0),
    )

    dados = {
        'posicao': info.nPos,
        'minimo': int(info.nMin),
        'limite': limite,
        'sem_rolagem': limite <= info.nMin and info.nPage > 0,
    }

    barra = SCROLLBARINFO()
    barra.cbSize = ctypes.sizeof(barra)

    if user32.GetScrollBarInfo(hwnd, -5, ctypes.byref(barra)):
        r = barra.rcScrollBar

        dados.update(
            rect=(r.left, r.top, r.right, r.bottom),
            seta=int(barra.dxyLineButton),
            thumb_top=int(barra.xyThumbTop),
            thumb_bottom=int(barra.xyThumbBottom),
            estado=int(barra.rgstate[0]),
        )

    return dados


def pontos_arraste(dados, para_topo=False):
    esquerda, topo, direita, baixo = dados['rect']
    seta = dados['seta']
    inicio_thumb = dados['thumb_top']
    fim_thumb = dados['thumb_bottom']

    if (
        direita - esquerda < 4
        or baixo - topo <= 2 * seta + 8
        or fim_thumb <= inicio_thumb
        or inicio_thumb < seta
        or fim_thumb > baixo - topo - seta + 2
        or dados['estado'] & (0x1 | 0x8000 | 0x10000)
    ):
        raise RuntimeError(
            'A barra de documentos não está disponível para arrastar.'
        )

    x = (esquerda + direita) // 2
    destino = (
        topo + seta + 2
        if para_topo
        else baixo - seta - 2
    )

    return (
        (int(x), int(topo + (inicio_thumb + fim_thumb) // 2)),
        (int(x), int(destino)),
    )


def janela_saj_no_ponto(caixa):
    from pywinauto import Desktop
    import win32gui
    import win32process

    x = int(caixa.left + caixa.width // 2)
    y = int(caixa.top + caixa.height // 2)
    ativo = int(win32gui.GetForegroundWindow())

    if (
        not ativo
        or not win32gui.IsWindowVisible(ativo)
        or not win32gui.IsWindowEnabled(ativo)
    ):
        raise RuntimeError(
            'A janela ativa do SAJ não está disponível.'
        )

    ponto = int(win32gui.WindowFromPoint((x, y)))

    if not ponto or not win32gui.IsWindowVisible(ponto):
        raise RuntimeError(
            'O elemento não está em uma janela visível.'
        )

    pid_ponto = win32process.GetWindowThreadProcessId(ponto)[1]
    pid_ativo = win32process.GetWindowThreadProcessId(ativo)[1]

    if pid_ponto != pid_ativo:
        raise RuntimeError(
            'O elemento localizado não pertence '
            'ao programa em primeiro plano.'
        )

    raiz_ponto = int(win32gui.GetAncestor(ponto, 2))
    raiz_ativa = int(win32gui.GetAncestor(ativo, 2))

    if raiz_ponto != raiz_ativa:
        raise RuntimeError(
            'O elemento está atrás da janela ativa. '
            'Nenhum clique foi enviado.'
        )

    esquerda, topo, direita, baixo = win32gui.GetWindowRect(ativo)

    if not (
        esquerda <= x < direita
        and topo <= y < baixo
    ):
        raise RuntimeError(
            'O elemento está fora da janela ativa.'
        )

    dono, visitados, pertence = ativo, set(), False

    while dono and dono not in visitados:
        visitados.add(dono)
        titulo = normalizar(win32gui.GetWindowText(dono))

        if titulo == normalizar(TITULO):
            break

        if any(
            t in titulo
            for t in (
                'SAJ',
                'SISTEMA DE AUTOMACAO DA JUSTICA',
                'DIGITALIZACAO DE PECAS',
                'FLUXO DE TRABALHO',
            )
        ):
            pertence = True
            break

        dono = (
            win32gui.GetWindow(dono, 4)
            or win32gui.GetParent(dono)
        )

    if not pertence:
        raise RuntimeError(
            'A janela ativa e seus proprietários '
            'não foram reconhecidos como SAJ.'
        )

    return Desktop(
        backend='win32'
    ).window(handle=ativo).wrapper_object()


class Motor:
    def __init__(self, parar, evento):
        import pyautogui as pg

        self.pg = pg
        self.parar = parar
        self.evento = evento
        self.pg.FAILSAFE = True
        self.pg.PAUSE = .25
        self.fase = 'início'

    def verificar(self):
        if self.parar.is_set():
            raise ParadaSolicitada('Parada solicitada')

        try:
            self.pg.failSafeCheck()
        except self.pg.FailSafeException as exc:
            raise ParadaSolicitada(
                'Parada de emergência pelo mouse'
            ) from exc

    def aguardar(self, segundos=1):
        limite = time.monotonic() + segundos

        while time.monotonic() < limite:
            self.verificar()
            time.sleep(
                min(.1, max(0, limite - time.monotonic()))
            )

    def log(self, texto):
        self.evento('log', texto)

    def etapa(self, texto):
        self.fase = texto
        self.evento('fase', texto)
        self.log('Etapa: ' + texto)

    def localizar(self, chave, regiao=None, tempo=20, opcional=False):
        import pyscreeze

        ref = carregar_referencia(chave)
        area = (
            normalizar_regiao(regiao, self.pg.size())
            if regiao else None
        )

        if area and (
            ref.width > area[2]
            or ref.height > area[3]
        ):
            if opcional:
                return None
            raise RuntimeError(
                'A referência não cabe na região: ' + chave
            )

        limite = time.monotonic() + tempo
        primeira = True

        while primeira or time.monotonic() < limite:
            primeira = False
            self.verificar()

            try:
                encontrados = list(
                    self.pg.locateAllOnScreen(
                        ref,
                        confidence=.94,
                        region=area,
                        grayscale=False,
                    )
                )
            except (
                self.pg.ImageNotFoundException,
                pyscreeze.ImageNotFoundException,
            ):
                encontrados = []

            unicos = []

            for caixa in encontrados:
                if chave == 'obs_pesquisar_ativa':
                    captura = self.pg.screenshot(
                        region=normalizar_regiao(
                            (
                                caixa.left,
                                caixa.top,
                                caixa.width,
                                caixa.height,
                            ),
                            self.pg.size(),
                        )
                    )

                    if not conferir_aba_ativa(ref, captura):
                        continue

                if chave in (
                    'obs_rodape',
                    'obs_linha_resultado',
                ):
                    captura = self.pg.screenshot(
                        region=normalizar_regiao(
                            (
                                caixa.left,
                                caixa.top,
                                caixa.width,
                                caixa.height,
                            ),
                            self.pg.size(),
                        )
                    )

                    if not conferir_rodape(ref, captura):
                        continue

                if chave in BOTOES:
                    captura = self.pg.screenshot(
                        region=normalizar_regiao(
                            (
                                caixa.left,
                                caixa.top,
                                caixa.width,
                                caixa.height,
                            ),
                            self.pg.size(),
                        )
                    )

                    if not conferir_aparencia_botao(ref, captura):
                        continue

                if not any(
                    abs(caixa.left - c.left)
                    < max(6, caixa.width // 2)
                    and abs(caixa.top - c.top)
                    < max(6, caixa.height // 2)
                    for c in unicos
                ):
                    unicos.append(caixa)

            if len(unicos) > 1:
                raise RuntimeError(
                    'Mais de um alvo encontrado: ' + ALVOS[chave]
                )

            if unicos:
                return unicos[0]

            if time.monotonic() >= limite:
                break

            self.aguardar(
                min(.2, max(0, limite - time.monotonic()))
            )

        if not opcional:
            raise RuntimeError(
                'Não localizado: '
                + ALVOS[chave]
                + ' [' + chave + '.png]'
            )

        return None

    def clicar(self, chave, regiao=None, pausa=1):
        caixa = self.localizar(chave, regiao=regiao)
        self.verificar()
        janela_saj_no_ponto(caixa)

        self.pg.click(
            int(caixa.left + caixa.width // 2),
            int(caixa.top + caixa.height // 2),
        )
        self.aguardar(pausa)
        return caixa

    def aguardar_sumir(self, chave, tempo=20):
        limite = time.monotonic() + tempo

        while time.monotonic() < limite:
            self.verificar()

            if self.localizar(
                chave, tempo=.4, opcional=True
            ) is None:
                return

            self.aguardar(.2)

        raise RuntimeError(
            'A janela ou confirmação permaneceu aberta: '
            + ALVOS[chave]
        )

    def regiao_janela(self, janela):
        r = janela.rectangle()

        return normalizar_regiao(
            (
                r.left,
                r.top,
                r.right - r.left,
                r.bottom - r.top,
            ),
            self.pg.size(),
        )

    def garantir_pesquisar(self):
        limite = time.monotonic() + 20

        while time.monotonic() < limite:
            self.verificar()

            ativa = self.localizar(
                'obs_pesquisar_ativa',
                tempo=.4,
                opcional=True,
            )

            if ativa is not None:
                janela_saj_no_ponto(ativa)
                self.log(
                    'Aba Pesquisar já está ativa. '
                    'Seguindo para a consulta.'
                )
                return ativa

            inativa = self.localizar(
                'obs_pesquisar',
                tempo=.4,
                opcional=True,
            )

            if inativa is not None:
                self.etapa('ativar a aba Pesquisar')
                self.verificar()
                janela_saj_no_ponto(inativa)

                self.pg.click(
                    int(inativa.left + inativa.width // 2),
                    int(inativa.top + inativa.height // 2),
                )
                self.aguardar(1)

                ativa = self.localizar(
                    'obs_pesquisar_ativa', tempo=20
                )
                janela_saj_no_ponto(ativa)
                return ativa

            self.aguardar(.2)

        raise RuntimeError(
            'Aba Pesquisar não localizada em nenhum dos dois estados. '
            'Confira obs_pesquisar.png e obs_pesquisar_ativa.png.'
        )

    def painel_pesquisa(self, aba):
        from pywinauto import Desktop

        largura, altura = self.pg.size()

        x = min(
            largura - 1,
            int(aba.left + aba.width // 2),
        )
        y = min(
            altura - 1,
            int(aba.top + aba.height + 65),
        )

        controle = Desktop(
            backend='win32'
        ).from_point(x, y)

        candidatos = []

        for _ in range(10):
            self.verificar()

            if controle is None:
                break

            r = controle.rectangle()

            if (
                controle.is_visible()
                and controle.is_enabled()
                and 150 <= r.right - r.left <= largura * .65
                and r.bottom - r.top >= 100
                and r.left <= x < r.right
                and r.top <= y < r.bottom
                and r.top >= aba.top - 15
            ):
                dados = ler_barra_vertical(controle.handle)

                if dados is not None:
                    candidatos.append((controle, dados))

            controle = controle.parent()

        if candidatos:
            return min(
                candidatos,
                key=lambda par: (
                    par[0].rectangle().right
                    - par[0].rectangle().left
                ),
            )

        return None, None

    def subir_painel(self):
        self.etapa(
            'conferir e subir a barra do painel Pesquisar'
        )

        aba = self.garantir_pesquisar()
        janela_saj_no_ponto(aba)
        largura, altura = self.pg.size()

        controle, dados = self.painel_pesquisa(aba)

        if controle is not None:
            for tentativa in range(5):
                self.verificar()
                dados = ler_barra_vertical(controle.handle)

                if dados is None:
                    break

                if (
                    dados['sem_rolagem']
                    or dados['posicao'] <= dados['minimo']
                ):
                    self.log(
                        'Topo do painel Pesquisar confirmado pelo Windows.'
                    )
                    r = controle.rectangle()

                    return normalizar_regiao(
                        (
                            r.left,
                            r.top,
                            r.right - r.left,
                            r.bottom - r.top,
                        ),
                        self.pg.size(),
                    )

                if tentativa == 4:
                    raise RuntimeError(
                        'O painel Pesquisar não chegou ao topo '
                        'após os arrastes.'
                    )

                if 'rect' not in dados:
                    break

                r = controle.rectangle()
                a, b, c, d = dados['rect']

                if not (
                    r.left <= a < c <= r.right + 5
                    and r.top - 5 <= b < d <= r.bottom + 5
                ):
                    raise RuntimeError(
                        'A barra localizada não pertence '
                        'ao painel Pesquisar.'
                    )

                inicio, fim = pontos_arraste(
                    dados, para_topo=True
                )

                if not all(
                    0 <= x < largura and 0 <= y < altura
                    for x, y in (inicio, fim)
                ):
                    raise RuntimeError(
                        'A barra da pesquisa está fora da tela.'
                    )

                self.pg.moveTo(*inicio, duration=.15)
                self.verificar()
                self.pg.dragTo(
                    *fim, duration=.7, button='left'
                )
                self.aguardar(1)

        esquerda = max(0, int(aba.left) - 150)
        direita = min(
            largura,
            esquerda + min(500, largura // 2),
        )

        # Não procura mais o cabeçalho da grade.
        # O rótulo Processo é procurado somente no formulário.
        regiao = normalizar_regiao(
            (
                esquerda,
                aba.top,
                direita - esquerda,
                altura - aba.top,
            ),
            self.pg.size(),
        )

        rotulo = self.localizar(
            'obs_processo',
            regiao=self.regiao_rotulo_processo(regiao),
            tempo=1,
            opcional=True,
        )

        if (
            rotulo is not None
            and aba.top + aba.height - 5
            <= rotulo.top
            <= aba.top + aba.height + 60
        ):
            self.log(
                'Campo Processo visível no topo. '
                'Não é necessário procurar ou mover barra.'
            )
            return regiao

        seta = None

        if (IMAGENS / 'obs_barra_pesquisa.png').is_file():
            seta = self.localizar(
                'obs_barra_pesquisa',
                regiao=regiao,
                tempo=1,
                opcional=True,
            )

        if seta is None:
            raise RuntimeError(
                'O campo Processo não está visível. '
                'Confira obs_processo.png; se a lista estiver rolada, '
                'calibre obs_barra_pesquisa com a seta superior '
                'da barra do painel Pesquisar.'
            )

        janela_saj_no_ponto(seta)
        x = int(seta.left + seta.width // 2)
        y = int(seta.top + seta.height // 2)

        self.pg.moveTo(x, y, duration=.15)
        self.pg.scroll(80)
        self.aguardar(1)

        esquerda = max(0, int(aba.left) - 150)
        direita = min(largura, int(seta.left) - 2)

        if direita <= esquerda:
            raise RuntimeError(
                'A seta calibrada não delimita o painel Pesquisar.'
            )

        area = normalizar_regiao(
            (
                esquerda,
                aba.top,
                direita - esquerda,
                altura - aba.top,
            ),
            self.pg.size(),
        )

        rotulo = self.localizar(
            'obs_processo',
            regiao=self.regiao_rotulo_processo(area),
            tempo=3,
            opcional=True,
        )

        for _ in range(3):
            if rotulo:
                break

            self.verificar()
            self.pg.scroll(80)
            self.aguardar(1)

            rotulo = self.localizar(
                'obs_processo',
                regiao=self.regiao_rotulo_processo(area),
                tempo=3,
                opcional=True,
            )

        if not rotulo:
            raise RuntimeError(
                'Processo não apareceu após subir a barra. '
                'Confira as referências do painel.'
            )

        if rotulo.top > seta.top + 60:
            raise RuntimeError(
                'O rótulo Processo não está no topo esperado '
                'do formulário.'
            )

        self.log(
            'Painel rolado para cima; '
            'primeiro campo Processo visível.'
        )
        return area

    def regiao_rotulo_processo(self, painel):
        aba = self.garantir_pesquisar()
        self.aba_pesquisa = aba

        referencia = carregar_referencia('obs_processo')
        margem = max(4, referencia.height // 2)

        esquerda = max(
            0,
            int(aba.left) - max(150, aba.width * 3),
        )
        direita = min(
            int(painel[0] + painel[2]),
            int(aba.left) - margem,
        )
        topo = max(
            int(painel[1]),
            int(aba.top + aba.height) - margem,
        )
        baixo = min(
            int(painel[1] + painel[3]),
            topo + max(55, referencia.height * 4),
        )

        return normalizar_regiao(
            (
                esquerda,
                topo,
                direita - esquerda,
                baixo - topo,
            ),
            self.pg.size(),
        )

    def campo_processo(self):
        area = self.subir_painel()
        faixa = self.regiao_rotulo_processo(area)

        rotulo = self.localizar(
            'obs_processo',
            regiao=faixa,
            tempo=5,
        )

        x = int(rotulo.left + rotulo.width // 2)
        y = int(
            rotulo.top + rotulo.height
            + max(8, round(rotulo.height * .65))
        )

        largura, altura = self.pg.size()

        if not (0 <= x < largura and 0 <= y < altura):
            raise RuntimeError(
                'A caixa abaixo de Processo está fora da tela.'
            )

        if not (
            area[0] <= x < area[0] + area[2]
            and area[1] <= y < area[1] + area[3]
        ):
            raise RuntimeError(
                'O ponto abaixo de Processo está fora '
                'do painel Pesquisar.'
            )

        self.verificar()
        self.janela_consulta = janela_saj_no_ponto(rotulo)

        import win32process

        self.pid_saj = win32process.GetWindowThreadProcessId(
            int(self.janela_consulta.handle)
        )[1]

        return None, (x, y)

    def verificar_foco_consulta(self):
        import win32gui
        import win32process

        self.verificar()
        ativo = int(win32gui.GetForegroundWindow())

        if (
            not ativo
            or not win32gui.IsWindowVisible(ativo)
            or not win32gui.IsWindowEnabled(ativo)
        ):
            raise RuntimeError(
                'O SAJ não está disponível em primeiro plano.'
            )

        pid_ativo = win32process.GetWindowThreadProcessId(ativo)[1]

        if pid_ativo != getattr(self, 'pid_saj', None):
            raise RuntimeError(
                'Outro programa está em primeiro plano. '
                'As teclas não serão enviadas para ele.'
            )

        if win32gui.GetClassName(ativo) == '#32770':
            raise RuntimeError(
                'Existe uma caixa de diálogo ativa. '
                'Confira a tela antes de selecionar o processo.'
            )

        atual, visitados, pertence = ativo, set(), False

        while atual and atual not in visitados:
            visitados.add(atual)
            titulo = normalizar(
                win32gui.GetWindowText(atual)
            )

            if titulo == normalizar(TITULO):
                break

            if any(
                t in titulo
                for t in (
                    'SAJ',
                    'SISTEMA DE AUTOMACAO DA JUSTICA',
                    'FLUXO DE TRABALHO',
                )
            ):
                pertence = True
                break

            atual = (
                win32gui.GetWindow(atual, 4)
                or win32gui.GetParent(atual)
            )

        if not pertence:
            raise RuntimeError(
                'A janela ativa não foi reconhecida como '
                'pertencente ao SAJ da consulta.'
            )

    def aguardar_caixa_marcada(self, esperada, tempo=2):
        limite = time.monotonic() + tempo
        while time.monotonic() < limite:
            self.verificar_foco_consulta()
            atual, estado, _ = self.caixa_resultado_visivel()
            if (atual is not None and estado is True
                    and abs(atual.left - esperada.left) <= 3
                    and abs(atual.top - esperada.top) <= 3):
                return True
            self.aguardar(.2)
        return False

    def selecionar_processo(self, registro):
        self.verificar_foco_consulta()
        caixa, marcada, fundo = self.caixa_resultado_visivel()
        rodape = self.localizar('obs_rodape', regiao=self.regiao_rodape(),
                                tempo=0, opcional=True)
        if caixa is None or rodape is None:
            raise RuntimeError('A caixa da linha e o rodapé precisam estar disponíveis antes da seleção. Nenhuma observação foi alterada.')
        if marcada is True:
            self.log('A caixa do processo já está marcada. Seguindo sem alternar sua seleção.')
            return
        janela = janela_saj_no_ponto(caixa)
        if int(janela.handle) != int(self.janela_consulta.handle):
            raise RuntimeError('A caixa do resultado não pertence à janela da consulta.')
        quantidade = 2 if fundo == 'branco' else 1
        self.log('Fundo ' + fundo + ': enviar ' + str(quantidade) + ' Espaço(s).')
        for indice in range(quantidade):
            self.verificar_foco_consulta()
            self.pg.press('space')
            if indice < quantidade - 1:
                self.aguardar(.5)
        self.aguardar(.5)
        if self.aguardar_caixa_marcada(caixa):
            self.log('Caixa do processo marcada e conferida após os Espaços.')
            return
        atual, estado, _ = self.caixa_resultado_visivel()
        if (atual is None or estado is not False
                or abs(atual.left - caixa.left) > 3
                or abs(atual.top - caixa.top) > 3):
            raise RuntimeError('A caixa não foi reencontrada desmarcada na mesma linha. Nenhum clique adicional foi enviado.')
        janela = janela_saj_no_ponto(atual)
        if int(janela.handle) != int(self.janela_consulta.handle):
            raise RuntimeError('A janela da caixa mudou antes da tentativa com o mouse.')
        self.verificar_foco_consulta()
        self.log('A caixa continua desmarcada. Tentar um clique no centro da caixa com o mouse.')
        self.pg.click(int(atual.left + atual.width // 2),
                      int(atual.top + atual.height // 2))
        self.aguardar(.5)
        if self.aguardar_caixa_marcada(atual, tempo=5):
            self.log('Caixa do processo marcada e conferida após o clique do mouse.')
            return
        raise RuntimeError('A caixa não foi confirmada como marcada após os Espaços e o clique. Limpar e Editar observação não foram acionados.')

    def nova_pesquisa(self):
        self.etapa(
            'nova pesquisa e conferência do topo '
            'para o próximo processo'
        )

        self.clicar('obs_nova')
        self.campo_processo()

        self.log(
            'Nova pesquisa preparada; '
            'campo Processo localizado por imagem.'
        )

    def regiao_rodape(self):
        x, y, w, h = self.regiao_janela(
            self.janela_consulta
        )
        topo = y + int(h * .65)

        return normalizar_regiao(
            (x, topo, w, y + h - topo),
            self.pg.size(),
        )

    def preparar_regiao_resultado(self):
        # A altura da primeira linha varia com o layout do Fluxo.
        # A antiga faixa estreita podia terminar antes do resultado.
        aba = self.aba_pesquisa
        x, y, w, h = self.regiao_janela(self.janela_consulta)
        esquerda = max(x, int(aba.left + aba.width + max(100, aba.width * 2)))
        topo = max(y, int(aba.top - aba.height))
        self.area_linha_resultado = normalizar_regiao(
            (esquerda, topo, x + w - esquerda, y + h - topo), self.pg.size()
        )
        self.linha_consulta = None

    def caixa_resultado_visivel(self):
        from pyscreeze import Box
        self.verificar()
        x, y, w, h = self.area_linha_resultado
        referencia = carregar_referencia('obs_linha_resultado')
        candidatos = detectar_caixas_resultado(
            self.pg.screenshot(region=self.area_linha_resultado), referencia.width
        )
        if len(candidatos) > 1:
            raise RuntimeError('Mais de uma caixa foi encontrada na área do resultado. Nenhum processo foi marcado.')
        if not candidatos:
            return None, None, None
        caixa, estado, fundo = candidatos[0]
        return Box(int(x + caixa.left), int(y + caixa.top), caixa.width, caixa.height), estado, fundo

    def linha_resultado_visivel(self):
        return self.caixa_resultado_visivel()[0]

    def aguardar_grade_limpa(self, tempo=5):
        # O rodapé pode permanecer depois de Nova pesquisa.
        limite = time.monotonic() + tempo

        while True:
            self.verificar()

            if self.linha_resultado_visivel() is None:
                return

            restante = limite - time.monotonic()

            if restante <= 0:
                raise RuntimeError(
                    'A linha da consulta anterior permaneceu '
                    'após Nova pesquisa. '
                    'Nenhuma observação foi alterada.'
                )

            self.aguardar(
                min(INTERVALO_VERIFICACAO, restante)
            )

    def aguardar_consulta(self):
        self.etapa('aguardar a linha do resultado e o rodapé da consulta')
        limite = time.monotonic() + TEMPO_CONSULTA
        aviso = time.monotonic() + 3
        anterior, estavel = None, 0
        while time.monotonic() < limite:
            self.verificar()
            linha = self.linha_resultado_visivel()
            rodape = self.localizar('obs_rodape', regiao=self.regiao_rodape(),
                                    tempo=0, opcional=True)
            if linha is not None and rodape is not None:
                self.verificar_foco_consulta()
                atual = tuple(map(int, linha))
                estavel = estavel + 1 if atual == anterior else 1
                anterior = atual
                if estavel >= 2:
                    self.linha_consulta = linha
                    self.log('Linha do resultado e rodapé confirmados; preparar o foco para selecionar o processo.')
                    return True
            else:
                anterior, estavel = None, 0
            if time.monotonic() >= aviso:
                self.log('Consulta: linha ' + ('reconhecida' if linha is not None else 'não reconhecida')
                         + '; rodapé ' + ('reconhecido' if rodape is not None else 'não reconhecido') + '.')
                aviso = time.monotonic() + 3
            restante = limite - time.monotonic()
            if restante > 0:
                self.aguardar(min(INTERVALO_VERIFICACAO, restante))
        return False

    def consultar_processo(self, registro):
        self.garantir_pesquisar()

        nova = self.localizar(
            'obs_nova', tempo=.6, opcional=True
        )

        if nova:
            self.clicar('obs_nova')

        for tentativa in range(
            1, MAX_TENTATIVAS_CONSULTA + 1
        ):
            self.etapa(
                'consultar o mesmo processo — '
                f'tentativa {tentativa}/'
                f'{MAX_TENTATIVAS_CONSULTA}'
            )

            _, ponto = self.campo_processo()
            self.preparar_regiao_resultado()
            self.aguardar_grade_limpa()

            self.verificar()
            self.pg.click(*ponto)
            self.aguardar(.5)

            self.pg.hotkey('ctrl', 'a')
            self.pg.press('backspace')
            self.pg.press('home')
            self.aguardar(.5)

            self.pg.write(
                digitos(registro['processo'])[:13],
                interval=.1,
            )
            self.aguardar(1)

            self.verificar_foco_consulta()
            self.pg.hotkey('alt', 'c')

            if self.aguardar_consulta():
                return

            if tentativa < MAX_TENTATIVAS_CONSULTA:
                self.log(
                    'Linha do resultado e rodapé não foram '
                    f'confirmados em {TEMPO_CONSULTA} segundos. '
                    'Clicando em Nova pesquisa para repetir '
                    'o MESMO processo. '
                    'Nenhuma observação foi alterada.'
                )
                self.nova_pesquisa()

        raise RuntimeError(
            'Consulta não concluída: linha do resultado '
            'e rodapé não reconhecidos em '
            f'{MAX_TENTATIVAS_CONSULTA} tentativas de '
            f'{TEMPO_CONSULTA} segundos. '
            'Nenhuma observação foi alterada.'
        )

    def selecionar_texto_observacao(self):
        # Seleção completa do campo multilinha, sem Ctrl+A.
        self.pg.hotkey('ctrl', 'home')
        self.pg.hotkey('ctrl', 'shift', 'end')

    def ler_texto_observacao(self, ponto):
        from pywinauto import Desktop
        self.verificar()
        janela_saj_no_ponto(ponto)
        x = int(ponto.left + ponto.width // 2)
        y = int(ponto.top + ponto.height // 2)
        controle = Desktop(backend='win32').from_point(x, y)
        classe = controle.class_name().upper()
        if not any(nome in classe for nome in ('EDIT', 'MEMO', 'RICH')):
            return None
        r = controle.rectangle()
        if not (r.left <= x < r.right and r.top <= y < r.bottom):
            return None
        try:
            # pywinauto consulta WM_GETTEXT com limite de tempo.
            return controle.window_text()
        except (OSError, RuntimeError):
            return None

    def conferir_texto_observacao(self, titulo, ponto, texto):
        import pyperclip
        comparar = lambda v: str(v).replace('\r\n', '\n').replace('\r', '\n')
        janela = janela_saj_no_ponto(titulo)

        def conferir_janela():
            self.verificar()
            atual = janela_saj_no_ponto(ponto)
            if int(atual.handle) != int(janela.handle):
                raise RuntimeError('A janela da observação mudou durante a conferência. Salvar não foi acionado.')

        # O texto já colado pode ser lido diretamente do Memo/Edit,
        # sem depender de o controle implementar Ctrl+C.
        limite = time.monotonic() + 2
        while time.monotonic() < limite:
            conferir_janela()
            lido = self.ler_texto_observacao(ponto)
            if lido is not None and comparar(lido) == comparar(texto):
                self.log('Texto completo conferido diretamente no campo de observação.')
                return
            self.aguardar(.2)

        for atalho in (('ctrl', 'c'), ('ctrl', 'insert')):
            conferir_janela()
            self.selecionar_texto_observacao()
            sentinela = '__SAJ_CONFERENCIA_' + str(time.monotonic_ns()) + '__'
            pyperclip.copy(sentinela)
            conferir_janela()
            self.pg.hotkey(*atalho)
            limite = time.monotonic() + 1.5
            while time.monotonic() < limite:
                self.aguardar(.1)
                conferir_janela()
                lido = pyperclip.paste()
                if lido != sentinela:
                    if comparar(lido) == comparar(texto):
                        self.log('Texto completo conferido pela cópia do campo de observação.')
                        return
                    break
        raise RuntimeError('Não foi possível conferir o Texto completo por leitura direta nem por cópia. Salvar não foi acionado.')

    def preencher_observacao(self, titulo, texto):
        import pyperclip
        import numpy as np
        from pyscreeze import Box

        self.etapa(
            'clicar na área branca e preencher a observação'
        )

        janela_saj_no_ponto(titulo)

        x = int(titulo.left + titulo.width // 2)
        y = int(
            titulo.top + titulo.height
            + max(35, titulo.height * 2)
        )

        ponto = Box(x - 2, y - 2, 4, 4)
        janela_saj_no_ponto(ponto)

        area = normalizar_regiao(
            (x - 4, y - 4, 9, 9),
            self.pg.size(),
        )
        pixels = np.asarray(
            self.pg.screenshot(region=area).convert('RGB'),
            dtype=np.int16,
        )

        brancos = (
            (pixels.min(axis=2) >= 230)
            & (
                pixels.max(axis=2) - pixels.min(axis=2)
                <= 30
            )
        )

        if float(brancos.mean()) < .85:
            raise RuntimeError(
                'A área branca abaixo do título Observação '
                'não foi confirmada. '
                'Confira obs_titulo.png; '
                'capture somente a barra de título.'
            )

        anterior = pyperclip.paste()

        try:
            self.verificar()
            self.pg.click(x, y)
            self.aguardar(.5)

            janela_saj_no_ponto(titulo)

            self.selecionar_texto_observacao()
            pyperclip.copy(texto)
            janela_saj_no_ponto(ponto)
            self.pg.hotkey('ctrl', 'v')
            self.aguardar(1)

            self.etapa('conferir o texto colado na observação')
            self.conferir_texto_observacao(titulo, ponto, texto)
            self.verificar()
            janela_saj_no_ponto(ponto)
            self.pg.press('right')
            self.log('Texto da observação conferido com o texto original. Seguir para Salvar.')

        finally:
            pyperclip.copy(anterior)

    def processar(self, registro):
        self.consultar_processo(registro)

        self.etapa(
            'selecionar o processo conforme o fundo e conferir a caixa'
        )
        self.selecionar_processo(registro)

        self.etapa('limpar observação anterior')
        self.clicar('obs_limpar')

        confirmacao = self.localizar('obs_confirmacao')
        janela = janela_saj_no_ponto(confirmacao)

        self.etapa('confirmar limpeza')
        self.clicar(
            'obs_confirmar',
            regiao=self.regiao_janela(janela),
        )
        self.aguardar_sumir('obs_confirmacao')

        self.verificar_foco_consulta()

        self.etapa('editar observação')
        self.clicar('obs_editar')

        titulo = self.localizar('obs_titulo')
        janela = janela_saj_no_ponto(titulo)

        self.preencher_observacao(
            titulo, registro['status']
        )

        self.etapa('salvar observação')
        self.clicar(
            'obs_salvar',
            regiao=self.regiao_janela(janela),
        )

        self.etapa('fechar observação')
        self.clicar(
            'obs_fechar',
            regiao=self.regiao_janela(janela),
        )
        self.aguardar_sumir('obs_titulo')

        self.nova_pesquisa()

    def recuperar(self):
        while True:
            self.verificar()

            try:
                for chave in ('obs_confirmacao', 'obs_titulo'):
                    caixa = self.localizar(
                        chave, tempo=.5, opcional=True
                    )

                    if caixa:
                        janela = janela_saj_no_ponto(caixa)
                        self.verificar()
                        janela.type_keys(
                            '{ESC}',
                            set_foreground=False,
                        )
                        self.aguardar(1)
                        self.aguardar_sumir(chave, tempo=3)

                self.nova_pesquisa()
                return

            except ParadaSolicitada:
                raise

            except Exception as exc:
                if isinstance(
                    exc,
                    getattr(
                        self.pg,
                        'FailSafeException',
                        ParadaSolicitada,
                    ),
                ):
                    raise ParadaSolicitada(
                        'Parada de emergência pelo mouse'
                    ) from exc

                self.log(
                    'Recuperação ainda não concluída: '
                    + str(exc)
                    + '. Nova tentativa em 6 segundos.'
                )
                self.evento(
                    'fase',
                    'Aguardando recuperação do SAJ',
                )
                self.aguardar(6)

    def executar(self, tarefas, abrir_fluxo):
        self.log(
            'Início em 5 segundos. '
            'Deixe o SAJ em primeiro plano.'
        )
        self.aguardar(5)

        feitos, erros = 0, 0

        for indice, (iid, r) in enumerate(tarefas, 1):
            self.evento(
                'atual',
                f'{indice}/{len(tarefas)} • {r["processo"]}',
            )
            self.evento(
                'linha',
                (iid, 'Em execução'),
            )

            interrompido, erro = False, False

            try:
                self.verificar()

                if indice == 1 and abrir_fluxo:
                    self.etapa('abrir Fluxo de Trabalho')
                    self.clicar('obs_fluxo')

                self.processar(r)

                resultado = (
                    'Concluído — observação salva; '
                    'nova pesquisa preparada'
                )
                feitos += 1

            except ParadaSolicitada as exc:
                interrompido = True
                resultado = (
                    'Interrompido em '
                    + self.fase
                    + ': '
                    + str(exc)
                )

            except Exception as exc:
                if isinstance(
                    exc,
                    getattr(
                        self.pg,
                        'FailSafeException',
                        ParadaSolicitada,
                    ),
                ):
                    interrompido = True
                    resultado = (
                        'Interrompido — emergência pelo mouse'
                    )
                else:
                    erro = True
                    erros += 1
                    resultado = (
                        'Erro em '
                        + self.fase
                        + ': '
                        + ' '.join(str(exc).split())
                    )

            self.log(resultado)
            self.evento('linha', (iid, resultado))

            try:
                gravar_historico(
                    r, self.fase, resultado
                )
            except Exception as exc:
                self.log(
                    'Não foi possível registrar o histórico: '
                    + str(exc)
                )
                self.evento(
                    'linha',
                    (
                        iid,
                        resultado + ' | Falha ao gravar histórico',
                    ),
                )

            self.evento(
                'progresso',
                indice / len(tarefas) * 100,
            )

            if interrompido:
                self.evento(
                    'fase',
                    'Interrompido pelo usuário',
                )
                return

            if erro and indice < len(tarefas):
                self.log(
                    'Erro registrado. '
                    'Preparando a pesquisa para seguir o lote.'
                )

                try:
                    self.recuperar()
                except ParadaSolicitada:
                    self.evento(
                        'fase',
                        'Recuperação interrompida pelo usuário',
                    )
                    return

        self.evento(
            'fase',
            f'Finalizado: {feitos} concluídos; '
            f'{erros} com erro',
        )


class Aplicativo:
    def __init__(self, root):
        self.root = root
        self.fila = queue.Queue()
        self.parar = threading.Event()
        self.executando = False

        self.registros = {}
        self.excluidas = set()
        self.carregada = ''
        self.conferencia = None

        self.planilha = tk.StringVar()
        self.abrir_fluxo = tk.BooleanVar(value=False)

        self.estado = tk.StringVar(
            value='Escolha a planilha e clique em Conferir'
        )
        self.atual = tk.StringVar(
            value='Nenhum processo em execução'
        )

        root.title(TITULO)
        root.geometry('1180x740')
        root.minsize(850, 540)

        try:
            root.state('zoomed')
        except tk.TclError:
            root.attributes('-zoomed', True)

        root.configure(bg=BG)

        estilo = ttk.Style(root)
        estilo.theme_use('clam')
        estilo.configure(
            '.',
            background=BG,
            font=('Tahoma', 9),
        )
        estilo.configure(
            'Treeview',
            background='white',
            fieldbackground='white',
            rowheight=26,
        )
        estilo.configure(
            'Primary.TButton',
            background=BLUE,
            foreground='white',
            padding=7,
        )

        tk.Label(
            root,
            text=TITULO,
            bg=BLUE,
            fg='white',
            font=('Tahoma', 13, 'bold'),
            anchor='w',
            padx=14,
            pady=12,
        ).pack(fill='x')

        config = ttk.Frame(root, padding=10)
        config.pack(fill='x')

        ttk.Label(
            config,
            text='Planilha Excel — colunas Processo e Observação',
        ).pack(anchor='w')

        linha = ttk.Frame(config)
        linha.pack(fill='x', pady=5)

        entrada = ttk.Entry(
            linha,
            textvariable=self.planilha,
        )
        entrada.pack(
            side='left',
            fill='x',
            expand=True,
        )

        selecionar = ttk.Button(
            linha,
            text='Selecionar...',
            command=self.selecionar,
        )
        selecionar.pack(
            side='left', padx=(8, 0)
        )

        abrir = ttk.Checkbutton(
            config,
            text='Abrir Fluxo de Trabalho ao iniciar',
            variable=self.abrir_fluxo,
            command=self.invalidar,
        )
        abrir.pack(anchor='w', pady=4)

        ttk.Label(
            config,
            text=(
                'Se já estiver no Fluxo de Trabalho, deixe desmarcado. '
                'O robô sempre confere a barra antes de localizar '
                'o campo Processo.'
            ),
        ).pack(anchor='w')

        acoes = ttk.Frame(config)
        acoes.pack(fill='x', pady=7)

        conferir = ttk.Button(
            acoes,
            text='Conferir planilha',
            command=self.conferir,
        )
        conferir.pack(side='left')

        calibrar = ttk.Button(
            acoes,
            text='Calibrar imagens',
            command=self.calibrar,
        )
        calibrar.pack(side='left', padx=8)

        self.excluir = ttk.Button(
            acoes,
            text='Excluir selecionadas',
            command=self.excluir_linhas,
        )
        self.excluir.pack(side='left')

        self.controles = [
            entrada,
            selecionar,
            abrir,
            conferir,
            calibrar,
            self.excluir,
        ]

        rodape = ttk.Frame(root, padding=10)
        rodape.pack(side='bottom', fill='x')

        botoes = ttk.Frame(rodape)
        botoes.pack(fill='x')

        self.individual = ttk.Button(
            botoes,
            text='Iniciar selecionado',
            style='Primary.TButton',
            command=lambda: self.iniciar(False),
        )
        self.individual.pack(side='left')

        self.lote = ttk.Button(
            botoes,
            text='Iniciar lote',
            style='Primary.TButton',
            command=lambda: self.iniciar(True),
        )
        self.lote.pack(side='left', padx=8)

        ttk.Button(
            botoes,
            text='Parar',
            command=self.solicitar_parada,
        ).pack(side='left')

        ttk.Label(
            rodape,
            textvariable=self.estado,
            foreground=BLUE,
        ).pack(anchor='w', pady=(8, 2))

        ttk.Label(
            rodape,
            textvariable=self.atual,
        ).pack(anchor='w')

        self.progresso = ttk.Progressbar(
            rodape,
            maximum=100,
        )
        self.progresso.pack(fill='x', pady=6)

        abas = ttk.Notebook(root)
        abas.pack(
            fill='both',
            expand=True,
            padx=10,
            pady=5,
        )

        processos = ttk.Frame(abas)
        historico = ttk.Frame(abas)

        abas.add(processos, text='Processos')
        abas.add(
            historico,
            text='Histórico da execução',
        )

        for frame in (processos, historico):
            frame.rowconfigure(0, weight=1)
            frame.columnconfigure(0, weight=1)

        self.tabela = ttk.Treeview(
            processos,
            columns=('processo', 'status', 'resultado'),
            show='headings',
            selectmode='extended',
        )

        for chave, texto, largura in [
            ('processo', 'Processo', 240),
            ('status', 'Observação', 240),
            ('resultado', 'Resultado', 500),
        ]:
            self.tabela.heading(
                chave, text=texto
            )
            self.tabela.column(
                chave,
                width=largura,
                minwidth=90,
                stretch=chave == 'resultado',
            )

        sy = ttk.Scrollbar(
            processos,
            orient='vertical',
            command=self.tabela.yview,
        )
        sx = ttk.Scrollbar(
            processos,
            orient='horizontal',
            command=self.tabela.xview,
        )

        self.tabela.configure(
            yscrollcommand=sy.set,
            xscrollcommand=sx.set,
        )
        self.tabela.grid(
            row=0, column=0, sticky='nsew'
        )
        sy.grid(
            row=0, column=1, sticky='ns'
        )
        sx.grid(
            row=1, column=0, sticky='ew'
        )

        self.tabela.tag_configure(
            'erro', foreground='#b3261e'
        )
        self.tabela.tag_configure(
            'feito', foreground='#176332'
        )
        self.tabela.bind(
            '<Delete>', self.excluir_linhas
        )

        self.log = tk.Text(
            historico,
            state='disabled',
            wrap='word',
            bg='white',
            font=('Tahoma', 9),
        )
        scroll = ttk.Scrollbar(
            historico,
            orient='vertical',
            command=self.log.yview,
        )
        self.log.configure(
            yscrollcommand=scroll.set
        )
        self.log.grid(
            row=0, column=0, sticky='nsew'
        )
        scroll.grid(
            row=0, column=1, sticky='ns'
        )

        self.planilha.trace_add(
            'write',
            lambda *a: self.invalidar(),
        )

        self.bloquear(False)
        root.protocol(
            'WM_DELETE_WINDOW',
            self.fechar,
        )
        root.after(100, self.poll)

    def evento(self, tipo, dados):
        self.fila.put((tipo, dados))

    def assinatura(self):
        p = Path(self.planilha.get()).resolve()
        s = p.stat()

        return (
            str(p),
            s.st_mtime_ns,
            s.st_size,
            bool(self.abrir_fluxo.get()),
        )

    def invalidar(self):
        if not self.executando:
            self.conferencia = None
            self.estado.set(
                'Clique em Conferir planilha antes de iniciar'
            )
            self.bloquear(False)

    def bloquear(self, ativo):
        self.executando = ativo

        for c in self.controles:
            c.configure(
                state='disabled' if ativo else 'normal'
            )

        estado = (
            'normal'
            if not ativo and self.conferencia is not None
            else 'disabled'
        )
        self.individual.configure(state=estado)
        self.lote.configure(state=estado)

    def selecionar(self):
        if self.executando:
            return

        p = filedialog.askopenfilename(
            filetypes=[('Excel', '*.xlsx')]
        )
        if p:
            self.planilha.set(p)

    def conferir(self):
        if self.executando:
            return

        try:
            assinatura = self.assinatura()
            registros = ler_planilha(self.planilha.get())

            if assinatura[0] != self.carregada:
                self.excluidas.clear()

            self.tabela.delete(
                *self.tabela.get_children()
            )
            self.registros.clear()

            for r in registros:
                if (
                    r['linha'],
                    digitos(r['processo']),
                ) in self.excluidas:
                    continue

                iid = self.tabela.insert(
                    '',
                    'end',
                    values=(
                        r['processo'],
                        r['status'],
                        r['erro'] or 'Pronto',
                    ),
                    tags=('erro',) if r['erro'] else (),
                )
                self.registros[iid] = r

            self.carregada = assinatura[0]
            self.conferencia = assinatura
            self.bloquear(False)

            validos = sum(
                not r['erro']
                for r in self.registros.values()
            )
            self.estado.set(
                f'{len(self.registros)} processos; '
                f'{validos} válidos'
            )
            self.evento(
                'log',
                'Planilha conferida. '
                'Observação será usada sem alterar seu texto.',
            )

        except Exception as exc:
            self.conferencia = None
            self.bloquear(False)
            messagebox.showerror(
                'Conferência', str(exc)
            )

    def excluir_linhas(self, event=None):
        if self.executando:
            return 'break'

        ids = self.tabela.selection()

        for iid in ids:
            r = self.registros.pop(iid)
            self.excluidas.add((
                r['linha'],
                digitos(r['processo']),
            ))

        if ids:
            self.tabela.delete(*ids)

        self.estado.set(
            f'{len(self.registros)} processos na lista'
        )
        return 'break'

    def solicitar_parada(self):
        self.parar.set()
        if self.executando:
            self.estado.set('Parada solicitada...')

    def fechar(self):
        if self.executando:
            self.solicitar_parada()
            messagebox.showinfo(
                'Parando',
                'Aguarde a execução encerrar antes de fechar.',
            )
        else:
            self.root.destroy()

    def poll(self):
        while True:
            try:
                tipo, dados = self.fila.get_nowait()
            except queue.Empty:
                break

            if tipo == 'log':
                self.log.configure(state='normal')
                self.log.insert(
                    'end',
                    time.strftime('%H:%M:%S')
                    + ' > ' + dados + '\n',
                )
                self.log.see('end')
                self.log.configure(state='disabled')

            elif tipo == 'linha':
                iid, texto = dados

                self.tabela.set(
                    iid, 'resultado', texto
                )
                self.tabela.item(
                    iid,
                    tags=(
                        ('feito',)
                        if texto.startswith('Concluído')
                        else ('erro',)
                        if texto.startswith(('Erro', 'Interrompido'))
                        else ()
                    ),
                )
                self.tabela.see(iid)

            elif tipo == 'fase':
                self.estado.set(dados)

            elif tipo == 'atual':
                self.atual.set(dados)

            elif tipo == 'progresso':
                self.progresso['value'] = dados

            elif tipo == 'fim':
                self.bloquear(False)
                self.root.deiconify()

        self.root.after(100, self.poll)

    def iniciar(self, lote):
        if self.executando:
            return

        try:
            if self.conferencia != self.assinatura():
                raise ValueError(
                    'Confira a planilha novamente antes de iniciar.'
                )

            ids = (
                self.tabela.get_children()
                if lote else self.tabela.selection()
            )

            if not lote and len(ids) != 1:
                raise ValueError(
                    'Selecione exatamente um processo.'
                )

            tarefas = []

            for iid in ids:
                r = self.registros[iid]

                if r['erro']:
                    if not lote:
                        raise ValueError(r['erro'])
                    continue

                tarefas.append((iid, dict(r)))

            if not tarefas:
                raise ValueError(
                    'Não há linhas válidas para executar.'
                )

            erros = validar_imagens(
                self.abrir_fluxo.get()
            )

            if erros:
                raise ValueError('\n\n'.join(erros))

            import pyautogui
            import pywinauto
            import cv2
            import pyperclip

        except Exception as exc:
            messagebox.showerror(
                'Preparação', str(exc)
            )
            return

        abrir = bool(self.abrir_fluxo.get())
        self.parar.clear()
        self.progresso['value'] = 0
        self.bloquear(True)
        self.root.iconify()

        def trabalhar():
            try:
                Motor(
                    self.parar,
                    self.evento,
                ).executar(
                    tarefas,
                    abrir,
                )

            except ParadaSolicitada as exc:
                self.evento(
                    'fase',
                    'Interrompido pelo usuário',
                )
                self.evento('log', str(exc))

            except Exception as exc:
                self.evento(
                    'fase',
                    'Execução interrompida',
                )
                self.evento('log', str(exc))

            finally:
                self.evento('fim', None)

        threading.Thread(
            target=trabalhar,
            daemon=True,
        ).start()

    def calibrar(self):
        if self.executando:
            return

        top = tk.Toplevel(self.root)
        top.title('Calibrar imagens — Observação')
        top.geometry('900x700')
        top.minsize(550, 350)
        top.labels = {}

        canvas = tk.Canvas(
            top,
            bg=BG,
            highlightthickness=0,
        )
        sy = ttk.Scrollbar(
            top,
            orient='vertical',
            command=canvas.yview,
        )
        sy.pack(side='right', fill='y')
        canvas.pack(
            side='left',
            fill='both',
            expand=True,
        )
        canvas.configure(
            yscrollcommand=sy.set
        )

        conteudo = ttk.Frame(
            canvas, padding=12
        )
        janela = canvas.create_window(
            (0, 0),
            window=conteudo,
            anchor='nw',
        )
        conteudo.bind(
            '<Configure>',
            lambda e: canvas.configure(
                scrollregion=canvas.bbox('all')
            ),
        )
        canvas.bind(
            '<Configure>',
            lambda e: canvas.itemconfigure(
                janela, width=e.width
            ),
        )

        ttk.Label(
            conteudo,
            text=(
                'Clique em CAPTURAR e volte ao SAJ em até 4 segundos.\n'
                'Use recortes pequenos, sem números ou nomes de processos.\n'
                'Processo: somente o rótulo acima da primeira caixa.\n'
                'Não é necessário calibrar o cabeçalho Processo da grade.\n'
                'Pesquisar: calibre a aba INATIVA e a aba ATIVA.\n'
                'Barra opcional: somente a seta para cima.\n'
                'Rodapé: texto completo Mostrando 1 de 1.\n'
                'Linha do resultado: consulte um processo e aguarde, '
                'sem pressionar Espaço.\n'
                'Capture SOMENTE a caixa DESMARCADA da primeira linha, '
                'com pequena margem branca.\n'
                'Não inclua sequência, número do processo, '
                'partes ou ícones vizinhos.\n'
                'Essa imagem detecta carregamento; '
                'a caixa não será clicada pelo robô.\n'
                'Rodapé residual com grade vazia não libera a seleção.\n'
                'Após confirmar linha e rodapé, envia dois Espaços '
                'com 0,5 segundo entre eles.\n'
                'Confirmação: trecho fixo da pergunta e botão Sim.\n'
                'Observação: obs_titulo deve conter '
                'somente a barra de título da janela.\n'
                'O robô clica na área branca abaixo do título, '
                'cola a Observação e confere o texto antes de salvar.\n'
                'As demais referências obs_ podem ser reaproveitadas.'
            ),
            wraplength=730,
            justify='left',
        ).pack(fill='x', pady=(0, 15))

        for chave, descricao in ALVOS.items():
            linha = ttk.Frame(conteudo)
            linha.pack(fill='x', pady=6)
            linha.columnconfigure(0, weight=1)

            label = ttk.Label(
                linha,
                text=descricao + (
                    ' ✓'
                    if (IMAGENS / (chave + '.png')).is_file()
                    else ''
                ),
                wraplength=600,
                justify='left',
            )
            label.grid(
                row=0,
                column=0,
                sticky='w',
                padx=(0, 8),
            )
            top.labels[chave] = label

            ttk.Button(
                linha,
                text='CAPTURAR',
                command=lambda k=chave: self.capturar(k, top),
            ).grid(row=0, column=1)

        def validar():
            erros = validar_imagens(
                self.abrir_fluxo.get()
            )

            if erros:
                messagebox.showerror(
                    'Imagens pendentes',
                    '\n\n'.join(erros),
                    parent=top,
                )
            else:
                messagebox.showinfo(
                    'Validação',
                    'Arquivos válidos. Teste um processo no SAJ '
                    'para conferir o reconhecimento.',
                    parent=top,
                )

        ttk.Button(
            conteudo,
            text='Validar imagens',
            command=validar,
        ).pack(anchor='w', pady=15)

        def rolar(e):
            delta = getattr(e, 'delta', 0)
            canvas.yview_scroll(
                -3
                if delta > 0 or getattr(e, 'num', None) == 4
                else 3,
                'units',
            )
            return 'break'

        top.bind('<MouseWheel>', rolar)
        top.bind('<Button-4>', rolar)
        top.bind('<Button-5>', rolar)

    def capturar(self, chave, top):
        try:
            import pyautogui as pg
            from PIL import ImageTk

        except ImportError as exc:
            messagebox.showerror(
                'Dependências', str(exc)
            )
            return

        top.withdraw()
        self.root.withdraw()

        def restaurar():
            self.root.deiconify()
            top.deiconify()
            top.labels[chave].configure(
                text=ALVOS[chave] + (
                    ' ✓'
                    if (IMAGENS / (chave + '.png')).is_file()
                    else ''
                )
            )

        def foto():
            try:
                imagem = pg.screenshot()
                sobre = tk.Toplevel(self.root)
                sobre.overrideredirect(True)
                sobre.geometry(
                    f'{imagem.width}x{imagem.height}+0+0'
                )

                canvas = tk.Canvas(
                    sobre,
                    cursor='crosshair',
                    highlightthickness=0,
                )
                canvas.pack(
                    fill='both', expand=True
                )
                canvas.foto = ImageTk.PhotoImage(imagem)
                canvas.create_image(
                    0, 0,
                    image=canvas.foto,
                    anchor='nw',
                )

            except Exception as exc:
                restaurar()
                messagebox.showerror(
                    'Captura', str(exc)
                )
                return

            inicio = []
            retangulo = []

            def fechar(e=None):
                sobre.destroy()
                restaurar()

            def baixo(e):
                inicio[:] = [e.x, e.y]
                retangulo[:] = [
                    canvas.create_rectangle(
                        e.x, e.y,
                        e.x, e.y,
                        outline='red',
                        width=2,
                    )
                ]

            def mover(e):
                if retangulo:
                    canvas.coords(
                        retangulo[0],
                        *inicio,
                        e.x,
                        e.y,
                    )

            def soltar(e):
                if not inicio:
                    return

                x1, x2 = sorted([inicio[0], e.x])
                y1, y2 = sorted([inicio[1], e.y])

                try:
                    if x2 - x1 > 6 and y2 - y1 > 6:
                        IMAGENS.mkdir(exist_ok=True)
                        imagem.crop(
                            (x1, y1, x2, y2)
                        ).save(
                            IMAGENS / (chave + '.png')
                        )
                        self.evento(
                            'log',
                            'Imagem capturada: ' + chave,
                        )

                except Exception as exc:
                    messagebox.showerror(
                        'Captura', str(exc)
                    )

                finally:
                    fechar()

            canvas.bind(
                '<ButtonPress-1>', baixo
            )
            canvas.bind(
                '<B1-Motion>', mover
            )
            canvas.bind(
                '<ButtonRelease-1>', soltar
            )
            sobre.bind('<Escape>', fechar)
            sobre.focus_force()

        self.root.after(4000, foto)


if __name__ == '__main__':
    janela = tk.Tk()
    Aplicativo(janela)
    janela.mainloop()