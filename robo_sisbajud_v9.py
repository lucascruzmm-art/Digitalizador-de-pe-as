import csv
import queue
import random
import re
import sys
import threading
import time
import unicodedata
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from openpyxl import load_workbook

TITULO = 'Robô Sisbajud TJSP — BETA modular 2.2'

BASE = (
    Path(sys.executable).resolve().parent
    if getattr(sys, 'frozen', False)
    else Path(__file__).resolve().parent
)

IMAGENS = BASE / 'imagens_saj'
HISTORICO = BASE / 'historico_saj_beta.csv'
HISTORICO_ANTERIOR = BASE / 'historico_saj.csv'

INTERVALO = 1.5
ESPERA_SAJ = 6
ESPERA_APOS_ALT_L = 8
ESPERA_APOS_DIGITAR_PROCESSO = 1
ESPERA_APOS_BUSCAR_PROCESSO = 1
TEMPO_BUSCA_PENDENCIAS = 3

BG = '#e6e6e6'
PANEL = '#f3f3f3'
BLUE = '#005a9e'
TEXT = '#202020'
MUTED = '#606060'

ALVOS = {
    'digitalizacao': 'Digitalização de Peças — barra superior',
    'processo_rotulo': (
        'NOVO: somente a palavra Processo, sem ícones nem campo abaixo'
    ),
    'pendencias': 'Título Pendências e Prazos do Processo',
    'importar': 'Ícone de folhas sobrepostas',
    'codigo': 'Título Código + filtro vazio abaixo',
    'aguardando': 'Cabeçalho Peças aguardando liberação',
    'salvar': 'Salvar habilitado',
    'caixa_desmarcada': 'somente a caixa vazia de selecionar todas',
    'caixa_marcada': 'a mesma caixa marcada',
    'liberar': 'botão de liberação após marcar a caixa',
    'limpar': 'botão Limpar',
    'sigilo_lista': (
        'SIGILO 1: Exibir em ordem cronológica da lista superior'
    ),
    'sigilo_grupo': 'SIGILO 2: texto Peças sigilosas',
    'sigilo_decisao_texto': (
        'NOVO: somente a palavra Decisão abaixo do grupo, sem seleção'
    ),
    'sigilo_decisao_azul': (
        'NOVO: somente a palavra Decisão selecionada, com o fundo azul'
    ),
    'sigilo_cadeado': (
        'SIGILO: cadeado ativo da barra, incluindo a seta do menu'
    ),
    'sigilo_remover': 'SIGILO: opção Remover sigilo',
}

ACOES = ('juntada', 'sigilo', 'liberacao')

NOMES_ACOES = {
    'juntada': 'Juntar PDF',
    'sigilo': 'Retirar sigilo da Decisão',
    'liberacao': 'Liberar peças',
}


def normalizar_acoes(acoes):
    escolhidas = set(acoes or ())
    if not escolhidas or escolhidas - set(ACOES):
        raise ValueError(
            'Marque pelo menos uma das três ações da execução.'
        )
    return tuple(a for a in ACOES if a in escolhidas)


def descrever_acoes(acoes):
    return ' → '.join(
        NOMES_ACOES[a] for a in normalizar_acoes(acoes)
    )


def imagens_necessarias(acoes, inicio=False):
    acoes = normalizar_acoes(acoes)
    chaves = {'processo_rotulo', 'pendencias', 'limpar'}

    if 'juntada' in acoes:
        chaves.update({
            'importar', 'codigo', 'aguardando', 'salvar',
        })

    if 'sigilo' in acoes:
        chaves.update({
            'sigilo_lista',
            'sigilo_grupo',
            'sigilo_decisao_texto',
            'sigilo_decisao_azul',
            'sigilo_cadeado',
            'sigilo_remover',
        })

    if 'liberacao' in acoes:
        chaves.update({
            'aguardando',
            'sigilo_lista',
            'caixa_desmarcada',
            'caixa_marcada',
            'liberar',
        })

    if inicio:
        chaves.add('digitalizacao')

    return chaves


def validar_codigo(valor):
    codigo = str(valor).strip()
    if not re.fullmatch(r'[0-9]+', codigo) or int(codigo) <= 0:
        raise ValueError(
            'Informe um código numérico maior que zero, '
            'sem letras ou pontuação.'
        )
    return codigo


class ParadaSolicitada(RuntimeError):
    pass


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
        modelo.reshape(-1, 3), axis=0, return_counts=True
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
        and float(np.mean(diferenca <= 50)) >= 0.8
    )


def campo_limpo_visual(captura, ponto):
    from PIL import Image
    import cv2
    import numpy as np

    if not isinstance(captura, Image.Image) or min(captura.size) <= 0:
        return None

    try:
        px, py = (int(v) for v in ponto)
    except (TypeError, ValueError, OverflowError):
        return None

    largura, altura = captura.size
    if not (0 <= px < largura and 0 <= py < altura):
        return None

    rgb = np.asarray(captura.convert('RGB'), dtype=np.uint8)
    minimo = rgb.min(axis=2).astype(np.int16)
    maximo = rgb.max(axis=2).astype(np.int16)
    luz = rgb.astype(np.float32).mean(axis=2)

    branco = (
        (minimo >= 230)
        & (luz >= 235)
        & (maximo - minimo <= 18)
    ).astype(np.uint8)

    total, _, stats, _ = cv2.connectedComponentsWithStats(
        branco, connectivity=8
    )
    candidatos = []

    for i in range(1, total):
        x, y, w, h, area = (int(v) for v in stats[i])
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
        x + 1:x + w - 1,
    ].astype(np.int16)

    if min(dentro.shape[:2]) < 4:
        return None

    luz_dentro = dentro.mean(axis=2)
    saturacao = dentro.max(axis=2) - dentro.min(axis=2)

    colorido = (
        (saturacao > 35) & (luz_dentro < 235)
    ).astype(np.uint8)

    total, _, stats, _ = cv2.connectedComponentsWithStats(
        colorido, connectivity=8
    )
    for i in range(1, total):
        _, _, cw, ch, area = (int(v) for v in stats[i])
        if cw >= 3 and ch >= 4 and area >= 12:
            return None

    escuro = (
        (luz_dentro <= 180) & (saturacao <= 35)
    ).astype(np.uint8)
    minimo_caret = max(8, int(np.ceil(escuro.shape[0] * 0.65)))

    hastes = []
    for cx in range(min(3, escuro.shape[1])):
        coluna = escuro[:, cx].astype(np.int8)
        transicoes = np.diff(np.pad(coluna, (1, 1)))
        inicios = np.flatnonzero(transicoes == 1)
        finais = np.flatnonzero(transicoes == -1)
        for cy, fim in zip(inicios, finais):
            if fim - cy >= minimo_caret:
                hastes.append((cx, int(cy), int(fim)))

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
        escuro, connectivity=8
    )
    estreitos_altos = 0

    for i in range(1, total):
        _, _, cw, ch, area = (int(v) for v in stats[i])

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

    if not isinstance(regiao, (tuple, list)) or len(regiao) != 4:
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

    return int(x), int(y), int(direita - x), int(baixo - y)


def carregar_referencia(chave):
    from PIL import Image

    caminho = IMAGENS / (chave + '.png')
    if not caminho.is_file():
        raise ValueError('Imagem não encontrada: ' + caminho.name)

    with Image.open(caminho) as imagem:
        imagem.load()

        if imagem.format != 'PNG' or min(imagem.size) < 7:
            raise ValueError(
                'Imagem inválida ou recorte pequeno demais: '
                + caminho.name
            )

        referencia = imagem.convert('RGB').copy()

        if chave == 'sigilo_decisao_azul':
            recorte_selecao_azul(referencia)
        if chave == 'sigilo_cadeado':
            conferir_cores_cadeado(referencia, referencia)
        if chave in ('salvar', 'limpar'):
            conferir_aparencia_botao(referencia, referencia)

        return referencia


def recorte_selecao_azul(imagem):
    pixels = imagem.load()
    pontos = []

    for y in range(imagem.height):
        for x in range(imagem.width):
            r, g, b = pixels[x, y][:3]
            if b > 80 and b - r > 25 and b - g > 10:
                pontos.append((x, y))

    if len(pontos) < 25:
        raise ValueError(
            'Capture somente a palavra Decisão selecionada, '
            'incluindo o fundo azul.'
        )

    x1 = min(x for x, y in pontos)
    y1 = min(y for x, y in pontos)
    x2 = max(x for x, y in pontos) + 1
    y2 = max(y for x, y in pontos) + 1

    if (
        x2 - x1 < 14
        or y2 - y1 < 6
        or len(pontos) / ((x2 - x1) * (y2 - y1)) < 0.45
    ):
        raise ValueError(
            'Recorte insuficiente. Inclua a palavra Decisão '
            'inteira e seu fundo azul.'
        )

    return (
        imagem.crop((x1, y1, x2, y2)),
        (x1, y1, x2 - x1, y2 - y1),
    )


def conferir_cores_cadeado(referencia, captura):
    import numpy as np

    if referencia.size != captura.size:
        return False

    modelo = np.asarray(
        referencia.convert('RGB'), dtype=np.float32
    )
    atual = np.asarray(
        captura.convert('RGB'), dtype=np.float32
    )
    luz = modelo.mean(axis=2)
    fundo = float(np.percentile(luz, 85))
    tracos = luz <= min(125, fundo - 55)

    if np.count_nonzero(tracos) < 6:
        raise ValueError(
            'Refaça sigilo_cadeado.png: capture o cadeado ATIVO, '
            'com traços escuros, e a pequena seta. '
            'Não capture o cadeado cinza desativado.'
        )

    diferenca = np.abs(atual - modelo).mean(axis=2)[tracos]

    return (
        float(diferenca.mean()) <= 32
        and float(np.mean(diferenca <= 45)) >= 0.8
    )


def regiao_cadeado_sigilo(painel, tamanho, referencia):
    largura, altura = (int(v) for v in tamanho)
    direita_arvore = int(painel[2])

    escala = max(
        0.75,
        min(3.0, referencia.width / 20, referencia.height / 12),
    )

    esquerda = max(0, direita_arvore - 2)
    direita = min(
        largura, direita_arvore + max(32, round(45 * escala))
    )
    topo = max(0, int(painel[1]))
    baixo = min(altura, int(painel[3]))

    if direita <= esquerda or baixo <= topo:
        raise RuntimeError(
            'A barra lateral superior está fora da área visível. '
            'O cadeado não será acionado.'
        )

    regiao = normalizar_regiao(
        (esquerda, topo, direita - esquerda, baixo - topo),
        tamanho,
    )

    if referencia.width > regiao[2] or referencia.height > regiao[3]:
        raise RuntimeError(
            'Refaça sigilo_cadeado.png com um recorte pequeno '
            'do cadeado ativo e sua seta. '
            'A imagem não cabe na barra lateral superior.'
        )

    return regiao


def encontrar_contornos(referencia, captura, regiao):
    import cv2
    import numpy as np
    from pyscreeze import Box

    margem = 2

    molde = referencia.crop((
        margem,
        margem,
        referencia.width - margem,
        referencia.height - margem,
    ))

    bordas = cv2.Canny(
        cv2.cvtColor(np.array(molde), cv2.COLOR_RGB2GRAY),
        40, 100,
    )
    tela = cv2.Canny(
        cv2.cvtColor(np.array(captura), cv2.COLOR_RGB2GRAY),
        40, 100,
    )

    if (
        bordas.shape[0] > tela.shape[0]
        or bordas.shape[1] > tela.shape[1]
        or np.count_nonzero(bordas) < 20
    ):
        return None

    resultado = cv2.matchTemplate(
        tela, bordas, cv2.TM_CCOEFF_NORMED
    )
    candidatos = []

    for _ in range(2):
        _, nota, _, (x, y) = cv2.minMaxLoc(resultado)
        if nota < 0.82:
            break

        candidatos.append((x, y))
        dx = max(6, molde.width // 2)
        dy = max(6, molde.height // 2)

        resultado[
            max(0, y - dy):y + dy + 1,
            max(0, x - dx):x + dx + 1,
        ] = -1

    if len(candidatos) > 1:
        raise RuntimeError(
            'Mais de um grupo Peças sigilosas encontrado '
            'na lista superior.'
        )

    if not candidatos:
        return None

    x, y = candidatos[0]

    return Box(
        int(regiao[0] + x - margem),
        int(regiao[1] + y - margem),
        int(referencia.width),
        int(referencia.height),
    )


def referencia_valida(chave):
    try:
        carregar_referencia(chave)
        return True
    except Exception:
        return False


def validar_referencias(chaves):
    erros = []

    for chave in ALVOS:
        if chave in chaves:
            try:
                carregar_referencia(chave)
            except Exception as exc:
                erros.append(ALVOS[chave] + '\n' + str(exc))

    novas = {
        'sigilo_grupo',
        'sigilo_decisao_texto',
        'sigilo_decisao_azul',
    }

    if (
        novas.issubset(chaves)
        and all(referencia_valida(k) for k in novas)
    ):
        grupo = carregar_referencia('sigilo_grupo')
        if any(
            carregar_referencia(k).height > grupo.height + 10
            for k in novas - {'sigilo_grupo'}
        ):
            erros.append(
                'Refaça as duas imagens novas da Decisão: '
                'capture somente a palavra, sem Peças sigilosas '
                'acima ou páginas abaixo.'
            )

    return erros


def ler_planilha(caminho, pasta='', acoes=ACOES):
    juntar = 'juntada' in normalizar_acoes(acoes)
    arquivos = {}

    if juntar:
        if not str(pasta).strip() or not Path(pasta).is_dir():
            raise ValueError(
                'Para Juntar PDF, selecione uma pasta de PDFs válida.'
            )

        for arquivo in Path(pasta).iterdir():
            if arquivo.is_file() and arquivo.suffix.lower() == '.pdf':
                arquivos.setdefault(
                    digitos(arquivo.stem), []
                ).append(arquivo.resolve())

    livro = load_workbook(
        caminho, read_only=True, data_only=True
    )

    try:
        linhas = iter(livro.active.values)
        cabecalhos = [normalizar(v) for v in next(linhas, ())]

        coluna = next((
            i for i, v in enumerate(cabecalhos)
            if v in (
                'PROCESSO',
                'NUMERO DO PROCESSO',
                'NUMERO PROCESSO',
                'NUM_PROC',
            )
        ), None)

        if coluna is None:
            raise ValueError(
                'A planilha precisa do cabeçalho '
                'numero do processo ou Processo.'
            )

        if juntar and not any(n in cabecalhos for n in ('STATUS', 'OBSERVACAO')):
            raise ValueError(
                'Para Juntar PDF, a planilha também precisa '
                'do cabeçalho status.'
            )

        coluna_status = (
            cabecalhos.index('STATUS') if 'STATUS' in cabecalhos
            else cabecalhos.index('OBSERVACAO') if 'OBSERVACAO' in cabecalhos else None
        )

        vistos = set()
        resultado = []

        for numero_linha, linha in enumerate(linhas, 2):
            if not any(v is not None for v in linha):
                continue

            original = linha[coluna] if coluna < len(linha) else None
            processo = str(original or '').strip()
            chave = digitos(processo)

            status = (
                normalizar(linha[coluna_status])
                if coluna_status is not None and coluna_status < len(linha)
                else ''
            )

            pdfs = arquivos.get(chave, [])
            erro = ''

            if not isinstance(original, str) or len(chave) != 20:
                erro = 'Processo deve ser Texto com 20 dígitos'
            elif chave in vistos:
                erro = 'Processo repetido na planilha'
            elif juntar and status not in (
                'NEGATIVO', 'IRRISORIO', 'PARCIAL', 'INTEGRAL', 'SEM RELACIONAMENTO'
            ):
                erro = 'Status inválido para Juntar PDF'
            elif juntar and len(pdfs) != 1:
                erro = 'PDF ausente ou mais de um correspondente'

            vistos.add(chave)

            codigo = (
                {
                    'NEGATIVO': '938',
                    'IRRISORIO': '938',
                    'SEM RELACIONAMENTO': '938',
                    'PARCIAL': '939',
                    'INTEGRAL': '939',
                }.get(status, '')
                if juntar else ''
            )

            resultado.append(dict(
                linha=numero_linha,
                processo=processo,
                status=status,
                codigo=codigo,
                pdf=(
                    str(pdfs[0])
                    if juntar and len(pdfs) == 1 else ''
                ),
                erro=erro,
            ))

        return resultado

    finally:
        livro.close()


def ler_historico():
    juntadas = set()

    for caminho, legado in (
        (HISTORICO_ANTERIOR, True),
        (HISTORICO, False),
    ):
        if not caminho.exists():
            continue

        with caminho.open(
            encoding='utf-8-sig', newline=''
        ) as arquivo:
            for r in csv.DictReader(arquivo, delimiter=';'):
                if (
                    r.get('processo')
                    and (legado or r.get('acao') == 'juntada')
                ):
                    juntadas.add(digitos(r['processo']))

    return juntadas


def gravar_historico(
    registro,
    fase,
    resultado,
    acoes=ACOES,
    acao='',
    estado='resumo',
):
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
                'codigo',
                'acoes',
                'acao',
                'estado',
                'fase',
                'resultado',
                'pdf',
            ])

        escritor.writerow([
            time.strftime('%Y-%m-%d %H:%M:%S'),
            registro['processo'],
            registro.get('status', ''),
            registro.get('codigo', ''),
            '+'.join(normalizar_acoes(acoes)),
            acao,
            estado,
            fase,
            resultado,
            (
                Path(registro.get('pdf', '')).name
                if registro.get('pdf') else ''
            ),
        ])


