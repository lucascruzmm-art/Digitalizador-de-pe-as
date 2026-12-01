import csv
import queue
import re
import sys
import threading
import time
import unicodedata
from pathlib import Path
from collections import namedtuple

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from openpyxl import load_workbook


TITULO = 'SAJ — Encerrar transição de fila — Beta 5'

BASE = Path(__file__).resolve().parent
IMAGENS = BASE / 'imagens_saj'
HISTORICO = BASE / 'historico_transicao_fila.csv'

BG, BLUE = '#e6e6e6', '#005a9e'
PREFIXO = 'Transição de fila de trabalho'

TEMPO_PENDENCIAS = 15
TEMPO_LIMPEZA = 20

ALVOS = {
    'digitalizacao':
        'Botão Digitalização de Peças da barra principal',

    'processo_rotulo':
        'Somente a palavra Processo acima da caixa na Digitalização',

    'limpar':
        'Botão Limpar habilitado da Digitalização',

    'pend_titulo':
        'Barra COMPLETA de título Pendências e Prazos do Processo, '
        'de uma borda à outra',

    'pend_prefixo':
        'Somente Transição de fila de trabalho na linha NÃO selecionada; '
        'não inclua os dois-pontos nem a fila',

    'pend_prefixo_selecionado':
        'O mesmo prefixo com a linha selecionada; '
        'exclua os dois-pontos e a fila',

    'pend_confirmar':
        'Confirmar HABILITADO: referência para delimitar a janela; '
        'o encerramento usa Alt+C',

    'pend_confirmar_inativo':
        'Botão Confirmar DESABILITADO, antes de marcar a caixa',

    'pend_fechar':
        'Botão Fechar da janela de pendências',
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
            + ' ['
            + caminho.name
            + ']'
        )

    with Image.open(caminho) as imagem:
        imagem.load()

        if imagem.format != 'PNG' or min(imagem.size) < 7:
            raise ValueError('Recorte inválido: ' + caminho.name)

        return imagem.convert('RGB').copy()


def validar_imagens(abrir_fluxo):
    erros = []

    for chave in ALVOS:
        if chave == 'digitalizacao' and not abrir_fluxo:
            continue

        try:
            referencia = carregar_referencia(chave)

            if chave in ('limpar', 'pend_confirmar'):
                conferir_aparencia_botao(referencia, referencia)

            if chave == 'pend_titulo' and referencia.width < 250:
                raise ValueError(
                    'Capture a barra completa do título, '
                    'de uma borda à outra.'
                )

        except Exception as exc:
            erros.append(str(exc))

    return erros


def normalizar(valor):
    texto = unicodedata.normalize(
        'NFD', str(valor or '').upper()
    )

    return ''.join(
        caractere
        for caractere in texto
        if unicodedata.category(caractere) != 'Mn'
    ).strip()


def digitos(valor):
    return re.sub(r'\D', '', str(valor))


def ler_planilha(caminho):
    livro = load_workbook(
        caminho,
        read_only=True,
        data_only=True
    )

    try:
        linhas = iter(livro.active.values)

        nomes = [
            normalizar(valor)
            for valor in next(linhas, ())
        ]

        coluna = next(
            (
                indice
                for indice, nome in enumerate(nomes)
                if nome in (
                    'PROCESSO',
                    'NUMERO DO PROCESSO',
                    'NUMERO PROCESSO'
                )
            ),
            None
        )

        if coluna is None:
            raise ValueError(
                'A planilha precisa da coluna Processo. '
                'Status não é necessário.'
            )

        vistos = set()
        resultado = []

        for numero, linha in enumerate(linhas, 2):
            if not any(valor is not None for valor in linha):
                continue

            original = (
                linha[coluna]
                if coluna < len(linha)
                else None
            )

            processo = str(original or '').strip()
            chave = digitos(processo)
            erro = ''

            if not isinstance(original, str) or len(chave) != 20:
                erro = (
                    'Processo deve estar como Texto '
                    'e ter 20 dígitos'
                )

            elif chave in vistos:
                erro = 'Processo repetido na planilha'

            vistos.add(chave)

            resultado.append({
                'linha': numero,
                'processo': processo,
                'status': PREFIXO,
                'erro': erro
            })

        return resultado

    finally:
        livro.close()


def gravar_historico(registro, fase, resultado):
    novo = (
        not HISTORICO.exists()
        or HISTORICO.stat().st_size == 0
    )

    with HISTORICO.open(
        'a',
        encoding='utf-8-sig',
        newline=''
    ) as arquivo:
        escritor = csv.writer(arquivo, delimiter=';')

        if novo:
            escritor.writerow([
                'data',
                'processo',
                'fase',
                'resultado'
            ])

        escritor.writerow([
            time.strftime('%Y-%m-%d %H:%M:%S'),
            registro['processo'],
            fase,
            resultado
        ])


Caixa = namedtuple('Caixa', 'left top width height')


def detectar_quadradinhos(
    imagem,
    origem=(0, 0),
    altura_texto=None
):
    """Localiza o contorno e lê o interior da caixa."""
    import cv2
    import numpy as np

    rgb = np.asarray(
        imagem.convert('RGB'),
        dtype=np.int16
    )

    cinza = rgb.mean(axis=2)

    mascara = (
        (cinza < 180).astype(np.uint8) * 255
    )

    contornos, _ = cv2.findContours(
        mascara,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE
    )

    maximo = (
        max(28, round(altura_texto * 3))
        if altura_texto
        else 60
    )

    candidatos = []

    for contorno in contornos:
        x, y, largura, altura = cv2.boundingRect(contorno)

        if (
            x <= 0
            or y <= 0
            or x + largura >= rgb.shape[1]
            or y + altura >= rgb.shape[0]
        ):
            continue

        if not (
            8 <= largura <= maximo
            and 8 <= altura <= maximo
            and .72 <= largura / altura <= 1.38
        ):
            continue

        recorte = (
            mascara[
                y:y + altura,
                x:x + largura
            ] > 0
        )

        bordas = (
            recorte[0, :].mean(),
            recorte[-1, :].mean(),
            recorte[:, 0].mean(),
            recorte[:, -1].mean()
        )

        if min(bordas) < .7:
            continue

        margem = max(
            2,
            round(min(largura, altura) * .15)
        )

        dentro = rgb[
            y + margem:y + altura - margem,
            x + margem:x + largura - margem
        ]

        if not dentro.size:
            continue

        vermelho = dentro[:, :, 0]
        verde = dentro[:, :, 1]
        azul = dentro[:, :, 2]

        pixels_azuis = (
            (vermelho < 160)
            & (verde < 210)
            & (azul > 100)
            & (azul - vermelho > 45)
        )

        luz = dentro.mean(axis=2)
        escuros = int((luz < 110).sum())

        if float(pixels_azuis.mean()) >= .25:
            estado = True

        elif escuros >= max(
            3,
            round(luz.size * .04)
        ):
            estado = True

        elif (
            float((luz >= 210).mean()) >= .8
            and escuros <= 2
        ):
            estado = False

        else:
            estado = None

        candidatos.append({
            'caixa': Caixa(
                int(origem[0] + x),
                int(origem[1] + y),
                largura,
                altura
            ),
            'marcada': estado
        })

    return sorted(
        candidatos,
        key=lambda item: (
            item['caixa'].top,
            item['caixa'].left
        )
    )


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
        x, y, largura, altura = (
            int(valor)
            for valor in regiao
        )

    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            'A área de busca contém coordenadas inválidas.'
        ) from exc

    if largura <= 0 or altura <= 0:
        raise ValueError(
            'A área de busca está vazia: '
            'largura e altura devem ser positivas.'
        )

    direita = x + largura
    baixo = y + altura

    if tamanho is not None:
        largura_tela, altura_tela = (
            int(valor)
            for valor in tamanho
        )

        x = max(0, x)
        y = max(0, y)

        direita = min(largura_tela, direita)
        baixo = min(altura_tela, baixo)

    if direita <= x or baixo <= y:
        raise ValueError(
            'A área de busca está fora '
            'da parte visível da tela.'
        )

    return (
        int(x),
        int(y),
        int(direita - x),
        int(baixo - y)
    )