def importar_pdf(caminho, verificar, aguardar, registrar):
    from pywinauto import Desktop

    arquivo = Path(caminho)
    if not arquivo.is_file():
        raise RuntimeError('PDF não está mais disponível.')

    desktop = Desktop(backend='win32')
    janela = None
    limite = time.monotonic() + 20

    while time.monotonic() < limite:
        verificar()

        janelas = [
            w for w in desktop.windows()
            if (
                w.is_visible()
                and w.window_text().strip().casefold()
                == 'importar arquivo'
            )
        ]

        if len(janelas) > 1:
            raise RuntimeError(
                'Mais de uma janela Importar arquivo aberta.'
            )

        if janelas:
            janela = janelas[0]
            break

        aguardar(0.25)

    if janela is None or not janela.is_enabled():
        raise RuntimeError(
            'Janela Importar arquivo ausente ou bloqueada.'
        )

    candidatos = {}

    for controle in janela.descendants():
        if controle.class_name() != 'Edit':
            continue

        corresponde = controle.control_id() in (1148, 1152)
        ancestral = controle.parent()

        for _ in range(4):
            if ancestral is None or ancestral.handle == janela.handle:
                break
            if ancestral.control_id() == 1148:
                corresponde = True
                break
            ancestral = ancestral.parent()

        if (
            corresponde
            and controle.is_visible()
            and controle.is_enabled()
        ):
            candidatos[controle.handle] = controle

    if len(candidatos) != 1:
        raise RuntimeError(
            'Campo Nome não identificado com segurança. '
            'Enter não enviado.'
        )

    campo = next(iter(candidatos.values()))

    verificar()
    janela.set_focus()
    campo.click_input()
    aguardar(1)

    verificar()
    campo.set_edit_text(arquivo.name)
    aguardar(1)

    if campo.window_text() != arquivo.name:
        raise RuntimeError(
            'Nome do PDF não confere. Enter não enviado.'
        )

    verificar()
    campo.set_focus()

    if not campo.has_focus() or campo.window_text() != arquivo.name:
        raise RuntimeError(
            'Foco ou nome do PDF não conferem. Enter não enviado.'
        )

    verificar()
    registrar('PDF conferido: ' + arquivo.name)
    campo.type_keys('{ENTER}', set_foreground=False)
    aguardar(1)

    limite = time.monotonic() + 15
    while time.monotonic() < limite:
        verificar()

        try:
            aberta = janela.is_visible()
        except Exception:
            aberta = False

        if not aberta:
            return

        aguardar(0.25)

    raise RuntimeError(
        'Importação permaneceu aberta. Confira a mensagem no SAJ.'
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
    info.cbSize = ctypes.sizeof(info)
    info.fMask = 23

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
        'sem_rolagem': (
            limite <= info.nMin and info.nPage > 0
        ),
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
        or dados['estado'] & (1 | 32768 | 65536)
    ):
        raise RuntimeError(
            'A barra de documentos não está disponível para arrastar.'
        )

    x = (esquerda + direita) // 2
    destino = (
        topo + seta + 2
        if para_topo else baixo - seta - 2
    )

    return (
        (int(x), int(topo + (inicio_thumb + fim_thumb) // 2)),
        (int(x), int(destino)),
    )


class Motor:
    def __init__(self, parar, evento):
        import pyautogui as pg

        self.pg = pg
        self.parar = parar
        self.evento = evento
        pg.FAILSAFE = True
        pg.PAUSE = 0.25

        self.fase = 'preparação'
        self.acao_atual = ''
        self.tentadas = []
        self.concluidas = []
        self.resultados_acoes = []

    def verificar(self):
        if self.parar.is_set():
            raise ParadaSolicitada('Interrompido pelo usuário')

        try:
            self.pg.failSafeCheck()
        except self.pg.FailSafeException as exc:
            raise ParadaSolicitada(
                'Parada de emergência pelo mouse'
            ) from exc
        self.fechar_dialogo_pendencias_sem_encerrar()

    def localizar_titulo_pendencias_para_ativar(self):
        """A largura da barra pode mudar; comparar só o texto claro já calibrado."""
        import itertools
        import pyscreeze
        from PIL import ImageDraw
        pontos = []
        for chave in ('pendencias', 'pend_titulo'):
            if not (IMAGENS / (chave + '.png')).is_file():
                continue
            referencia = carregar_referencia(chave).convert('RGB')
            if referencia.width > 12 and referencia.height > 12:
                interior = referencia.crop((3, 3, referencia.width-3, referencia.height-3))
                mascara = interior.convert('L').point(lambda p: 255 if p > 175 else 0)
                desenho = ImageDraw.Draw(mascara)
                # Algumas referências incluem bordas cinza claras. Não tratar
                # uma linha/coluna de fundo claro como parte das letras.
                for y in range(mascara.height):
                    if mascara.crop((0,y,mascara.width,y+1)).histogram()[255] > mascara.width*.6:
                        desenho.line((0,y,mascara.width,y), fill=0)
                for x in range(mascara.width):
                    if mascara.crop((x,0,x+1,mascara.height)).histogram()[255] > mascara.height*.6:
                        desenho.line((x,0,x,mascara.height), fill=0)
                letras = mascara.getbbox()
                if letras and letras[2]-letras[0] >= 60 and letras[3]-letras[1] >= 6:
                    referencia = referencia.crop((max(0, letras[0]), max(0, letras[1]),
                                                 min(referencia.width, letras[2]+6), min(referencia.height, letras[3]+6)))
            try:
                caixas = list(itertools.islice(self.pg.locateAllOnScreen(referencia, confidence=.92), 20))
            except (self.pg.ImageNotFoundException, pyscreeze.ImageNotFoundException):
                caixas = []
            if len(caixas) >= 20:
                raise RuntimeError('Muitas correspondências do título de pendências; confira o recorte da calibração.')
            for caixa in caixas:
                centro = (int(caixa.left+caixa.width//2), int(caixa.top+caixa.height//2))
                if not any(abs(centro[0]-x) <= max(12, caixa.height) and abs(centro[1]-y) <= max(12, caixa.height) for x,y in pontos):
                    pontos.append(centro)
        if len(pontos) > 1:
            raise RuntimeError('Mais de um título de Pendências e Prazos visível; nenhum clique enviado.')
        return pontos[0] if pontos else None

    def ativar_titulo_pendencias_e_enviar_enter(self, pid):
        """Fluxo pedido: clicar na legenda, ativar a janela e só então Enter."""
        import win32gui
        import win32process
        self._fechando_dialogo_pendencias = True
        try:
            self.verificar()
            ponto = self.localizar_titulo_pendencias_para_ativar()
            if ponto is None:
                return None  # Usar reconhecimento nativo da versão anterior.
            sobre = win32gui.WindowFromPoint(ponto)
            if not sobre or win32process.GetWindowThreadProcessId(sobre)[1] != pid:
                raise RuntimeError('Título de pendências encoberto por outro aplicativo; nenhum clique enviado.')
            self.log('Pendências e Prazos: clicar no título para ativar a janela.')
            self.pg.click(*ponto)
            self.aguardar(.25)
            self.verificar()
            restante = self.localizar_titulo_pendencias_para_ativar()
            if restante is None:
                self.log('Pendências e Prazos: título desapareceu após a ativação; não enviar Enter.')
                return True
            ativo = win32gui.GetForegroundWindow()
            sobre = win32gui.WindowFromPoint(restante)
            if (not ativo or not sobre or win32process.GetWindowThreadProcessId(ativo)[1] != pid
                    or win32process.GetWindowThreadProcessId(sobre)[1] != pid
                    or win32gui.GetAncestor(ativo, 2) != win32gui.GetAncestor(sobre, 2)):
                raise RuntimeError('A janela de pendências não ficou ativa após clicar no título; Enter não enviado.')
            self.log('Pendências e Prazos: título ativado; enviar Enter uma vez.')
            self.pg.press('enter')
            self._enter_apos_ativar_titulo = True
            limite = time.monotonic() + 2
            while time.monotonic() < limite:
                self.verificar()
                self.aguardar(.15)
                ativo = win32gui.GetForegroundWindow()
                if not ativo or win32process.GetWindowThreadProcessId(ativo)[1] != pid:
                    raise RuntimeError('Outro aplicativo ficou ativo durante a conferência do fechamento.')
                if self.localizar_titulo_pendencias_para_ativar() is None:
                    self.log('Pendências e Prazos fechada após clique no título e Enter.')
                    return True
            self.log('Título ativado e Enter enviado; tentar Fechar sem repetir Enter.')
            return False
        finally:
            self._fechando_dialogo_pendencias = False

    def fechar_dialogo_pendencias_sem_encerrar(self):
        """Dispensa somente o diálogo conhecido do SAJ, inclusive se abrir tarde."""
        if not getattr(self, '_dispensar_pendencias', False) or getattr(self, '_fechando_dialogo_pendencias', False) or getattr(self, '_buscando_dialogo_pendencias', False):
            return False
        agora = time.monotonic()
        if agora - getattr(self, '_ultima_busca_dialogo_pendencias', -1) < .5:
            return False
        self._ultima_busca_dialogo_pendencias = agora
        import win32gui
        import win32process
        ativo = win32gui.GetForegroundWindow()
        if not ativo or not win32gui.IsWindowVisible(ativo):
            return False
        pid = win32process.GetWindowThreadProcessId(ativo)[1]
        dono, vistos, saj = ativo, set(), False
        while dono and dono not in vistos:
            vistos.add(dono)
            titulo = normalizar(win32gui.GetWindowText(dono))
            if titulo == normalizar(TITULO):
                return False
            if any(t in titulo for t in ('SISTEMA DE AUTOMACAO DA JUSTICA', 'DIGITALIZACAO DE PECAS', 'FLUXO DE TRABALHO')) or titulo.startswith('SAJ'):
                saj = True
                break
            dono = win32gui.GetWindow(dono, 4) or win32gui.GetParent(dono)
        if not saj:
            return False
        self._enter_apos_ativar_titulo = False
        ativado = self.ativar_titulo_pendencias_e_enviar_enter(pid)
        if ativado is True:
            return True
        # O clique no título pode ter ativado o modal em lugar da janela principal.
        ativo = win32gui.GetForegroundWindow()
        if not ativo or win32process.GetWindowThreadProcessId(ativo)[1] != pid:
            raise RuntimeError('A janela ativa mudou durante o fechamento de pendências.')
        candidatos = []
        titulos_para_ativar = {}
        def adicionar_dialogo(hwnd):
            # No SAJ, a legenda pode ser uma barra interna de apenas 32 pixels.
            # Subir até o contêiner, sem confundi-lo com a janela principal do SAJ.
            atual = hwnd
            for _ in range(5):
                if not atual or win32process.GetWindowThreadProcessId(atual)[1] != pid:
                    break
                if atual == ativo and not re.fullmatch(r'PENDENCIAS(?: E)? PRAZOS(?: DO PROCESSO)?', normalizar(win32gui.GetWindowText(atual))):
                    # Um modal com legenda vazia pode ser a janela ativa, mas
                    # a própria janela principal reconhecida como SAJ não é o diálogo.
                    titulo_atual = normalizar(win32gui.GetWindowText(atual))
                    if any(t in titulo_atual for t in ('SISTEMA DE AUTOMACAO DA JUSTICA', 'DIGITALIZACAO DE PECAS', 'FLUXO DE TRABALHO')) or titulo_atual.startswith('SAJ'):
                        break
                e,t,d,b = win32gui.GetWindowRect(atual)
                if d-e >= 200 and b-t >= 100:
                    if win32gui.IsWindowVisible(atual) and win32gui.IsWindowEnabled(atual):
                        candidatos.append(atual)
                        return atual
                    break
                pai = win32gui.GetParent(atual)
                if not pai or pai == atual:
                    break
                atual = pai
        def examinar(hwnd, extra):
            if (win32gui.IsWindowVisible(hwnd) and win32process.GetWindowThreadProcessId(hwnd)[1] == pid
                    and re.fullmatch(r'PENDENCIAS(?: E)? PRAZOS(?: DO PROCESSO)?', normalizar(win32gui.GetWindowText(hwnd)))):
                dialogo = adicionar_dialogo(hwnd)
                if dialogo:
                    e,t,d,b = win32gui.GetWindowRect(hwnd)
                    titulos_para_ativar[dialogo] = ((e+d)//2, (t+b)//2 if b-t <= 64 else t+min(16, (b-t)//10))
        examinar(ativo, None)
        win32gui.EnumChildWindows(ativo, examinar, None)
        if not candidatos:
            # Reaproveita a imagem já calibrada quando a legenda é desenhada,
            # sem texto nativo. O contêiner e o foco continuam sendo conferidos.
            self._buscando_dialogo_pendencias = True
            try:
                rotulo = self.localizar('pendencias', tempo=0, opcional=True)
            finally:
                self._buscando_dialogo_pendencias = False
            if rotulo is not None:
                ponto = (int(rotulo.left+rotulo.width//2), int(rotulo.top+rotulo.height//2))
                dialogo = adicionar_dialogo(win32gui.WindowFromPoint(ponto))
                if dialogo:
                    titulos_para_ativar[dialogo] = ponto
        candidatos = list(set(candidatos))
        if len(candidatos) != 1:
            if ativado is False:
                raise RuntimeError('O título foi ativado e Enter enviado, mas o fechamento não foi confirmado. Não seguir com a janela aberta.')
            return False
        dialogo = candidatos[0]
        e,t,d,b = win32gui.GetWindowRect(dialogo)
        sobre = win32gui.WindowFromPoint(((e+d)//2, (t+b)//2))
        if win32gui.GetForegroundWindow() != ativo or (sobre != dialogo and not win32gui.IsChild(dialogo, sobre)):
            return False
        self._fechando_dialogo_pendencias = True
        try:
            self.verificar()
            if not self._enter_apos_ativar_titulo:
                ponto_titulo = titulos_para_ativar.get(dialogo)
                if ponto_titulo is None:
                    raise RuntimeError('Título de Pendências e Prazos sem posição confirmada; Enter não enviado.')
                sobre_titulo = win32gui.WindowFromPoint(ponto_titulo)
                if sobre_titulo != dialogo and not win32gui.IsChild(dialogo, sobre_titulo):
                    raise RuntimeError('Título de Pendências e Prazos encoberto; nenhum clique enviado.')
                self.log('Pendências e Prazos: clicar no título nativo antes de enviar Enter.')
                self.pg.click(*ponto_titulo)
                self.aguardar(.25)
                self.verificar()
                ativo = win32gui.GetForegroundWindow()
                if not ativo or win32process.GetWindowThreadProcessId(ativo)[1] != pid:
                    raise RuntimeError('Outro aplicativo ficou ativo após clicar no título; Enter não enviado.')
            foco = self.foco_da_janela(ativo)
            if win32gui.GetForegroundWindow() != ativo:
                raise RuntimeError('A janela ativa mudou antes de enviar Enter; nenhuma tecla enviada.')
            confirmacao_habilitada = []
            def conferir_confirmacao(hwnd, extra):
                if (win32gui.IsWindowVisible(hwnd) and win32gui.IsWindowEnabled(hwnd)
                        and normalizar(win32gui.GetWindowText(hwnd)).replace('&', '').strip() == 'CONFIRMAR'):
                    confirmacao_habilitada.append(hwnd)
            win32gui.EnumChildWindows(dialogo, conferir_confirmacao, None)
            pode_enter = (foco == dialogo or (foco and win32gui.IsChild(dialogo, foco))) and not confirmacao_habilitada and not self._enter_apos_ativar_titulo
            if pode_enter:
                self.log('Encerrar pendências desmarcado: Enter no diálogo Pendências e Prazos, sem encerrar pendências.')
                self.pg.press('enter')
            else:
                self.log('Recurso alternativo: usar somente Fechar, sem enviar outro Enter nesta etapa.')
                if not self.clicar_fechar_dialogo_pendencias(dialogo, ativo, pid):
                    raise RuntimeError('Diálogo de pendências sem foco e botão Fechar não confirmado; Enter não enviado.')
            inicio = time.monotonic()
            limite = inicio + 10
            tentou_fechar = not pode_enter
            while win32gui.IsWindow(dialogo) and win32gui.IsWindowVisible(dialogo):
                self.verificar()
                if not tentou_fechar and time.monotonic() - inicio >= 1:
                    tentou_fechar = True
                    self.clicar_fechar_dialogo_pendencias(dialogo, ativo, pid)
                if time.monotonic() >= limite:
                    raise RuntimeError('Janela de Pendências e Prazos permaneceu aberta após Enter e tentativa de Fechar.')
                self.aguardar(.1)
            return True
        finally:
            self._fechando_dialogo_pendencias = False

    def foco_da_janela(self, ativo):
        # GetGUIThreadInfo não é exposto por todas as versões do pywin32.
        import ctypes
        from ctypes import wintypes
        import win32process
        class GUITHREADINFO(ctypes.Structure):
            _fields_ = [('cbSize', wintypes.DWORD), ('flags', wintypes.DWORD),
                        ('hwndActive', wintypes.HWND), ('hwndFocus', wintypes.HWND),
                        ('hwndCapture', wintypes.HWND), ('hwndMenuOwner', wintypes.HWND),
                        ('hwndMoveSize', wintypes.HWND), ('hwndCaret', wintypes.HWND),
                        ('rcCaret', wintypes.RECT)]
        info = GUITHREADINFO()
        info.cbSize = ctypes.sizeof(info)
        ler_foco = ctypes.windll.user32.GetGUIThreadInfo
        ler_foco.argtypes = [wintypes.DWORD, ctypes.POINTER(GUITHREADINFO)]
        ler_foco.restype = wintypes.BOOL
        if not ler_foco(win32process.GetWindowThreadProcessId(ativo)[0], ctypes.byref(info)):
            raise RuntimeError('Não foi possível confirmar o foco do diálogo; nenhuma tecla enviada.')
        return int(info.hwndFocus or 0)

    def clicar_fechar_dialogo_pendencias(self, dialogo, ativo, pid):
        """Recurso alternativo: só o botão Fechar do diálogo já reconhecido."""
        import win32gui
        import win32process
        if win32gui.GetForegroundWindow() != ativo:
            raise RuntimeError('A janela ativa mudou antes de fechar Pendências e Prazos.')
        botoes = []
        def examinar(hwnd, extra):
            if (win32gui.IsWindowVisible(hwnd) and win32gui.IsWindowEnabled(hwnd)
                    and win32process.GetWindowThreadProcessId(hwnd)[1] == pid
                    and normalizar(win32gui.GetWindowText(hwnd)).replace('&', '').strip() == 'FECHAR'
                    and win32gui.GetClassName(hwnd).upper().endswith(('BUTTON', 'BITBTN'))):
                botoes.append(hwnd)
        win32gui.EnumChildWindows(dialogo, examinar, None)
        botoes = list(set(botoes))
        if len(botoes) != 1:
            self.log('Botão Fechar não confirmado como único no diálogo; nenhum clique alternativo enviado.')
            return False
        botao = botoes[0]
        e,t,d,b = win32gui.GetWindowRect(botao)
        ponto = ((e+d)//2, (t+b)//2)
        sobre = win32gui.WindowFromPoint(ponto)
        self.verificar()
        if (win32gui.GetForegroundWindow() != ativo or not win32gui.IsWindow(dialogo)
                or not win32gui.IsWindowVisible(dialogo) or not win32gui.IsChild(dialogo, botao)
                or not win32gui.IsWindowVisible(botao) or not win32gui.IsWindowEnabled(botao)
                or normalizar(win32gui.GetWindowText(botao)).replace('&', '').strip() != 'FECHAR'
                or (sobre != botao and not win32gui.IsChild(botao, sobre))):
            raise RuntimeError('Botão Fechar encoberto ou diálogo alterado; nenhum clique enviado.')
        self.log('Clicar somente em Fechar no diálogo Pendências e Prazos, sem encerrar pendências.')
        self.pg.click(*ponto)
        return True

    def aguardar(self, segundos=INTERVALO):
        limite = time.monotonic() + segundos

        while time.monotonic() < limite:
            self.verificar()
            time.sleep(
                min(0.1, max(0, limite - time.monotonic()))
            )

    def log(self, texto):
        self.evento('log', texto)

    def etapa(self, texto):
        self.fase = texto
        self.evento('fase', texto)
        self.log('Etapa: ' + texto)

    def localizar(self, chave, tempo=20, opcional=False, regiao=None):
        import pyscreeze

        if regiao is not None:
            regiao = normalizar_regiao(regiao, self.pg.size())

        referencia = carregar_referencia(chave)
        limite = time.monotonic() + tempo

        primeira = True
        while primeira or time.monotonic() < limite:
            primeira = False
            self.verificar()

            try:
                caixa = self.pg.locateOnScreen(
                    referencia,
                    confidence=0.92,
                    region=regiao,
                )
            except (
                self.pg.ImageNotFoundException,
                pyscreeze.ImageNotFoundException,
            ):
                caixa = None

            if caixa:
                return caixa

            if time.monotonic() >= limite:
                break

            self.aguardar(
                min(0.25, max(0, limite - time.monotonic()))
            )

        if not opcional:
            raise RuntimeError(
                'Não localizado: '
                + ALVOS[chave]
                + ' [' + chave + '.png]'
            )

        return None

    def localizar_rotulo_processo(self, tempo=20, opcional=False):
        largura, altura = (int(v) for v in self.pg.size())
        topo = min(90, max(0, altura - 1))

        regiao = (
            0,
            topo,
            min(450, largura),
            min(300, altura - topo),
        )

        if referencia_valida('sigilo_lista'):
            cabecalho = self.localizar(
                'sigilo_lista',
                tempo=0.5,
                opcional=True,
                regiao=(
                    0, topo,
                    min(600, largura),
                    altura - topo,
                ),
            )

            if cabecalho:
                x = max(0, int(cabecalho.left) - 10)
                baixo = int(cabecalho.top)
                y = max(topo, baixo - 180)

                if baixo > y:
                    regiao = (
                        x, y,
                        min(450, largura - x),
                        baixo - y,
                    )

        return self.localizar_unico(
            'processo_rotulo',
            regiao=regiao,
            tempo=tempo,
            opcional=opcional,
            confianca=0.96,
        )

    def clicar_campo_processo(self, pausa=0.5):
        self.etapa(
            'localizar a palavra Processo e clicar na caixa abaixo'
        )

        rotulo = self.localizar_rotulo_processo()
        x = int(rotulo.left + rotulo.width // 2)
        y = int(
            rotulo.top + rotulo.height
            + max(8, round(rotulo.height * 0.65))
        )

        largura, altura = self.pg.size()
        if not (0 <= x < largura and 0 <= y < altura):
            raise RuntimeError(
                'A caixa abaixo de Processo está fora da área visível.'
            )

        self.verificar()
        self.pg.click(x, y)
        self.aguardar(pausa)

    def clicar(
        self,
        chave,
        inferior=False,
        pausa=INTERVALO,
        regiao=None,
    ):
        caixa = self.localizar(chave, regiao=regiao)

        self.verificar()
        self.pg.click(
            int(caixa.left + caixa.width // 2),
            int(
                caixa.top
                + (
                    int(caixa.height * 0.78)
                    if inferior else caixa.height // 2
                )
            ),
        )
        self.aguardar(pausa)

    def tecla(self, tecla, pausa=INTERVALO):
        self.verificar()
        self.pg.press(tecla)
        self.aguardar(pausa)

    def saj_disponivel(self, caixa):
        from pywinauto import Desktop
        import win32gui
        import ctypes
        from ctypes import wintypes

        self.verificar()

        try:
            x = int(caixa.left + caixa.width // 2)
            y = int(caixa.top + caixa.height // 2)

            controle = Desktop(backend='win32').from_point(x, y)
            raiz = controle.top_level_parent()
            titulo = normalizar(raiz.window_text())

            saj = (
                'SAJ' in titulo
                or 'SISTEMA DE AUTOMACAO DA JUSTICA' in titulo
                or 'DIGITALIZACAO' in titulo
            )

            if (
                not saj
                or titulo == normalizar(TITULO)
                or not controle.is_visible()
                or not controle.is_enabled()
                or not raiz.is_enabled()
                or int(win32gui.GetForegroundWindow()) != int(raiz.handle)
            ):
                return False

            user32 = ctypes.WinDLL('user32', use_last_error=True)
            user32.IsHungAppWindow.argtypes = [wintypes.HWND]
            user32.IsHungAppWindow.restype = wintypes.BOOL

            return not bool(
                user32.IsHungAppWindow(int(raiz.handle))
            )

        except Exception:
            return False

    def cancelar_importacao_aberta(self):
        from pywinauto import Desktop
        import win32gui

        self.verificar()
        janelas = [
            w for w in Desktop(backend='win32').windows()
            if (
                w.is_visible()
                and w.is_enabled()
                and normalizar(w.window_text()) == 'IMPORTAR ARQUIVO'
            )
        ]

        if len(janelas) != 1:
            return

        janela = janelas[0]

        if int(win32gui.GetForegroundWindow()) != int(janela.handle):
            return

        dono = win32gui.GetWindow(int(janela.handle), 4)
        pertence_saj = False
        visitados = set()

        for _ in range(8):
            if not dono or dono in visitados:
                break

            visitados.add(dono)
            titulo_dono = normalizar(win32gui.GetWindowText(dono))

            if (
                'SAJ' in titulo_dono
                or 'SISTEMA DE AUTOMACAO DA JUSTICA' in titulo_dono
                or 'DIGITALIZACAO' in titulo_dono
            ):
                pertence_saj = titulo_dono != normalizar(TITULO)
                break

            dono = (
                win32gui.GetWindow(dono, 4)
                or win32gui.GetParent(dono)
            )

        if not pertence_saj:
            return

        self.log(
            'Cancelando a janela Importar arquivo '
            'do processo com erro.'
        )
        janela.set_focus()
        self.verificar()
        janela.type_keys('{ESC}', set_foreground=False)
        self.aguardar()

    def clicar_quando_disponivel(
        self, chave, pausa=INTERVALO, recuperar=False
    ):
        referencia = carregar_referencia(chave)

        while True:
            self.verificar()

            if recuperar:
                self.cancelar_importacao_aberta()

            caixa = self.localizar(
                chave, tempo=0.6, opcional=True
            )

            if caixa and self.saj_disponivel(caixa):
                area = normalizar_regiao(
                    (
                        caixa.left, caixa.top,
                        caixa.width, caixa.height,
                    ),
                    self.pg.size(),
                )
                captura = self.pg.screenshot(region=area)

                if conferir_aparencia_botao(referencia, captura):
                    self.verificar()
                    self.evento('fase', self.fase)
                    self.pg.click(
                        int(caixa.left + caixa.width // 2),
                        int(caixa.top + caixa.height // 2),
                    )
                    self.aguardar(pausa)
                    return

            self.evento(
                'fase', 'Aguardando o SAJ: ' + ALVOS[chave]
            )
            self.log(
                ALVOS[chave]
                + ' ainda indisponível. Nova tentativa em 6 segundos.'
            )
            self.aguardar(ESPERA_SAJ)

    def verificar_campo_limpo_visual(self, rotulo):
        largura, altura = (int(v) for v in self.pg.size())
        x = max(0, int(rotulo.left) - 4)
        y = int(rotulo.top + rotulo.height) + 1

        area = normalizar_regiao(
            (
                x, y,
                min(320, max(180, int(rotulo.width) * 6)),
                max(45, int(rotulo.height) * 4),
            ),
            (largura, altura),
        )

        px = int(rotulo.left + rotulo.width // 2) - area[0]
        py = int(
            rotulo.top + rotulo.height
            + max(8, round(rotulo.height * 0.65))
        ) - area[1]

        self.verificar()
        captura = self.pg.screenshot(region=area)
        estado = campo_limpo_visual(captura, (px, py))

        if estado is None:
            self.aguardar(0.25)
            captura = self.pg.screenshot(region=area)
            estado = campo_limpo_visual(captura, (px, py))

        return estado

    def limpar_para_proximo(self, recuperar=False):
        while True:
            self.etapa(
                'limpar após erro para seguir ao próximo processo'
                if recuperar
                else 'limpar para o próximo processo'
            )

            self.clicar_quando_disponivel(
                'limpar',
                pausa=1,
                recuperar=recuperar,
            )
            cursor_ajustado = False

            while True:
                self.verificar()
                rotulo = self.localizar_rotulo_processo(
                    tempo=1, opcional=True
                )

                if rotulo and self.saj_disponivel(rotulo):
                    estado = self.verificar_campo_limpo_visual(rotulo)

                    if estado is True:
                        self.log(
                            'Tela limpa e campo Processo preparado '
                            'para o próximo número.'
                        )
                        return

                    if estado is False:
                        self.log(
                            'O campo Processo ainda contém conteúdo. '
                            'Aguardando 6 segundos para tentar '
                            'Limpar novamente.'
                        )
                        self.aguardar(ESPERA_SAJ)
                        break

                    if estado is None and not cursor_ajustado:
                        self.log(
                            'Posicionando o cursor no início do campo '
                            'Processo para conferir a limpeza.'
                        )
                        self.clicar_campo_processo(pausa=1)
                        self.tecla('home', pausa=1)
                        cursor_ajustado = True
                        continue

                self.evento(
                    'fase', 'Aguardando o SAJ concluir a limpeza'
                )
                self.log(
                    'Aguardando a tela de digitalização ficar '
                    'preparada. Nova verificação em 6 segundos.'
                )
                self.aguardar(ESPERA_SAJ)

    def recuperar_apos_erro(self):
        while True:
            self.verificar()

            try:
                self.limpar_para_proximo(recuperar=True)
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

                self.evento(
                    'fase', 'Aguardando recuperação da tela do SAJ'
                )
                self.log(
                    'A limpeza ainda não pôde ser concluída: '
                    + str(exc)
                    + '. Nova tentativa em 6 segundos.'
                )
                self.aguardar(ESPERA_SAJ)

    def localizar_unico(
        self,
        chave,
        regiao=None,
        tempo=8,
        opcional=False,
        confianca=0.94,
    ):
        import pyscreeze

        if regiao is not None:
            regiao = normalizar_regiao(regiao, self.pg.size())

        referencia = carregar_referencia(chave)

        if regiao and (
            referencia.width > regiao[2]
            or referencia.height > regiao[3]
        ):
            if opcional:
                return None
            raise RuntimeError(
                'A área visível é menor que a imagem: '
                + chave + '.png'
            )

        limite = time.monotonic() + tempo
        primeira = True

        while primeira or time.monotonic() < limite:
            primeira = False
            self.verificar()

            try:
                encontrados = list(
                    self.pg.locateAllOnScreen(
                        referencia,
                        confidence=confianca,
                        region=regiao,
                        grayscale=False,
                    )
                )
            except (
                self.pg.ImageNotFoundException,
                pyscreeze.ImageNotFoundException,
            ):
                encontrados = []

            distintos = []

            for caixa in encontrados:
                if chave == 'sigilo_cadeado':
                    area = normalizar_regiao(
                        (
                            caixa.left, caixa.top,
                            caixa.width, caixa.height,
                        ),
                        self.pg.size(),
                    )
                    captura = self.pg.screenshot(region=area)

                    if not conferir_cores_cadeado(referencia, captura):
                        continue

                if not any(
                    abs(caixa.left - outra.left)
                    < max(6, caixa.width // 2)
                    and abs(caixa.top - outra.top)
                    < max(6, caixa.height // 2)
                    for outra in distintos
                ):
                    distintos.append(caixa)

            if len(distintos) > 1:
                if chave == 'sigilo_cadeado':
                    raise RuntimeError(
                        'Mais de um cadeado com aparência ativa '
                        'encontrado na barra lateral superior. '
                        'Refaça apenas sigilo_cadeado.png com o '
                        'ícone ativo e a pequena seta, sem outros botões.'
                    )
                raise RuntimeError(
                    'Mais de um alvo encontrado: ' + ALVOS[chave]
                )

            if distintos:
                return distintos[0]

            if time.monotonic() >= limite:
                break

            self.aguardar(
                min(0.2, max(0, limite - time.monotonic()))
            )

        if not opcional:
            raise RuntimeError(
                'Não localizado: '
                + ALVOS[chave]
                + ' [' + chave + '.png]'
            )

        return None

    def arrastar_documentos_ate_fim(self):
        from pywinauto import Desktop

        self.etapa(
            'verificar se a lista de documentos precisa de rolagem'
        )
        largura, altura = self.pg.size()

        cabecalho = self.localizar_unico(
            'sigilo_lista',
            regiao=(0, 90, min(500, largura), altura - 90),
        )

        x = cabecalho.left + cabecalho.width // 2
        y = cabecalho.top + cabecalho.height + 22

        controle = Desktop(backend='win32').from_point(
            int(x), int(y)
        )
        alvo = None

        for _ in range(8):
            self.verificar()
            if controle is None:
                break

            r = controle.rectangle()
            classe = controle.class_name().lower()

            eh_lista = (
                'tree' in classe
                or 'list' in classe
                or callable(getattr(controle, 'roots', None))
            )

            if (
                eh_lista
                and controle.is_visible()
                and controle.is_enabled()
                and r.left >= 0
                and r.top >= 0
                and r.right <= largura
                and r.bottom <= altura
                and (
                    cabecalho.top + cabecalho.height - 15
                    <= r.top
                    <= cabecalho.top + cabecalho.height + 20
                )
                and 90 <= r.right - r.left <= min(500, largura // 2)
                and r.bottom - r.top > 60
                and r.left <= x < r.right
                and r.top <= y < r.bottom
            ):
                alvo = controle
                break

            controle = controle.parent()

        if alvo is None:
            raise RuntimeError(
                'Não foi possível identificar a lista superior '
                'de documentos. A execução parou sem alterar sigilo.'
            )

        for _ in range(3):
            self.verificar()

            if not alvo.is_visible() or not alvo.is_enabled():
                raise RuntimeError(
                    'A lista superior de documentos não está disponível.'
                )

            r = alvo.rectangle()
            painel = (
                int(r.left), int(r.top),
                int(r.right), int(r.bottom),
            )

            if not alvo.has_style(0x00200000):
                self.log(
                    'Lista superior sem barra vertical: '
                    'todos os documentos já estão visíveis. '
                    'Seguindo sem arrastar.'
                )
                return painel

            dados = ler_barra_vertical(alvo.handle)

            if dados is None:
                if not alvo.has_style(0x00200000):
                    self.log(
                        'Lista superior sem barra vertical: '
                        'todos os documentos já estão visíveis. '
                        'Seguindo sem arrastar.'
                    )
                    return painel
                raise RuntimeError(
                    'Existe barra vertical na lista superior, '
                    'mas não foi possível ler sua posição.'
                )

            if dados['sem_rolagem']:
                self.log(
                    'Todos os documentos já cabem na lista superior. '
                    'Seguindo sem arrastar.'
                )
                return painel

            if dados['posicao'] >= dados['limite']:
                self.log('Fim da lista de documentos confirmado.')
                return painel

            if 'rect' not in dados:
                raise RuntimeError(
                    'A barra de documentos não forneceu '
                    'uma posição válida para arrastar.'
                )

            b = dados['rect']
            if not (
                r.left + 60 <= b[0] < b[2] <= r.right + 5
                and r.top - 5 <= b[1] < b[3] <= r.bottom + 5
            ):
                raise RuntimeError(
                    'A barra localizada não pertence '
                    'à lista superior de documentos.'
                )

            inicio, fim = pontos_arraste(dados)

            if not all(
                0 <= px < largura and 0 <= py < altura
                for px, py in (inicio, fim)
            ):
                raise RuntimeError(
                    'A barra de documentos está fora '
                    'da área visível da tela.'
                )

            self.etapa('arrastar a barra de documentos até o fim')
            self.pg.moveTo(*inicio, duration=0.15)
            self.verificar()
            self.pg.dragTo(*fim, duration=0.7, button='left')
            self.aguardar(1)

        dados = ler_barra_vertical(alvo.handle)

        if dados and (
            dados['sem_rolagem']
            or dados['posicao'] >= dados['limite']
        ):
            r = alvo.rectangle()
            self.log('Fim da lista de documentos confirmado.')
            return (
                int(r.left), int(r.top),
                int(r.right), int(r.bottom),
            )

        if dados is None and not alvo.has_style(0x00200000):
            r = alvo.rectangle()
            self.log(
                'Lista superior sem barra vertical. '
                'Seguindo sem novo arraste.'
            )
            return (
                int(r.left), int(r.top),
                int(r.right), int(r.bottom),
            )

        raise RuntimeError(
            'A lista não chegou ao fim após o arraste. '
            'O robô não vai presumir ausência de peças sigilosas.'
        )

    def localizar_grupo_sigilo(self, regiao, tempo=5, opcional=False):
        regiao = normalizar_regiao(regiao, self.pg.size())
        referencia = carregar_referencia('sigilo_grupo')
        limite = time.monotonic() + tempo
        primeira = True

        while primeira or time.monotonic() < limite:
            primeira = False
            self.verificar()

            grupo = self.localizar_unico(
                'sigilo_grupo',
                regiao=regiao,
                tempo=0 if tempo <= 0 else 0.3,
                opcional=True,
            )

            if grupo:
                return grupo

            captura = self.pg.screenshot(region=regiao)
            grupo = encontrar_contornos(
                referencia, captura, regiao
            )

            if grupo:
                return grupo

            if time.monotonic() >= limite:
                break

            self.aguardar(
                min(0.2, max(0, limite - time.monotonic()))
            )

        if not opcional:
            raise RuntimeError(
                'Não foi possível reencontrar Peças sigilosas '
                'na lista superior.'
            )

        return None

    def faixa_primeira_decisao(self, grupo, painel):
        normal = carregar_referencia('sigilo_decisao_texto')
        azul = carregar_referencia('sigilo_decisao_azul')
        altura = max(normal.height, azul.height)

        if altura > grupo.height + 10:
            raise RuntimeError(
                'Refaça as duas novas imagens da Decisão: '
                'capture somente a palavra, '
                'sem o grupo acima ou páginas abaixo.'
            )

        esquerda = max(
            int(painel[0]),
            int(grupo.left) + max(8, int(grupo.height) // 2),
        )
        topo = max(
            int(painel[1]),
            int(grupo.top + grupo.height) - 1,
        )
        direita = int(painel[2])
        baixo = min(
            int(painel[3]), topo + altura + 8
        )

        if direita <= esquerda or baixo <= topo:
            return None

        return normalizar_regiao(
            (esquerda, topo, direita - esquerda, baixo - topo),
            self.pg.size(),
        )

    def contexto_decisao_sigilo(self, grupo, painel, tempo=5):
        regiao = self.faixa_primeira_decisao(grupo, painel)
        if regiao is None:
            return None

        limite = time.monotonic() + tempo

        while time.monotonic() < limite:
            self.verificar()

            selecionada = self.localizar_unico(
                'sigilo_decisao_azul',
                regiao=regiao,
                tempo=0.4,
                opcional=True,
                confianca=0.96,
            )

            if selecionada and self.conferir_azul_decisao(selecionada):
                return 'selecionada', selecionada

            normal = self.localizar_unico(
                'sigilo_decisao_texto',
                regiao=regiao,
                tempo=0.4,
                opcional=True,
                confianca=0.94,
            )

            if normal:
                return 'normal', normal

            self.aguardar(0.2)

        return None

    def conferir_azul_decisao(self, caixa):
        import pyscreeze

        referencia = carregar_referencia('sigilo_decisao_azul')
        patch, (dx, dy, w, h) = recorte_selecao_azul(referencia)

        largura, altura = self.pg.size()
        x = max(0, caixa.left + dx - 2)
        y = max(0, caixa.top + dy - 2)

        regiao = (
            x, y,
            min(w + 4, largura - x),
            min(h + 4, altura - y),
        )

        self.verificar()
        captura = self.pg.screenshot(
            region=normalizar_regiao(regiao, (largura, altura))
        )

        try:
            return self.pg.locate(
                patch, captura,
                confidence=0.96,
                grayscale=False,
            ) is not None

        except (
            self.pg.ImageNotFoundException,
            pyscreeze.ImageNotFoundException,
        ):
            return False

    def confirmar_grupo_sem_decisao(self, grupo):
        try:
            return self._grupo_sem_decisao_nativo(grupo)
        except ParadaSolicitada:
            raise
        except Exception:
            return False

    def _grupo_sem_decisao_nativo(self, grupo):
        from pywinauto import Desktop

        self.verificar()
        controle = Desktop(backend='win32').from_point(
            int(grupo.left + grupo.width // 2),
            int(grupo.top + grupo.height // 2),
        )

        for _ in range(8):
            if controle is None:
                return False

            roots = getattr(controle, 'roots', None)

            if callable(roots):
                for item in roots():
                    textos = item.texts()
                    nome = normalizar(
                        ' '.join(str(t) for t in textos)
                    )

                    if not nome.startswith('PECAS SIGILOSAS'):
                        continue

                    filhos = item.children()
                    nomes = [
                        normalizar(
                            ' '.join(str(t) for t in filho.texts())
                        )
                        for filho in filhos
                    ]

                    if nomes and all(nomes):
                        return not any(
                            re.match(r'^DECISAO(?:\b|$)', nome)
                            for nome in nomes
                        )

                    expandido = getattr(item, 'is_expanded', None)

                    return (
                        not filhos
                        and callable(expandido)
                        and bool(expandido())
                    )

                return False

            controle = controle.parent()

        return False

    def tratar_sigilo(self):
        self.etapa('verificar peças sigilosas por imagem')
        painel = self.arrastar_documentos_ate_fim()

        largura, altura = self.pg.size()
        esquerda = max(0, painel[0])
        direita = min(largura, painel[2])
        topo = max(0, painel[1])

        regiao_grupo = (
            esquerda,
            topo,
            direita - esquerda,
            min(altura, painel[3]) - topo,
        )

        grupo = self.localizar_grupo_sigilo(
            regiao_grupo, tempo=0, opcional=True
        )

        if grupo is None:
            self.sem_pecas_sigilosas = True
            self.log(
                'Grupo Peças sigilosas ausente. '
                'A ação de sigilo foi conferida sem alterações.'
            )
            return False

        if self.confirmar_grupo_sem_decisao(grupo):
            self.log('sem decisão sigilosa')
            return False

        contexto = self.contexto_decisao_sigilo(
            grupo, painel, tempo=1
        )

        if contexto is None:
            self.etapa(
                'clicar uma vez no texto Peças sigilosas'
            )
            grupo = self.localizar_grupo_sigilo(regiao_grupo)

            self.verificar()
            self.pg.click(
                int(grupo.left + grupo.width // 2),
                int(grupo.top + grupo.height // 2),
            )
            self.aguardar(1)

            self.etapa(
                'localizar a palavra Decisão na linha abaixo do grupo'
            )
            grupo = self.localizar_grupo_sigilo(regiao_grupo)

            if self.confirmar_grupo_sem_decisao(grupo):
                self.log('sem decisão sigilosa')
                return False

            contexto = self.contexto_decisao_sigilo(
                grupo, painel, tempo=5
            )

            if contexto is None:
                painel = self.arrastar_documentos_ate_fim()
                grupo = self.localizar_grupo_sigilo(regiao_grupo)
                contexto = self.contexto_decisao_sigilo(
                    grupo, painel, tempo=6
                )

            if contexto is None:
                raise RuntimeError(
                    'Decisão não encontrada na primeira linha '
                    'abaixo de Peças sigilosas. '
                    'Confira sigilo_decisao_texto.png: '
                    'capture somente a palavra Decisão, '
                    'sem o grupo ou páginas. '
                    'Nenhum sigilo foi removido.'
                )

        estado, caixa = contexto

        if estado != 'selecionada':
            self.etapa(
                'clicar somente na Decisão abaixo de Peças sigilosas'
            )
            self.verificar()
            self.pg.click(
                int(caixa.left + caixa.width // 2),
                int(caixa.top + caixa.height // 2),
            )
            self.aguardar(1)
        else:
            self.log('A Decisão do grupo já está selecionada.')

        self.etapa(
            'confirmar visualmente a Decisão selecionada'
        )

        limite = time.monotonic() + 8
        confirmada = False

        while time.monotonic() < limite:
            grupo = self.localizar_grupo_sigilo(
                regiao_grupo, tempo=1
            )
            faixa = self.faixa_primeira_decisao(grupo, painel)

            caixa = (
                None
                if faixa is None
                else self.localizar_unico(
                    'sigilo_decisao_azul',
                    regiao=faixa,
                    tempo=0.6,
                    opcional=True,
                    confianca=0.96,
                )
            )

            if caixa and self.conferir_azul_decisao(caixa):
                confirmada = True
                break

            self.aguardar(0.2)

        if not confirmada:
            raise RuntimeError(
                'A seleção azul da Decisão dentro de Peças sigilosas '
                'não foi confirmada. O cadeado não será acionado.'
            )

        self.etapa('clicar no cadeado ativo')

        regiao_barra = regiao_cadeado_sigilo(
            painel,
            self.pg.size(),
            carregar_referencia('sigilo_cadeado'),
        )

        cadeado = self.localizar_unico(
            'sigilo_cadeado', regiao=regiao_barra
        )

        self.verificar()
        self.pg.click(
            int(cadeado.left + cadeado.width // 2),
            int(cadeado.top + cadeado.height // 2),
        )
        self.aguardar(1)

        self.etapa('clicar em Remover sigilo')
        remover = self.localizar_unico('sigilo_remover')

        self.verificar()
        self.pg.click(
            int(remover.left + remover.width // 2),
            int(remover.top + remover.height // 2),
        )
        self.aguardar()

        if self.localizar_unico(
            'sigilo_remover', tempo=1, opcional=True
        ):
            raise RuntimeError(
                'O menu Remover sigilo permaneceu aberto. Confira o SAJ.'
            )

        self.log(
            'Ciclo Peças sigilosas → Decisão → cadeado → '
            'Remover sigilo concluído.'
        )
        return True

    def lista_liberadas_ocupa_painel(self):
        """Confirma o layout sem painel inferior, sem esperar imagens."""
        from pywinauto import Desktop

        largura, altura = self.pg.size()

        cabecalho = self.localizar_unico(
            'sigilo_lista',
            tempo=0,
            opcional=True,
            regiao=(0, 90, min(500, largura), altura - 90),
        )

        if cabecalho is None or not self.saj_disponivel(cabecalho):
            return False

        limpar = self.localizar(
            'limpar', tempo=0, opcional=True
        )

        if limpar is None or not self.saj_disponivel(limpar):
            return False

        x = int(cabecalho.left + cabecalho.width // 2)
        y = int(cabecalho.top + cabecalho.height + 22)

        controle = Desktop(backend='win32').from_point(x, y)

        for _ in range(8):
            self.verificar()

            if controle is None:
                break

            r = controle.rectangle()
            classe = controle.class_name().lower()

            eh_lista = (
                'tree' in classe
                or 'list' in classe
                or callable(getattr(controle, 'roots', None))
            )

            if (
                eh_lista
                and controle.is_visible()
                and controle.is_enabled()
                and (
                    cabecalho.top + cabecalho.height - 15
                    <= r.top
                    <= cabecalho.top + cabecalho.height + 20
                )
                and 90 <= r.right - r.left <= min(500, largura // 2)
                and r.left <= x < r.right
                and r.top <= y < r.bottom
                and r.bottom - r.top >= max(
                    150, (limpar.top - r.top) * 0.65
                )
                and 0 <= limpar.top - r.bottom <= max(
                    110, cabecalho.height * 7
                )
            ):
                return True

            controle = controle.parent()

        return False

    def subir_aguardando_ate_topo(self):
        from pywinauto import Desktop

        # A ausência do cabeçalho não inicia mais uma espera de 20 s.
        titulo = self.localizar(
            'aguardando', tempo=0, opcional=True
        )

        if titulo is None:
            if self.lista_liberadas_ocupa_painel():
                self.log(
                    'sem peças ag. liberação: painel inferior oculto '
                    'e lista de peças liberadas ampliada.'
                )
                return None

            titulo = self.localizar(
                'aguardando', tempo=1, opcional=True
            )

            if titulo is None:
                raise RuntimeError(
                    'Não foi possível confirmar o painel de liberação '
                    'nem o layout sem peças. Confira a tela e a '
                    'calibração; ausência de imagem não foi tratada '
                    'como ausência de peças.'
                )

        largura, altura = (int(v) for v in self.pg.size())

        x = int(
            titulo.left + min(90, max(25, titulo.width // 2))
        )
        y = int(titulo.top + titulo.height + 12)

        if not (0 <= x < largura and 0 <= y < altura):
            raise RuntimeError(
                'O painel Peças aguardando liberação '
                'está fora da área visível.'
            )

        self.verificar()
        controle = Desktop(backend='win32').from_point(x, y)
        alvo = None

        for _ in range(8):
            self.verificar()

            if controle is None:
                break

            r = controle.rectangle()
            classe = controle.class_name().lower()

            eh_lista = (
                'tree' in classe
                or 'list' in classe
                or callable(getattr(controle, 'roots', None))
            )

            if (
                eh_lista
                and controle.is_visible()
                and controle.is_enabled()
                and r.left >= 0
                and r.right <= largura
                and r.bottom <= altura
                and (
                    titulo.top - 5
                    <= r.top
                    <= titulo.top + titulo.height + 16
                )
                and 90 <= r.right - r.left <= min(500, largura // 2)
                and r.bottom - r.top >= 30
                and r.left <= x < r.right
                and r.top <= y < r.bottom
            ):
                alvo = controle
                break

            controle = controle.parent()

        if alvo is None:
            raise RuntimeError(
                'Não foi possível identificar a lista inferior '
                'Peças aguardando liberação. '
                'Nenhuma caixa foi marcada.'
            )

        contador = getattr(alvo, 'item_count', None)
        self.verificar()

        try:
            vazia = callable(contador) and int(contador()) == 0
        except Exception:
            vazia = False

        if vazia:
            self.log(
                'A lista Peças aguardando liberação está vazia.'
            )
            return None

        for _ in range(3):
            self.verificar()

            if not alvo.is_visible() or not alvo.is_enabled():
                raise RuntimeError(
                    'A lista Peças aguardando liberação '
                    'não está disponível.'
                )

            r = alvo.rectangle()
            painel = (
                int(r.left), int(r.top),
                int(r.right), int(r.bottom),
            )

            if not alvo.has_style(0x00200000):
                self.log(
                    'Peças aguardando liberação sem barra vertical: '
                    'todos os documentos já estão visíveis. '
                    'Seguindo para selecionar todas.'
                )
                return painel

            dados = ler_barra_vertical(alvo.handle)

            if dados is None:
                if not alvo.has_style(0x00200000):
                    self.log(
                        'Peças aguardando liberação sem rolagem '
                        'vertical. A primeira linha está visível.'
                    )
                    return painel

                raise RuntimeError(
                    'Não foi possível ler a posição da barra '
                    'de Peças aguardando liberação.'
                )

            if (
                dados['sem_rolagem']
                or dados['posicao'] <= dados['minimo']
            ):
                self.log(
                    'Topo de Peças aguardando liberação confirmado.'
                )
                return painel

            if 'rect' not in dados:
                raise RuntimeError(
                    'A barra de Peças aguardando liberação '
                    'não forneceu uma posição válida.'
                )

            b = dados['rect']

            if not (
                r.left + 60 <= b[0] < b[2] <= r.right + 5
                and r.top - 5 <= b[1] < b[3] <= r.bottom + 5
            ):
                raise RuntimeError(
                    'A barra localizada não pertence ao painel '
                    'inferior Peças aguardando liberação.'
                )

            inicio, fim = pontos_arraste(
                dados, para_topo=True
            )

            if not all(
                0 <= px < largura and 0 <= py < altura
                for px, py in (inicio, fim)
            ):
                raise RuntimeError(
                    'A barra inferior está fora da área visível da tela.'
                )

            self.etapa(
                'subir a barra de Peças aguardando liberação até o topo'
            )
            self.pg.moveTo(*inicio, duration=0.15)
            self.verificar()
            self.pg.dragTo(*fim, duration=0.7, button='left')
            self.aguardar(1)

        dados = ler_barra_vertical(alvo.handle)

        if dados and (
            dados['sem_rolagem']
            or dados['posicao'] <= dados['minimo']
        ):
            r = alvo.rectangle()
            self.log(
                'Topo de Peças aguardando liberação confirmado.'
            )
            return (
                int(r.left), int(r.top),
                int(r.right), int(r.bottom),
            )

        raise RuntimeError(
            'A lista Peças aguardando liberação não chegou ao topo. '
            'Nenhuma caixa foi marcada.'
        )

    def selecionar_todas(self):
        self.etapa(
            'conferir o topo de Peças aguardando liberação'
        )
        painel = self.subir_aguardando_ate_topo()

        if painel is None:
            return None

        self.etapa(
            'selecionar todas as peças aguardando liberação'
        )

        titulo = self.localizar('aguardando')
        largura, altura = self.pg.size()
        x = max(0, titulo.left)

        altura_caixa = max(
            carregar_referencia('caixa_desmarcada').height,
            carregar_referencia('caixa_marcada').height,
        )

        regiao = normalizar_regiao(
            (
                painel[0], painel[1],
                min(350, painel[2] - painel[0]),
                min(
                    painel[3] - painel[1],
                    max(26, altura_caixa * 2),
                ),
            ),
            self.pg.size(),
        )

        vazia = self.localizar(
            'caixa_desmarcada',
            tempo=1,
            opcional=True,
            regiao=regiao,
        )
        marcada = self.localizar(
            'caixa_marcada',
            tempo=1,
            opcional=True,
            regiao=regiao,
        )

        caixas = [
            (c, estado)
            for c, estado in (
                (vazia, False),
                (marcada, True),
            )
            if c is not None
        ]

        if not caixas:
            raise RuntimeError(
                'Caixa de selecionar todas não localizada na '
                'primeira linha, mesmo com Peças aguardando '
                'liberação no topo. '
                'Nenhuma peça individual foi marcada.'
            )

        caixa, selecionada = min(
            caixas,
            key=lambda item: (item[0].top, item[0].left),
        )

        if not selecionada:
            self.verificar()
            self.pg.click(self.pg.center(caixa))

        self.aguardar(1)

        rx = max(0, caixa.left - 4)
        ry = max(0, caixa.top - 4)
        confer = (
            rx, ry,
            min(caixa.width + 8, largura - rx),
            min(caixa.height + 8, altura - ry),
        )

        self.localizar(
            'caixa_marcada', tempo=5, regiao=confer
        )

        return (
            x,
            max(0, titulo.top),
            min(450, largura - x),
            min(190, altura - max(0, titulo.top)),
        )

    def carregar_processo(self, registro):
        self.etapa('preencher número do processo')
        self.clicar_campo_processo()
        self.tecla('home', pausa=0.5)

        self.verificar()
        self.pg.write(
            digitos(registro['processo']), interval=0.1
        )
        self.aguardar(ESPERA_APOS_DIGITAR_PROCESSO)

        self.etapa('carregar processo com Tab')
        self.tecla(
            'tab', pausa=ESPERA_APOS_BUSCAR_PROCESSO
        )

        self.etapa('verificar pendências')
        if self.localizar(
            'pendencias',
            tempo=TEMPO_BUSCA_PENDENCIAS,
            opcional=True,
        ):
            self.tecla('enter')
            limite = time.monotonic() + 10

            while self.localizar(
                'pendencias', tempo=0.5, opcional=True
            ):
                if time.monotonic() >= limite:
                    raise RuntimeError(
                        'Janela de pendências permaneceu aberta.'
                    )
                self.aguardar(0.25)

    def juntar_pdf(self, registro):
        import pyperclip

        self.etapa('abrir importação de peça')
        self.clicar('importar', pausa=1)

        self.etapa('preencher código ' + registro['codigo'])
        self.clicar('codigo', inferior=True, pausa=1)

        self.verificar()
        self.pg.hotkey('ctrl', 'a')
        pyperclip.copy(registro['codigo'])
        self.pg.hotkey('ctrl', 'v')
        self.aguardar(1)
        self.tecla('enter', pausa=1)

        self.etapa('importar o PDF correspondente')
        importar_pdf(
            registro['pdf'],
            self.verificar,
            self.aguardar,
            self.log,
        )

        self.localizar('aguardando')
        self.aguardar(1)

        self.etapa('salvar a peça importada')
        self.clicar('salvar', pausa=1)

        return 'PDF juntado e salvo'

    def liberar_pecas(self):
        regiao = self.selecionar_todas()

        if regiao is None:
            return 'sem peças ag. liberação'

        self.etapa('clicar no botão de liberação')
        self.clicar('liberar', pausa=4, regiao=regiao)

        self.etapa('liberar com Alt + L')
        self.verificar()
        self.pg.hotkey('alt', 'l')

        self.etapa(
            'aguardar 8 segundos para o SAJ salvar automaticamente'
        )
        self.aguardar(ESPERA_APOS_ALT_L)

        return 'Peças liberadas; gravação automática aguardada'

    def executar_acao(self, registro, acoes, acao, funcao):
        self.verificar()
        self.acao_atual = acao
        self.etapa('iniciar ação: ' + NOMES_ACOES[acao])

        gravar_historico(
            registro,
            self.fase,
            'Ação iniciada',
            acoes,
            acao,
            'iniciada',
        )

        self.tentadas.append(acao)
        detalhe = funcao()
        self.concluidas.append(acao)
        self.resultados_acoes.append(detalhe)

        gravar_historico(
            registro,
            self.fase,
            detalhe,
            acoes,
            acao,
            'concluida',
        )
        self.acao_atual = ''

    def processo(self, registro, acoes):
        acoes = normalizar_acoes(acoes)
        self._dispensar_pendencias = 'juntada' in acoes and 'transicao' not in acoes

        self.sem_pecas_sigilosas = False
        self.acao_atual = ''
        self.tentadas = []
        self.concluidas = []
        self.resultados_acoes = []

        self.carregar_processo(registro)

        if 'juntada' in acoes:
            self.executar_acao(
                registro,
                acoes,
                'juntada',
                lambda: self.juntar_pdf(registro),
            )

        if 'sigilo' in acoes:
            def sigilo():
                return (
                    'Sigilo da Decisão removido'
                    if self.tratar_sigilo()
                    else 'sem decisão sigilosa'
                )

            self.executar_acao(
                registro, acoes, 'sigilo', sigilo
            )

        if 'liberacao' in acoes:
            self.executar_acao(
                registro,
                acoes,
                'liberacao',
                self.liberar_pecas,
            )

        if (
            'sigilo' in acoes
            and 'liberacao' in acoes
            and 'sem decisão sigilosa' in self.resultados_acoes
            and 'sem peças ag. liberação' in self.resultados_acoes
        ):
            aviso = (
                'sem decisão sigilosa e '
                'sem peças aguardando liberação'
            )

            self.resultados_acoes = [
                detalhe
                for detalhe in self.resultados_acoes
                if detalhe not in (
                    'sem decisão sigilosa',
                    'sem peças ag. liberação',
                )
            ]
            self.resultados_acoes.append(aviso)
            self.log(aviso)

        self.limpar_para_proximo()

        return (
            'Concluído: '
            + ' | '.join(self.resultados_acoes)
            + ' | Tela limpa'
        )

    def executar(self, tarefas, acoes, inicio):
        acoes = normalizar_acoes(acoes)

        self.log(
            'Ações selecionadas: ' + descrever_acoes(acoes)
        )
        self.log(
            'Início em 5 segundos. Coloque o SAJ em primeiro plano.'
        )
        self.aguardar(5)

        concluidos = 0
        falhas = 0

        for indice, (iid, registro) in enumerate(tarefas, 1):
            gancho = getattr(self.parar, 'antes_processo', None)
            if gancho:
                gancho(registro['processo'])
            try:
                self.verificar()
            except ParadaSolicitada:
                self.evento('fase', 'Interrompido pelo usuário')
                self.log(
                    'Parada solicitada antes de iniciar '
                    'o próximo processo.'
                )
                return

            self.fase = 'início'
            self.acao_atual = ''
            self.tentadas = []
            self.concluidas = []
            self.resultados_acoes = []

            resultado = ''
            erro_linha = False
            precisa_recuperar = False
            interrompido = False

            self.evento('linha', (iid, 'Em execução'))
            self.evento(
                'atual',
                f'{indice}/{len(tarefas)} • {registro["processo"]}',
            )

            try:
                self.verificar()

                if indice == 1 and inicio:
                    self.etapa('abrir Digitalização de Peças')
                    self.clicar('digitalizacao')

                resultado = self.processo(registro, acoes)

            except ParadaSolicitada as exc:
                interrompido = True
                resultado = (
                    f'Interrompido na etapa {self.fase}: {exc}'
                )
                self.log(resultado)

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
                        f'Interrompido na etapa {self.fase}: '
                        'parada de emergência pelo mouse'
                    )
                else:
                    erro_linha = True
                    precisa_recuperar = True
                    motivo = (
                        ' '.join(str(exc).split())
                        or type(exc).__name__
                    )
                    resultado = (
                        f'Erro na etapa {self.fase}: {motivo}'
                    )

                self.log(resultado)

            if erro_linha or interrompido:
                feitas = (
                    ', '.join(
                        NOMES_ACOES[a] for a in self.concluidas
                    )
                    or 'nenhuma'
                )
                pendentes = (
                    ', '.join(
                        NOMES_ACOES[a]
                        for a in acoes
                        if a not in self.concluidas
                    )
                    or 'nenhuma'
                )

                resultado += (
                    ' | Ações concluídas: '
                    + feitas
                    + ' | Não concluídas: '
                    + pendentes
                )

            fase_registro = self.fase
            self.evento('linha', (iid, resultado))

            try:
                gravar_historico(
                    registro,
                    fase_registro,
                    resultado,
                    acoes,
                    self.acao_atual,
                    (
                        'interrompida'
                        if interrompido
                        else 'erro'
                        if erro_linha
                        else 'resumo'
                    ),
                )

            except Exception as exc:
                detalhe = (
                    ' '.join(str(exc).split())
                    or type(exc).__name__
                )

                if not erro_linha and not interrompido:
                    resultado = (
                        'Erro ao gravar histórico após execução: '
                        + detalhe + ' | ' + resultado
                    )
                else:
                    resultado += (
                        ' | Falha no histórico: ' + detalhe
                    )

                erro_linha = True
                self.log('Falha no histórico: ' + detalhe)
                self.evento('linha', (iid, resultado))

            self.evento(
                'progresso', indice / len(tarefas) * 100
            )

            if interrompido:
                self.evento('fase', 'Interrompido pelo usuário')
                return

            if erro_linha:
                falhas += 1
            else:
                concluidos += 1

            if precisa_recuperar and indice < len(tarefas):
                self.log(
                    'O erro foi registrado em Resultado. '
                    'Preparando a tela para o próximo processo.'
                )

                try:
                    self.recuperar_apos_erro()
                except ParadaSolicitada:
                    self.evento(
                        'fase',
                        'Interrompido pelo usuário durante a recuperação',
                    )
                    self.log(
                        'Recuperação interrompida pelo usuário. '
                        'O resultado com o motivo do erro foi mantido.'
                    )
                    return

        self.evento(
            'fase',
            f'Execução encerrada: {concluidos} concluídos; '
            f'{falhas} com erro',
        )
        self.log(
            f'Execução encerrada. {concluidos} concluídos '
            f'e {falhas} com erro. Confira a coluna Resultado.'
        )


class Aplicativo:
    def __init__(self, root):
        self.root = root
        self.eventos = queue.Queue()
        self.parar = threading.Event()
        self.executando = False
        self.registros = {}

        self.planilha = tk.StringVar()
        self.pasta = tk.StringVar()
        self.inicio = tk.BooleanVar(value=True)
        self.acoes_vars = {
            a: tk.BooleanVar(value=True) for a in ACOES
        }

        self.controles = []
        self.excluidas = set()
        self.conferencia = None
        self.planilha_carregada = ''
        self.codigos_manuais = {}
        self.editor_codigo = None
        self.editor_codigo_iid = None

        self.estado = tk.StringVar(value='Aguardando configuração')
        self.atual = tk.StringVar(value='Nenhum processo em execução')
        self.resumo = tk.StringVar(value='Nenhuma planilha carregada')

        root.title(TITULO)
        largura = min(1280, max(850, root.winfo_screenwidth() - 80))
        altura = min(820, max(540, root.winfo_screenheight() - 100))
        root.geometry(f'{largura}x{altura}+20+20')
        root.minsize(850, 540)

        try:
            root.state('zoomed')
        except tk.TclError:
            root.attributes('-zoomed', True)

        root.configure(bg=BG)
        self.tema()

        cabecalho = tk.Frame(root, bg=BLUE)
        cabecalho.pack(side='top', fill='x')

        titulo = tk.Label(
            cabecalho,
            text=TITULO,
            bg=BLUE,
            fg='white',
            font=('Tahoma', 12, 'bold'),
            anchor='w',
            justify='left',
            padx=12,
            pady=10,
        )
        titulo.pack(fill='x')
        cabecalho.bind(
            '<Configure>',
            lambda e: titulo.configure(
                wraplength=max(300, e.width - 30)
            ),
        )

        tk.Label(
            root,
            text='  BETA: selecione as ações desejadas na lateral',
            bg='#353535',
            fg='white',
            font=('Tahoma', 9, 'bold'),
            anchor='w',
            pady=6,
        ).pack(side='top', fill='x')

        rodape = ttk.Frame(root, padding=(10, 7))
        rodape.pack(side='bottom', fill='x')
        ttk.Separator(rodape).pack(fill='x', pady=(0, 6))

        botoes = ttk.Frame(rodape)
        botoes.pack(fill='x')

        self.btn_individual = ttk.Button(
            botoes,
            text='Iniciar selecionado',
            command=lambda: self.iniciar(False),
            style='Primary.TButton',
        )
        self.btn_individual.pack(side='left')

        self.btn_lote = ttk.Button(
            botoes,
            text='Iniciar lote',
            command=lambda: self.iniciar(True),
            style='Primary.TButton',
        )
        self.btn_lote.pack(side='left', padx=8)

        self.btn_parar = ttk.Button(
            botoes,
            text='Parar',
            command=self.solicitar_parada,
            style='Stop.TButton',
        )
        self.btn_parar.pack(side='left')

        ttk.Label(
            rodape,
            textvariable=self.estado,
            style='Status.TLabel',
        ).pack(anchor='w', pady=(6, 0))

        ttk.Label(
            rodape,
            textvariable=self.atual,
        ).pack(anchor='w', pady=2)

        self.progresso = ttk.Progressbar(rodape, maximum=100)
        self.progresso.pack(fill='x', pady=4)

        principal = ttk.Frame(root, padding=8)
        principal.pack(fill='both', expand=True)
        principal.columnconfigure(0, minsize=290)
        principal.columnconfigure(1, weight=1)
        principal.rowconfigure(0, weight=1)

        lateral = ttk.Frame(principal, padding=(0, 0, 8, 0))
        lateral.grid(row=0, column=0, sticky='nsew')

        canvas = tk.Canvas(
            lateral,
            bg=BG,
            highlightthickness=0,
            width=280,
        )
        sy = ttk.Scrollbar(
            lateral,
            orient='vertical',
            command=canvas.yview,
        )
        sy.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)
        canvas.configure(yscrollcommand=sy.set)

        config = ttk.Frame(canvas, padding=8)
        item = canvas.create_window(
            (0, 0), window=config, anchor='nw'
        )
        config.bind(
            '<Configure>',
            lambda e: canvas.configure(
                scrollregion=canvas.bbox('all')
            ),
        )
        canvas.bind(
            '<Configure>',
            lambda e: canvas.itemconfigure(item, width=e.width),
        )

        ttk.Label(
            config,
            text='Configurações da execução',
            font=('Tahoma', 9, 'bold'),
            foreground=BLUE,
        ).pack(anchor='w', pady=(0, 12))

        ttk.Label(
            config,
            text='Ações da execução',
            font=('Tahoma', 9, 'bold'),
            foreground=BLUE,
        ).pack(anchor='w', pady=(4, 5))

        for numero, acao in enumerate(ACOES, 1):
            caixa = ttk.Checkbutton(
                config,
                text=f'{numero}. ' + NOMES_ACOES[acao],
                variable=self.acoes_vars[acao],
                command=self.atualizar_opcoes,
            )
            caixa.pack(anchor='w', pady=4)
            self.controles.append(caixa)

        ttk.Label(
            config,
            text=(
                'A ordem é sempre 1 → 2 → 3.\n'
                'Marque apenas as ações desejadas.'
            ),
            justify='left',
        ).pack(anchor='w', pady=(4, 8))

        for texto, var, diretorio in [
            ('Planilha Excel', self.planilha, False),
            ('Pasta PDFs (somente para juntada)', self.pasta, True),
        ]:
            ttk.Label(config, text=texto).pack(
                anchor='w', pady=(5, 3)
            )
            entrada = ttk.Entry(config, textvariable=var)
            entrada.pack(fill='x')

            botao = ttk.Button(
                config,
                text='Selecionar...',
                command=lambda v=var, d=diretorio: self.selecionar(v, d),
            )
            botao.pack(anchor='e', pady=(4, 10))

            self.controles.extend((entrada, botao))
            if diretorio:
                self.entrada_pasta = entrada
                self.botao_pasta = botao

        ttk.Separator(config).pack(fill='x', pady=8)

        caixa_inicio = ttk.Checkbutton(
            config,
            text='Abrir Digitalização de Peças ao iniciar',
            variable=self.inicio,
        )
        caixa_inicio.pack(anchor='w', pady=8)
        self.controles.append(caixa_inicio)

        for texto, comando in [
            ('Conferir planilha e ações', self.conferir),
            ('Calibrar imagens', self.calibrar),
        ]:
            botao = ttk.Button(
                config, text=texto, command=comando
            )
            botao.pack(fill='x', pady=4)
            self.controles.append(botao)

        ttk.Separator(config).pack(fill='x', pady=12)

        ttk.Label(
            config,
            text='Códigos dos documentos',
            font=('Tahoma', 9, 'bold'),
        ).pack(anchor='w')

        ttk.Label(
            config,
            text=(
                'Padrões: NEGATIVO / IRRISÓRIO / SEM RELACIONAMENTO 938; PARCIAL / INTEGRAL 939.\n'
                'Para alterar: dê dois cliques na célula Código '
                'e pressione Enter.'
            ),
            wraplength=245,
            justify='left',
        ).pack(anchor='w', pady=6)

        ttk.Label(
            config,
            text=(
                'Sem Juntar PDF, basta a coluna Processo.\n'
                'O histórico protege contra repetir a juntada; '
                'sigilo e liberação podem ser conferidos depois.'
            ),
            wraplength=245,
            justify='left',
        ).pack(anchor='w', pady=8)

        def rolar_lateral(e):
            if canvas.yview() == (0.0, 1.0):
                return

            px, py = root.winfo_pointerxy()
            if not (
                canvas.winfo_rootx()
                <= px
                < canvas.winfo_rootx() + canvas.winfo_width()
                and canvas.winfo_rooty()
                <= py
                < canvas.winfo_rooty() + canvas.winfo_height()
            ):
                return

            numero = getattr(e, 'num', None)
            delta = getattr(e, 'delta', 0)
            passo = -3 if numero == 4 or delta > 0 else 3
            canvas.yview_scroll(passo, 'units')
            return 'break'

        root.bind('<MouseWheel>', rolar_lateral)
        root.bind('<Button-4>', rolar_lateral)
        root.bind('<Button-5>', rolar_lateral)

        self.abas = ttk.Notebook(principal)
        self.abas.grid(row=0, column=1, sticky='nsew')

        processos = ttk.Frame(self.abas, padding=6)
        self.aba_historico = ttk.Frame(self.abas, padding=6)
        self.abas.add(processos, text='Processos')
        self.abas.add(
            self.aba_historico,
            text='Histórico da execução',
        )

        processos.columnconfigure(0, weight=1)
        processos.rowconfigure(1, weight=1)

        barra_processos = ttk.Frame(processos)
        barra_processos.grid(
            row=0, column=0, sticky='ew', pady=(2, 8)
        )
        ttk.Label(
            barra_processos, textvariable=self.resumo
        ).pack(side='left')

        self.btn_excluir = ttk.Button(
            barra_processos,
            text='Excluir selecionadas',
            command=self.excluir_selecionados,
        )
        self.btn_excluir.pack(side='right', padx=(8, 0))

        tabela_area = ttk.Frame(processos)
        tabela_area.grid(row=1, column=0, sticky='nsew')
        tabela_area.columnconfigure(0, weight=1)
        tabela_area.rowconfigure(0, weight=1)

        self.tabela = ttk.Treeview(
            tabela_area,
            columns=('processo', 'status', 'codigo', 'resultado'),
            show='headings',
            selectmode='extended',
        )

        for chave, texto, tamanho in [
            ('processo', 'Processo', 240),
            ('status', 'Status', 100),
            ('codigo', 'Código', 65),
            ('resultado', 'Resultado', 360),
        ]:
            self.tabela.heading(chave, text=texto)
            self.tabela.column(
                chave,
                width=tamanho,
                minwidth=60,
                stretch=chave == 'resultado',
            )

        sy = ttk.Scrollbar(
            tabela_area,
            orient='vertical',
            command=self.tabela.yview,
        )
        sx = ttk.Scrollbar(
            tabela_area,
            orient='horizontal',
            command=self.tabela.xview,
        )
        self.tabela.configure(
            yscrollcommand=sy.set,
            xscrollcommand=sx.set,
        )
        self.tabela.grid(row=0, column=0, sticky='nsew')
        sy.grid(row=0, column=1, sticky='ns')
        sx.grid(row=1, column=0, sticky='ew')

        self.tabela.tag_configure('erro', foreground='#b3261e')
        self.tabela.tag_configure('feito', foreground='#176332')
        self.tabela.bind('<Delete>', self.excluir_selecionados)
        self.tabela.bind('<Double-1>', self.editar_codigo)
        self.tabela.bind('<F2>', lambda e: self.editar_codigo())

        self.menu_processos = tk.Menu(root, tearoff=0)
        self.menu_processos.add_command(
            label='Editar código da linha',
            command=self.editar_codigo,
        )
        self.menu_processos.add_command(
            label='Excluir linhas selecionadas',
            command=self.excluir_selecionados,
        )
        self.tabela.bind('<Button-3>', self.abrir_menu_processos)

        self.aba_historico.columnconfigure(0, weight=1)
        self.aba_historico.rowconfigure(0, weight=1)

        self.log = tk.Text(
            self.aba_historico,
            bg='white',
            fg=TEXT,
            relief='sunken',
            bd=1,
            font=('Tahoma', 9),
            state='disabled',
            wrap='word',
            padx=8,
            pady=8,
        )
        scroll_log = ttk.Scrollbar(
            self.aba_historico,
            orient='vertical',
            command=self.log.yview,
        )
        self.log.configure(yscrollcommand=scroll_log.set)
        self.log.grid(row=0, column=0, sticky='nsew')
        scroll_log.grid(row=0, column=1, sticky='ns')

        root.protocol('WM_DELETE_WINDOW', self.fechar)
        self.planilha.trace_add(
            'write', lambda *args: self.atualizar_opcoes()
        )
        self.pasta.trace_add(
            'write', lambda *args: self.atualizar_opcoes()
        )

        self.atualizar_opcoes()
        root.after(100, self.poll)

    def opcoes_execucao(self):
        return normalizar_acoes(
            a for a in ACOES if self.acoes_vars[a].get()
        )

    def assinatura_conferencia(self, acoes=None):
        acoes = (
            self.opcoes_execucao()
            if acoes is None
            else normalizar_acoes(acoes)
        )
        caminho = Path(self.planilha.get()).resolve()
        dados = caminho.stat()

        return (
            str(caminho),
            dados.st_mtime_ns,
            dados.st_size,
            self.pasta.get().strip() if 'juntada' in acoes else '',
            acoes,
        )

    def atualizar_opcoes(self):
        if self.executando:
            return

        self.cancelar_edicao_codigo()
        self.conferencia = None
        self.estado.set(
            'Escolha as ações e clique em Conferir planilha e ações'
        )
        self.definir_executando(False)

    def definir_executando(self, ativo):
        if ativo:
            self.cancelar_edicao_codigo()

        self.executando = ativo
        for controle in self.controles:
            controle.configure(
                state='disabled' if ativo else 'normal'
            )

        if not ativo and not self.acoes_vars['juntada'].get():
            self.entrada_pasta.configure(state='disabled')
            self.botao_pasta.configure(state='disabled')

        estado = (
            'normal'
            if not ativo and self.conferencia is not None
            else 'disabled'
        )
        self.btn_individual.configure(state=estado)
        self.btn_lote.configure(state=estado)
        self.btn_excluir.configure(
            state='disabled' if ativo else 'normal'
        )

    def mostrar_historico(self):
        self.abas.select(self.aba_historico)

    def tema(self):
        s = ttk.Style(self.root)
        s.theme_use('clam')

        s.configure(
            '.',
            background=BG,
            foreground=TEXT,
            font=('Tahoma', 9),
        )
        s.configure('TFrame', background=BG)
        s.configure('TLabel', background=BG, foreground=TEXT)
        s.configure(
            'TEntry',
            fieldbackground='white',
            foreground=TEXT,
            insertcolor=TEXT,
            padding=4,
        )
        s.configure(
            'TButton',
            background='#efefef',
            foreground=TEXT,
            padding=(10, 6),
            bordercolor='#9b9b9b',
        )
        s.map(
            'TButton',
            background=[('active', '#dcecf7')],
            foreground=[('disabled', '#888888')],
        )
        s.configure(
            'Primary.TButton',
            background=BLUE,
            foreground='white',
            font=('Tahoma', 9, 'bold'),
        )
        s.map(
            'Primary.TButton',
            background=[('active', '#1475b8')],
        )
        s.configure(
            'Stop.TButton',
            background='#efefef',
            foreground='#9b2525',
        )
        s.map(
            'Stop.TButton',
            background=[('active', '#f5dddd')],
        )
        s.configure(
            'TCheckbutton', background=BG, foreground=TEXT
        )
        s.map(
            'TCheckbutton',
            background=[('active', BG)],
            indicatorbackground=[
                ('selected', BLUE),
                ('!selected', 'white'),
            ],
        )
        s.configure(
            'Treeview',
            background='white',
            fieldbackground='white',
            foreground=TEXT,
            rowheight=26,
            bordercolor='#b0b0b0',
        )
        s.configure(
            'Treeview.Heading',
            background='#efefef',
            foreground=TEXT,
            font=('Tahoma', 9),
            padding=5,
        )
        s.map(
            'Treeview',
            background=[('selected', '#c8dff0')],
            foreground=[('selected', '#123c5b')],
        )
        s.configure(
            'TNotebook',
            background=BG,
            bordercolor='#b0b0b0',
        )
        s.configure(
            'TNotebook.Tab',
            background='#e9e9e9',
            foreground=TEXT,
            padding=(14, 6),
        )
        s.map(
            'TNotebook.Tab',
            background=[('selected', '#f5f5f5')],
            foreground=[('selected', BLUE)],
        )
        s.configure(
            'Horizontal.TProgressbar',
            background=BLUE,
            troughcolor='#ececec',
            borderwidth=0,
        )
        s.configure(
            'Status.TLabel',
            background=BG,
            foreground=BLUE,
            font=('Tahoma', 9, 'bold'),
        )

    def evento(self, tipo, dados):
        self.eventos.put((tipo, dados))

    def poll(self):
        while True:
            try:
                tipo, dados = self.eventos.get_nowait()
            except queue.Empty:
                break

            if tipo == 'log':
                self.log.configure(state='normal')
                self.log.insert(
                    'end',
                    time.strftime('%H:%M:%S') + ' > ' + dados + '\n',
                )
                self.log.see('end')
                self.log.configure(state='disabled')

            elif tipo == 'linha':
                iid, texto = dados
                self.tabela.set(iid, 'resultado', texto)
                self.registros[iid]['resultado'] = texto
                self.registros[iid]['tentado'] = True

                tags = (
                    ('erro',)
                    if texto.startswith(('Erro', 'Interrompido'))
                    else ('feito',)
                    if texto.startswith('Concluído')
                    else ()
                )
                self.tabela.item(iid, tags=tags)
                self.tabela.see(iid)

            elif tipo == 'fase':
                self.estado.set(dados)
                if dados.startswith('Interrompido'):
                    self.mostrar_historico()

            elif tipo == 'atual':
                self.atual.set(dados)

            elif tipo == 'progresso':
                self.progresso['value'] = dados

            elif tipo == 'fim':
                self.definir_executando(False)
                self.root.deiconify()

        self.root.after(100, self.poll)

    def solicitar_parada(self):
        self.parar.set()
        if self.executando:
            self.estado.set('Parada solicitada...')

    def fechar(self):
        if self.executando:
            self.solicitar_parada()
            messagebox.showinfo(
                'Interrompendo',
                'Aguarde o encerramento antes de fechar.',
            )
        else:
            self.root.destroy()

    def selecionar(self, var, diretorio):
        if self.executando:
            return

        caminho = (
            filedialog.askdirectory()
            if diretorio
            else filedialog.askopenfilename(
                filetypes=[('Excel', '*.xlsx')]
            )
        )
        if caminho:
            var.set(caminho)

    def conferir(self):
        if self.executando or not self.salvar_edicao_codigo():
            return

        try:
            acoes = self.opcoes_execucao()
            registros = ler_planilha(
                self.planilha.get(),
                self.pasta.get(),
                acoes,
            )
            assinatura = self.assinatura_conferencia(acoes)

            if self.planilha_carregada != assinatura[0]:
                self.excluidas.clear()
                self.codigos_manuais.clear()

            anteriores = {
                (r['linha'], digitos(r['processo'])): r.get('resultado')
                for r in self.registros.values()
                if r.get('tentado')
            }

            self.tabela.delete(*self.tabela.get_children())
            self.registros.clear()

            for r in registros:
                chave = r['linha'], digitos(r['processo'])
                if chave in self.excluidas:
                    continue

                if 'juntada' in acoes and chave in self.codigos_manuais:
                    r['codigo'] = self.codigos_manuais[chave]

                anterior = (
                    anteriores.get(chave)
                    if self.planilha_carregada == assinatura[0]
                    else None
                )

                texto = (
                    r['erro']
                    or anterior
                    or 'Pronto para as ações selecionadas'
                )
                r['tentado'] = bool(anterior)
                r['resultado'] = anterior or ''

                iid = self.tabela.insert(
                    '',
                    'end',
                    values=(
                        r['processo'],
                        r['status'],
                        r['codigo'],
                        texto,
                    ),
                    tags=(
                        ('erro',)
                        if r['erro'] or texto.startswith(
                            ('Erro', 'Interrompido')
                        )
                        else ()
                    ),
                )
                self.registros[iid] = r

            self.conferencia = assinatura
            self.planilha_carregada = assinatura[0]
            self.definir_executando(False)
            self.estado.set(
                'Conferido: ' + descrever_acoes(acoes)
            )
            self.atualizar_resumo()
            self.progresso['value'] = 0
            self.evento(
                'log',
                f'{len(self.registros)} linhas conferidas para: '
                + descrever_acoes(acoes),
            )

        except Exception as exc:
            self.conferencia = None
            self.definir_executando(False)
            messagebox.showerror('Conferência', str(exc))

    def atualizar_resumo(self):
        registros = list(self.registros.values())
        validos = sum(not r['erro'] for r in registros)
        self.resumo.set(
            f'{len(registros)} processos | {validos} válidos | '
            f'{len(registros) - validos} com pendências'
        )

    def excluir_selecionados(self, event=None):
        if self.executando:
            return 'break'

        self.cancelar_edicao_codigo()
        ids = tuple(self.tabela.selection())
        if not ids:
            return 'break'

        for iid in ids:
            r = self.registros[iid]
            self.excluidas.add((
                r['linha'], digitos(r['processo'])
            ))

        self.tabela.delete(*ids)
        for iid in ids:
            self.registros.pop(iid, None)

        self.atualizar_resumo()
        self.estado.set(
            f'{len(ids)} linha(s) removida(s) da lista'
        )
        self.evento(
            'log',
            f'{len(ids)} linha(s) excluída(s) '
            'apenas da lista do robô.',
        )
        return 'break'

    def cancelar_edicao_codigo(self, event=None):
        editor = getattr(self, 'editor_codigo', None)
        self.editor_codigo = None
        self.editor_codigo_iid = None
        if editor is not None:
            editor.destroy()
        return 'break'

    def salvar_edicao_codigo(self, event=None):
        editor = getattr(self, 'editor_codigo', None)
        if editor is None:
            return True

        iid = self.editor_codigo_iid

        try:
            codigo = validar_codigo(editor.get())
        except ValueError as exc:
            messagebox.showerror(
                'Código inválido', str(exc), parent=self.root
            )
            editor.focus_set()
            return False

        r = self.registros[iid]
        r['codigo'] = codigo
        self.codigos_manuais[
            r['linha'], digitos(r['processo'])
        ] = codigo

        self.tabela.set(iid, 'codigo', codigo)
        self.cancelar_edicao_codigo()
        self.estado.set(
            'Código atualizado para '
            + codigo
            + '; a alteração vale nesta sessão'
        )
        self.evento(
            'log',
            'Código manual '
            + codigo
            + ' para o processo '
            + r['processo'],
        )
        return True

    def editar_codigo(self, event=None):
        if self.executando or not self.salvar_edicao_codigo():
            return 'break'

        if event is not None:
            if (
                self.tabela.identify_region(event.x, event.y) != 'cell'
                or self.tabela.identify_column(event.x) != '#3'
            ):
                return
            iid = self.tabela.identify_row(event.y)
        else:
            selecionadas = self.tabela.selection()
            iid = (
                self.tabela.focus()
                or (selecionadas[0] if selecionadas else '')
            )

        if not iid or iid not in self.registros:
            return 'break'

        if not self.acoes_vars['juntada'].get():
            messagebox.showinfo(
                'Código',
                'O código é utilizado pela ação Juntar PDF. '
                'Marque essa ação e confira a planilha para editar.',
                parent=self.root,
            )
            return 'break'

        self.tabela.selection_set(iid)
        self.tabela.focus(iid)
        self.tabela.see(iid)
        self.tabela.update_idletasks()

        caixa = self.tabela.bbox(iid, 'codigo')
        if not caixa:
            return 'break'

        x, y, w, h = caixa
        editor = ttk.Entry(self.tabela)
        editor.insert(0, self.registros[iid]['codigo'])
        editor.place(x=x, y=y, width=w, height=h)

        self.editor_codigo = editor
        self.editor_codigo_iid = iid

        def confirmar(event=None):
            if self.salvar_edicao_codigo():
                self.tabela.focus_set()
            return 'break'

        editor.bind('<Return>', confirmar)
        editor.bind('<Tab>', confirmar)
        editor.bind('<Escape>', self.cancelar_edicao_codigo)
        editor.select_range(0, 'end')
        editor.focus_set()
        return 'break'

    def abrir_menu_processos(self, event):
        if self.executando:
            return 'break'

        iid = self.tabela.identify_row(event.y)
        if not iid:
            return 'break'

        if iid not in self.tabela.selection():
            self.tabela.selection_set(iid)

        self.tabela.focus(iid)
        try:
            self.menu_processos.tk_popup(
                event.x_root, event.y_root
            )
        finally:
            self.menu_processos.grab_release()

        return 'break'

    def calibrar(self):
        if self.executando:
            return

        top = tk.Toplevel(self.root)
        top.title('Calibração e validação • SISBAJUD')
        top.configure(bg=BG)
        top.labels_referencias = {}

        largura = min(900, max(320, top.winfo_screenwidth() - 80))
        altura = min(700, max(300, top.winfo_screenheight() - 120))
        top.geometry(f'{largura}x{altura}+25+25')
        top.minsize(min(500, largura), min(300, altura))

        ttk.Label(
            top,
            text=(
                'Role a lista pela barra lateral, '
                'roda do mouse ou Page Down.'
            ),
            foreground=BLUE,
        ).pack(anchor='w', padx=15, pady=10)

        area = ttk.Frame(top)
        area.pack(
            fill='both', expand=True,
            padx=10, pady=(0, 10),
        )

        canvas = tk.Canvas(
            area, bg=BG, highlightthickness=0
        )
        barra = ttk.Scrollbar(
            area, orient='vertical', command=canvas.yview
        )
        barra.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)
        canvas.configure(yscrollcommand=barra.set)

        conteudo = ttk.Frame(canvas)
        janela_conteudo = canvas.create_window(
            (0, 0), window=conteudo, anchor='nw'
        )
        conteudo.bind(
            '<Configure>',
            lambda e: canvas.configure(
                scrollregion=canvas.bbox('all')
            ),
        )

        descricoes = []

        def redimensionar(event):
            canvas.itemconfigure(
                janela_conteudo, width=event.width
            )
            for label in descricoes:
                label.configure(
                    wraplength=max(100, event.width - 170)
                )
            instrucoes.configure(
                wraplength=max(100, event.width - 30)
            )

        canvas.bind('<Configure>', redimensionar)

        instrucoes = ttk.Label(
            conteudo,
            justify='left',
            text=(
                'Clique em CAPTURAR e volte ao SAJ em até 4 segundos.\n'
                'Arraste um recorte pequeno. Esc cancela.\n'
                'NOVO Processo: capture SOMENTE a palavra Processo.\n'
                'Não inclua setas, ícones, cursor, borda nem a caixa abaixo.\n'
                'O robô clicará na caixa abaixo do texto, '
                'com ou sem borda azul.\n'
                'Código: rótulo acima + filtro vazio abaixo.\n'
                'Caixas: capture somente o quadradinho, nos dois estados.\n'
                'Liberação: capture o ícone habilitado '
                'depois de marcar a caixa.\n'
                'Cabeçalho: capture o texto completo '
                'Peças aguardando liberação.\n'
                'Sigilo: capture o texto Exibir em ordem cronológica '
                'da lista superior.\n'
                'Sigilo: o grupo será aberto com um clique '
                'no próprio texto Peças sigilosas.\n'
                'NOVO: capture somente a palavra Decisão '
                'na primeira linha abaixo do grupo.\n'
                'Deixe uma pequena margem à direita e não inclua '
                'o ícone, o grupo ou páginas.\n'
                'Depois clique na Decisão e capture somente '
                'a mesma palavra com o fundo azul.\n'
                'Cadeado: capture somente o botão ATIVO escuro '
                'da barra à direita da lista superior, '
                'com sua pequena seta.\n'
                'Não capture o cadeado da linha Decisão '
                'ou o cadeado cinza desativado.\n'
                'Capture a opção Remover sigilo com o menu aberto.\n'
                'Use Validar imagens das ações selecionadas '
                'antes de iniciar.'
            ),
        )
        instrucoes.pack(fill='x', padx=12, pady=15)

        for chave, descricao in ALVOS.items():
            bar = ttk.Frame(conteudo)
            bar.pack(fill='x', padx=12, pady=7)
            bar.columnconfigure(0, weight=1)

            label = ttk.Label(
                bar,
                justify='left',
                text=descricao + (
                    ' ✓' if referencia_valida(chave)
                    else ' — capturar'
                ),
                wraplength=500,
            )
            label.grid(
                row=0, column=0,
                sticky='w', padx=(0, 12),
            )

            descricoes.append(label)
            top.labels_referencias[chave] = label

            ttk.Button(
                bar,
                text='CAPTURAR',
                command=lambda k=chave: self.capturar(k, top),
            ).grid(row=0, column=1, sticky='e')

        def validar_todas():
            try:
                chaves = imagens_necessarias(
                    self.opcoes_execucao(),
                    self.inicio.get(),
                )
                erros = validar_referencias(chaves)
            except Exception as exc:
                messagebox.showerror(
                    'Validação', str(exc), parent=top
                )
                return

            for chave, label in top.labels_referencias.items():
                label.configure(
                    text=ALVOS[chave] + (
                        ' ✓' if referencia_valida(chave)
                        else ' — capturar'
                    )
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
                    'As imagens das ações selecionadas estão válidas.',
                    parent=top,
                )

        ttk.Button(
            conteudo,
            text='Validar imagens das ações selecionadas',
            command=validar_todas,
        ).pack(anchor='w', padx=12, pady=15)

        ttk.Label(
            conteudo,
            text='Fim da lista de calibração.',
            foreground=BLUE,
        ).pack(anchor='w', padx=12, pady=18)

        def rolar(event):
            if canvas.yview() == (0.0, 1.0):
                return 'break'

            if getattr(event, 'num', None) == 4:
                passo = -3
            elif getattr(event, 'num', None) == 5:
                passo = 3
            else:
                delta = getattr(event, 'delta', 0)
                if not delta:
                    return
                passo = (
                    -max(1, round(abs(delta) / 120))
                    * (1 if delta > 0 else -1)
                )

            canvas.yview_scroll(passo, 'units')
            return 'break'

        top.bind('<MouseWheel>', rolar)
        top.bind('<Button-4>', rolar)
        top.bind('<Button-5>', rolar)

        def navegar(event):
            if event.keysym == 'Home':
                canvas.yview_moveto(0)
            elif event.keysym == 'End':
                canvas.yview_moveto(1)
            else:
                canvas.yview_scroll(
                    -1 if event.keysym == 'Prior' else 1,
                    'pages',
                )
            return 'break'

        for tecla in ('Prior', 'Next', 'Home', 'End'):
            top.bind('<' + tecla + '>', navegar)

        top.focus_set()

    def capturar(self, chave, top):
        try:
            import pyautogui as pg
            from PIL import ImageTk
        except ImportError as exc:
            messagebox.showerror('Dependências', str(exc))
            return

        top.withdraw()
        self.root.withdraw()

        def restaurar():
            self.root.deiconify()
            top.deiconify()

            label = getattr(
                top, 'labels_referencias', {}
            ).get(chave)

            if label is not None:
                label.configure(
                    text=ALVOS[chave] + (
                        ' ✓' if referencia_valida(chave)
                        else ' — capturar'
                    )
                )

        def foto():
            try:
                imagem = pg.screenshot()
                overlay = tk.Toplevel(self.root)
                overlay.overrideredirect(True)
                overlay.geometry(
                    f'{imagem.width}x{imagem.height}+0+0'
                )

                canvas = tk.Canvas(
                    overlay,
                    cursor='crosshair',
                    highlightthickness=0,
                )
                canvas.pack(fill='both', expand=True)
                canvas.foto = ImageTk.PhotoImage(imagem)
                canvas.create_image(
                    0, 0, image=canvas.foto, anchor='nw'
                )

            except Exception as exc:
                restaurar()
                messagebox.showerror('Captura', str(exc))
                return

            inicio = []
            retangulo = []

            def fechar(event=None):
                overlay.destroy()
                restaurar()

            def baixo(event):
                inicio[:] = [event.x, event.y]
                retangulo[:] = [
                    canvas.create_rectangle(
                        event.x, event.y,
                        event.x, event.y,
                        outline='red', width=2,
                    )
                ]

            def mover(event):
                if retangulo:
                    canvas.coords(
                        retangulo[0],
                        *inicio,
                        event.x,
                        event.y,
                    )

            def soltar(event):
                if not inicio:
                    return

                x1, x2 = sorted([inicio[0], event.x])
                y1, y2 = sorted([inicio[1], event.y])

                try:
                    if x2 - x1 > 6 and y2 - y1 > 6:
                        IMAGENS.mkdir(exist_ok=True)
                        imagem.crop(
                            (x1, y1, x2, y2)
                        ).save(IMAGENS / (chave + '.png'))

                        self.evento(
                            'log',
                            'Imagem capturada: ' + ALVOS[chave],
                        )

                except Exception as exc:
                    messagebox.showerror('Captura', str(exc))
                finally:
                    fechar()

            canvas.bind('<ButtonPress-1>', baixo)
            canvas.bind('<B1-Motion>', mover)
            canvas.bind('<ButtonRelease-1>', soltar)
            overlay.bind('<Escape>', fechar)
            overlay.focus_force()

        self.root.after(4000, foto)

    def iniciar(self, lote):
        if self.executando or not self.salvar_edicao_codigo():
            return

        try:
            acoes = self.opcoes_execucao()

            if self.conferencia != self.assinatura_conferencia(acoes):
                raise ValueError(
                    'As ações, a planilha ou a pasta mudaram. '
                    'Clique em Conferir planilha e ações novamente.'
                )

            import pyautogui
            import pyperclip
            import cv2
            import pywinauto

            anteriores = (
                ler_historico()
                if 'juntada' in acoes else set()
            )
            tarefas = []
            ids = (
                self.tabela.get_children()
                if lote else self.tabela.selection()
            )

            if not lote and len(ids) != 1:
                raise ValueError('Selecione exatamente um processo.')

            for iid in ids:
                r = self.registros[iid]

                if r['erro']:
                    if not lote:
                        raise ValueError(r['erro'])
                    continue

                if (
                    'juntada' in acoes
                    and digitos(r['processo']) in anteriores
                ):
                    if lote:
                        self.tabela.set(
                            iid,
                            'resultado',
                            'Juntada já tentada no histórico — '
                            'revisar; nenhuma ação iniciada',
                        )
                        continue

                    if not messagebox.askyesno(
                        'Juntada já tentada',
                        'Há uma tentativa anterior de juntada '
                        'deste processo no histórico beta ou anterior. '
                        'Confira o SAJ para evitar PDF duplicado. '
                        'Deseja executar novamente as ações selecionadas?',
                    ):
                        return

                if 'juntada' in acoes:
                    validar_codigo(r['codigo'])

                tarefas.append((iid, dict(r)))

            if not tarefas:
                raise ValueError(
                    'Não há processos pendentes elegíveis.'
                )

            necessarios = imagens_necessarias(
                acoes, self.inicio.get()
            )
            erros_imagens = validar_referencias(necessarios)

            if erros_imagens:
                raise ValueError(
                    'Calibre ou substitua estas imagens '
                    'antes de iniciar:\n\n'
                    + '\n\n'.join(erros_imagens)
                )

        except Exception as exc:
            messagebox.showerror('Preparação', str(exc))
            return

        self.definir_executando(True)
        self.parar.clear()
        self.progresso['value'] = 0
        self.estado.set('Preparando execução')

        inicio = self.inicio.get()
        self.root.iconify()

        def trabalho():
            try:
                Motor(
                    self.parar, self.evento
                ).executar(
                    tarefas, acoes, inicio
                )
            except Exception as exc:
                self.evento('fase', 'Execução interrompida')
                self.evento('log', str(exc))
            finally:
                self.evento('fim', None)

        threading.Thread(
            target=trabalho, daemon=True
        ).start()


if __name__ == '__main__':
    janela = tk.Tk()
    Aplicativo(janela)
    janela.mainloop()