def conferir_aparencia_botao(referencia, captura):
    import numpy as np

    if referencia.size != captura.size:
        return False

    modelo = np.asarray(
        referencia.convert('RGB'),
        dtype=np.uint8
    )

    atual = np.asarray(
        captura.convert('RGB'),
        dtype=np.float32
    )

    cores, contagens = np.unique(
        modelo.reshape(-1, 3),
        axis=0,
        return_counts=True
    )

    fundo = cores[
        int(contagens.argmax())
    ].astype(np.float32)

    modelo = modelo.astype(np.float32)

    tracos = (
        np.abs(modelo - fundo).mean(axis=2) >= 30
    )

    if np.count_nonzero(tracos) < 6:
        raise ValueError(
            'A imagem do botão precisa incluir '
            'seu texto ou ícone habilitado.'
        )

    diferenca = (
        np.abs(atual - modelo).mean(axis=2)[tracos]
    )

    return (
        float(diferenca.mean()) <= 35
        and float(np.mean(diferenca <= 50)) >= .8
    )


def campo_limpo_visual(captura, ponto):
    from PIL import Image
    import cv2
    import numpy as np

    if (
        not isinstance(captura, Image.Image)
        or min(captura.size) <= 0
    ):
        return None

    try:
        px, py = (int(valor) for valor in ponto)

    except (TypeError, ValueError, OverflowError):
        return None

    largura, altura = captura.size

    if not (0 <= px < largura and 0 <= py < altura):
        return None

    rgb = np.asarray(
        captura.convert('RGB'),
        dtype=np.uint8
    )

    minimo = rgb.min(axis=2).astype(np.int16)
    maximo = rgb.max(axis=2).astype(np.int16)
    luz = rgb.astype(np.float32).mean(axis=2)

    branco = (
        (minimo >= 230)
        & (luz >= 235)
        & (maximo - minimo <= 18)
    ).astype(np.uint8)

    total, _, stats, _ = cv2.connectedComponentsWithStats(
        branco,
        connectivity=8
    )

    candidatos = []

    for indice in range(1, total):
        x, y, w, h, area = (
            int(valor)
            for valor in stats[indice]
        )

        if (
            w >= 30
            and 8 <= h <= 40
            and area >= 80
            and x <= px < x + w
            and y <= py < y + h
        ):
            candidatos.append((w * h, x, y, w, h))

    if not candidatos:
        return None

    _, x, y, w, h = min(candidatos)

    dentro = rgb[
        y + 1:y + h - 1,
        x + 1:x + w - 1
    ].astype(np.int16)

    if min(dentro.shape[:2]) < 4:
        return None

    luz_dentro = dentro.mean(axis=2)

    saturacao = (
        dentro.max(axis=2) - dentro.min(axis=2)
    )

    colorido = (
        (saturacao > 35)
        & (luz_dentro < 235)
    ).astype(np.uint8)

    total, _, stats, _ = cv2.connectedComponentsWithStats(
        colorido,
        connectivity=8
    )

    for indice in range(1, total):
        _, _, cw, ch, area = (
            int(valor)
            for valor in stats[indice]
        )

        if cw >= 3 and ch >= 4 and area >= 12:
            return None

    escuro = (
        (luz_dentro <= 180)
        & (saturacao <= 35)
    ).astype(np.uint8)

    minimo_caret = max(
        8,
        int(np.ceil(escuro.shape[0] * .65))
    )

    hastes = []

    for cx in range(min(3, escuro.shape[1])):
        coluna = escuro[:, cx].astype(np.int8)

        transicoes = np.diff(
            np.pad(coluna, (1, 1))
        )

        inicios = np.flatnonzero(transicoes == 1)
        finais = np.flatnonzero(transicoes == -1)

        for cy, fim in zip(inicios, finais):
            if fim - cy >= minimo_caret:
                hastes.append((
                    cx,
                    int(cy),
                    int(fim)
                ))

    grupos = []

    for haste in hastes:
        if (
            grupos
            and haste[0] == grupos[-1][-1][0] + 1
            and abs(haste[1] - grupos[-1][-1][1]) <= 2
            and abs(haste[2] - grupos[-1][-1][2]) <= 2
        ):
            grupos[-1].append(haste)

        else:
            grupos.append([haste])

    for grupo in grupos:
        if len(grupo) <= 2:
            for cx, cy, fim in grupo:
                escuro[cy:fim, cx] = 0

    total, _, stats, _ = cv2.connectedComponentsWithStats(
        escuro,
        connectivity=8
    )

    estreitos_altos = 0

    for indice in range(1, total):
        _, _, cw, ch, area = (
            int(valor)
            for valor in stats[indice]
        )

        if ch <= 3:
            continue

        if cw <= 2:
            if ch >= 5 and area >= 4:
                estreitos_altos += 1

            continue

        if cw >= 3 and ch >= 4 and area >= 5:
            return False

    if estreitos_altos >= 2:
        return False

    if estreitos_altos:
        return None

    return True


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

    pid_ponto = (
        win32process.GetWindowThreadProcessId(ponto)[1]
    )

    pid_ativo = (
        win32process.GetWindowThreadProcessId(ativo)[1]
    )

    if pid_ponto != pid_ativo:
        raise RuntimeError(
            'O elemento localizado não pertence '
            'ao programa em primeiro plano.'
        )

    if (
        int(win32gui.GetAncestor(ponto, 2))
        != int(win32gui.GetAncestor(ativo, 2))
    ):
        raise RuntimeError(
            'O elemento está atrás da janela ativa. '
            'Nenhum clique foi enviado.'
        )

    esquerda, topo, direita, baixo = (
        win32gui.GetWindowRect(ativo)
    )

    if not (
        esquerda <= x < direita
        and topo <= y < baixo
    ):
        raise RuntimeError(
            'O elemento está fora da janela ativa.'
        )

    dono = ativo
    visitados = set()
    pertence = False

    while dono and dono not in visitados:
        visitados.add(dono)

        titulo = normalizar(
            win32gui.GetWindowText(dono)
        )

        if titulo == normalizar(TITULO):
            break

        if any(
            trecho in titulo
            for trecho in (
                'SAJ',
                'SISTEMA DE AUTOMACAO DA JUSTICA',
                'DIGITALIZACAO DE PECAS',
                'FLUXO DE TRABALHO'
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

    return (
        Desktop(backend='win32')
        .window(handle=ativo)
        .wrapper_object()
    )


class Motor:
    def __init__(self, parar, evento):
        import pyautogui as pg

        self.pg = pg
        self.parar = parar
        self.evento = evento

        pg.FAILSAFE = True
        pg.PAUSE = .25

        self.fase = 'início'
        self.resultado_pendencia = None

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
                min(
                    .1,
                    max(0, limite - time.monotonic())
                )
            )

    def log(self, texto):
        self.evento('log', texto)

    def etapa(self, texto):
        self.fase = texto
        self.evento('fase', texto)
        self.log('Etapa: ' + texto)

    def varios(self, chave, regiao=None):
        import pyscreeze

        referencia = carregar_referencia(chave)

        if chave == 'pend_titulo':
            # A largura da janela muda conforme as pendências.
            # O trecho à esquerda do título permanece igual.
            referencia = referencia.crop((
                0,
                0,
                min(230, referencia.width),
                referencia.height
            ))

        area = (
            normalizar_regiao(regiao, self.pg.size())
            if regiao
            else None
        )

        if area and (
            referencia.width > area[2]
            or referencia.height > area[3]
        ):
            return []

        self.verificar()

        try:
            encontrados = list(
                self.pg.locateAllOnScreen(
                    referencia,
                    confidence=.94,
                    region=area,
                    grayscale=False
                )
            )

        except (
            self.pg.ImageNotFoundException,
            pyscreeze.ImageNotFoundException
        ):
            encontrados = []

        unicos = []

        for caixa in encontrados:
            if chave in ('limpar', 'pend_confirmar'):
                captura = self.pg.screenshot(
                    region=normalizar_regiao(
                        tuple(caixa),
                        self.pg.size()
                    )
                )

                if not conferir_aparencia_botao(
                    referencia,
                    captura
                ):
                    continue

            repetida = any(
                abs(caixa.left - outra.left)
                < max(5, caixa.width // 2)
                and abs(caixa.top - outra.top)
                < max(5, caixa.height // 2)
                for outra in unicos
            )

            if not repetida:
                unicos.append(caixa)

        return sorted(
            unicos,
            key=lambda caixa: (
                caixa.top,
                caixa.left
            )
        )

    def localizar(
        self,
        chave,
        regiao=None,
        tempo=15,
        opcional=False
    ):
        limite = time.monotonic() + tempo
        primeira = True

        while primeira or time.monotonic() < limite:
            primeira = False

            encontrados = self.varios(chave, regiao)

            if len(encontrados) > 1:
                raise RuntimeError(
                    'Mais de um alvo encontrado: '
                    + ALVOS[chave]
                )

            if encontrados:
                return encontrados[0]

            restante = limite - time.monotonic()

            if restante <= 0:
                break

            self.aguardar(min(.25, restante))

        if not opcional:
            raise RuntimeError(
                'Não localizado: ' + ALVOS[chave]
            )

        return None

    def clicar_caixa(self, caixa, pausa=.5):
        self.verificar()
        janela_saj_no_ponto(caixa)

        self.pg.click(
            int(caixa.left + caixa.width // 2),
            int(caixa.top + caixa.height // 2)
        )

        self.aguardar(pausa)

    def clicar(self, chave, regiao=None, pausa=1):
        caixa = self.localizar(chave, regiao=regiao)
        self.clicar_caixa(caixa, pausa)
        return caixa

    def aguardar_sumir(self, chave, tempo=15):
        limite = time.monotonic() + tempo

        while time.monotonic() < limite:
            if self.localizar(
                chave,
                tempo=0,
                opcional=True
            ) is None:
                return

            self.aguardar(.25)

        raise RuntimeError(
            'A janela permaneceu aberta: '
            + ALVOS[chave]
        )

    def rotulo_processo(self, tempo=15, opcional=False):
        largura, altura = self.pg.size()

        return self.localizar(
            'processo_rotulo',
            regiao=(
                0,
                90,
                min(450, largura),
                min(180, altura - 90)
            ),
            tempo=tempo,
            opcional=opcional
        )

    def ponto_processo(self, rotulo):
        return (
            int(rotulo.left + rotulo.width // 2),
            int(
                rotulo.top
                + rotulo.height
                + max(8, round(rotulo.height * .65))
            )
        )

    def campo_limpo(self, rotulo):
        x, y = self.ponto_processo(rotulo)

        area = normalizar_regiao(
            (
                max(0, rotulo.left - 4),
                rotulo.top + rotulo.height + 1,
                320,
                max(45, rotulo.height * 4)
            ),
            self.pg.size()
        )

        captura = self.pg.screenshot(region=area)

        return campo_limpo_visual(
            captura,
            (x - area[0], y - area[1])
        )

    def foco_limpeza_disponivel(self, caixa):
        import win32gui
        import win32process
        import ctypes
        from ctypes import wintypes

        self.verificar()

        try:
            ativo = int(
                win32gui.GetForegroundWindow()
            )

            x = int(caixa.left + caixa.width // 2)
            y = int(caixa.top + caixa.height // 2)

            ponto = int(
                win32gui.WindowFromPoint((x, y))
            )

            if not ativo or not ponto:
                return False

            if (
                not win32gui.IsWindowVisible(ativo)
                or not win32gui.IsWindowEnabled(ativo)
            ):
                return False

            if (
                not win32gui.IsWindowVisible(ponto)
                or not win32gui.IsWindowEnabled(ponto)
            ):
                return False

            classe = (
                win32gui.GetClassName(ponto).lower()
            )

            if 'hint' in classe or 'tooltip' in classe:
                return False

            pid = (
                win32process
                .GetWindowThreadProcessId(ativo)[1]
            )

            if (
                win32process
                .GetWindowThreadProcessId(ponto)[1]
                != pid
            ):
                return False

            esperado = getattr(
                self, 'pid_saj', None
            )

            if esperado is not None and pid != esperado:
                return False

            if normalizar(
                win32gui.GetWindowText(ativo)
            ) == normalizar(TITULO):
                return False

            l, t, r, b = win32gui.GetWindowRect(ativo)

            if not (l <= x < r and t <= y < b):
                return False

            dono_ponto = int(
                win32gui.GetAncestor(ponto, 3)
            )

            dono_ativo = int(
                win32gui.GetAncestor(ativo, 3)
            )

            if (
                not dono_ponto
                or dono_ponto != dono_ativo
            ):
                return False

            user32 = ctypes.WinDLL(
                'user32',
                use_last_error=True
            )

            user32.IsHungAppWindow.argtypes = [
                wintypes.HWND
            ]
            user32.IsHungAppWindow.restype = (
                wintypes.BOOL
            )

            if user32.IsHungAppWindow(ativo):
                return False

            raiz = int(
                win32gui.GetAncestor(ponto, 2)
            )
            atual = ponto

            for _ in range(12):
                if (
                    not atual
                    or not win32gui.IsWindowEnabled(atual)
                ):
                    return False

                if atual == raiz:
                    break

                atual = win32gui.GetParent(atual)

            else:
                return False

            atual = ativo
            visitados = set()
            pertence = False

            while atual and atual not in visitados:
                visitados.add(atual)

                texto = normalizar(
                    win32gui.GetWindowText(atual)
                )

                if texto == normalizar(TITULO):
                    return False

                if any(
                    trecho in texto
                    for trecho in (
                        'SAJ',
                        'SISTEMA DE AUTOMACAO DA JUSTICA',
                        'DIGITALIZACAO DE PECAS'
                    )
                ):
                    pertence = True
                    break

                atual = (
                    win32gui.GetWindow(atual, 4)
                    or win32gui.GetParent(atual)
                )

            return pertence

        except Exception:
            return False

    def limpar(self):
        self.etapa(
            'aguardar a Digitalização e limpar '
            'para a próxima consulta'
        )

        self.verificar()

        largura, altura = self.pg.size()

        # Afasta o ponteiro para retirar notas de informação.
        self.pg.moveTo(
            int(largura * .7),
            int(altura * .6),
            duration=.15
        )

        limite = (
            time.monotonic() + TEMPO_LIMPEZA
        )

        clicou = False
        ajustou = False
        ultimo_clique = 0
        ultimo_aviso = 0

        while time.monotonic() < limite:
            self.verificar()

            pendencia = self.localizar(
                'pend_titulo',
                tempo=0,
                opcional=True
            )

            if pendencia is not None:
                if self.resultado_pendencia in (
                    None,
                    'sem janela de Pendências e Prazos'
                ):
                    # Trata uma janela que apareceu
                    # depois dos 15 segundos iniciais.
                    self.resultado_pendencia = (
                        self.tratar_pendencias(pendencia)
                    )

                    self.log(
                        'Resultado da pendência: '
                        + self.resultado_pendencia
                    )

                    self.etapa(
                        'limpar para a próxima consulta'
                    )

                    limite = (
                        time.monotonic()
                        + TEMPO_LIMPEZA
                    )

                    clicou = False
                    ajustou = False
                    continue

            elif not clicou:
                caixa = self.localizar(
                    'limpar',
                    tempo=0,
                    opcional=True
                )

                if (
                    caixa is not None
                    and self.foco_limpeza_disponivel(caixa)
                ):
                    self.verificar()

                    self.pg.click(
                        int(
                            caixa.left
                            + caixa.width // 2
                        ),
                        int(
                            caixa.top
                            + caixa.height // 2
                        )
                    )

                    clicou = True
                    ajustou = False
                    ultimo_clique = time.monotonic()

                    self.aguardar(.5)
                    continue

            else:
                rotulo = self.rotulo_processo(
                    tempo=0,
                    opcional=True
                )

                if (
                    rotulo is not None
                    and self.foco_limpeza_disponivel(rotulo)
                ):
                    estado = self.campo_limpo(rotulo)

                    if estado is True:
                        self.log(
                            'Limpeza confirmada; pronto '
                            'para o próximo processo.'
                        )
                        return

                    if estado is None and not ajustou:
                        self.verificar()

                        self.pg.click(
                            *self.ponto_processo(rotulo)
                        )
                        self.pg.press('home')

                        ajustou = True
                        self.aguardar(.3)
                        continue

                    if (
                        estado is False
                        and time.monotonic()
                        - ultimo_clique >= 2
                    ):
                        clicou = False

            agora = time.monotonic()

            if agora - ultimo_aviso >= 3:
                self.log(
                    'Aguardando o SAJ liberar a '
                    'Digitalização para limpar.'
                )
                ultimo_aviso = agora

            self.aguardar(
                min(
                    .3,
                    max(
                        0,
                        limite - time.monotonic()
                    )
                )
            )

        raise RuntimeError(
            'Não foi possível confirmar a limpeza '
            'em 20 segundos. O resultado da '
            'pendência foi preservado.'
        )

    def limites_dialogo(self, titulo):
        import win32gui

        janela_saj_no_ponto(titulo)

        x = int(
            titulo.left + titulo.width // 2
        )
        y = int(
            titulo.top + titulo.height // 2
        )

        hwnd = win32gui.WindowFromPoint((x, y))
        candidatos = []

        for _ in range(10):
            self.verificar()

            if not hwnd:
                break

            l, t, r, b = (
                win32gui.GetWindowRect(hwnd)
            )

            if (
                win32gui.IsWindowVisible(hwnd)
                and win32gui.IsWindowEnabled(hwnd)
                and 250 <= r - l
                <= min(1000, self.pg.size()[0] * .9)
                and b - t >= 100
                and l <= x < r
                and t <= y < b
                and abs(t - titulo.top)
                <= max(40, titulo.height * 2)
            ):
                candidatos.append((
                    l,
                    t,
                    r - l,
                    b - t
                ))

            hwnd = win32gui.GetParent(hwnd)

        if not candidatos:
            raise RuntimeError(
                'Não foi possível delimitar '
                'a janela de pendências.'
            )

        menor = min(
            candidatos,
            key=lambda area: area[2] * area[3]
        )

        return normalizar_regiao(
            menor,
            self.pg.size()
        )

    def regiao_lista(self, titulo, dialogo):
        botoes = (
            self.varios(
                'pend_confirmar_inativo',
                dialogo
            )
            + self.varios(
                'pend_confirmar',
                dialogo
            )
        )

        if not botoes:
            raise RuntimeError(
                'Botão Confirmar não localizado '
                'para delimitar a lista.'
            )

        topo = titulo.top + titulo.height
        baixo = min(
            caixa.top for caixa in botoes
        ) - 3

        return normalizar_regiao(
            (
                dialogo[0],
                topo,
                dialogo[2],
                baixo - topo
            ),
            self.pg.size()
        )

    def prefixos(self, area):
        encontrados = (
            self.varios('pend_prefixo', area)
            + self.varios(
                'pend_prefixo_selecionado',
                area
            )
        )

        unicos = []

        for caixa in encontrados:
            if not any(
                abs(caixa.left - outra.left) < 8
                and abs(caixa.top - outra.top) < 8
                for outra in unicos
            ):
                unicos.append(caixa)

        return sorted(
            unicos,
            key=lambda caixa: (
                caixa.top,
                caixa.left
            )
        )

    def area_caixa(self, rotulo, dialogo):
        altura = max(
            18,
            round(rotulo.height * 1.8) + 4
        )

        centro = (
            rotulo.top + rotulo.height // 2
        )

        x = max(
            dialogo[0],
            rotulo.left
            - max(35, round(rotulo.height * 3.5))
        )

        direita = min(
            dialogo[0] + dialogo[2],
            rotulo.left
            + max(22, rotulo.height * 2)
        )

        return normalizar_regiao(
            (
                x,
                centro - altura // 2,
                direita - x,
                altura
            ),
            self.pg.size()
        )

    def quadradinhos(self, area, altura_texto=None):
        self.verificar()

        imagem = self.pg.screenshot(region=area)

        return detectar_quadradinhos(
            imagem,
            (area[0], area[1]),
            altura_texto
        )

    def estado_caixa(self, area):
        caixas = self.quadradinhos(area)

        if (
            len(caixas) != 1
            or caixas[0]['marcada'] is None
        ):
            raise RuntimeError(
                'Não foi possível conferir o '
                'quadradinho ao lado do prefixo '
                'pelo contorno e pelos pixels. '
                'Confirmar não foi acionado.'
            )

        return (
            caixas[0]['marcada'],
            caixas[0]['caixa']
        )

    def aguardar_caixa_marcada(self, area, tempo=3):
        limite = time.monotonic() + tempo

        while True:
            self.verificar()

            try:
                marcada, _ = self.estado_caixa(area)

            except RuntimeError:
                marcada = False

            if marcada:
                return

            restante = limite - time.monotonic()

            if restante <= 0:
                raise RuntimeError(
                    'A caixa da transição não ficou '
                    'marcada após o clique. '
                    'Confirmar não foi acionado.'
                )

            self.aguardar(min(.2, restante))

    def conferir_outras_marcadas(self, lista, areas):
        for item in self.quadradinhos(lista):
            caixa = item['caixa']

            x = caixa.left + caixa.width // 2
            y = caixa.top + caixa.height // 2

            if item['marcada'] is None:
                raise RuntimeError(
                    'Há uma caixa com estado indefinido '
                    'na lista. Confirmar não foi acionado.'
                )

            pertence_aos_alvos = any(
                area[0] <= x < area[0] + area[2]
                and area[1] <= y < area[1] + area[3]
                for area in areas
            )

            if item['marcada'] and not pertence_aos_alvos:
                raise RuntimeError(
                    'Há outra pendência marcada fora '
                    'das linhas de Transição de fila '
                    'de trabalho. Confirmar não foi acionado.'
                )

    def fechar_pendencias(self, titulo):
        self.etapa(
            'fechar pendências com Enter '
            'sem encerrar outros tipos'
        )

        janela_saj_no_ponto(titulo)
        self.verificar()

        self.pg.press('enter')
        self.aguardar(.5)

        restante = self.localizar(
            'pend_titulo',
            tempo=0,
            opcional=True
        )

        if restante is not None:
            # Recurso alternativo somente se Enter
            # não tiver fechado a janela.
            dialogo = self.limites_dialogo(restante)

            self.clicar(
                'pend_fechar',
                regiao=dialogo
            )

        self.aguardar_sumir(
            'pend_titulo',
            tempo=5
        )

    def tratar_pendencias(self, titulo):
        self.etapa(
            'procurar o prefixo '
            'Transição de fila de trabalho'
        )

        dialogo = self.limites_dialogo(titulo)
        topo = titulo.top + titulo.height

        # Primeiro procura o texto dentro da janela.
        # A constatação de ausência não depende
        # de reconhecer Confirmar ou os quadradinhos.
        lista = normalizar_regiao(
            (
                dialogo[0],
                topo,
                dialogo[2],
                dialogo[1] + dialogo[3] - topo
            ),
            self.pg.size()
        )

        alvos = self.prefixos(lista)

        if not alvos:
            self.fechar_pendencias(titulo)
            return 'sem pendência de alteração de fila'

        lista = self.regiao_lista(
            titulo,
            dialogo
        )

        areas = [
            self.area_caixa(alvo, dialogo)
            for alvo in alvos
        ]

        self.conferir_outras_marcadas(
            lista,
            areas
        )

        for area in areas:
            marcada, caixa = self.estado_caixa(area)

            if not marcada:
                self.etapa(
                    'marcar somente a caixa '
                    'da transição de fila'
                )

                self.clicar_caixa(caixa)

            self.aguardar_caixa_marcada(area)

        self.conferir_outras_marcadas(
            lista,
            areas
        )

        for area in areas:
            if not self.estado_caixa(area)[0]:
                raise RuntimeError(
                    'Uma caixa alvo deixou de estar '
                    'marcada. Confirmar não foi acionado.'
                )

        self.etapa(
            'confirmar o encerramento com Alt + C'
        )

        self.verificar()
        janela_saj_no_ponto(titulo)

        self.pg.hotkey('alt', 'c')

        self.etapa(
            'aguardar a janela de pendências '
            'fechar automaticamente'
        )

        self.aguardar_sumir('pend_titulo')

        return (
            'Transição de fila de trabalho encerrada'
            f' — {len(areas)} pendência(s)'
        )

    def processar(self, registro):
        import win32process

        self.resultado_pendencia = None

        self.etapa(
            'preencher o processo na Digitalização'
        )

        rotulo = self.rotulo_processo()
        janela = janela_saj_no_ponto(rotulo)

        self.pid_saj = (
            win32process.GetWindowThreadProcessId(
                int(janela.handle)
            )[1]
        )

        self.verificar()

        self.pg.click(
            *self.ponto_processo(rotulo)
        )

        self.aguardar(.5)

        self.pg.hotkey('ctrl', 'a')
        self.pg.press('backspace')
        self.pg.press('home')

        self.aguardar(.5)

        self.pg.write(
            digitos(registro['processo']),
            interval=.1
        )

        self.aguardar(1)
        self.verificar()

        self.pg.press('tab')
        self.aguardar(1)

        self.etapa(
            'aguardar a janela Pendências e Prazos'
        )

        titulo = self.localizar(
            'pend_titulo',
            tempo=TEMPO_PENDENCIAS,
            opcional=True
        )

        if titulo is None:
            resultado = (
                'sem janela de Pendências e Prazos'
            )

        else:
            resultado = self.tratar_pendencias(titulo)

        self.resultado_pendencia = resultado

        self.log(
            'Resultado da pendência: ' + resultado
        )

        self.limpar()

        return self.resultado_pendencia

    def recuperar(self):
        while True:
            self.verificar()

            try:
                titulo = self.localizar(
                    'pend_titulo',
                    tempo=.5,
                    opcional=True
                )

                if titulo:
                    self.fechar_pendencias(titulo)

                self.limpar()
                return

            except ParadaSolicitada:
                raise

            except Exception as exc:
                self.log(
                    'Recuperação ainda não concluída: '
                    + str(exc)
                    + '. Nova tentativa em 6 segundos.'
                )

                self.aguardar(6)

    def executar(self, tarefas, abrir_fluxo):
        self.log(
            'Início em 5 segundos. '
            'Deixe o SAJ em primeiro plano.'
        )

        self.aguardar(5)

        feitos = 0
        ressalvas = 0
        erros = 0

        for indice, (iid, registro) in enumerate(
            tarefas, 1
        ):
            self.resultado_pendencia = None

            self.evento(
                'atual',
                f'{indice}/{len(tarefas)}'
                f' • {registro["processo"]}'
            )

            self.evento(
                'linha',
                (iid, 'Em execução')
            )

            precisa_recuperar = False
            interrompido = False
            ressalva = False

            try:
                self.verificar()

                if indice == 1 and abrir_fluxo:
                    self.etapa(
                        'abrir Digitalização de Peças'
                    )

                    self.clicar('digitalizacao')

                resultado = (
                    'Concluído — '
                    + self.processar(registro)
                )

                feitos += 1

            except ParadaSolicitada as exc:
                interrompido = True

                feito = (
                    ' | Resultado da pendência: '
                    + self.resultado_pendencia
                    if self.resultado_pendencia
                    else ''
                )

                resultado = (
                    'Interrompido em '
                    + self.fase
                    + ': '
                    + str(exc)
                    + feito
                )

            except Exception as exc:
                if isinstance(
                    exc,
                    getattr(
                        self.pg,
                        'FailSafeException',
                        ParadaSolicitada
                    )
                ):
                    interrompido = True

                    feito = (
                        ' | Resultado da pendência: '
                        + self.resultado_pendencia
                        if self.resultado_pendencia
                        else ''
                    )

                    resultado = (
                        'Interrompido — emergência '
                        'pelo mouse'
                        + feito
                    )

                else:
                    precisa_recuperar = True

                    motivo = ' '.join(
                        str(exc).split()
                    )

                    if self.resultado_pendencia is not None:
                        ressalva = True
                        ressalvas += 1

                        resultado = (
                            'Atenção — '
                            + self.resultado_pendencia
                            + ' | Limpeza não confirmada: '
                            + motivo
                        )

                    else:
                        erros += 1

                        resultado = (
                            'Erro em '
                            + self.fase
                            + ': '
                            + motivo
                        )

            self.log(resultado)

            self.evento(
                'linha',
                (iid, resultado)
            )

            try:
                gravar_historico(
                    registro,
                    self.fase,
                    resultado
                )

            except Exception as exc:
                self.log(
                    'Falha ao gravar histórico: '
                    + str(exc)
                )

                self.evento(
                    'linha',
                    (
                        iid,
                        resultado
                        + ' | Falha ao gravar histórico'
                    )
                )

            self.evento(
                'progresso',
                indice / len(tarefas) * 100
            )

            if interrompido:
                self.evento(
                    'fase',
                    'Interrompido pelo usuário'
                )
                return

            if (
                precisa_recuperar
                and indice < len(tarefas)
            ):
                try:
                    self.recuperar()

                except ParadaSolicitada:
                    self.evento(
                        'fase',
                        'Recuperação interrompida pelo '
                        'usuário; o resultado da '
                        'pendência foi preservado'
                    )
                    return

                if ressalva:
                    ressalvas -= 1
                    feitos += 1

                    resultado = (
                        'Concluído — '
                        + self.resultado_pendencia
                        + ' | limpeza recuperada'
                    )

                    self.log(resultado)

                    self.evento(
                        'linha',
                        (iid, resultado)
                    )

                    try:
                        gravar_historico(
                            registro,
                            'recuperação da limpeza',
                            resultado
                        )

                    except Exception as exc:
                        self.log(
                            'Falha ao gravar recuperação '
                            'no histórico: '
                            + str(exc)
                        )

        self.evento(
            'fase',
            f'Finalizado: {feitos} concluídos; '
            f'{ressalvas} com ressalva de limpeza; '
            f'{erros} com erro'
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
        self.abrir_fluxo = tk.BooleanVar(value=True)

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
            font=('Tahoma', 9)
        )

        estilo.configure(
            'Treeview',
            background='white',
            fieldbackground='white',
            rowheight=26
        )

        estilo.configure(
            'Primary.TButton',
            background=BLUE,
            foreground='white',
            padding=7
        )

        tk.Label(
            root,
            text=TITULO,
            bg=BLUE,
            fg='white',
            font=('Tahoma', 13, 'bold'),
            anchor='w',
            padx=14,
            pady=12
        ).pack(fill='x')

        config = ttk.Frame(root, padding=10)
        config.pack(fill='x')

        ttk.Label(
            config,
            text='Planilha Excel — coluna Processo'
        ).pack(anchor='w')

        linha = ttk.Frame(config)
        linha.pack(fill='x', pady=5)

        entrada = ttk.Entry(
            linha,
            textvariable=self.planilha
        )

        entrada.pack(
            side='left',
            fill='x',
            expand=True
        )

        selecionar = ttk.Button(
            linha,
            text='Selecionar...',
            command=self.selecionar
        )

        selecionar.pack(
            side='left',
            padx=(8, 0)
        )

        abrir = ttk.Checkbutton(
            config,
            text='Abrir Digitalização de Peças ao iniciar',
            variable=self.abrir_fluxo,
            command=self.invalidar
        )

        abrir.pack(anchor='w', pady=4)

        ttk.Label(
            config,
            text=(
                'Se já estiver na Digitalização, deixe '
                'desmarcado. Somente transições de fila '
                'serão encerradas.'
            )
        ).pack(anchor='w')

        acoes = ttk.Frame(config)
        acoes.pack(fill='x', pady=7)

        conferir = ttk.Button(
            acoes,
            text='Conferir planilha',
            command=self.conferir
        )
        conferir.pack(side='left')

        calibrar = ttk.Button(
            acoes,
            text='Calibrar imagens',
            command=self.calibrar
        )
        calibrar.pack(side='left', padx=8)

        self.excluir = ttk.Button(
            acoes,
            text='Excluir selecionadas',
            command=self.excluir_linhas
        )
        self.excluir.pack(side='left')

        self.controles = [
            entrada,
            selecionar,
            abrir,
            conferir,
            calibrar,
            self.excluir
        ]

        rodape = ttk.Frame(root, padding=10)
        rodape.pack(side='bottom', fill='x')

        botoes = ttk.Frame(rodape)
        botoes.pack(fill='x')

        self.individual = ttk.Button(
            botoes,
            text='Iniciar selecionado',
            style='Primary.TButton',
            command=lambda: self.iniciar(False)
        )
        self.individual.pack(side='left')

        self.lote = ttk.Button(
            botoes,
            text='Iniciar lote',
            style='Primary.TButton',
            command=lambda: self.iniciar(True)
        )
        self.lote.pack(side='left', padx=8)

        ttk.Button(
            botoes,
            text='Parar',
            command=self.solicitar_parada
        ).pack(side='left')

        ttk.Label(
            rodape,
            textvariable=self.estado,
            foreground=BLUE
        ).pack(anchor='w', pady=(8, 2))

        ttk.Label(
            rodape,
            textvariable=self.atual
        ).pack(anchor='w')

        self.progresso = ttk.Progressbar(
            rodape,
            maximum=100
        )
        self.progresso.pack(fill='x', pady=6)

        abas = ttk.Notebook(root)
        abas.pack(
            fill='both',
            expand=True,
            padx=10,
            pady=5
        )

        processos = ttk.Frame(abas)
        historico = ttk.Frame(abas)

        abas.add(processos, text='Processos')
        abas.add(
            historico,
            text='Histórico da execução'
        )

        for frame in (processos, historico):
            frame.rowconfigure(0, weight=1)
            frame.columnconfigure(0, weight=1)

        self.tabela = ttk.Treeview(
            processos,
            columns=('processo', 'status', 'resultado'),
            show='headings',
            selectmode='extended'
        )

        colunas = [
            ('processo', 'Processo', 240),
            ('status', 'Pendência alvo', 240),
            ('resultado', 'Resultado', 500)
        ]

        for chave, texto, largura in colunas:
            self.tabela.heading(chave, text=texto)

            self.tabela.column(
                chave,
                width=largura,
                minwidth=90,
                stretch=chave == 'resultado'
            )

        sy = ttk.Scrollbar(
            processos,
            orient='vertical',
            command=self.tabela.yview
        )

        sx = ttk.Scrollbar(
            processos,
            orient='horizontal',
            command=self.tabela.xview
        )

        self.tabela.configure(
            yscrollcommand=sy.set,
            xscrollcommand=sx.set
        )

        self.tabela.grid(
            row=0,
            column=0,
            sticky='nsew'
        )

        sy.grid(
            row=0,
            column=1,
            sticky='ns'
        )

        sx.grid(
            row=1,
            column=0,
            sticky='ew'
        )

        self.tabela.tag_configure(
            'erro',
            foreground='#b3261e'
        )

        self.tabela.tag_configure(
            'atencao',
            foreground='#9a6700'
        )

        self.tabela.tag_configure(
            'feito',
            foreground='#176332'
        )

        self.tabela.bind(
            '<Delete>',
            self.excluir_linhas
        )

        self.log = tk.Text(
            historico,
            state='disabled',
            wrap='word',
            bg='white',
            font=('Tahoma', 9)
        )

        scroll = ttk.Scrollbar(
            historico,
            orient='vertical',
            command=self.log.yview
        )

        self.log.configure(
            yscrollcommand=scroll.set
        )

        self.log.grid(
            row=0,
            column=0,
            sticky='nsew'
        )

        scroll.grid(
            row=0,
            column=1,
            sticky='ns'
        )

        self.planilha.trace_add(
            'write',
            lambda *args: self.invalidar()
        )

        self.bloquear(False)

        root.protocol(
            'WM_DELETE_WINDOW',
            self.fechar
        )

        root.after(100, self.poll)

    def evento(self, tipo, dados):
        self.fila.put((tipo, dados))

    def assinatura(self):
        caminho = Path(
            self.planilha.get()
        ).resolve()

        info = caminho.stat()

        return (
            str(caminho),
            info.st_mtime_ns,
            info.st_size,
            bool(self.abrir_fluxo.get())
        )

    def invalidar(self):
        if not self.executando:
            self.conferencia = None

            self.estado.set(
                'Clique em Conferir planilha '
                'antes de iniciar'
            )

            self.bloquear(False)

    def bloquear(self, ativo):
        self.executando = ativo

        for controle in self.controles:
            controle.configure(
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

        caminho = filedialog.askopenfilename(
            filetypes=[('Excel', '*.xlsx')]
        )

        if caminho:
            self.planilha.set(caminho)

    def conferir(self):
        if self.executando:
            return

        try:
            assinatura = self.assinatura()

            registros = ler_planilha(
                self.planilha.get()
            )

            if assinatura[0] != self.carregada:
                self.excluidas.clear()

            self.tabela.delete(
                *self.tabela.get_children()
            )

            self.registros.clear()

            for registro in registros:
                identidade = (
                    registro['linha'],
                    digitos(registro['processo'])
                )

                if identidade in self.excluidas:
                    continue

                iid = self.tabela.insert(
                    '',
                    'end',
                    values=(
                        registro['processo'],
                        registro['status'],
                        registro['erro'] or 'Pronto'
                    ),
                    tags=(
                        ('erro',)
                        if registro['erro']
                        else ()
                    )
                )

                self.registros[iid] = registro

            self.carregada = assinatura[0]
            self.conferencia = assinatura

            self.bloquear(False)

            validos = sum(
                not registro['erro']
                for registro in self.registros.values()
            )

            self.estado.set(
                f'{len(self.registros)} processos; '
                f'{validos} válidos'
            )

            self.evento(
                'log',
                'Planilha conferida. Somente o prefixo '
                'Transição de fila de trabalho '
                'será considerado.'
            )

        except Exception as exc:
            self.conferencia = None
            self.bloquear(False)

            messagebox.showerror(
                'Conferência',
                str(exc)
            )

    def excluir_linhas(self, event=None):
        if self.executando:
            return 'break'

        ids = self.tabela.selection()

        for iid in ids:
            registro = self.registros.pop(iid)

            self.excluidas.add((
                registro['linha'],
                digitos(registro['processo'])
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
                'Aguarde a execução encerrar '
                'antes de fechar.'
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
                    + ' > '
                    + dados
                    + '\n'
                )

                self.log.see('end')
                self.log.configure(state='disabled')

            elif tipo == 'linha':
                iid, texto = dados
                self.tabela.set(iid, 'resultado', texto)

                if texto.startswith('Concluído'):
                    tags = ('feito',)

                elif texto.startswith('Atenção'):
                    tags = ('atencao',)

                elif texto.startswith(
                    ('Erro', 'Interrompido')
                ):
                    tags = ('erro',)

                else:
                    tags = ()

                self.tabela.item(iid, tags=tags)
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
                    'Confira a planilha novamente '
                    'antes de iniciar.'
                )

            ids = (
                self.tabela.get_children()
                if lote
                else self.tabela.selection()
            )

            if not lote and len(ids) != 1:
                raise ValueError(
                    'Selecione exatamente um processo.'
                )

            tarefas = []

            for iid in ids:
                registro = self.registros[iid]

                if registro['erro']:
                    if not lote:
                        raise ValueError(
                            registro['erro']
                        )

                    continue

                tarefas.append((
                    iid,
                    dict(registro)
                ))

            if not tarefas:
                raise ValueError(
                    'Não há linhas válidas para executar.'
                )

            erros = validar_imagens(
                self.abrir_fluxo.get()
            )

            if erros:
                raise ValueError(
                    '\n\n'.join(erros)
                )

            import pyautogui
            import pywinauto
            import cv2

        except Exception as exc:
            messagebox.showerror(
                'Preparação',
                str(exc)
            )
            return

        abrir = bool(self.abrir_fluxo.get())

        self.parar.clear()
        self.progresso['value'] = 0
        self.bloquear(True)
        self.root.iconify()

        def trabalhar():
            try:
                motor = Motor(
                    self.parar,
                    self.evento
                )

                motor.executar(
                    tarefas,
                    abrir
                )

            except ParadaSolicitada as exc:
                self.evento(
                    'fase',
                    'Interrompido pelo usuário'
                )

                self.evento('log', str(exc))

            except Exception as exc:
                self.evento(
                    'fase',
                    'Execução interrompida'
                )

                self.evento('log', str(exc))

            finally:
                self.evento('fim', None)

        threading.Thread(
            target=trabalhar,
            daemon=True
        ).start()

    def calibrar(self):
        if self.executando:
            return

        top = tk.Toplevel(self.root)

        top.title(
            'Calibrar imagens — Transição de fila'
        )

        top.geometry('900x700')
        top.minsize(550, 350)
        top.labels = {}

        canvas = tk.Canvas(
            top,
            bg=BG,
            highlightthickness=0
        )

        sy = ttk.Scrollbar(
            top,
            orient='vertical',
            command=canvas.yview
        )

        sy.pack(side='right', fill='y')

        canvas.pack(
            side='left',
            fill='both',
            expand=True
        )

        canvas.configure(
            yscrollcommand=sy.set
        )

        conteudo = ttk.Frame(
            canvas,
            padding=12
        )

        janela = canvas.create_window(
            (0, 0),
            window=conteudo,
            anchor='nw'
        )

        conteudo.bind(
            '<Configure>',
            lambda evento: canvas.configure(
                scrollregion=canvas.bbox('all')
            )
        )

        canvas.bind(
            '<Configure>',
            lambda evento: canvas.itemconfigure(
                janela,
                width=evento.width
            )
        )

        instrucoes = (
            'Clique em CAPTURAR, volte ao SAJ em até '
            '4 segundos e recorte o elemento.\n'
            'Processo: somente a palavra Processo acima '
            'da caixa, na Digitalização.\n'
            'Título: capture a barra COMPLETA Pendências '
            'e Prazos do Processo. O robô utiliza apenas '
            'a parte fixa à esquerda para reconhecer '
            'janelas de larguras diferentes.\n'
            'Prefixo: somente Transição de fila de trabalho. '
            'Não inclua os dois-pontos, fila ou data.\n'
            'Capture o prefixo nas duas aparências: antes '
            'de selecionar e depois de selecionar.\n'
            'Caixas: reconhecimento automático do contorno '
            'e do interior. Não é necessário capturar '
            'os quadradinhos.\n'
            'Confirmar: capture o botão habilitado. '
            'Após conferir as caixas, o robô usa Alt+C '
            'e aguarda o fechamento automático.\n'
            'Confirmar inativo: capture o botão '
            'desabilitado, antes de marcar a caixa.\n'
            'Sem a pendência procurada: o robô usa Enter, '
            'registra a ausência, limpa e segue.\n'
            'Fechar: recurso alternativo caso Enter '
            'não feche a janela. Não é acionado depois '
            'de confirmar o encerramento.\n'
            'As demais pendências não serão marcadas. '
            'Se houver outra já marcada durante a '
            'seleção da transição, a confirmação '
            'será bloqueada.\n'
            'Esta Beta utiliza somente a coluna Processo. '
            'Não junta PDF nem altera observação.'
        )

        ttk.Label(
            conteudo,
            text=instrucoes,
            wraplength=730,
            justify='left'
        ).pack(
            fill='x',
            pady=(0, 15)
        )

        for chave, descricao in ALVOS.items():
            linha = ttk.Frame(conteudo)
            linha.pack(fill='x', pady=6)
            linha.columnconfigure(0, weight=1)

            existe = (
                IMAGENS / (chave + '.png')
            ).is_file()

            label = ttk.Label(
                linha,
                text=descricao + (' ✓' if existe else ''),
                wraplength=600,
                justify='left'
            )

            label.grid(
                row=0,
                column=0,
                sticky='w',
                padx=(0, 8)
            )

            top.labels[chave] = label

            ttk.Button(
                linha,
                text='CAPTURAR',
                command=lambda k=chave: self.capturar(
                    k, top
                )
            ).grid(
                row=0,
                column=1
            )

        def validar():
            erros = validar_imagens(
                self.abrir_fluxo.get()
            )

            if erros:
                messagebox.showerror(
                    'Imagens pendentes',
                    '\n\n'.join(erros),
                    parent=top
                )

            else:
                messagebox.showinfo(
                    'Validação',
                    'Arquivos válidos. Teste um processo '
                    'no SAJ para conferir o reconhecimento.',
                    parent=top
                )

        ttk.Button(
            conteudo,
            text='Validar imagens',
            command=validar
        ).pack(
            anchor='w',
            pady=15
        )

        def rolar(evento):
            delta = getattr(evento, 'delta', 0)

            para_cima = (
                delta > 0
                or getattr(evento, 'num', None) == 4
            )

            canvas.yview_scroll(
                -3 if para_cima else 3,
                'units'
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
                'Dependências',
                str(exc)
            )
            return

        top.withdraw()
        self.root.withdraw()

        def restaurar():
            self.root.deiconify()
            top.deiconify()

            existe = (
                IMAGENS / (chave + '.png')
            ).is_file()

            top.labels[chave].configure(
                text=(
                    ALVOS[chave]
                    + (' ✓' if existe else '')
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
                    highlightthickness=0
                )

                canvas.pack(
                    fill='both',
                    expand=True
                )

                canvas.foto = ImageTk.PhotoImage(imagem)

                canvas.create_image(
                    0,
                    0,
                    image=canvas.foto,
                    anchor='nw'
                )

            except Exception as exc:
                restaurar()

                messagebox.showerror(
                    'Captura',
                    str(exc)
                )
                return

            inicio = []
            retangulo = []

            def fechar(evento=None):
                sobre.destroy()
                restaurar()

            def baixo(evento):
                inicio[:] = [
                    evento.x,
                    evento.y
                ]

                retangulo[:] = [
                    canvas.create_rectangle(
                        evento.x,
                        evento.y,
                        evento.x,
                        evento.y,
                        outline='red',
                        width=2
                    )
                ]

            def mover(evento):
                if retangulo:
                    canvas.coords(
                        retangulo[0],
                        *inicio,
                        evento.x,
                        evento.y
                    )

            def soltar(evento):
                if not inicio:
                    return

                x1, x2 = sorted([
                    inicio[0],
                    evento.x
                ])

                y1, y2 = sorted([
                    inicio[1],
                    evento.y
                ])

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
                            'Imagem capturada: ' + chave
                        )

                except Exception as exc:
                    messagebox.showerror(
                        'Captura',
                        str(exc)
                    )

                finally:
                    fechar()

            canvas.bind(
                '<ButtonPress-1>',
                baixo
            )

            canvas.bind(
                '<B1-Motion>',
                mover
            )

            canvas.bind(
                '<ButtonRelease-1>',
                soltar
            )

            sobre.bind(
                '<Escape>',
                fechar
            )

            sobre.focus_force()

        self.root.after(4000, foto)


if __name__ == '__main__':
    janela = tk.Tk()
    Aplicativo(janela)
    janela.mainloop()
