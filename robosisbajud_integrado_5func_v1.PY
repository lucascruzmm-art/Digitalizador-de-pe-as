import ast
import importlib.util
import sys
import re
import time
import queue
import threading
from pathlib import Path
import tkinter as tk
BASE = Path(__file__).resolve().parent
ARQUIVO_PRINCIPAL = 'robo_sisbajud_v9.py'
ARQUIVO_OBSERVACAO = 'robo_observacao_v12.py'
ARQUIVO_TRANSICAO = 'robo_transicao_fila_v1.py'
TITULO = 'Robô Sisbajud TJSP - Integrado - Versão 1.3.28'
DIGITAIS = ('juntada', 'peticoes', 'sigilo', 'liberacao')
ACOES_AUTOS = ('peticoes', 'sigilo', 'liberacao')
CONSULTA_FLUXO = {'obs_fluxo', 'obs_pesquisar', 'obs_pesquisar_ativa', 'obs_processo', 'obs_nova', 'obs_rodape', 'obs_linha_resultado'}
ACOES = ('transicao',) + DIGITAIS + ('observacao',)
TEMPO_BUSCA_PENDENCIAS_INTEGRADO = 2
NAVEGACAO = {'obs_titulo_digital': 'INTEGRAÇÃO: somente o título Digitalização de Peças Processuais da janela do SAJ, sem número do processo', 'obs_fechar_digital': 'INTEGRAÇÃO: X da janela Digitalização de Peças, na mesma barra do título; não capture o X que encerra todo o SAJ'}

def selecionar_campo_sem_ctrl_a(pg, multilinha=False):
    if multilinha:
        pg.hotkey('ctrl', 'home')
        pg.hotkey('ctrl', 'shift', 'end')
    else:
        pg.press('home')
        pg.keyDown('shift')
        try:
            pg.press('end')
        finally:
            pg.keyUp('shift')

class RetirarAtalhoCtrlA(ast.NodeTransformer):

    def __init__(self):
        self.funcoes = []
        self.alteracoes = 0

    def visit_FunctionDef(self, node):
        self.funcoes.append(node.name)
        self.generic_visit(node)
        self.funcoes.pop()
        return node

    def visit_Call(self, node):
        self.generic_visit(node)
        if not isinstance(node.func, ast.Attribute) or node.func.attr != 'hotkey':
            return node
        teclas = [str(a.value).lower() for a in node.args if isinstance(a, ast.Constant)]
        if not ('a' in teclas and any((t in ('ctrl', 'control', 'ctrlleft', 'ctrlright') for t in teclas))):
            return node
        multilinha = bool(self.funcoes and self.funcoes[-1] == 'preencher_observacao')
        novo = ast.Call(func=ast.Name(id='_selecionar_sem_ctrl_a', ctx=ast.Load()), args=[node.func.value, ast.Constant(value=multilinha)], keywords=[])
        self.alteracoes += 1
        return ast.copy_location(novo, node)

class TecladoProtegido:

    def __init__(self, original):
        self.original = original
        self.controles_pressionados = set()

    def __getattr__(self, nome):
        return getattr(self.original, nome)

    def conferir(self, teclas):
        nomes = {str(t).lower() for t in teclas}
        controles = {'ctrl', 'control', 'ctrlleft', 'ctrlright'}
        if 'a' in nomes and (nomes.intersection(controles) or self.controles_pressionados):
            raise RuntimeError('Ctrl+A bloqueado pelo robô. Nenhum Ctrl+A foi enviado ao SAJ.')

    def hotkey(self, *teclas, **opcoes):
        self.conferir(teclas)
        return self.original.hotkey(*teclas, **opcoes)

    def keyDown(self, tecla, *args, **opcoes):
        self.conferir([tecla])
        resultado = self.original.keyDown(tecla, *args, **opcoes)
        if str(tecla).lower() in ('ctrl', 'control', 'ctrlleft', 'ctrlright'):
            self.controles_pressionados.add(str(tecla).lower())
        return resultado

    def keyUp(self, tecla, *args, **opcoes):
        try:
            return self.original.keyUp(tecla, *args, **opcoes)
        finally:
            self.controles_pressionados.discard(str(tecla).lower())

    def press(self, teclas, *args, **opcoes):
        self.conferir([teclas] if isinstance(teclas, str) else teclas)
        return self.original.press(teclas, *args, **opcoes)

    def write(self, texto, *args, **opcoes):
        self.conferir(list(texto))
        return self.original.write(texto, *args, **opcoes)
    typewrite = write

def carregar_modulo(nome, arquivo):
    caminho = BASE / arquivo
    if not caminho.is_file():
        raise FileNotFoundError(f'Falta o arquivo aprovado {arquivo}.\nColoque os três códigos aprovados e este integrado na mesma pasta.')
    spec = importlib.util.spec_from_file_location(nome, caminho)
    if spec is None or spec.loader is None:
        raise RuntimeError('Não foi possível carregar ' + arquivo)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nome] = modulo
    try:
        arvore = ast.parse(caminho.read_text(encoding='utf-8-sig'), filename=str(caminho))
        ajuste = RetirarAtalhoCtrlA()
        arvore = ajuste.visit(arvore)
        ast.fix_missing_locations(arvore)
        modulo.__dict__['_selecionar_sem_ctrl_a'] = selecionar_campo_sem_ctrl_a
        exec(compile(arvore, str(caminho), 'exec'), modulo.__dict__)
        modulo.__dict__['_atalhos_substituidos'] = ajuste.alteracoes
    except Exception:
        sys.modules.pop(nome, None)
        raise
    return modulo
principal = carregar_modulo('saj_principal_aprovado', ARQUIVO_PRINCIPAL)
observacao = carregar_modulo('saj_observacao_aprovada', ARQUIVO_OBSERVACAO)
transicao = carregar_modulo('saj_transicao_aprovada', ARQUIVO_TRANSICAO)
peticoes = carregar_modulo('saj_peticoes_aprovadas', 'peticoes_sigilosas/robo_retira_sigilo_peticao_v1.py')
peticoes.Parada = principal.ParadaSolicitada
MotorPrincipalAprovado = principal.Motor
AplicativoPrincipalAprovado = principal.Aplicativo
ler_planilha_aprovada = principal.ler_planilha
imagens_necessarias_aprovadas = principal.imagens_necessarias
validar_referencias_aprovadas = principal.validar_referencias
principal.TITULO = TITULO
observacao.TITULO = TITULO
transicao.TITULO = TITULO
principal.IMAGENS = BASE / 'imagens_saj'
observacao.IMAGENS = BASE / 'imagens_saj'
transicao.IMAGENS = BASE / 'imagens_saj'
principal.HISTORICO = BASE / 'historico_saj_beta.csv'
principal.HISTORICO_ANTERIOR = BASE / 'historico_saj.csv'
observacao.ParadaSolicitada = principal.ParadaSolicitada
transicao.ParadaSolicitada = principal.ParadaSolicitada
principal.ACOES = ACOES
principal.TEMPO_BUSCA_PENDENCIAS = TEMPO_BUSCA_PENDENCIAS_INTEGRADO
principal.NOMES_ACOES = {'transicao': 'Encerrar pendência', 'juntada': 'Juntar PDF', 'peticoes': 'Retirar sigilo: Petição', 'sigilo': 'Retirar sigilo: Decisão', 'liberacao': 'Liberar peças', 'observacao': 'Mudar observação'}
principal.ALVOS.update(observacao.ALVOS)
principal.ALVOS.update(NAVEGACAO)
principal.ALVOS.update(transicao.ALVOS)
principal.ALVOS.update({
    'sigilo_menu_oculto': 'SIGILO opcional: pequena seta para baixo no fim da barra lateral da árvore SUPERIOR',
    'sigilo_cadeado_menu': 'SIGILO opcional: botão horizontal do cadeado ATIVO com a seta à direita, dentro do menu lateral aberto',
})


def normalizar_acoes(acoes):
    escolhidas = set(acoes or ())
    if not escolhidas or escolhidas - set(ACOES):
        raise ValueError('Marque pelo menos uma ação disponível.')
    return tuple((acao for acao in ACOES if acao in escolhidas))
principal.normalizar_acoes = normalizar_acoes

def imagens_necessarias(acoes, inicio=False):
    acoes = normalizar_acoes(acoes)
    chaves = set()
    documentos = tuple(a for a in DIGITAIS if a in acoes)
    if documentos:
        chaves.update(imagens_necessarias_aprovadas(documentos, inicio=False))
    precisa_autos = any(a in acoes for a in ACOES_AUTOS) or ('transicao' in acoes and 'juntada' not in acoes)
    if precisa_autos or 'observacao' in acoes:
        chaves.update(CONSULTA_FLUXO)
    if 'juntada' in acoes:
        chaves.add('digitalizacao')
        if precisa_autos or 'observacao' in acoes:
            chaves.update(NAVEGACAO)
    if 'transicao' in acoes:
        chaves.update(chave for chave in transicao.ALVOS if chave != 'digitalizacao')
        chaves.discard('pendencias')
        if 'juntada' not in acoes:
            chaves.update(('processo_rotulo', 'limpar', 'pendencias'))
    if 'peticoes' in acoes:
        chaves.update(('sigilo_lista', 'sigilo_grupo'))
    if 'observacao' in acoes:
        chaves.update(chave for chave in observacao.ALVOS if chave != 'obs_barra_pesquisa')
    return chaves
principal.imagens_necessarias = imagens_necessarias

def validar_referencias(chaves):
    erros = validar_referencias_aprovadas(chaves)
    for chave in observacao.BOTOES.intersection(chaves):
        try:
            referencia = observacao.carregar_referencia(chave)
            observacao.conferir_aparencia_botao(referencia, referencia)
        except Exception as exc:
            texto = observacao.ALVOS[chave] + '\n' + str(exc)
            if texto not in erros:
                erros.append(texto)
    if 'pend_titulo' in chaves:
        try:
            referencia = transicao.carregar_referencia('pend_titulo')
            if referencia.width < 250:
                raise ValueError('Capture a barra completa do título Pendências e Prazos.')
        except Exception as exc:
            erros.append(str(exc))
    return erros
principal.validar_referencias = validar_referencias

def ler_planilha(caminho, pasta='', acoes=ACOES):
    acoes = normalizar_acoes(acoes)
    registros = ler_planilha_aprovada(caminho, pasta, acoes)
    if 'observacao' not in acoes:
        return registros
    livro = principal.load_workbook(caminho, read_only=True, data_only=True)
    try:
        linhas = iter(livro.active.values)
        nomes = [principal.normalizar(valor) for valor in next(linhas, ())]
        if 'STATUS' not in nomes:
            raise ValueError('Para Mudar observação, inclua a coluna Status.')
        coluna = nomes.index('STATUS')
        originais = {}
        for numero, linha in enumerate(linhas, 2):
            valor = linha[coluna] if coluna < len(linha) else None
            originais[numero] = '' if valor is None else str(valor)
    finally:
        livro.close()
    for registro in registros:
        texto = originais.get(registro['linha'], '')
        registro['observacao'] = texto
        registro['status'] = texto
        if not texto.strip() and (not registro['erro']):
            registro['erro'] = 'Status vazio para mudar observação'
    return registros
principal.ler_planilha = ler_planilha

class ObservadorIntegrado(observacao.Motor):

    def verificar(self):
        super().verificar()
        if getattr(self.integrador, '_limite_recuperacao', None) is not None:
            self.integrador.conferir_prazo_recuperacao()
        self.integrador.conferir_pendencia()

    def aguardar_consulta(self):
        self.integrador.monitorar_pendencias = True
        return super().aguardar_consulta()

def ler_arvore_com_ocr_windows(imagem, verificar, tempo=15):
    """OCR local do Windows; a captura temporária não sai da máquina."""
    import base64
    import json
    import os
    import subprocess
    import tempfile
    script = r'''
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime]
$null = [Windows.Storage.FileAccessMode, Windows.Storage, ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.IRandomAccessStream, Windows.Storage.Streams, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrResult, Windows.Foundation, ContentType=WindowsRuntime]
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
} | Select-Object -First 1
function Await($operation, [Type]$resultType) {
    $task = $asTask.MakeGenericMethod($resultType).Invoke($null, @($operation))
    $task.Wait()
    return $task.Result
}
$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($env:SAJ_OCR_IMAGEM)) ([Windows.Storage.StorageFile])
$stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
try {
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
    if ($null -eq $engine) {
        $language = [Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages | Select-Object -First 1
        if ($null -ne $language) { $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($language) }
    }
    if ($null -eq $engine) { throw 'O reconhecimento de texto do Windows não está disponível para os idiomas instalados.' }
    $result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
    $lines = @($result.Lines | ForEach-Object {
        $words = @($_.Words)
        if ($words.Count -gt 0) {
            $left = ($words | ForEach-Object {$_.BoundingRect.X} | Measure-Object -Minimum).Minimum
            $top = ($words | ForEach-Object {$_.BoundingRect.Y} | Measure-Object -Minimum).Minimum
            $right = ($words | ForEach-Object {$_.BoundingRect.X + $_.BoundingRect.Width} | Measure-Object -Maximum).Maximum
            $bottom = ($words | ForEach-Object {$_.BoundingRect.Y + $_.BoundingRect.Height} | Measure-Object -Maximum).Maximum
            $lineText = $_.Text
            $wordBoxes = @($words | ForEach-Object {
                [PSCustomObject]@{text=$_.Text; left=$_.BoundingRect.X; top=$_.BoundingRect.Y; width=$_.BoundingRect.Width; height=$_.BoundingRect.Height}
            })
            [PSCustomObject]@{text=$lineText; left=$left; top=$top; width=($right-$left); height=($bottom-$top); words=$wordBoxes}
        }
    })
    ConvertTo-Json -InputObject $lines -Compress -Depth 6
} finally { $bitmap.Dispose(); $stream.Dispose() }
'''
    if sys.platform != 'win32':
        raise RuntimeError('A leitura da lista virtual requer o reconhecimento de texto local do Windows.')
    verificar()
    escala = min(2., 2000. / max(imagem.size))
    with tempfile.TemporaryDirectory(prefix='saj_arvore_') as pasta:
        caminho = Path(pasta) / 'lista.png'
        imagem.resize((int(imagem.width * escala), int(imagem.height * escala))).save(caminho)
        ambiente = dict(os.environ, SAJ_OCR_IMAGEM=str(caminho))
        comando = ['powershell.exe', '-NoProfile', '-NonInteractive', '-EncodedCommand',
                   base64.b64encode(script.encode('utf-16-le')).decode('ascii')]
        processo = subprocess.Popen(comando, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   env=ambiente, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        limite = time.monotonic() + tempo
        try:
            # communicate drena stdout e stderr enquanto o PowerShell produz JSON.
            # Esperar poll() antes da leitura bloqueia quando a saída enche o pipe.
            while True:
                verificar()
                restante = limite - time.monotonic()
                if restante <= 0:
                    raise RuntimeError('O reconhecimento de texto local excedeu o prazo; nenhuma ação adicional foi enviada ao SAJ.')
                try:
                    saida, erro = processo.communicate(timeout=min(.05, restante))
                    break
                except subprocess.TimeoutExpired:
                    continue
            if processo.returncode:
                detalhe = erro.decode('utf-8-sig', errors='replace').strip()
                raise RuntimeError('Falha no reconhecimento local da lista virtual: ' + detalhe[:700])
            linhas = json.loads(saida.decode('utf-8-sig'))
            if not isinstance(linhas, list):
                raise RuntimeError('O reconhecimento da lista virtual não retornou linhas válidas.')
            resultado = []
            for linha in linhas:
                item = dict(text=str(linha['text']), **{k:float(linha[k])/escala for k in ('left','top','width','height')})
                if linha.get('words'):
                    item['words'] = [dict(text=str(p['text']), **{k:float(p[k])/escala for k in ('left','top','width','height')}) for p in linha['words']]
                resultado.append(item)
            return resultado
        finally:
            if processo.poll() is None:
                processo.kill()
                processo.communicate()


def distancia_um(a, b):
    if abs(len(a)-len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x,y in zip(a,b)) <= 1
    maior, menor = (a,b) if len(a)>len(b) else (b,a)
    for i,(x,y) in enumerate(zip(maior,menor)):
        if x != y:
            return maior[i+1:] == menor[i:]
    return True


def texto_de_icone(texto):
    texto = re.sub(r'[^A-Z0-9]', '', principal.normalizar(texto))
    return len(texto)<=2 or (len(texto)<=3 and len(set(texto))<=1)


def limpar_rotulo_sigilo(texto):
    texto = re.sub(r'^[^\wÀ-ÿ]+', '', str(texto).strip())
    partes = texto.split()
    while len(partes)>1 and texto_de_icone(partes[0]):
        partes.pop(0)  # O OCR pode interpretar o ícone de folha como O, Q, D, □ etc.
    if not partes:
        return None
    primeira = re.sub(r'[^A-Z]', '', principal.normalizar(partes[0]))
    if distancia_um(primeira, 'DECISAO'):
        return ' '.join(['Decisão']+partes[1:])
    if distancia_um(primeira, 'PAGINA'):
        return None
    texto = ' '.join(partes)
    if principal.normalizar(texto).startswith('PECAS SIGILOSAS'):
        return None
    return texto if len(re.sub(r'[^A-Z]', '', principal.normalizar(texto))) >= 3 else None


def nomes_filhos_sigilosos(linhas, grupo_x, grupo_y, altura_grupo):
    """Lê descendentes abaixo do grupo sem limitar a profundidade pelo tamanho da fonte."""
    palavras = []
    for linha in linhas:
        palavras.extend(linha.get('words') or [linha])
    palavras = [p for p in palavras if p['top'] >= grupo_y-2]
    faixas = []
    for palavra in sorted(palavras, key=lambda p:(p['top']+p['height']/2, p['left'])):
        centro = palavra['top']+palavra['height']/2
        faixa = next((f for f in faixas if abs(f[0]-centro) <= max(3,min(6,altura_grupo*.4))), None)
        if faixa is None:
            faixas.append([centro,[palavra]])
        else:
            faixa[1].append(palavra)
    nomes = []
    for centro, tokens in sorted(faixas):
        tokens.sort(key=lambda p:p['left'])
        while len(tokens)>1 and texto_de_icone(tokens[0]['text']):
            tokens.pop(0)
        recuo = tokens[0]['left']-grupo_x
        # A fonte, o DPI e os ícones mudam o recuo. Não há um recuo máximo:
        # documentos mais profundos continuam dentro do grupo; páginas são filtradas.
        if recuo >= 3:
            texto = limpar_rotulo_sigilo(' '.join(p['text'] for p in tokens))
            if texto is not None:
                nomes.append(texto)
    return nomes


def reconhecer_autos_visiveis(linhas, processo, origem=(0, 80)):
    """Prova visual da página e do CNJ; rótulo ajustado à fonte real da máquina."""
    titulos = [l for l in linhas if 'VISUALIZACAO DE AUTOS' in principal.normalizar(l['text']) and l['top'] < 100]
    contexto = ' '.join(principal.normalizar(l['text']) for l in linhas)
    if not titulos and not ('DOCUMENTOS' in contexto and 'VISUALIZACAO DO PROCESSO' in contexto):
        return None
    palavras = [p for l in linhas for p in (l.get('words') or [l])]
    esperado = principal.digitos(processo)
    if not any(esperado in principal.digitos(l['text']) for l in linhas):
        conferido = False
        for palavra in palavras:
            centro = palavra['top']+palavra['height']/2
            faixa = sorted((p for p in palavras if abs(p['top']+p['height']/2-centro)
                            <= max(6,min(p['height'],palavra['height'])/2)),key=lambda p:p['left'])
            if esperado in principal.digitos(' '.join(p['text'] for p in faixa)):
                conferido = True
                break
        if not conferido:
            return None
    rotulos = [l for l in palavras if re.match(r'^PROCESSO(?:\b|:)', principal.normalizar(l['text']))
               and l['left'] < 160 and 20 <= l['top'] <= 130]
    if len(rotulos) != 1:
        return None
    from pyscreeze import Box
    l = rotulos[0]
    # Não incluir Outro nº quando o OCR agrupar rótulos na mesma linha.
    largura = min(l['width'], max(25, l['height'] * 4))
    return Box(int(origem[0] + l['left']), int(origem[1] + l['top']),
               int(largura), max(8, int(l['height'])))


class EntradaPeticoes:
    """Pausas locais por chamada, sem alterar pg.PAUSE dos demais motores."""
    SEM_PAUSA = {'click', 'press', 'hotkey', 'keyDown', 'keyUp', 'moveTo', 'write', 'typewrite'}

    def __init__(self, protegida):
        self.protegida = protegida

    def __getattr__(self, nome):
        valor = getattr(self.protegida, nome)
        if nome not in self.SEM_PAUSA:
            return valor
        def chamar(*args, **kwargs):
            kwargs['_pause'] = False
            return valor(*args, **kwargs)
        return chamar


def validar_calibracao_peticoes():
    from PIL import Image
    layout = peticoes.carregar_layout()
    faltas = [chave for chave in (*peticoes.IMAGENS_ALVOS, 'lista', 'protocolo')
              if not peticoes.calibragem_pronta(chave, layout)]
    if faltas:
        raise ValueError('Calibragem de petições incompleta: ' + ', '.join(faltas) +
                         '. Use Calibrar imagens → Sigilo de petições.')
    for chave in peticoes.IMAGENS_ALVOS:
        with Image.open(peticoes.IMAGENS / (chave + '.png')) as imagem:
            imagem.verify()


class PeticoesIntegradas(peticoes.Motor):
    def __init__(self, integrador, registro):
        super().__init__(registro['processo'], integrador.parar,
                         lambda tipo, dados: integrador.evento('log', '[Petições] ' + str(dados)) if tipo == 'log' else None,
                         entrada=EntradaPeticoes(integrador.pg))
        self.integrador = integrador
        self.registro = registro

    def verificar(self):
        super().verificar()
        if getattr(self.integrador, '_limite_recuperacao', None) is not None:
            self.integrador.conferir_prazo_recuperacao()
        if getattr(self, '_fechando_pendencias', False):
            return
        agora = time.monotonic()
        if agora-getattr(self, '_ultima_busca_pendencias', -1) < .15:
            return
        self._ultima_busca_pendencias = agora
        self.fechar_pendencias_cadastro()

    def fechar_pendencias_cadastro(self):
        import win32gui
        import win32process
        ativo = win32gui.GetForegroundWindow()
        pagina = getattr(self.integrador, 'autos_hwnd', None)
        pid = getattr(self, 'pid', None)
        if pid is None and pagina and win32gui.IsWindow(pagina):
            pid = win32process.GetWindowThreadProcessId(pagina)[1]
        if (pid is None or not ativo or win32process.GetWindowThreadProcessId(ativo)[1] != pid):
            return False
        candidatos = []
        def examinar(hwnd, extra):
            if (win32gui.IsWindowVisible(hwnd) and win32process.GetWindowThreadProcessId(hwnd)[1] == pid
                    and re.fullmatch(r'PENDENCIAS E PRAZOS(?: DO PROCESSO)?', principal.normalizar(win32gui.GetWindowText(hwnd)))):
                atual = hwnd
                for _ in range(4):
                    e,t,d,b = win32gui.GetWindowRect(atual)
                    if d-e>=200 and b-t>=100:
                        if win32gui.IsWindowEnabled(atual):
                            candidatos.append(atual)
                        break
                    pai = win32gui.GetParent(atual)
                    if not pai or pai==ativo:
                        break
                    atual = pai
        examinar(ativo,None)
        win32gui.EnumChildWindows(ativo,examinar,None)
        candidatos = list(set(candidatos))
        if len(candidatos)!=1:
            self._pendencia_enter_enviado = None
            return False
        dialogo = candidatos[0]
        if getattr(self, '_pendencia_enter_enviado', None)==dialogo:
            return False
        e,t,d,b = win32gui.GetWindowRect(dialogo)
        sobre = win32gui.WindowFromPoint((int((e+d)//2),int((t+b)//2)))
        if (win32gui.GetForegroundWindow()!=ativo or not sobre
                or (sobre!=dialogo and not win32gui.IsChild(dialogo,sobre))):
            return False
        self._fechando_pendencias = True
        try:
            self.log('Pendências e Prazos no Cadastro: enviar Enter para fechar, sem marcar pendências.')
            self._pendencia_enter_enviado = dialogo
            self.pg.press('enter')
            self.aguardar(.25)
            return True
        finally:
            self._fechando_pendencias = False

    def tecla(self, tecla, vezes=1):
        if tecla.lower() == 'f5':
            if vezes != 1:
                raise RuntimeError('A atualização após petições deve enviar um único F5.')
            return self.integrador.atualizar_processo_apos_peticoes(self.registro)
        return super().tecla(tecla, vezes)

    def registrar(self, numero, identidade, resultado):
        detalhe = f'Petição {numero} ({identidade}): {resultado}'
        principal.gravar_historico(self.registro, self.integrador.fase, detalhe,
                                   self.integrador.acoes_integradas, 'peticoes', 'item')
        self.log(detalhe)

    def resumo(self):
        return (f'Petições: {self.conferidas} conferidas; {self.salvas} retiradas salvas; '
                f'{self.nao_identificadas} sem estado identificado')


class CalibradorPeticoes:
    calibrar = peticoes.Aplicativo.calibrar
    capturar = peticoes.Aplicativo.capturar

    def __init__(self, aplicativo):
        self.root = aplicativo.root
        self.executando = False
        self.janelas_calibragem = []
        self.evento = aplicativo.evento


def resumo_da_acao(acao, detalhe, peticoes_salvas=None, nao_identificadas=0):
    """Resumo de apresentação; o detalhe original continua no histórico da ação."""
    normal = principal.normalizar(str(detalhe or ''))
    if acao == 'juntada' and normal.startswith('PDF JUNTADO'):
        return {'quantidade': 1}
    if acao == 'transicao':
        if normal.startswith('TRANSICAO DE FILA DE TRABALHO ENCERRADA'):
            numero = re.search(r'(\d+)\s+PENDENCIA', normal)
            if numero:
                return {'quantidade': int(numero.group(1))}
        if normal.startswith('SEM '):
            return {'quantidade': 0}
    if acao == 'peticoes':
        if peticoes_salvas is not None:
            return {'quantidade': int(peticoes_salvas), 'nao_identificadas': int(nao_identificadas)}
        numero = re.search(r'(\d+)\s+RETIRADAS SALVAS', normal)
        if numero:
            desconhecidas = re.search(r'(\d+)\s+SEM ESTADO IDENTIFICADO', normal)
            return {'quantidade': int(numero.group(1)), 'nao_identificadas': int(desconhecidas.group(1)) if desconhecidas else 0}
        if normal.startswith('SEM PECAS SIGILOSAS'):
            return {'quantidade': 0, 'nao_identificadas': 0}
    if acao == 'sigilo':
        if normal == 'SIGILO DA DECISAO REMOVIDO':
            return {'quantidade': 1}
        if normal == 'SEM DECISAO SIGILOSA':
            return {'quantidade': 0}
    if acao == 'liberacao':
        if normal.startswith('PECAS LIBERADAS'):
            return {'realizada': True}
        if normal.startswith('SEM PECAS AG. LIBERACAO'):
            return {'realizada': False}
    if acao == 'observacao' and normal.startswith('OBSERVACAO ATUALIZADA'):
        return {'texto': 'Observação atualizada com o Status'}
    return {'texto': str(detalhe or '')}


def texto_resumo_acao(acao, resumo):
    if 'texto' in resumo:
        return resumo['texto']
    n = resumo.get('quantidade', 0)
    if acao == 'juntada':
        return f'{n} documento juntado' if n == 1 else f'{n} documentos juntados'
    if acao == 'transicao':
        if not n:
            return 'sem pendência de Transição de Fila'
        return (f'{n} Pendência de Transição de Fila fechada' if n == 1
                else f'{n} Pendências de Transição de Fila fechadas')
    if acao == 'peticoes':
        desconhecidas = resumo.get('nao_identificadas', 0)
        if not n and not desconhecidas:
            return 'sem petições sigilosas'
        texto = f'{n} petição com sigilo removido' if n == 1 else f'{n} petições com sigilo removido'
        return texto
    if acao == 'sigilo':
        if not n:
            return 'sem decisão sigilosa'
        return f'{n} decisão com sigilo removido' if n == 1 else f'{n} decisões com sigilo removido'
    if acao == 'liberacao':
        return 'Todas as peças liberadas' if resumo.get('realizada') else 'sem peças aguardando liberação'
    return ''


def resultado_erro(acoes, concluidas):
    feitas = set(concluidas)
    finalizadas = ', '.join(principal.NOMES_ACOES[a] for a in acoes if a in feitas) or 'nenhuma'
    pendentes = ', '.join(principal.NOMES_ACOES[a] for a in acoes if a not in feitas) or 'nenhuma'
    return f'Erro! Ações concluídas: {finalizadas} | Não concluídas: {pendentes}'


def resultado_concluido(acoes, resumos):
    ordem = ('juntada', 'transicao', 'peticoes', 'sigilo', 'liberacao', 'observacao')
    trechos = [texto_resumo_acao(acao, resumos[acao]) for acao in ordem if acao in acoes and acao in resumos]
    trechos = [t for t in trechos if t]
    if len(trechos) == 1 and trechos[0] == 'Todas as peças liberadas':
        trechos[0] = 'todas as peças liberadas'
    return 'Concluído: ' + ' | '.join(trechos)


class RecuperacaoBloqueada(principal.ParadaSolicitada):
    """Interrompe a recuperação sem converter o erro original em parada manual."""


class MotorIntegrado(MotorPrincipalAprovado):

    def __init__(self, parar, evento):
        super().__init__(parar, evento)
        self.observador = ObservadorIntegrado(parar, self.evento_observacao)
        self.observador.integrador = self
        self.pendencias = transicao.Motor(parar, self.evento_observacao)
        self.pg = TecladoProtegido(self.pg)
        self.observador.pg = TecladoProtegido(self.observador.pg)
        self.pendencias.pg = TecladoProtegido(self.pendencias.pg)
        self.monitorar_pendencias = False
        self.verificando_pendencia = False
        self.registro_corrente = None
        self.ultima_verificacao = 0
        self.pendencias_vistas = 0
        self.tela_atual = 'desconhecida'
        self.primeiro_processo = True
        self.abrir_tela_inicial = True
        self.acoes_integradas = ()
        self.peticoes_correntes = None
        self.grupo_apos_peticoes = None
        self.autos_iniciados = False
        self.autos_hwnd = None
        self.autos_rotulo_relativo = None

    def conferir_foco_codigo(self, caixa, hwnd):
        import win32gui
        self.verificar()
        janela = observacao.janela_saj_no_ponto(caixa)
        ativo = int(win32gui.GetForegroundWindow())
        if ativo != int(hwnd) or int(janela.handle) != int(hwnd):
            raise RuntimeError('A janela mudou durante o preenchimento do código. Nenhum outro comando de digitação foi enviado.')
        titulo = principal.normalizar(win32gui.GetWindowText(ativo))
        if titulo in ('ABRIR', 'OPEN', 'IMPORTAR ARQUIVO'):
            raise RuntimeError('Uma janela de arquivo apareceu antes da confirmação do código. Preenchimento interrompido para não escrever no Nome do arquivo.')
        return janela

    def selecionar_texto_codigo(self, caixa, hwnd):
        self.conferir_foco_codigo(caixa, hwnd)
        self.pg.press('home')
        self.pg.keyDown('shift')
        try:
            self.pg.press('end')
        finally:
            self.pg.keyUp('shift')
        self.conferir_foco_codigo(caixa, hwnd)

    def preencher_codigo_documento(self, codigo):
        import pyperclip
        import win32process
        codigo = principal.validar_codigo(codigo)
        self.etapa('localizar a célula Código do tipo de documento')
        caixa = self.localizar_unico('codigo', tempo=15)
        janela = observacao.janela_saj_no_ponto(caixa)
        hwnd = int(janela.handle)
        self.conferir_foco_codigo(caixa, hwnd)
        pid_saj = win32process.GetWindowThreadProcessId(hwnd)[1]
        anterior = pyperclip.paste()
        try:
            self.etapa('preencher código ' + codigo + ' e confirmar com Enter')
            self.pg.click(int(caixa.left + caixa.width // 2),
                          int(caixa.top + caixa.height * .78))
            self.aguardar(.5)
            self.conferir_foco_codigo(caixa, hwnd)
            self.pg.press('f2')
            self.aguardar(.3)
            self.selecionar_texto_codigo(caixa, hwnd)
            self.pg.press('backspace')
            self.conferir_foco_codigo(caixa, hwnd)
            pyperclip.copy(codigo)
            self.conferir_foco_codigo(caixa, hwnd)
            self.pg.hotkey('ctrl', 'v')
            self.aguardar(1)
            # Não tentar copiar a célula nem procurar novamente codigo.png:
            # a grade não expõe sua leitura e o filtro muda a aparência.
            self.conferir_foco_codigo(caixa, hwnd)
            self.pg.press('enter')
            self.log('Código ' + codigo + ' colado; Enter enviado. Aguardando o importador do SAJ.')
            self.aguardar(1)
        finally:
            pyperclip.copy(anterior)
        self.aguardar_importador_pdf(pid_saj)

    def aguardar_importador_pdf(self, pid_saj):
        import win32gui
        import win32process
        self.etapa('aguardar o importador de arquivo do SAJ')
        limite = time.monotonic() + 15
        while True:
            self.verificar()
            ativo = win32gui.GetForegroundWindow()
            if ativo and win32process.GetWindowThreadProcessId(ativo)[1] == pid_saj:
                titulo = principal.normalizar(win32gui.GetWindowText(ativo))
                if titulo == 'IMPORTAR ARQUIVO' and win32gui.IsWindowEnabled(ativo):
                    return
                if titulo in ('ABRIR', 'OPEN'):
                    raise RuntimeError('Abriu uma janela Abrir em vez do importador de arquivo esperado do SAJ. Nenhum nome de PDF foi enviado. Confira o tipo de documento na tela.')
            if time.monotonic() >= limite:
                raise RuntimeError('O importador de arquivo não ficou disponível após confirmar o código. Nenhum nome de PDF foi enviado.')
            self.aguardar(0.25)

    def juntar_pdf(self, registro):
        codigo = principal.validar_codigo(registro['codigo'])
        if not Path(registro['pdf']).is_file():
            raise RuntimeError('PDF não está mais disponível.')
        self.etapa('abrir importação de peça')
        self.clicar('importar', pausa=1)
        self.preencher_codigo_documento(codigo)
        self.etapa('importar o PDF correspondente')
        principal.importar_pdf(registro['pdf'], self.verificar, self.aguardar, self.log)
        self.localizar('aguardando')
        self.aguardar(1)
        self.etapa('salvar a peça importada')
        self.clicar('salvar', pausa=1)
        return 'PDF juntado e salvo; código ' + codigo + ' informado'

    def verificar(self):
        super().verificar()
        self.conferir_prazo_recuperacao()
        self.conferir_pendencia()

    def conferir_pendencia(self, forcar=False):
        if not self.monitorar_pendencias or self.verificando_pendencia or self.registro_corrente is None or ('transicao' not in self.acoes_integradas):
            return False
        agora = time.monotonic()
        if not forcar and agora - self.ultima_verificacao < 0.5:
            return False
        self.ultima_verificacao = agora
        self.verificando_pendencia = True
        fase_anterior = self.fase
        acao_anterior = self.acao_atual
        try:
            titulo = self.pendencias.localizar('pend_titulo', tempo=0, opcional=True)
            if titulo is None:
                return False
            self.executar_acao(self.registro_corrente, self.acoes_integradas, 'transicao', lambda: self.pendencias.tratar_pendencias(titulo))
            self.pendencias_vistas += 1
            return True
        finally:
            self.fase = fase_anterior
            self.acao_atual = acao_anterior
            self.verificando_pendencia = False

    def carregar_processo(self, registro):
        if 'transicao' not in self.acoes_integradas:
            return super().carregar_processo(registro)
        self.etapa('preencher número do processo')
        self.clicar_campo_processo()
        self.tecla('home', pausa=0.5)
        self.verificar()
        self.pg.write(principal.digitos(registro['processo']), interval=0.1)
        self.aguardar(principal.ESPERA_APOS_DIGITAR_PROCESSO)
        self.etapa('carregar processo com Tab')
        self.monitorar_pendencias = True
        limite = time.monotonic() + TEMPO_BUSCA_PENDENCIAS_INTEGRADO
        self.tecla('tab', pausa=principal.ESPERA_APOS_BUSCAR_PROCESSO)
        self.etapa('verificar pendências de transição de fila')
        while self.pendencias_vistas == 0:
            self.verificar()
            if self.conferir_pendencia(forcar=True):
                break
            if time.monotonic() >= limite:
                break
            self.aguardar(min(.1, max(0, limite - time.monotonic())))
        if not self.pendencias_vistas and 'transicao' not in getattr(self, 'concluidas', ()):
            self.executar_acao(registro, self.acoes_integradas, 'transicao', lambda: 'sem janela de Pendências e Prazos')

    def evento_observacao(self, tipo, dados):
        if tipo == 'fase':
            self.fase = dados
        self.evento(tipo, dados)

    def executar(self, tarefas, acoes, inicio):
        self.acoes_integradas = normalizar_acoes(acoes)
        if 'peticoes' in self.acoes_integradas:
            validar_calibracao_peticoes()
        self.abrir_tela_inicial = bool(inicio)
        self.primeiro_processo = True
        self.tela_atual = 'desconhecida'
        self.autos_iniciados = False
        self.autos_hwnd = None
        self.autos_rotulo_relativo = None
        self._bloqueio_recuperacao = False
        callback = self.evento
        def evento_execucao(tipo, dados):
            if tipo == 'linha' and str(dados[1]).startswith('Erro'):
                # Só encurta a apresentação. O motor grava a causa técnica
                # original no histórico e mantém seus checkpoints de execução.
                dados = (dados[0], resultado_erro(self.acoes_integradas, self.concluidas))
            if self._bloqueio_recuperacao:
                if tipo == 'fase' and str(dados).startswith('Interrompido'):
                    dados = 'Execução interrompida: SAJ não permite seguir ao próximo processo'
                elif tipo == 'log' and str(dados).startswith('Recuperação interrompida pelo usuário.'):
                    dados = 'Recuperação não concluída no SAJ. O resultado com o motivo do erro foi mantido.'
            callback(tipo, dados)
        self.evento = evento_execucao
        try:
            return super().executar(tarefas, self.acoes_integradas, False)
        finally:
            self.evento = callback

    def abrir_digitalizacao(self):
        self.etapa('abrir Digitalização de Peças')
        self.tela_atual = 'abrindo_digitalizacao'
        self.clicar('digitalizacao', pausa=1)
        if 'observacao' in self.acoes_integradas:
            self.localizar_unico('obs_titulo_digital', tempo=15)
        else:
            self.localizar_rotulo_processo(tempo=15)
        self.tela_atual = 'digitalizacao'

    def fechar_digitalizacao(self):
        self.etapa('fechar a janela de Digitalização pelo X')
        titulo = self.localizar_unico('obs_titulo_digital', tempo=5)
        janela = observacao.janela_saj_no_ponto(titulo)
        retangulo = janela.rectangle()
        referencia = principal.carregar_referencia('obs_fechar_digital')
        margem = max(100, referencia.width * 4)
        esquerda = max(int(retangulo.left), int(retangulo.right) - margem)
        topo = max(int(retangulo.top), int(titulo.top) - 8)
        baixo = min(int(retangulo.bottom), int(titulo.top + titulo.height) + 8)
        regiao = principal.normalizar_regiao((esquerda, topo, int(retangulo.right) - esquerda, baixo - topo), self.pg.size())
        botao = self.localizar_unico('obs_fechar_digital', regiao=regiao, tempo=5)
        observacao.janela_saj_no_ponto(botao)
        self.verificar()
        self.pg.click(int(botao.left + botao.width // 2), int(botao.top + botao.height // 2))
        self.aguardar(1)
        limite = time.monotonic() + 5
        while True:
            self.verificar()
            ainda_aberta = self.localizar_unico('obs_titulo_digital', tempo=0, opcional=True)
            if ainda_aberta is None:
                self.tela_atual = 'principal'
                return
            if time.monotonic() >= limite:
                raise RuntimeError('A Digitalização não fechou. Confira a tela e as imagens do título e do X.')
            self.aguardar(0.3)

    def garantir_fluxo(self):
        if self.tela_atual == 'digitalizacao':
            self.fechar_digitalizacao()
        if self.tela_atual == 'fluxo':
            return
        self.etapa('abrir Fluxo de Trabalho → Pesquisar')
        self.tela_atual = 'abrindo_fluxo'
        self.observador.clicar('obs_fluxo')
        self.observador.garantir_pesquisar()
        self.tela_atual = 'fluxo'

    def validar_menu_remocao_decisao(self, caixa):
        import win32gui
        import win32process
        self.verificar()
        pagina = getattr(self, 'autos_hwnd', None)
        ativo = win32gui.GetForegroundWindow()
        ponto = (int(caixa.left+caixa.width//2),int(caixa.top+caixa.height//2))
        sobre = win32gui.WindowFromPoint(ponto)
        if not pagina or not win32gui.IsWindow(pagina) or not ativo or not sobre:
            raise RuntimeError('A página ou o menu da decisão não está disponível; nenhum clique em Remover sigilo foi enviado.')
        pid = win32process.GetWindowThreadProcessId(pagina)[1]
        if (win32process.GetWindowThreadProcessId(ativo)[1] != pid
                or win32process.GetWindowThreadProcessId(sobre)[1] != pid
                or not win32gui.IsWindowVisible(sobre) or not win32gui.IsWindowEnabled(sobre)):
            raise RuntimeError('O menu Remover sigilo não pertence ao SAJ ativo ou está desabilitado; nenhum clique foi enviado.')

    def localizar_seta_menu_sigilo(self, painel):
        import cv2
        import numpy as np
        from pyscreeze import Box
        referencia = principal.carregar_referencia('sigilo_menu_oculto').convert('RGB')
        largura,altura = self.pg.size()
        # O retângulo da árvore pode terminar antes do rodapé da barra lateral.
        # Incluir o botão completo e sua borda; manter a busca no divisor superior.
        esquerda = max(0,int(painel[2]-max(16,referencia.width)))
        direita = min(largura,int(painel[2]+80))
        topo = max(int(painel[1]),int(painel[3]-max(45,referencia.height*3)))
        baixo = min(altura,int(painel[3]+max(24,referencia.height+8)))
        regiao = (esquerda,topo,direita-esquerda,baixo-topo)
        self.log(f'Buscar setinha no rodapé da barra superior: área {regiao}; referência {referencia.width}x{referencia.height}.')
        if referencia.width>regiao[2] or referencia.height>regiao[3]:
            raise RuntimeError('A imagem sigilo_menu_oculto é maior que o rodapé. Recapture somente o pequeno botão da seta, sem a árvore nem o painel inferior.')
        seta = self.localizar_unico('sigilo_menu_oculto',regiao=regiao,tempo=1,opcional=True)
        if seta is not None and seta.left+seta.width//2>=painel[2]-2:
            return seta
        # Hover e bordas podem mudar a cor do fundo de um botão tão pequeno.
        # Comparar os traços da imagem calibrada, sem criar posição presumida.
        captura = self.pg.screenshot(region=regiao).convert('RGB')
        recorte = referencia.crop((1,1,referencia.width-1,referencia.height-1))
        molde = (np.asarray(recorte).max(axis=2)<130).astype(np.uint8)*255
        tela = (np.asarray(captura).max(axis=2)<130).astype(np.uint8)*255
        if molde.size==0 or np.count_nonzero(molde)<6 or molde.shape[0]>tela.shape[0] or molde.shape[1]>tela.shape[1]:
            raise RuntimeError('A imagem da setinha não contém traços suficientes para conferência. Recapture somente o pequeno botão, mantendo o desenho da seta.')
        notas = cv2.matchTemplate(tela,molde,cv2.TM_CCOEFF_NORMED)
        candidatos = []
        for _ in range(3):
            _,nota,_,(x,y) = cv2.minMaxLoc(notas)
            if nota<.90:
                break
            caixa = Box(esquerda+x-1,topo+y-1,referencia.width,referencia.height)
            if caixa.left+caixa.width//2>=painel[2]-2:
                candidatos.append(caixa)
            dx,dy=max(5,referencia.width//2),max(3,referencia.height//2)
            notas[max(0,y-dy):y+dy+1,max(0,x-dx):x+dx+1] = -1
        if len(candidatos)!=1:
            raise RuntimeError('A setinha da barra superior não foi identificada de forma única no rodapé; nenhum clique foi enviado.')
        self.log('Setinha confirmada pelos traços da imagem calibrada, com tolerância à cor do fundo.')
        return candidatos[0]

    def regiao_popup_sigilo(self, seta, alternativa):
        """Usa o retângulo do popup do SAJ, evitando os ícones das barras ao fundo."""
        try:
            import win32gui
            import win32process
            pagina = getattr(self,'autos_hwnd',None)
            if not pagina:
                return alternativa
            pid = win32process.GetWindowThreadProcessId(pagina)[1]
            candidatos = []
            def examinar(hwnd,extra):
                if hwnd==pagina or not win32gui.IsWindowVisible(hwnd) or win32process.GetWindowThreadProcessId(hwnd)[1]!=pid:
                    return
                classe = win32gui.GetClassName(hwnd).upper()
                estilo = win32gui.GetWindowLong(hwnd,-16)
                if not ('POPUP' in classe or estilo & 0x80000000):
                    return
                e,t,d,b = win32gui.GetWindowRect(hwnd)
                cx,cy = seta.left+seta.width//2,seta.top+seta.height//2
                dx,dy = max(e-cx,0,cx-d),max(t-cy,0,cy-b)
                if 50<=d-e<=700 and 20<=b-t<=250 and dx<=80 and dy<=80:
                    candidatos.append((hwnd,(e,t,d-e,b-t)))
            win32gui.EnumWindows(examinar,None)
            win32gui.EnumChildWindows(win32gui.GetAncestor(pagina,2),examinar,None)
            candidatos = list(dict.fromkeys(candidatos))
            if len(candidatos)==1:
                self.log('Busca do cadeado restrita ao retângulo do menu lateral aberto: '+str(candidatos[0][1]))
                return candidatos[0][1]
        except (ImportError,OSError,AttributeError):
            pass
        return alternativa

    def localizar_cadeado_no_menu(self, regiao, tempo=3):
        import cv2
        import numpy as np
        from pyscreeze import Box
        referencia = principal.carregar_referencia('sigilo_cadeado_menu').convert('RGB')
        ref = np.asarray(referencia)
        tracos = ref.max(axis=2)<110
        tracos[0,:]=False;tracos[-1,:]=False;tracos[:,0]=False
        # O desenho do cadeado fica à esquerda; não usar só a seta/borda preta,
        # que pode continuar escura mesmo quando o ícone está desabilitado.
        tracos[:,max(1,int(referencia.width*.75)):]=False
        if np.count_nonzero(tracos)<6:
            raise RuntimeError('sigilo_cadeado_menu não contém o desenho escuro do cadeado ativo. Capture o botão horizontal inteiro com o cadeado ATIVO e a seta à direita.')
        molde = cv2.cvtColor(ref,cv2.COLOR_RGB2GRAY)
        limite = time.monotonic()+tempo
        while True:
            self.verificar()
            tela = np.asarray(self.pg.screenshot(region=regiao).convert('RGB'))
            ativos = [];encontrados=0
            if molde.shape[0]<=tela.shape[0] and molde.shape[1]<=tela.shape[1]:
                notas = cv2.matchTemplate(cv2.cvtColor(tela,cv2.COLOR_RGB2GRAY),molde,cv2.TM_CCOEFF_NORMED)
                for _ in range(30):
                    _,nota,_,(x,y) = cv2.minMaxLoc(notas)
                    if nota<.88:
                        break
                    encontrados+=1
                    trecho = tela[y:y+referencia.height,x:x+referencia.width]
                    valores = trecho.max(axis=2)[tracos]
                    if np.median(valores)<=110 and np.mean(valores<120)>=.65:
                        ativos.append(Box(regiao[0]+x,regiao[1]+y,referencia.width,referencia.height))
                    dx,dy=max(6,referencia.width//2),max(4,referencia.height//2)
                    notas[max(0,y-dy):y+dy+1,max(0,x-dx):x+dx+1] = -1
            if len(ativos)==1:
                self.log(f'Cadeados semelhantes no menu: {encontrados}; ativo escuro confirmado: 1. Ícones cinza descartados.')
                return ativos[0]
            if len(ativos)>1:
                raise RuntimeError('Mais de um cadeado realmente ativo foi identificado dentro do menu; nenhum clique foi enviado.')
            if time.monotonic()>=limite:
                raise RuntimeError('O menu abriu, mas o cadeado ATIVO escuro não foi confirmado; nenhum clique em cadeado cinza foi enviado.')
            self.aguardar(.1)

    def localizar_cadeado_da_decisao(self, painel):
        self.cadeado_no_menu = False
        barra = principal.regiao_cadeado_sigilo(painel,self.pg.size(),principal.carregar_referencia('sigilo_cadeado'))
        cadeado = self.localizar_unico('sigilo_cadeado',regiao=barra,tempo=3,opcional=True)
        if cadeado is not None:
            return cadeado
        self.etapa('cadeado não visível: procurar a setinha do menu da barra lateral superior')
        for chave in ('sigilo_menu_oculto','sigilo_cadeado_menu'):
            if not principal.referencia_valida(chave):
                raise RuntimeError('Cadeado não visível. Calibre somente as imagens opcionais sigilo_menu_oculto e sigilo_cadeado_menu em Calibrar imagens → Demais funções. Nenhum clique às cegas foi enviado.')
        seta = self.localizar_seta_menu_sigilo(painel)
        if not self.saj_disponivel(seta):
            raise RuntimeError('A setinha do menu não está disponível na barra da árvore superior; nenhum clique foi enviado.')
        self.pg.click(int(seta.left+seta.width//2),int(seta.top+seta.height//2))
        self.aguardar(.25)
        largura,altura = self.pg.size()
        esquerda = max(0,int(seta.left-300))
        topo = max(0,int(seta.top-200))
        direita = min(largura,int(seta.left+seta.width+350))
        baixo = min(altura,int(seta.top+seta.height+200))
        regiao_menu = (esquerda,topo,direita-esquerda,baixo-topo)
        self.etapa('localizar o cadeado ativo dentro do menu da barra lateral')
        regiao_menu = self.regiao_popup_sigilo(seta,regiao_menu)
        cadeado = self.localizar_cadeado_no_menu(regiao_menu,tempo=3)
        self.validar_menu_remocao_decisao(cadeado)
        self.cadeado_no_menu = True
        return cadeado

    def liberar_pecas(self):
        self.preparar_foco_arvore()
        regiao = self.selecionar_todas()

        if regiao is None:
            return 'sem peças ag. liberação'

        self.etapa('clicar no botão de liberação')
        self.clicar('liberar', pausa=2, regiao=regiao)

        self.etapa('liberar com Alt + L')
        self.verificar()
        self.pg.hotkey('alt', 'l')

        self.etapa(
            'aguardar 8 segundos para o SAJ salvar automaticamente'
        )
        self.aguardar(principal.ESPERA_APOS_ALT_L)

        return 'Peças liberadas; gravação automática aguardada'

    def tratar_sigilo(self):
        self.decisao_pendente = True
        self.etapa('localizar a decisão sigilosa e confirmar o cadeado ativo')
        painel = self.arrastar_documentos_ate_fim()
        regiao = (painel[0],painel[1],painel[2]-painel[0],painel[3]-painel[1])
        grupo = self.localizar_grupo_sigilo(regiao,tempo=0,opcional=True)
        if grupo is None or self.confirmar_grupo_sem_decisao(grupo):
            self.decisao_pendente = False
            self.log('Sem decisão no grupo Peças sigilosas.')
            return False
        if not self.saj_disponivel(grupo):
            raise RuntimeError('Peças sigilosas está encoberta ou indisponível; nenhum clique enviado.')
        # Right expande sem alternar um grupo já aberto.
        self.pg.click(int(grupo.left+grupo.width//2),int(grupo.top+grupo.height//2))
        self.tecla('right',pausa=.25)
        grupo = self.localizar_grupo_sigilo(regiao,tempo=2)
        contexto = self.contexto_decisao_sigilo(grupo,painel,tempo=2)
        if contexto is None:
            faixa = self.faixa_primeira_decisao(grupo,painel)
            if faixa is not None:
                candidata = self.localizar_decisao_por_forma(self.pg.screenshot(region=faixa),faixa,exigir_azul=False)
                if candidata is not None:
                    contexto = ('palavra',candidata)
        if contexto is None:
            if self.confirmar_grupo_sem_decisao(grupo):
                self.decisao_pendente = False
                return False
            raise RuntimeError('Decisão não identificada na linha abaixo de Peças sigilosas; o cadeado não foi acionado.')
        _, decisao = contexto
        if not self.saj_disponivel(decisao):
            raise RuntimeError('A decisão localizada não está nos autos ativos; nenhum clique foi enviado.')
        self.etapa('selecionar a palavra Decisão dentro de Peças sigilosas')
        self.pg.click(int(decisao.left+decisao.width//2),int(decisao.top+decisao.height//2))
        self.aguardar(.25)
        self.etapa('confirmar e clicar no cadeado ativo da decisão selecionada')
        cadeado = self.localizar_cadeado_da_decisao(painel)
        if self.cadeado_no_menu:
            self.validar_menu_remocao_decisao(cadeado)
            # No menu horizontal, a seta do cadeado fica à direita do ícone.
            ponto_cadeado = (int(cadeado.left+cadeado.width-max(3,cadeado.width//5)),int(cadeado.top+cadeado.height//2))
        else:
            if not self.saj_disponivel(decisao) or not self.saj_disponivel(cadeado):
                raise RuntimeError('A decisão ou o cadeado ativo ficou indisponível; nenhum clique no cadeado foi enviado.')
            ponto_cadeado = (int(cadeado.left+cadeado.width//2),int(cadeado.top+cadeado.height//2))
        self.log('Palavra Decisão selecionada por clique direcionado e cadeado ativo confirmado; a cor azul não bloqueia esta etapa.')
        self.pg.click(*ponto_cadeado)
        self.aguardar(.25)
        self.etapa('clicar em Remover sigilo no menu do cadeado')
        remover = self.localizar_unico('sigilo_remover',tempo=3)
        self.validar_menu_remocao_decisao(remover)
        self.pg.click(int(remover.left+remover.width//2),int(remover.top+remover.height//2))
        self.aguardar(1)
        if self.localizar_unico('sigilo_remover',tempo=2,opcional=True):
            raise RuntimeError('O menu Remover sigilo permaneceu aberto; lote mantido neste processo.')
        limite = time.monotonic()+5
        while not self.saj_disponivel(decisao):
            self.verificar()
            if time.monotonic() >= limite:
                raise RuntimeError('O SAJ não voltou aos autos após Remover sigilo; lote mantido neste processo sem limpar a tela.')
            self.aguardar(.1)
        self.log('Decisão → cadeado ativo → Remover sigilo: comando executado, menu encerrado e autos disponíveis.')
        self.decisao_pendente = False
        return True

    def conferir_azul_decisao(self, caixa):
        # A seleção precisa existir no próprio rótulo da decisão, mas seu tom
        # não precisa ser idêntico ao tema da máquina usada na calibração.
        import numpy as np
        self.verificar()
        if not self.saj_disponivel(caixa):
            return False
        regiao = principal.normalizar_regiao(
            (caixa.left, caixa.top, caixa.width, caixa.height), self.pg.size())
        rgb = np.asarray(self.pg.screenshot(region=regiao).convert('RGB'), dtype=np.int16)
        if rgb.size == 0:
            return False
        r,g,b = rgb[:,:,0],rgb[:,:,1],rgb[:,:,2]
        azul = (b-r >= 15) & (g-r >= 5) & (b >= 75)
        return bool(azul.mean() >= .30 and (azul.mean(axis=1) >= .25).mean() >= .50)

    def localizar_decisao_por_forma(self, captura, regiao, exigir_azul=True):
        import cv2
        import numpy as np
        from pyscreeze import Box
        referencia = principal.carregar_referencia('sigilo_decisao_texto').convert('RGB')
        referencia = referencia.crop((2,2,referencia.width-2,referencia.height-2))
        ref = np.asarray(referencia)
        molde = (ref.max(axis=2) < 160).astype(np.uint8)*255
        tela = np.asarray(captura.convert('RGB'))
        if (molde.shape[0] > tela.shape[0] or molde.shape[1] > tela.shape[1]
                or np.count_nonzero(molde) < 15):
            return None
        candidatos = []
        # Letras pretas sobre azul claro ou brancas sobre azul escuro.
        for mascara in (tela.max(axis=2)<160, tela.min(axis=2)>225):
            notas = cv2.matchTemplate(mascara.astype(np.uint8)*255, molde, cv2.TM_CCOEFF_NORMED)
            for _ in range(2):
                _,nota,_,(x,y) = cv2.minMaxLoc(notas)
                if nota < .90:
                    break
                caixa = Box(regiao[0]+x,regiao[1]+y,referencia.width,referencia.height)
                if not exigir_azul or self.conferir_azul_decisao(caixa):
                    if not any(abs(c.left-caixa.left)<5 and abs(c.top-caixa.top)<5 for c in candidatos):
                        candidatos.append(caixa)
                notas[max(0,y-4):y+5,max(0,x-6):x+7] = -1
        if len(candidatos)>1:
            raise RuntimeError('Mais de uma Decisão selecionada na faixa; o cadeado não será acionado.')
        return candidatos[0] if candidatos else None

    def identificar_arvore_superior(self):
        """Mantém o detector aprovado; só aguarda uma indisponibilidade transitória."""
        import win32gui
        import win32process
        pagina = getattr(self, 'autos_hwnd', None)
        if not pagina or not win32gui.IsWindow(pagina):
            return None
        pid = win32process.GetWindowThreadProcessId(pagina)[1]
        limite = time.monotonic() + 15
        anunciou = False
        pendente_anterior = getattr(self, '_arvore_pendente', False)
        motivo = 'árvore ainda indisponível'
        while True:
            self.verificar()
            try:
                if not win32gui.IsWindow(pagina):
                    raise RuntimeError('A página dos autos foi fechada durante o carregamento; lote mantido neste processo.')
                ativo = win32gui.GetForegroundWindow()
                if ativo and win32process.GetWindowThreadProcessId(ativo)[1] != pid:
                    raise RuntimeError('Outro programa está ativo. Nenhum clique na árvore foi enviado.')
                raiz = win32gui.GetAncestor(pagina, 2)
                if (ativo and win32gui.GetAncestor(ativo, 2) == raiz
                        and win32gui.IsWindowVisible(pagina) and win32gui.IsWindowEnabled(pagina)
                        and win32gui.IsWindowEnabled(raiz)):
                    try:
                        achado = self.identificar_arvore_superior_agora()
                    except principal.ParadaSolicitada:
                        raise
                    except RuntimeError as exc:
                        if not str(exc).startswith('Os autos não estão no SAJ ativo;'):
                            raise
                        # O foco pode mudar entre as duas leituras enquanto o modal fecha.
                        achado = None
                    if achado is not None:
                        if anunciou:
                            self.log('Árvore superior disponível após o carregamento/fechamento das pendências. Seguir normalmente.')
                            self._arvore_pendente = pendente_anterior
                        return achado
                    motivo = 'árvore superior ainda carregando'
                else:
                    motivo = 'autos desabilitados ou janela do mesmo SAJ terminando de fechar'
            except (OSError, getattr(win32gui, 'error', OSError)):
                motivo = 'controle do Windows sendo recriado'
            self._arvore_pendente = True
            if time.monotonic() >= limite:
                raise RuntimeError(f'A árvore dos autos não ficou disponível em 15 segundos ({motivo}). Lote mantido neste processo; ausência de peças não foi presumida.')
            if not anunciou:
                self.log('Autos temporariamente indisponíveis; aguardar até 15 segundos pela árvore, sem repetir consulta nem ações concluídas.')
                anunciou = True
            self.aguardar(min(.2, max(0, limite-time.monotonic())))

    def identificar_arvore_superior_agora(self):
        import win32gui
        import win32process
        self.verificar()
        pagina = getattr(self,'autos_hwnd',None)
        ativo = win32gui.GetForegroundWindow()
        if not pagina or not win32gui.IsWindow(pagina) or not ativo:
            return None
        pid = win32process.GetWindowThreadProcessId(pagina)[1]
        if (win32process.GetWindowThreadProcessId(ativo)[1]!=pid
                or win32gui.GetAncestor(ativo,2)!=win32gui.GetAncestor(pagina,2)):
            raise RuntimeError('Os autos não estão no SAJ ativo; nenhum clique na árvore foi enviado.')
        p = tuple(map(int,win32gui.GetWindowRect(pagina)))
        candidatos = []
        def examinar(hwnd,extra):
            if ('TREE' not in win32gui.GetClassName(hwnd).upper() or not win32gui.IsWindowVisible(hwnd)
                    or not win32gui.IsWindowEnabled(hwnd) or win32process.GetWindowThreadProcessId(hwnd)[1]!=pid):
                return
            e,t,d,b = tuple(map(int,win32gui.GetWindowRect(hwnd)))
            if (p[0]<=e<=p[0]+100 and p[1]+60<=t<=p[1]+350
                    and 90<=d-e<=min(500,(p[2]-p[0])//2) and b-t>60 and b<=p[3]):
                candidatos.append((hwnd,(e,t,d,b)))
        win32gui.EnumChildWindows(pagina,examinar,None)
        if not candidatos:
            return None
        topo = min(r[1] for _,r in candidatos)
        superiores = [(h,r) for h,r in candidatos if abs(r[1]-topo)<=3]
        # Controles internos podem repetir o mesmo retângulo: usar a árvore mais interna.
        superiores = [(h,r) for h,r in superiores if not any(h!=k and win32gui.IsChild(h,k) for k,_ in superiores)]
        if len(superiores)>1:
            visiveis = []
            for h,r in superiores:
                sobre = win32gui.WindowFromPoint((int(r[0]+min(80,(r[2]-r[0])//2)),int(r[1]+10)))
                if sobre==h or win32gui.IsChild(h,sobre):
                    visiveis.append((h,r))
            superiores = visiveis
        if len(superiores)!=1:
            raise RuntimeError('A árvore superior não foi identificada de forma única; nenhum clique foi enviado.')
        return superiores[0]

    def cabecalho_pela_arvore(self):
        from pyscreeze import Box
        achado = self.identificar_arvore_superior()
        if achado is None:
            return None
        _,(e,t,d,b) = achado
        altura = int(principal.carregar_referencia('sigilo_lista').height)
        # Âncora geométrica para os métodos aprovados. O ponto calculado 22 px
        # abaixo dela fica na primeira linha da árvore, sem ler a cor do ComboBox.
        return Box(int(e+3),int(t-12-altura),int(min(188,d-e-20)),altura)

    def ponto_foco_arvore_disponivel(self, hwnd, ponto, tipo):
        import win32gui
        import win32process
        ativo = win32gui.GetForegroundWindow()
        sobre = win32gui.WindowFromPoint(ponto)
        if not ativo or not sobre or not win32gui.IsWindowVisible(hwnd) or not win32gui.IsWindowEnabled(hwnd):
            return False
        pid = win32process.GetWindowThreadProcessId(hwnd)[1]
        raiz = win32gui.GetAncestor(hwnd,2)
        if (win32process.GetWindowThreadProcessId(ativo)[1]!=pid or win32gui.GetAncestor(ativo,2)!=raiz
                or win32process.GetWindowThreadProcessId(sobre)[1]!=pid or win32gui.GetAncestor(sobre,2)!=raiz
                or not win32gui.IsWindowVisible(sobre) or not win32gui.IsWindowEnabled(sobre)):
            return False
        if sobre==hwnd or win32gui.IsChild(hwnd,sobre):
            return True
        if tipo!='barra de rolagem':
            return False
        pagina = getattr(self,'autos_hwnd',None)
        if not pagina or (sobre!=pagina and not win32gui.IsChild(pagina,sobre)):
            return False
        # VCL pode expor a barra como um controle irmão da árvore, ou atribuir
        # o hit-test não cliente ao painel pai. Ambos são do mesmo SAJ/página.
        classe = win32gui.GetClassName(sobre).upper()
        if 'SCROLL' not in classe and not win32gui.IsChild(sobre,hwnd):
            return False
        e,t,d,b = tuple(map(int,win32gui.GetWindowRect(sobre)))
        return e<=ponto[0]<d and t<=ponto[1]<b

    def preparar_foco_arvore(self, _limite=None):
        import win32gui
        import win32process
        self._arvore_pendente = True
        limite = time.monotonic()+2 if _limite is None else _limite
        achado = self.identificar_arvore_superior()
        if achado is None:
            raise RuntimeError('A árvore superior não foi localizada pela estrutura do Windows; lote mantido neste processo, sem dispensar funções.')
        hwnd,(e,t,d,b) = achado
        if win32gui.GetWindowLong(hwnd,-16)&0x00200000:
            dados = principal.ler_barra_vertical(hwnd)
            if dados is None:
                raise RuntimeError('A barra de rolagem existe, mas sua posição não foi confirmada; nenhum clique às cegas foi enviado.')
            if not dados['sem_rolagem']:
                if 'rect' not in dados:
                    raise RuntimeError('A barra superior não forneceu seu retângulo; nenhum clique foi enviado.')
                l,s,r,i = tuple(map(int,dados['rect']))
                if not (e+60<=l<r<=d+5 and t-5<=s<i<=b+5):
                    raise RuntimeError('A barra de rolagem lida não pertence à árvore superior.')
                inicio,fim = int(dados.get('thumb_top',-1)),int(dados.get('thumb_bottom',-1))
                if not (0<=inicio<fim<=i-s) or int(dados.get('estado',0))&(32768|65536):
                    raise RuntimeError('O polegar da barra superior não está visível; nenhum clique foi enviado.')
                ponto = (int((l+r)//2),int(s+(inicio+fim)//2))
                if not (l<=ponto[0]<r and s<=ponto[1]<i):
                    raise RuntimeError('O polegar da barra de rolagem não está no retângulo confirmado.')
                tipo = 'barra de rolagem'
            else:
                ponto = (int(e+min(110,max(60,d-e-24))),int(t+10));tipo='número do processo na primeira linha'
        else:
            ponto = (int(e+min(110,max(60,d-e-24))),int(t+10));tipo='número do processo na primeira linha'
        while True:
            self.verificar()
            if not win32gui.IsWindow(hwnd) or tuple(map(int,win32gui.GetWindowRect(hwnd)))!=(e,t,d,b):
                if time.monotonic()>=limite:
                    raise RuntimeError('A árvore mudou durante a preparação; nenhum clique em coordenadas antigas foi enviado.')
                self.aguardar(.1)
                return self.preparar_foco_arvore(_limite=limite)
            if self.ponto_foco_arvore_disponivel(hwnd,ponto,tipo):
                break
            if time.monotonic()>=limite:
                sobre = win32gui.WindowFromPoint(ponto)
                classe = win32gui.GetClassName(sobre) if sobre else 'nenhum controle'
                self.log(f'Ponto não liberado: {ponto}; árvore {(e,t,d,b)}; controle sob o ponto: {classe}, HWND {sobre}.')
                raise RuntimeError('O ponto da árvore continua encoberto ou indisponível após 2 segundos; nenhum clique foi enviado.')
            self.aguardar(.1)
            atual = self.identificar_arvore_superior()
            if atual is not None and atual!=achado:
                self.log('A árvore foi recriada ou reposicionada pelo SAJ; reler barra e ponto antes de clicar.')
                return self.preparar_foco_arvore(_limite=limite)
        self.pg.click(*ponto)
        self.aguardar(.15)
        self.log('Clique na '+tipo+' da árvore superior antes de conferir a rolagem; ordenação preservada.')
        self._arvore_pendente = False
        return achado

    def arrastar_documentos_ate_fim(self):
        self.preparar_foco_arvore()
        self._arvore_pendente = True
        painel = super().arrastar_documentos_ate_fim()
        self._arvore_pendente = False
        return painel

    def localizar(self, chave, tempo=20, opcional=False, regiao=None):
        if chave=='sigilo_lista':
            caixa = self.cabecalho_pela_arvore()
            if caixa is not None:
                return caixa
        return super().localizar(chave,tempo=tempo,opcional=opcional,regiao=regiao)


    def localizar_unico(self, chave, regiao=None, tempo=8, opcional=False, confianca=.94):
        if chave=='sigilo_lista':
            caixa = self.cabecalho_pela_arvore()
            if caixa is not None:
                return caixa
        if chave != 'sigilo_decisao_azul' or regiao is None:
            return super().localizar_unico(chave, regiao=regiao, tempo=tempo,
                                          opcional=opcional, confianca=confianca)
        caixa = super().localizar_unico(chave, regiao=regiao, tempo=tempo,
                                       opcional=True, confianca=confianca)
        if caixa is not None and self.conferir_azul_decisao(caixa):
            return caixa
        # A faixa é fornecida pela rotina aprovada: apenas a primeira linha
        # abaixo de Peças sigilosas. Contornos reconhecem a palavra sem exigir
        # a mesma cor de fundo; a seleção azul continua obrigatória.
        captura = self.pg.screenshot(region=principal.normalizar_regiao(regiao, self.pg.size()))
        candidata = self.localizar_decisao_por_forma(captura, regiao)
        if candidata is not None:
            self.log('Decisão selecionada confirmada pela forma da palavra e pelo fundo azul do tema atual.')
            return candidata
        if opcional:
            return None
        raise RuntimeError('A palavra Decisão e sua seleção azul não foram confirmadas na linha abaixo de Peças sigilosas.')

    def saj_disponivel(self, caixa):
        """Confirma a página real de autos, sem exigir foco na legenda/controle filho."""
        hwnd = getattr(self, 'autos_hwnd', None)
        if not hwnd or getattr(self, 'tela_atual', '') not in (
                'autos', 'abrindo_autos', 'verificando_peticoes', 'cadastro_peticoes'):
            return super().saj_disponivel(caixa)
        import win32gui
        import win32process
        self.verificar()
        try:
            if not win32gui.IsWindow(hwnd):
                return False
            ativo = win32gui.GetForegroundWindow()
            raiz = win32gui.GetAncestor(hwnd, 2)
            pid = win32process.GetWindowThreadProcessId(hwnd)[1]
            if (not ativo or win32gui.GetAncestor(ativo, 2) != raiz
                    or win32process.GetWindowThreadProcessId(ativo)[1] != pid
                    or not win32gui.IsWindowVisible(hwnd) or not win32gui.IsWindowEnabled(hwnd)
                    or not win32gui.IsWindowEnabled(raiz)):
                return False
            ponto = (int(caixa.left + caixa.width//2), int(caixa.top + caixa.height//2))
            sobre = win32gui.WindowFromPoint(ponto)
            if (not sobre or (sobre != hwnd and not win32gui.IsChild(hwnd, sobre))
                    or win32process.GetWindowThreadProcessId(sobre)[1] != pid
                    or not win32gui.IsWindowVisible(sobre)):
                return False
            # Legendas decorativas podem ser desabilitadas. Um controle de ação
            # desabilitado (árvore, botão, campo etc.) continua indisponível.
            if not win32gui.IsWindowEnabled(sobre):
                classe = win32gui.GetClassName(sobre).upper()
                if classe not in ('STATIC', 'TLABEL', 'TCUSTOMLABEL', 'TDBTEXT'):
                    return False
            if sys.platform == 'win32':
                import ctypes
                from ctypes import wintypes
                funcao = ctypes.WinDLL('user32', use_last_error=True).IsHungAppWindow
                funcao.argtypes = [wintypes.HWND]
                funcao.restype = wintypes.BOOL
                if funcao(raiz):
                    return False
            return True
        except Exception:
            return False

    def memorizar_autos(self, hwnd, rotulo):
        import win32gui
        esquerda, topo, direita, baixo = win32gui.GetWindowRect(hwnd)
        self.autos_hwnd = int(hwnd)
        self.autos_rotulo_relativo = (int(rotulo.left - esquerda), int(rotulo.top - topo), int(rotulo.width), int(rotulo.height))
        self.autos_iniciados = True
        self.tela_atual = 'autos'

    def localizar_rotulo_processo(self, tempo=20, opcional=False):
        import win32gui
        import win32process
        from pyscreeze import Box
        relativo = getattr(self, 'autos_rotulo_relativo', None)
        hwnd = getattr(self, 'autos_hwnd', None)
        contextos = ('autos','abrindo_autos','cadastro_peticoes','verificando_peticoes')
        if getattr(self, 'tela_atual', '') not in contextos or relativo is None:
            return super().localizar_rotulo_processo(tempo=tempo,opcional=opcional)
        limite = time.monotonic()+tempo
        reaprendido = False
        while True:
            self.verificar()
            if not hwnd or not win32gui.IsWindow(hwnd):
                raise RuntimeError('A página de autos confirmada foi fechada. Nenhum número foi digitado em outra tela.')
            ativo = win32gui.GetForegroundWindow()
            pid = win32process.GetWindowThreadProcessId(hwnd)[1]
            if not ativo or win32process.GetWindowThreadProcessId(ativo)[1] != pid:
                raise RuntimeError('Outro programa está em primeiro plano. Nenhum número foi digitado em outra tela.')
            esquerda,topo,direita,baixo = win32gui.GetWindowRect(hwnd)
            x,y,w,h = relativo
            caixa = Box(int(esquerda+x),int(topo+y),w,h)
            ponto = (int(caixa.left+caixa.width//2),int(caixa.top+caixa.height//2))
            sobre = win32gui.WindowFromPoint(ponto)
            pagina_ativa = (win32gui.IsWindowVisible(hwnd) and win32gui.IsWindowEnabled(hwnd)
                            and win32gui.GetAncestor(ativo,2) == win32gui.GetAncestor(hwnd,2))
            if (pagina_ativa and sobre and (sobre == hwnd or win32gui.IsChild(hwnd,sobre))
                    and win32process.GetWindowThreadProcessId(sobre)[1] == pid):
                # O rótulo/campo pode estar desabilitado ou somente leitura com um processo aberto.
                # Para localizá-lo, confirmar a página e a origem do ponto é suficiente.
                return caixa
            restante = limite-time.monotonic()
            if restante <= 0:
                if opcional:
                    return None
                raise RuntimeError('A página de autos não ficou disponível após a espera; nenhuma tecla foi enviada a outra tela.')
            registro = getattr(self,'registro_corrente',None)
            if pagina_ativa and not reaprendido and registro is not None and tempo>=3:
                reaprendido = True
                visual = self.reconhecer_autos_na_tela(registro)
                if visual is not None:
                    anterior = self.tela_atual
                    self.memorizar_autos(*visual)
                    self.tela_atual = anterior
                    hwnd=self.autos_hwnd;relativo=self.autos_rotulo_relativo
                    continue
            self.aguardar(min(.1,restante))

    def reconhecer_autos_pelo_cabecalho(self, registro):
        """Confere título e os dois campos nativos do CNJ, sem depender da raiz rolada."""
        import win32gui
        import win32process
        from pyscreeze import Box
        self.verificar()
        ativo = win32gui.GetForegroundWindow()
        if not ativo:
            return None
        pid = win32process.GetWindowThreadProcessId(ativo)[1]
        esperado_pid = getattr(getattr(self,'observador',None),'pid_saj',None)
        if esperado_pid is None or pid != esperado_pid:
            return None
        raiz = win32gui.GetAncestor(ativo,2)
        controles = []
        def ler(hwnd, extra):
            if win32gui.IsWindowVisible(hwnd) and win32process.GetWindowThreadProcessId(hwnd)[1] == pid:
                texto = win32gui.GetWindowText(hwnd).strip()
                if texto:
                    controles.append((hwnd,texto,win32gui.GetWindowRect(hwnd)))
        ler(raiz,None)
        win32gui.EnumChildWindows(raiz,ler,None)
        titulos = [c for c in controles if principal.normalizar(c[1]).startswith('VISUALIZACAO DE AUTOS')]
        numero = principal.digitos(registro['processo'])
        if len(numero)!=20:
            return None
        achados = []
        for titulo,_,rt in titulos:
            campos = [c for c in controles if rt[1] <= c[2][1] <= rt[1]+140
                      and rt[0]-40 <= c[2][0] <= rt[0]+300
                      and 0<c[2][2]-c[2][0]<=260 and 8<=c[2][3]-c[2][1]<=40]
            for campo,txt,r in campos:
                if principal.digitos(txt)!=numero[:13]:
                    continue
                for foro,txt_f,rf in campos:
                    if (principal.digitos(txt_f)!=numero[13:] or rf[0]<r[2]
                            or abs((rf[1]+rf[3]-r[1]-r[3])/2)>6 or rf[0]-r[2]>60):
                        continue
                    ponto = ((r[0]+r[2])//2,(r[1]+r[3])//2)
                    sobre = win32gui.WindowFromPoint(ponto)
                    if sobre!=campo and not win32gui.IsChild(campo,sobre):
                        continue
                    ponto_foro = ((rf[0]+rf[2])//2,(rf[1]+rf[3])//2)
                    sobre_foro = win32gui.WindowFromPoint(ponto_foro)
                    if sobre_foro!=foro and not win32gui.IsChild(foro,sobre_foro):
                        continue
                    pagina,vistos = campo,set()
                    while pagina and pagina not in vistos:
                        vistos.add(pagina)
                        if ((pagina==titulo or win32gui.IsChild(pagina,titulo))
                                and (pagina==foro or win32gui.IsChild(pagina,foro))):
                            e,t,d,b = win32gui.GetWindowRect(pagina)
                            if d-e>=300 and b-t>=150 and win32gui.IsWindowEnabled(pagina):
                                # Não transformar a janela inteira do SAJ em página dos autos.
                                if pagina!=raiz or principal.normalizar(win32gui.GetWindowText(raiz)).startswith('VISUALIZACAO DE AUTOS'):
                                    altura = 10
                                    y = ponto[1]-altura-max(8,round(altura*.65))
                                    rotulo = Box(r[0],y,min(40,r[2]-r[0]),altura)
                                    achados.append((pagina,rotulo))
                                    break
                        if pagina==raiz:
                            break
                        pagina = win32gui.GetParent(pagina)
        achados = list(dict.fromkeys(achados))
        if len(achados)>1:
            raise RuntimeError('Mais de um cabeçalho dos autos corresponde ao processo. Nenhuma ação foi iniciada.')
        if achados:
            if win32gui.GetForegroundWindow()!=ativo:
                return None
            self.log('Autos confirmados pelo título e pelas duas caixas do número completo no cabeçalho do Windows, sem depender da raiz da árvore.')
            return achados[0]
        return None

    def reconhecer_autos_na_tela(self, registro):
        import win32gui
        import win32process
        self.verificar()
        largura, altura = self.pg.size()
        regiao = (0, 80, min(600, largura), min(300, altura-80))
        linhas = ler_arvore_com_ocr_windows(self.pg.screenshot(region=regiao), self.verificar)
        rotulo = reconhecer_autos_visiveis(linhas, registro['processo'], regiao[:2])
        if rotulo is None:
            return None
        ponto = (int(rotulo.left + rotulo.width//2), int(rotulo.top+rotulo.height+max(8,round(rotulo.height*.65))))
        campo = win32gui.WindowFromPoint(ponto)
        ativo = win32gui.GetForegroundWindow()
        esperado = getattr(getattr(self,'observador',None),'pid_saj',None)
        if ativo and esperado is not None and win32process.GetWindowThreadProcessId(ativo)[1] != esperado:
            raise RuntimeError('Outro programa está ativo após F12. Nenhuma ação nos documentos foi iniciada.')
        if (not campo or not ativo or win32process.GetWindowThreadProcessId(campo)[1] != win32process.GetWindowThreadProcessId(ativo)[1]
                or win32gui.GetAncestor(campo,2) != win32gui.GetAncestor(ativo,2)):
            self.log('Autos ainda abrindo: campo encoberto ou posição ainda não confirmada. Aguardar e reler a tela, sem repetir F12.')
            return None
        # Procurar o contêiner MDI a partir do campo real, não de um rótulo de título.
        raiz = win32gui.GetAncestor(campo,2)
        hwnd, vistos = campo, set()
        while hwnd and hwnd != raiz and hwnd not in vistos:
            vistos.add(hwnd)
            pai = win32gui.GetParent(hwnd)
            ex = win32gui.GetWindowLong(hwnd,-20)
            if ex & 0x40 or (pai and 'MDICLIENT' in win32gui.GetClassName(pai).upper()):
                if not (hwnd == campo or win32gui.IsChild(hwnd,campo)):
                    break
                self.log('Visualização de Autos e número completo conferidos pela tela; contêiner da página identificado pelo campo Processo.')
                return int(hwnd), rotulo
            hwnd = pai
        titulos = [l for l in linhas if 'VISUALIZACAO DE AUTOS' in principal.normalizar(l['text']) and l['top'] < 100]
        if titulos:
            t = titulos[0]
            legenda = win32gui.WindowFromPoint((int(regiao[0]+t['left']+t['width']//2),
                                              int(regiao[1]+t['top']+t['height']//2)))
            hwnd, vistos = campo, set()
            while hwnd and hwnd != raiz and hwnd not in vistos:
                vistos.add(hwnd)
                if hwnd == legenda or win32gui.IsChild(hwnd,legenda):
                    e,t,d,b = win32gui.GetWindowRect(hwnd)
                    if d-e >= 300 and b-t >= 150:
                        self.log('Página dos autos confirmada pelo contêiner comum do título visível e do campo Processo.')
                        return int(hwnd), rotulo
                hwnd = win32gui.GetParent(hwnd)
        # Janela independente também é aceita quando o campo e o título visível pertencem a ela.
        if raiz and (raiz == campo or win32gui.IsChild(raiz,campo)):
            nome = principal.normalizar(win32gui.GetWindowText(raiz))
            if nome.startswith('VISUALIZACAO DE AUTOS'):
                self.log('Visualização de Autos independente conferida pela tela e pelo número completo.')
                return int(raiz), rotulo
        raise RuntimeError('Os autos estão visíveis, mas seu contêiner não pôde ser confirmado. Nenhuma ação nos documentos foi iniciada.')

    def localizar_janela_autos(self):
        import os
        import win32gui
        import win32process
        self.verificar()
        ativo = win32gui.GetForegroundWindow()
        if not ativo:
            raise RuntimeError('O SAJ não está em primeiro plano para localizar os autos.')
        pid = win32process.GetWindowThreadProcessId(ativo)[1]
        esperado = getattr(self.observador, 'pid_saj', None)
        if pid == os.getpid() or (esperado is not None and pid != esperado):
            raise RuntimeError('Outro programa está ativo. Nenhum comando foi enviado aos autos.')
        candidatos = set()
        def examinar(hwnd, extra):
            self.verificar()
            if (win32gui.IsWindowVisible(hwnd)
                    and win32process.GetWindowThreadProcessId(hwnd)[1] == pid
                    and principal.normalizar(win32gui.GetWindowText(hwnd)).startswith('VISUALIZACAO DE AUTOS')):
                e,t,d,b = win32gui.GetWindowRect(hwnd)
                if d-e >= 300 and b-t >= 150:
                    candidatos.add(int(hwnd))  # Não confundir um TLabel do cabeçalho com a janela inteira.
        def principal_saj(hwnd, extra):
            if win32process.GetWindowThreadProcessId(hwnd)[1] == pid:
                examinar(hwnd, None)
                win32gui.EnumChildWindows(hwnd, examinar, None)
        win32gui.EnumWindows(principal_saj, None)
        if len(candidatos) > 1:
            raise RuntimeError('Há mais de uma Visualização de Autos aberta; não é seguro escolher uma delas.')
        return next(iter(candidatos)) if candidatos else None

    def ativar_autos(self):
        import win32gui
        import win32process
        hwnd = getattr(self, 'autos_hwnd', None)
        if not hwnd or not win32gui.IsWindow(hwnd):
            raise RuntimeError('A página dos autos foi fechada. Reinicie a execução para fazer a consulta inicial pelo Fluxo.')
        self.verificar()
        ativo = win32gui.GetForegroundWindow()
        if (not ativo or not win32gui.IsWindowVisible(hwnd) or not win32gui.IsWindowEnabled(hwnd)
                or win32process.GetWindowThreadProcessId(ativo)[1] != win32process.GetWindowThreadProcessId(hwnd)[1]
                or win32gui.GetAncestor(ativo, 2) != win32gui.GetAncestor(hwnd, 2)):
            raise RuntimeError('A página dos autos está encoberta por outra janela ou programa; nenhum clique foi enviado.')
        pai = win32gui.GetParent(hwnd)
        if pai and 'MDICLIENT' in win32gui.GetClassName(pai).upper():
            win32gui.SendMessage(pai, 0x0222, hwnd, 0)  # WM_MDIACTIVATE, sem nova consulta.
        win32gui.BringWindowToTop(hwnd)
        esquerda, topo, direita, baixo = win32gui.GetWindowRect(hwnd)
        ponto = (int(esquerda + min(200, (direita - esquerda) // 2)), int(topo + 12))
        sobre = win32gui.WindowFromPoint(ponto)
        if sobre != hwnd and not win32gui.IsChild(hwnd, sobre):
            raise RuntimeError('A Visualização de Autos não ficou visível para ativação. Nenhum clique foi enviado.')
        self.pg.click(*ponto)
        self.aguardar(.2)
        return hwnd

    def consultar_fluxo_e_abrir_autos(self, registro):
        self.garantir_fluxo()
        self.etapa('consultar o primeiro processo pelo Fluxo → Pesquisar → Alt+C')
        self.observador.consultar_processo(registro)
        self.observador.verificar_foco_consulta()
        self.etapa('abrir Visualização de Autos com F12, somente na primeira consulta')
        self.monitorar_pendencias = True
        limite_pendencias = time.monotonic() + TEMPO_BUSCA_PENDENCIAS_INTEGRADO
        self.tecla('f12', pausa=0)
        self.tela_atual = 'abrindo_autos'
        limite = time.monotonic() + 20
        self.log('Aguardar pelo menos 2 segundos após F12 para os autos terminarem de abrir antes da conferência.')
        for _ in range(10):
            self.verificar()
            if 'transicao' not in self.acoes_integradas and time.monotonic() < limite_pendencias:
                if self.localizar('pendencias',tempo=0,opcional=True):
                    self.tecla('enter',pausa=.25)
            self.aguardar(.2)

        while time.monotonic() < limite:
            self.verificar()
            if 'transicao' not in self.acoes_integradas and time.monotonic() < limite_pendencias:
                if self.localizar('pendencias', tempo=0, opcional=True):
                    self.tecla('enter', pausa=.25)
            cabecalho = self.reconhecer_autos_pelo_cabecalho(registro)
            if cabecalho is not None:
                self.memorizar_autos(*cabecalho)
                break
            hwnd = self.localizar_janela_autos()
            if hwnd is not None:
                rotulo = self.localizar_rotulo_processo(tempo=0, opcional=True)
                if rotulo is not None and self.saj_disponivel(rotulo):
                    import win32gui
                    ponto = (int(rotulo.left + rotulo.width // 2), int(rotulo.top + rotulo.height // 2))
                    sobre = win32gui.WindowFromPoint(ponto)
                    if sobre == hwnd or win32gui.IsChild(hwnd, sobre):
                        self.memorizar_autos(hwnd, rotulo)
                        break
            visual = self.reconhecer_autos_na_tela(registro)
            if visual is not None:
                self.memorizar_autos(*visual)
                break
            self.aguardar(.1)
        else:
            raise RuntimeError('Não foi possível confirmar a página dos autos e o número após F12. A tela pode já estar aberta; nenhuma ação nos documentos foi iniciada.')
        if 'transicao' in self.acoes_integradas and 'transicao' not in self.concluidas:
            while not self.pendencias_vistas and time.monotonic() < limite_pendencias:
                self.verificar()
                self.conferir_pendencia(forcar=True)
                self.aguardar(min(.1, max(0, limite_pendencias - time.monotonic())))
            if not self.pendencias_vistas:
                self.executar_acao(registro, self.acoes_integradas, 'transicao', lambda: 'sem janela de Pendências e Prazos')
        self.log('Primeira consulta concluída. Manter esta página dos autos; próximos processos usarão Limpar e o campo Processo.')

    def preparar_autos_do_processo(self, registro):
        if not getattr(self, 'autos_iniciados', False):
            self.consultar_fluxo_e_abrir_autos(registro)
        else:
            if self.tela_atual != 'autos':
                self.ativar_autos()
                self.tela_atual = 'autos'
            self.carregar_processo(registro)

    def preparar_tela(self, acoes):
        primeira = self.primeiro_processo
        self.primeiro_processo = False
        if 'juntada' in acoes:
            if primeira and not self.abrir_tela_inicial:
                self.tela_atual = 'digitalizacao'
            elif self.tela_atual != 'digitalizacao':
                self.abrir_digitalizacao()
        elif getattr(self, 'autos_iniciados', False):
            # A página permanece aberta, inclusive se Observação deixou o Fluxo em frente.
            if self.tela_atual != 'autos':
                self.ativar_autos()
                self.tela_atual = 'autos'
        elif primeira and not self.abrir_tela_inicial:
            self.tela_atual = 'fluxo'
        else:
            self.garantir_fluxo()

    def ler_grupo_sigiloso_nativo(self, registro):
        from pywinauto import Desktop
        import win32gui
        import win32process
        self.etapa('verificar se há outras peças sigilosas além de decisão')
        largura, altura = self.pg.size()
        cabecalho = self.localizar_unico('sigilo_lista', regiao=(0, 90, min(500, largura), altura - 90))
        limite_lista = time.monotonic() + 3
        while not self.saj_disponivel(cabecalho):
            self.verificar()
            if time.monotonic() >= limite_lista:
                raise RuntimeError('A lista de documentos não ficou disponível nos autos ativos após 3 segundos; nenhum clique foi enviado.')
            self.aguardar(.1)
        x, y = int(cabecalho.left + cabecalho.width // 2), int(cabecalho.top + cabecalho.height + 22)
        controle = Desktop(backend='win32').from_point(x, y)
        for _ in range(8):
            self.verificar()
            if controle is None:
                break
            classe = str(controle.class_name()).lower() if callable(getattr(controle, 'class_name', None)) else ''
            if 'tree' in classe or callable(getattr(controle, 'roots', None)):
                r = controle.rectangle()
                ativo = win32gui.GetForegroundWindow()
                if (not controle.is_visible() or not controle.is_enabled()
                        or win32process.GetWindowThreadProcessId(controle.handle)[1] != win32process.GetWindowThreadProcessId(ativo)[1]
                        or win32gui.GetAncestor(controle.handle, 2) != win32gui.GetAncestor(ativo, 2)
                        or not r.left <= x < r.right or not r.top <= y < r.bottom
                        or abs(r.top - (cabecalho.top + cabecalho.height)) > 20):
                    raise RuntimeError('A árvore superior não foi confirmada na janela ativa do SAJ.')
                if 'virtualstringtree' in classe:
                    return self.ler_grupo_sigiloso_virtual(registro, controle)
                if not callable(getattr(controle, 'roots', None)):
                    # Classes TTreeView/SAJ podem chegar como HwndWrapper genérico.
                    # Confirmar o protocolo TreeView antes de usar o wrapper explícito.
                    quantidade = int(win32gui.SendMessage(controle.handle, 0x1105, 0, 0))
                    if not 0 < quantidade <= 20000:
                        raise RuntimeError('A classe ' + classe + ' não respondeu como árvore de documentos; nenhum cadastro foi aberto.')
                    from pywinauto.controls.common_controls import TreeViewWrapper
                    controle = TreeViewWrapper(controle.handle)
                    self.log('Árvore superior ' + classe + ' reconhecida pelo protocolo nativo TreeView.')
                break
            controle = controle.parent()
        else:
            controle = None
        if controle is None or not callable(getattr(controle, 'roots', None)):
            raise RuntimeError('Não foi possível ler a árvore de documentos. Cadastro de petições não foi aberto.')
        raizes = list(controle.roots())
        if not raizes:
            raise RuntimeError('A árvore de documentos ainda está vazia; não é possível concluir que não há petições sigilosas.')
        def texto(item):
            leitura = getattr(item, 'text', None)
            if callable(leitura):
                return str(leitura()).strip()
            return ' '.join(str(t) for t in item.texts()).strip()
        grupos = []
        for raiz in raizes:
            self.verificar()
            nome = texto(raiz)
            numero = re.search(r'(?<!\d)\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}(?!\d)', nome)
            if numero and principal.digitos(numero.group()) != principal.digitos(registro['processo']):
                raise RuntimeError('A árvore de documentos pertence a outro processo. Nenhum cadastro foi aberto.')
            candidatos = [raiz] if principal.normalizar(nome).startswith('PECAS SIGILOSAS') else list(raiz.children())
            grupos.extend(item for item in candidatos if re.fullmatch(r'PECAS SIGILOSAS(?:\s*\(\d+\))?', principal.normalizar(texto(item))))
        if len(grupos) > 1:
            raise RuntimeError('Mais de um grupo Peças sigilosas foi encontrado na árvore superior.')
        if not grupos:
            return []
        grupo = grupos[0]
        if callable(getattr(grupo, 'is_expanded', None)) and not grupo.is_expanded():
            self.etapa('expandir Peças sigilosas e conferir todos os itens do grupo')
            self.verificar()
            if callable(getattr(grupo, 'ensure_visible', None)):
                grupo.ensure_visible()
            grupo.expand()
            self.aguardar(.25)
        limite = time.monotonic() + 2
        anterior = None
        while time.monotonic() < limite:
            self.verificar()
            nomes = [texto(item) for item in grupo.children()]
            if all(nomes) and nomes == anterior:
                if nomes or (callable(getattr(grupo, 'is_expanded', None)) and grupo.is_expanded()):
                    return nomes
            anterior = nomes
            self.aguardar(.02)
        raise RuntimeError('O grupo Peças sigilosas não ficou legível. Nenhum cadastro foi aberto.')

    def ler_grupo_sigiloso_virtual(self, registro, controle):
        import win32gui
        import win32process
        self.log('Lista TVirtualStringTree: abrir Peças sigilosas e ler os rótulos pela tela, sem mensagens SysTreeView32.')
        painel = self.arrastar_documentos_ate_fim()
        regiao = (painel[0], painel[1], painel[2] - painel[0], painel[3] - painel[1])
        grupo = self.localizar_grupo_sigilo(regiao, tempo=0, opcional=True)
        if grupo is None:
            return []
        if not self.saj_disponivel(grupo):
            raise RuntimeError('Peças sigilosas não está disponível na janela ativa.')
        self.etapa('abrir Peças sigilosas na lista virtual do SAJ')
        self.pg.click(int(grupo.left + grupo.width // 2), int(grupo.top + grupo.height // 2))
        self.verificar()
        if not self.saj_disponivel(grupo):
            raise RuntimeError('A janela mudou antes de expandir Peças sigilosas.')
        self.tecla('right', pausa=.25)  # Expande; não alterna o grupo fechado/aberto.
        grupo = self.localizar_grupo_sigilo(regiao, tempo=2)
        grupo_x = grupo.left - painel[0]
        altura = grupo.height
        nomes = []
        anterior = None
        tentativas_sem_rotulos = 0
        for pagina in range(30):
            self.verificar()
            ativo = win32gui.GetForegroundWindow()
            if (win32process.GetWindowThreadProcessId(controle.handle)[1] != win32process.GetWindowThreadProcessId(ativo)[1]
                    or win32gui.GetAncestor(controle.handle, 2) != win32gui.GetAncestor(ativo, 2)):
                raise RuntimeError('A janela mudou durante a leitura das peças sigilosas.')
            if pagina > 0 and anterior is not None:
                posicao = principal.ler_barra_vertical(controle.handle)
                if posicao is None or posicao['posicao'] <= anterior:
                    raise RuntimeError('A rolagem não avançou para baixo; documentos fora do grupo não serão classificados como sigilosos.')
            visivel = self.localizar_grupo_sigilo(regiao, tempo=0, opcional=True)
            if pagina == 0 and visivel is None:
                raise RuntimeError('O grupo não permaneceu visível após abrir; não é seguro classificar seus itens.')
            inicio = 0 if visivel is None else visivel.top + visivel.height - painel[1]
            captura = self.pg.screenshot(region=regiao)
            corte = max(0,int(visivel.top-painel[1]-2)) if visivel is not None else 0
            # Excluir fisicamente os documentos liberados acima do grupo antes do OCR.
            captura_ocr = captura.crop((0,corte,captura.width,captura.height)).convert('RGB')
            captura_ocr.paste((255,255,255),(0,max(0,int(inicio+2-corte)),max(0,int(grupo_x-4)),captura_ocr.height))
            linhas = ler_arvore_com_ocr_windows(captura_ocr,self.verificar)
            for linha in linhas:
                linha['top'] += corte
                for palavra in linha.get('words',[]):
                    palavra['top'] += corte
            if not linhas:
                raise RuntimeError('O Windows não leu os rótulos de Peças sigilosas. Nenhum cadastro foi aberto.')
            atuais = nomes_filhos_sigilosos(linhas, grupo_x, inicio, altura)
            self.log('Filhos de Peças sigilosas lidos nesta faixa: ' + (' | '.join(atuais) if atuais else 'nenhum rótulo de documento nesta faixa'))
            nomes.extend(atuais)
            if any(not re.match(r'^DECISAO(?:\b|$)', principal.normalizar(nome)) for nome in atuais):
                return nomes  # Evidência de outra peça: o cadastro confere todas as petições.
            dados = principal.ler_barra_vertical(controle.handle)
            tem_barra = controle.has_style(0x00200000)
            fim = (not tem_barra or (dados is not None and
                   (dados['sem_rolagem'] or dados['posicao'] >= dados['limite'])))
            if fim:
                if nomes:
                    return nomes
                if visivel is not None:
                    import numpy as np
                    recorte = captura.crop((int(grupo_x + 8), max(0, int(inicio + 2)),
                                             max(int(grupo_x + 9), captura.width - 24), captura.height))
                    rgb = np.asarray(recorte.convert('RGB'))
                    vazio = rgb.size == 0 or int((rgb.mean(axis=2) < 150).sum()) < 6
                    grupo_lido = any('PECAS SIGILOSAS' in principal.normalizar(linha['text']) for linha in linhas)
                    if vazio and grupo_lido:
                        # A expansão pode buscar filhos no servidor depois da primeira captura.
                        self.aguardar(.25)
                        grupo_atual = self.localizar_grupo_sigilo(regiao, tempo=0, opcional=True)
                        if grupo_atual is not None:
                            nova = self.pg.screenshot(region=regiao)
                            y = int(grupo_atual.top + grupo_atual.height - painel[1] + 2)
                            miolo = np.asarray(nova.crop((int(grupo_x + 8), max(0, y),
                                                max(int(grupo_x + 9), nova.width - 24), nova.height)).convert('RGB'))
                            if miolo.size == 0 or int((miolo.mean(axis=2) < 150).sum()) < 6:
                                return []
                        continue
                tentativas_sem_rotulos += 1
                if tentativas_sem_rotulos < 3:
                    self.log('Rótulos ainda não confirmados; aguardar a expansão e reler a mesma faixa de Peças sigilosas.')
                    self.aguardar(.5)
                    continue
                candidatos = [l for l in linhas if l['top'] >= inicio-2]
                detalhe = ' | '.join(f"{l['text']} (recuo {l['left']-grupo_x:.0f})" for l in candidatos)[:400]
                self.log('Leitura não classificada abaixo do grupo: ' + (detalhe or 'sem texto'))
                raise RuntimeError('Nenhum filho legível após três leituras de Peças sigilosas; não é seguro declarar ausência de petições.')
            if dados is None:
                raise RuntimeError('A rolagem da lista virtual não pôde ser conferida; nenhum cadastro foi aberto.')
            if anterior == dados['posicao']:
                raise RuntimeError('A lista virtual não avançou ao conferir o grupo sigiloso.')
            anterior = dados['posicao']
            self.pg.moveTo(int((painel[0] + painel[2]) // 2), int((painel[1] + painel[3]) // 2))
            self.pg.scroll(-1)
            self.aguardar(.25)
        raise RuntimeError('O grupo excedeu o limite de leitura visual; não foi declarada ausência de sigilo.')

    def atualizar_processo_apos_peticoes(self, registro):
        from pywinauto import Desktop
        import win32gui
        import win32process
        import hashlib
        import numpy as np
        self.etapa('reativar os autos, enviar F5 e aguardar atualização da árvore')
        self.ativar_autos()
        cabecalho = self.localizar_unico('sigilo_lista', tempo=10)
        if not self.saj_disponivel(cabecalho):
            raise RuntimeError('A Visualização de Autos não está ativa após fechar o cadastro. F5 não enviado.')
        x, y = int(cabecalho.left + cabecalho.width // 2), int(cabecalho.top + cabecalho.height + 22)
        controle = Desktop(backend='win32').from_point(x, y)
        for _ in range(8):
            self.verificar()
            if controle is None:
                break
            if 'tree' in controle.class_name().lower():
                break
            controle = controle.parent()
        if controle is None or 'tree' not in controle.class_name().lower():
            raise RuntimeError('A árvore do processo não foi localizada para ativação. F5 não enviado.')
        r = controle.rectangle()
        ativo = win32gui.GetForegroundWindow()
        if (not controle.is_visible() or not controle.is_enabled()
                or win32process.GetWindowThreadProcessId(controle.handle)[1] != win32process.GetWindowThreadProcessId(ativo)[1]
                or win32gui.GetAncestor(controle.handle, 2) != win32gui.GetAncestor(ativo, 2)
                or not r.left <= x < r.right or not r.top <= y < r.bottom):
            raise RuntimeError('A árvore não pertence à tela ativa do processo. F5 não enviado.')
        ponto_x = int(r.left + min(110, max(60, (r.right - r.left) // 2)))
        ponto_y = int(r.top + max(7, min(16, cabecalho.height // 2 + 2)))
        ponto = principal.normalizar_regiao((ponto_x - 1, ponto_y - 1, 2, 2), self.pg.size())
        # Verificação do ponto antes do clique; não clicar no ícone de expansão ou em caixa de seleção.
        from pyscreeze import Box
        if not self.saj_disponivel(Box(*ponto)):
            raise RuntimeError('O número do processo está encoberto. F5 não enviado.')
        self.verificar()
        self.pg.click(ponto_x, ponto_y)  # Dar foco à árvore com um clique real.
        self.tecla('home', pausa=.15)  # Trazer a raiz ao topo, mesmo após rolagem.
        if not self.saj_disponivel(cabecalho):
            raise RuntimeError('A árvore perdeu o foco ao localizar o processo. F5 não enviado.')
        self.pg.click(ponto_x, ponto_y)  # Clicar no número do processo já visível.
        self.aguardar(.15)
        if not self.saj_disponivel(cabecalho):
            raise RuntimeError('O processo perdeu o foco antes da atualização. F5 não enviado.')
        self.log('Processo reativado pelo clique na raiz da árvore. Enviar F5 uma única vez.')
        self.tecla('f5', pausa=0)
        limite = time.monotonic() + 15
        self.aguardar(3)
        anterior, estavel = None, 0
        while time.monotonic() < limite:
            self.verificar()
            if self.saj_disponivel(cabecalho):
                atual = Desktop(backend='win32').from_point(x, y)
                for _ in range(8):
                    if atual is None or 'tree' in atual.class_name().lower():
                        break
                    atual = atual.parent()
                if (atual is not None and 'tree' in atual.class_name().lower()
                        and atual.is_visible() and atual.is_enabled()):
                    ret = atual.rectangle()
                    imagem = self.pg.screenshot(region=(int(ret.left), int(ret.top), int(ret.right - ret.left), int(ret.bottom - ret.top)))
                    rgb = np.asarray(imagem.convert('RGB'))
                    if int((rgb.mean(axis=2) < 150).sum()) > 20:
                        assinatura = hashlib.sha256(imagem.tobytes()).hexdigest()
                        estavel = estavel + 1 if assinatura == anterior else 1
                        anterior = assinatura
                        if estavel >= 2:
                            self.log('Árvore do processo disponível e estável após F5. Seguir para conferir a decisão pelo cadeado, sem classificação por OCR.')
                            return
                    else:
                        anterior, estavel = None, 0
                else:
                    anterior, estavel = None, 0
            else:
                anterior, estavel = None, 0
            self.aguardar(min(.25, max(0, limite - time.monotonic())))
        raise RuntimeError('A árvore não ficou disponível após F5. A etapa da decisão não foi iniciada; retiradas salvas foram mantidas.')

    def ha_pecas_sigilosas(self):
        self.etapa('conferir se o grupo Peças sigilosas existe no processo')
        painel = self.arrastar_documentos_ate_fim()
        regiao = (painel[0],painel[1],painel[2]-painel[0],painel[3]-painel[1])
        grupo = self.localizar_grupo_sigilo(regiao,tempo=0,opcional=True)
        if grupo is None:
            self.log('Grupo Peças sigilosas ausente no fim da árvore. Dispensar Cadastro e cadeado; seguir para a próxima ação.')
            return False
        if not self.saj_disponivel(grupo):
            raise RuntimeError('Peças sigilosas foi localizado, mas os autos não estão disponíveis; não foi declarada ausência de sigilo.')
        self.log('Grupo Peças sigilosas presente. Manter sequência aprovada Cadastro → F5 → decisão.')
        return True

    def retirar_sigilo_peticoes(self, registro):
        self.log('Conferir sempre as petições no Cadastro do mesmo processo; decisão será tratada depois do F5 pelo cadeado.')
        motor = PeticoesIntegradas(self, registro)
        self.peticoes_correntes = motor
        anterior = self.monitorar_pendencias
        self.monitorar_pendencias = False
        self.tela_atual = 'cadastro_peticoes'
        try:
            motor.ativar_saj()
            motor.executar_no_processo_atual()
            self.localizar_rotulo_processo(tempo=15)
            self.tela_atual = 'autos'
            return motor.resumo()
        except principal.ParadaSolicitada as exc:
            raise principal.ParadaSolicitada(str(exc) + ' | ' + motor.resumo()) from exc
        except Exception as exc:
            raise RuntimeError(str(exc) + ' | ' + motor.resumo()) from exc
        finally:
            self.log(motor.resumo())
            self.monitorar_pendencias = anterior if self.tela_atual == 'autos' else False

    def mudar_observacao(self, registro):
        texto = registro.get('observacao', registro.get('status', ''))
        if not isinstance(texto, str) or not texto.strip():
            raise ValueError('Status vazio para mudar observação.')
        self.garantir_fluxo()
        copia = dict(registro)
        copia['status'] = texto
        self.observador.processar(copia)
        self.tela_atual = 'fluxo'
        return 'Observação atualizada com o Status; nova pesquisa preparada'

    def atualizar_resumo_acao(self, registro, acao, detalhe, anterior):
        motor = getattr(self, 'peticoes_correntes', None)
        salvas = desconhecidas = None
        if acao == 'peticoes' and motor is not None and getattr(motor, 'registro', None) is registro and getattr(motor, 'salvas', None) is not None:
            salvas = motor.salvas
            desconhecidas = getattr(motor, 'nao_identificadas', 0)
        resumo = resumo_da_acao(acao, detalhe, salvas, desconhecidas or 0)
        if 'quantidade' in resumo:
            resumo['quantidade'] += anterior.get('quantidade', 0)
        self.resumos_acoes[acao] = resumo
        iid = registro.get('_iid_lote')
        if iid is not None:
            self.evento('checkpoint_resumo', (iid, acao, dict(resumo)))

    def executar_acao(self, registro, acoes, acao, funcao):
        if not hasattr(self, 'resumos_acoes'):
            self.resumos_acoes = {}
        anterior = dict(self.resumos_acoes.get(acao, {}))
        anteriores = registro.get('_retomada_concluidas', ())
        if acao in anteriores:
            self.verificar()
            if acao not in self.concluidas:
                self.concluidas.append(acao)
            preservado = registro.get('_retomada_resumos', {}).get(acao)
            if preservado is not None:
                self.resumos_acoes[acao] = dict(preservado)
            elif acao not in self.resumos_acoes:
                self.resumos_acoes[acao] = {'texto': 'Mantida ação já concluída: ' + principal.NOMES_ACOES[acao] + ' (quantidade não registrada)'}
            self.resultados_acoes.append('Mantida ação já concluída: ' + principal.NOMES_ACOES[acao])
            self.log('Retomada: preservar ' + principal.NOMES_ACOES[acao] + ' já concluída neste processo.')
            return
        iid = registro.get('_iid_lote')
        if iid is not None:
            self.evento('checkpoint_acao', (iid, acao, False))
        def executar_com_resumo():
            detalhe = funcao()
            self.atualizar_resumo_acao(registro, acao, detalhe, anterior)
            return detalhe
        try:
            return super().executar_acao(registro, acoes, acao, executar_com_resumo)
        finally:
            # Contabilizar retiradas já salvas mesmo se a etapa falhou depois.
            motor = getattr(self, 'peticoes_correntes', None)
            if acao == 'peticoes' and motor is not None and getattr(motor, 'registro', None) is registro and getattr(motor, 'salvas', None) is not None:
                self.atualizar_resumo_acao(registro, acao, None, anterior)
            # A ação pode ter terminado antes de uma falha no histórico.
            if iid is not None and acao in self.concluidas:
                self.evento('checkpoint_acao', (iid, acao, True))

    def processo(self, registro, acoes):
        self.resumos_acoes = {a: dict(r) for a, r in registro.get('_retomada_resumos', {}).items()}
        self.registro_corrente = registro
        self.monitorar_pendencias = False
        self.pendencias_vistas = 0
        try:
            self.processo_integrado(registro, acoes)
            return resultado_concluido(acoes, self.resumos_acoes)
        finally:
            self.monitorar_pendencias = False
            self.registro_corrente = None

    def processo_integrado(self, registro, acoes):
        acoes = normalizar_acoes(acoes)
        self.sem_pecas_sigilosas = False
        self.decisao_pendente = False
        self.grupo_apos_peticoes = None
        self.acao_atual = ''
        self.tentadas = []
        self.concluidas = []
        self.resultados_acoes = []
        self.preparar_tela(acoes)
        precisa_autos = any(a in acoes for a in ACOES_AUTOS) or ('transicao' in acoes and 'juntada' not in acoes)
        if 'juntada' in acoes:
            self.carregar_processo(registro)
            self.executar_acao(registro, acoes, 'juntada', lambda: self.juntar_pdf(registro))
            self.limpar_para_proximo()
            if precisa_autos or 'observacao' in acoes:
                self.fechar_digitalizacao()
        if precisa_autos:
            self.preparar_autos_do_processo(registro)
        tem_sigilo = self.ha_pecas_sigilosas() if any(a in acoes for a in ('peticoes','sigilo')) else True
        if 'peticoes' in acoes:
            self.executar_acao(registro, acoes, 'peticoes', lambda: self.retirar_sigilo_peticoes(registro) if tem_sigilo else 'Sem peças sigilosas; Cadastro dispensado')
        if 'sigilo' in acoes:

            def sigilo():
                if not tem_sigilo:
                    return 'sem decisão sigilosa'
                return 'Sigilo da Decisão removido' if self.tratar_sigilo() else 'sem decisão sigilosa'
            self.executar_acao(registro, acoes, 'sigilo', sigilo)
        if 'liberacao' in acoes:
            self.executar_acao(registro, acoes, 'liberacao', self.liberar_pecas)
        if 'sem decisão sigilosa' in self.resultados_acoes and 'sem peças ag. liberação' in self.resultados_acoes:
            aviso = 'sem decisão sigilosa e sem peças aguardando liberação'
            self.resultados_acoes = [detalhe for detalhe in self.resultados_acoes if detalhe not in ('sem decisão sigilosa', 'sem peças ag. liberação')]
            self.resultados_acoes.append(aviso)
            self.log(aviso)
        if precisa_autos:
            self.limpar_para_proximo()
        if 'observacao' in acoes:
            self.executar_acao(registro, acoes, 'observacao', lambda: self.mudar_observacao(registro))
        complemento = ' | Pesquisa preparada' if 'observacao' in acoes else ' | Tela limpa'
        return 'Concluído: ' + ' | '.join(self.resultados_acoes) + complemento

    def conferir_prazo_recuperacao(self):
        limite = getattr(self, '_limite_recuperacao', None)
        if limite is not None and time.monotonic() >= limite:
            self._bloqueio_recuperacao = True
            self.log('O SAJ não permitiu preparar o próximo processo em 20 segundos. Lote interrompido; erro original e ações salvas preservados.')
            raise RecuperacaoBloqueada('SAJ indisponível para continuar após o erro.')

    def preparar_proximo_apos_erro(self):
        """Reutiliza Fechar/Limpar aprovados e exige confirmação da limpeza."""
        if self.tela_atual in ('cadastro_peticoes', 'verificando_peticoes'):
            motor = getattr(self, 'peticoes_correntes', None)
            if motor is not None and motor.localizar('titulo', tempo=0, opcional=True):
                # Somente Fechar no cadastro reconhecido. Nunca confirma salvar/descartar.
                motor.clicar('fechar', pausa=.25)
                while motor.localizar('titulo', tempo=0, opcional=True):
                    self.verificar()
                    self.aguardar(.2)
                motor.ancora = None
        if self.tela_atual == 'abrindo_digitalizacao':
            self.abrir_digitalizacao()
        if self.tela_atual == 'digitalizacao':
            self.limpar_para_proximo(recuperar=True)
        elif self.tela_atual in ('fluxo', 'abrindo_fluxo') or not getattr(self, 'autos_hwnd', None):
            self.garantir_fluxo()
            self.observador.recuperar()
            self.tela_atual = 'fluxo'
            # Falha anterior à confirmação dos autos: a próxima consulta terá
            # sua própria abertura inicial, sem reaproveitar campo/handle ausente.
            if not getattr(self, 'autos_hwnd', None):
                self.autos_iniciados = False
                self.autos_hwnd = None
                self.autos_rotulo_relativo = None
        else:
            if getattr(self, 'decisao_pendente', False):
                menu = self.localizar_unico('sigilo_remover', tempo=0, opcional=True)
                if menu is not None:
                    self.validar_menu_remocao_decisao(menu)
                    self.pg.press('esc')
                    self.aguardar(.2)
            # A ativação exige a página conhecida do mesmo SAJ; um modal bloqueia.
            self.ativar_autos()
            self.tela_atual = 'autos'
            self.limpar_para_proximo(recuperar=True)
        # Só liberar os próximos processos depois do retorno da limpeza conferida.
        self._arvore_pendente = False
        self.decisao_pendente = False
        self.grupo_apos_peticoes = None
        self.peticoes_correntes = None
        self.log('Ignorar erros: tela preparada e conferida. Erro mantido; seguir para o próximo processo.')

    def recuperar_ignorando_erros(self):
        self._limite_recuperacao = time.monotonic() + 20
        self.monitorar_pendencias = False
        self.log('Ignorar erros marcado: tentar preparar o próximo processo por até 20 segundos, preservando o resultado da falha.')
        try:
            while True:
                self.verificar()
                try:
                    self.preparar_proximo_apos_erro()
                    return
                except principal.ParadaSolicitada:
                    raise
                except Exception as exc:
                    if isinstance(exc, getattr(self.pg, 'FailSafeException', principal.ParadaSolicitada)):
                        raise principal.ParadaSolicitada('Parada de emergência pelo mouse') from exc
                    self.log('O SAJ ainda não permite seguir: ' + str(exc))
                    self.aguardar(.5)
        finally:
            self._limite_recuperacao = None
            self.monitorar_pendencias = False

    def recuperar_apos_erro(self):
        if getattr(self, 'ignorar_erros', False):
            return self.recuperar_ignorando_erros()

        if getattr(self,'_arvore_pendente',False):
            raise RuntimeError('Lote interrompido neste processo: árvore/rolagem não confirmada. A tela não foi limpa e nenhuma função foi dispensada.')

        if getattr(self, 'decisao_pendente', False):
            self.log('Lote interrompido na decisão: não limpar nem consultar o próximo processo com uma etapa ou menu pendente.')
            raise RuntimeError('Lote interrompido neste processo para conferir a retirada de sigilo da decisão; alterações anteriores mantidas.')

        if self.tela_atual in ('verificando_peticoes', 'cadastro_peticoes', 'abrindo_autos'):
            self.log('Lote interrompido neste processo porque a etapa de petições não terminou. Próximas linhas não serão executadas e a juntada concluída não será repetida automaticamente.')
            raise RuntimeError('Lote interrompido para conferir a etapa de petições; o motivo e as alterações já salvas foram mantidos no resultado.')
        while True:
            self.verificar()
            try:
                if self.tela_atual == 'abrindo_digitalizacao':
                    self.abrir_digitalizacao()
                if self.tela_atual in ('digitalizacao', 'autos'):
                    return super().recuperar_apos_erro()
                self.garantir_fluxo()
                self.observador.recuperar()
                self.tela_atual = 'fluxo'
                return
            except principal.ParadaSolicitada:
                raise
            except Exception as exc:
                self.log('A recuperação da integração ainda não terminou: ' + str(exc) + '. Nova tentativa em 6 segundos.')
                self.evento('fase', 'Aguardando recuperação do SAJ')
                self.aguardar(6)

def visitar_widgets(widget):
    for filho in widget.winfo_children():
        yield filho
        yield from visitar_widgets(filho)

class AplicativoIntegrado(AplicativoPrincipalAprovado):

    def __init__(self, root):
        super().__init__(root)
        self.acoes_vars['observacao'].set(False)
        self.acoes_vars['transicao'].set(False)
        self.acoes_vars['peticoes'].set(False)
        for widget in visitar_widgets(root):
            try:
                texto = str(widget.cget('text'))
            except tk.TclError:
                continue
            if texto.startswith('A ordem é sempre'):
                widget.configure(text='A ordem é sempre 1 → 2 → 3 → 4 → 5.\nMarque apenas as funções desejadas.')
            elif texto == 'Abrir Digitalização de Peças ao iniciar':
                widget.configure(text='Abrir a tela necessária ao iniciar')
            elif texto.startswith('Sem Juntar PDF, basta a coluna Processo.'):
                widget.configure(text='Sem juntada, PDFs não são necessários.\nPara Mudar observação, use Processo e Status.\nO Status será copiado com seu texto original.')
        self.atualizar_opcoes()
        self.evento('log', 'Integração carregada: principal aprovado v9 + observações Beta 12 + transição v1 + petições Beta 14 aprovada (integração em validação).')
        self.evento('log', 'Navegação 1.3: Fluxo/Alt+C/F12 somente na primeira abertura dos autos; próximos processos por Limpar. Digitalização exclusiva para PDF.')

    def calibrar(self):
        if self.executando:
            return
        top = tk.Toplevel(self.root)
        top.title('Calibrar imagens')
        top.resizable(False, False)
        quadro = principal.ttk.Frame(top, padding=16)
        quadro.pack(fill='both', expand=True)
        principal.ttk.Label(quadro, text='Escolha as imagens que deseja calibrar.').pack(anchor='w', pady=(0, 12))
        def geral():
            top.destroy()
            self.calibrar_geral()
        def peticao():
            top.destroy()
            if not hasattr(self, 'calibrador_peticoes'):
                self.calibrador_peticoes = CalibradorPeticoes(self)
            self.calibrador_peticoes.calibrar()
        principal.ttk.Button(quadro, text='Demais funções', command=geral).pack(fill='x', pady=3)
        principal.ttk.Button(quadro, text='Sigilo de petições', command=peticao).pack(fill='x', pady=3)

    def calibrar_geral(self):
        anteriores = set(self.root.winfo_children())
        super().calibrar()
        novos = [widget for widget in self.root.winfo_children() if widget not in anteriores and isinstance(widget, tk.Toplevel)]
        for top in novos:
            for widget in visitar_widgets(top):
                try:
                    texto = str(widget.cget('text'))
                except tk.TclError:
                    continue
                if texto.startswith('Clique em CAPTURAR'):
                    widget.configure(text=texto + '\n\nCADEADO OCULTO (OPCIONAL):\nsigilo_menu_oculto: recorte somente a pequena seta para baixo no fim da barra da árvore superior.\nsigilo_cadeado_menu: selecione a decisão, abra a pequena seta e capture somente o cadeado ativo COM a seta à direita dentro do menu.\nAs imagens da 1.3.11 podem ser reaproveitadas, se já foram calibradas. Só são usadas quando o cadeado normal não aparece.\n\nMUDAR OBSERVAÇÃO:\nReaproveite as imagens obs_ da Beta 12.\nLinha: somente a caixa DESMARCADA da primeira linha, antes dos dois Espaços.\nRodapé: Mostrando 1 de 1.\nTítulo Observação: somente a barra de título; o robô clica na área branca abaixo.\nobs_titulo_digital: título Digitalização de Peças Processuais.\nobs_fechar_digital: X dessa janela, na mesma altura do título.\nNão capture o X que encerra todo o SAJ.\n\nENCERRAR TRANSIÇÃO:\nUse as imagens pend_ do robô aprovado.\nSem a pendência procurada, Enter fecha a janela.\nCom a transição marcada, Alt+C confirma.\nA barra da pesquisa continua opcional quando o campo está visível ou o Windows informa sua posição.')

def aplicar_status(registro, texto, acoes, codigo_manual=None):
    copia = dict(registro)
    copia['status'] = texto
    copia['observacao'] = texto
    erro = copia.get('erro', '')
    if erro in ('Status inválido para Juntar PDF', 'Status vazio para mudar observação'):
        erro = ''
    categoria = principal.normalizar(texto)
    if 'juntada' in acoes:
        copia['codigo'] = codigo_manual or {'IRRISORIO': '938', 'PARCIAL': '939', 'INTEGRAL': '939'}.get(categoria, '')
        if not erro and categoria not in ('IRRISORIO', 'PARCIAL', 'INTEGRAL'):
            erro = 'Status inválido para Juntar PDF'
        if not erro and (not copia.get('pdf')):
            erro = 'PDF ausente ou mais de um correspondente'
    if 'observacao' in acoes and (not texto.strip()) and (not erro):
        erro = 'Status vazio para mudar observação'
    copia['erro'] = erro
    return copia

class MetricasExecucao:
    """Métricas da execução atual; uma linha tem apenas um resultado final vigente."""

    def __init__(self):
        self.inicio = None
        self.fim = None
        self.resultados = {}
        self.acumulado = 0

    def iniciar(self, agora):
        self.inicio = agora
        self.fim = None
        self.resultados.clear()
        self.acumulado = 0

    def retomar(self, agora):
        if self.inicio is None:
            self.iniciar(agora)
        elif self.fim is not None:
            self.acumulado += max(0, self.fim - self.inicio)
            self.inicio = agora
            self.fim = None

    def registrar(self, tipo, dados, agora):
        if self.inicio is None or self.fim is not None:
            return
        if tipo == 'linha':
            iid, texto = dados
            # O histórico pode corrigir um Concluído para Erro. Substituir,
            # nunca acumular eventos da mesma linha nem contar ações isoladas.
            if texto.startswith('Concluído'):
                self.resultados[iid] = 'sucesso'
            elif texto.startswith('Erro'):
                self.resultados[iid] = 'erro'
            else:
                self.resultados.pop(iid, None)
        elif tipo == 'fim':
            self.encerrar(agora)

    def encerrar(self, agora):
        if self.inicio is not None and self.fim is None:
            self.fim = agora

    def valores(self, agora):
        segundos = 0 if self.inicio is None else self.acumulado + max(0, (self.fim if self.fim is not None else agora) - self.inicio)
        sucessos = sum(v == 'sucesso' for v in self.resultados.values())
        erros = sum(v == 'erro' for v in self.resultados.values())
        return segundos, sucessos, erros, segundos / sucessos if sucessos else None


class LoteRetomavel:
    """Estado real do motor na sessão, independente do texto editável da tabela."""
    def __init__(self, ids, assinatura, acoes):
        self.ids = tuple(ids)
        self.assinatura = assinatura
        self.acoes = tuple(acoes)
        self.resultados = {}
        self.concluidas = {}
        self.tentadas = {}
        self.falhas = set()
        self.resumos = {}

    def registrar(self, tipo, dados):
        if tipo == 'linha':
            iid, texto = dados
            self.resultados[iid] = 'sucesso' if texto.startswith('Concluído') else 'pendente'
            if texto.startswith('Erro'):
                self.falhas.add(iid)
            elif texto.startswith('Concluído'):
                self.falhas.discard(iid)
        elif tipo == 'checkpoint_resumo':
            iid, acao, resumo = dados
            self.resumos.setdefault(iid, {})[acao] = dict(resumo)
        elif tipo == 'checkpoint_acao':
            iid, acao, concluida = dados
            self.tentadas.setdefault(iid, set()).add(acao)
            if concluida:
                self.concluidas.setdefault(iid, set()).add(acao)

    def somente_erros(self, existentes):
        existentes = set(existentes)
        return [iid for iid in self.ids if iid in existentes and iid in self.falhas]

    def pendentes(self, existentes):
        existentes = set(existentes)
        return [iid for iid in self.ids if iid in existentes and self.resultados.get(iid) != 'sucesso']


def formatar_duracao(segundos):
    horas, resto = divmod(int(max(0, segundos)), 3600)
    minutos, segundos = divmod(resto, 60)
    return f'{horas:02d}:{minutos:02d}:{segundos:02d}'


class AplicativoVersao11(AplicativoIntegrado):

    def __init__(self, root):
        self.ignorar_erros_var = tk.BooleanVar(master=root, value=False)
        self.metricas = MetricasExecucao()
        self.eventos_metricas = queue.SimpleQueue()
        self.lote_retomavel = None
        self.retomando = False
        self.posicoes_execucao = ()
        self.total_execucao = 0
        self.edicoes_manuais = {}
        self.coluna_editor = None
        self.status_manuais = {}
        super().__init__(root)
        self.compactar_lateral()
        self.organizar_acoes_interface()
        self.tabela.column('status', width=150)
        self.tabela.bind('<Double-1>', self.editar_celula)
        self.tabela.bind('<F2>', lambda evento: self.editar_coluna(getattr(self, 'ultima_coluna', 'processo')))
        self.tabela.bind('<ButtonRelease-1>', self.guardar_coluna, add='+')
        self.tabela.bind('<Control-a>', self.selecionar_todos_processos)
        self.tabela.bind('<Control-A>', self.selecionar_todos_processos)
        self.tabela.configure(selectmode='extended')
        self.menu_processos.insert_command(0, label='Editar célula (F2)', command=lambda: self.editar_coluna(getattr(self, 'ultima_coluna', 'processo')))
        self.menu_processos.add_command(label='Selecionar todos (Ctrl+A)', command=self.selecionar_todos_processos)
        self.btn_exportar = principal.ttk.Button(self.btn_parar.master, text='Exportar relatório', command=self.exportar_relatorio)
        self.btn_exportar.pack(side='right')
        self.btn_retomar = principal.ttk.Button(self.btn_parar.master, text='Retomar lote', command=self.retomar_lote, state='disabled')
        self.btn_retomar_erros = principal.ttk.Button(self.btn_parar.master, text='Retomar erros', command=self.retomar_erros, state='disabled')
        self.evento('log', 'Proteção sem Ctrl+A carregada: ' + str(sum(mod._atalhos_substituidos for mod in (principal, observacao, transicao))) + ' chamadas substituídas nos módulos de base.')
        self.evento('log', 'Todas as colunas: dois cliques ou F2. Enter/Tab salva; Esc cancela. Ctrl/Shift seleciona várias linhas; Ctrl+A seleciona a tabela. Alterações valem nesta sessão, sem modificar o Excel.')
        self.modernizar_layout()
        self.criar_painel_metricas()

    def criar_painel_metricas(self):
        ttk = principal.ttk
        rodape = self.progresso.master
        # Substitui só a apresentação do andamento; mantém a variável da base.
        for widget in rodape.winfo_children():
            if isinstance(widget, ttk.Label) and str(widget.cget('textvariable')) == str(self.atual):
                widget.destroy()
        painel = ttk.Frame(rodape)
        painel.pack(fill='x', pady=2, before=self.progresso)
        painel.columnconfigure(0, weight=1)
        self.resumo_execucao = tk.StringVar(master=self.root)
        self.tempos_execucao = tk.StringVar(master=self.root)
        self.rotulo_resumo = ttk.Label(painel, textvariable=self.resumo_execucao, font=('Segoe UI', 8))
        self.rotulo_resumo.grid(row=0, column=0, sticky='w')
        self.rotulo_tempos = ttk.Label(painel, textvariable=self.tempos_execucao, font=('Segoe UI', 8), anchor='e')
        self.rotulo_tempos.grid(row=0, column=1, sticky='e', padx=(12, 0))
        def ajustar(evento):
            self.rotulo_resumo.configure(wraplength=max(120, evento.width - self.rotulo_tempos.winfo_reqwidth() - 24))
        painel.bind('<Configure>', ajustar)
        self.atualizar_metricas_periodicamente()

    def evento(self, tipo, dados):
        # A thread do motor só envia dados. Todo acesso ao Tk fica na thread UI.
        if tipo == 'atual' and getattr(self, 'posicoes_execucao', ()):
            numero, separador, processo = dados.partition(' • ')
            indice = int(numero.split('/')[0]) - 1
            if 0 <= indice < len(self.posicoes_execucao):
                dados = f'{self.posicoes_execucao[indice]}/{self.total_execucao}' + separador + processo
        elif tipo == 'progresso' and getattr(self, 'posicoes_execucao', ()):
            indice = max(0, min(len(self.posicoes_execucao)-1, round(dados * len(self.posicoes_execucao) / 100)-1))
            dados = self.posicoes_execucao[indice] / self.total_execucao * 100
        if tipo in ('linha', 'fim', 'checkpoint_acao', 'checkpoint_resumo'):
            self.eventos_metricas.put((tipo, dados, time.monotonic()))
        return super().evento(tipo, dados)

    def consumir_metricas(self):
        while True:
            try:
                tipo, dados, instante = self.eventos_metricas.get_nowait()
            except queue.Empty:
                break
            self.metricas.registrar(tipo, dados, instante)
            if getattr(self, 'lote_retomavel', None) is not None:
                self.lote_retomavel.registrar(tipo, dados)

    def exibir_metricas(self):
        if not hasattr(self, 'resumo_execucao'):
            return
        segundos, sucessos, erros, media = self.metricas.valores(time.monotonic())
        self.resumo_execucao.set(f'{self.atual.get()}  |  Concluídos com sucesso: {sucessos}  |  Erros: {erros}')
        media_texto = '—' if media is None else formatar_duracao(media)
        self.tempos_execucao.set(f'Tempo decorrido: {formatar_duracao(segundos)}  |  Tempo médio por processo: {media_texto}')

    def atualizar_metricas_periodicamente(self):
        self.consumir_metricas()
        self.exibir_metricas()
        self.atualizar_botao_retomar()
        self.root.after(250, self.atualizar_metricas_periodicamente)

    def definir_executando(self, ativo):
        if ativo and not self.executando:
            # Só inicia depois que as validações da preparação passaram.
            self.consumir_metricas()
            if self.retomando:
                self.metricas.retomar(time.monotonic())
            else:
                self.metricas.iniciar(time.monotonic())
            self.atual.set('Aguardando primeiro processo')
        elif not ativo:
            self.consumir_metricas()
            self.metricas.encerrar(time.monotonic())
        super().definir_executando(ativo)
        if hasattr(self, 'btn_exportar'):
            self.btn_exportar.configure(state='disabled' if ativo else 'normal')
        self.exibir_metricas()
        self.atualizar_botao_retomar()

    def organizar_acoes_interface(self):
        ttk = principal.ttk
        variaveis = {str(var) for var in self.acoes_vars.values()}
        antigas = [w for w in visitar_widgets(self.root)
                   if isinstance(w, ttk.Checkbutton) and str(w.cget('variable')) in variaveis]
        if len(antigas) != len(ACOES):
            raise RuntimeError('Não foi possível organizar as ações da interface.')
        config = antigas[0].master
        destruindo = set(visitar_widgets(config))
        self.controles = [w for w in self.controles if w not in destruindo]
        for widget in list(config.winfo_children()):
            widget.destroy()
        config.configure(style='Sidebar.TFrame', padding=(12, 10))
        canvas = config.master
        canvas.configure(bg='#ffffff', width=314, highlightthickness=1,
                         highlightbackground='#d9e2ec', highlightcolor='#d9e2ec')
        for irmao in canvas.master.winfo_children():
            if isinstance(irmao, ttk.Scrollbar):
                irmao.pack_forget()
        canvas.master.master.columnconfigure(0, minsize=334)

        self.desdobrar_var = tk.BooleanVar(master=self.root, value=False)
        self.subopcoes_vars = {
            'transicao': {
                'transicao_fila': tk.BooleanVar(master=self.root, value=self.acoes_vars['transicao'].get()),
                'todas': tk.BooleanVar(master=self.root, value=False),
            },
            'sigilo': {
                'peticao': self.acoes_vars['peticoes'],
                'decisao': tk.BooleanVar(master=self.root, value=self.acoes_vars['sigilo'].get()),
            },
        }
        self.titulos_grupos = {}
        self.caixas_acoes_interface = {}
        self.numeros_etapas = {}
        ttk.Label(config, text='Rotina do processo', style='Section.TLabel').pack(anchor='w', pady=(0, 7))

        def caixa(pai, texto, variavel, comando, chave, futuro=False):
            widget = ttk.Checkbutton(pai, text=texto, variable=variavel, command=comando,
                                     style='Future.Action.TCheckbutton' if futuro else 'Action.TCheckbutton')
            self.controles.append(widget)
            self.caixas_acoes_interface[chave] = widget
            return widget

        def breve(pai):
            return ttk.Label(pai, text='EM BREVE', style='Soon.TLabel')

        linhas = ((1, 'desdobrar', 'Desdobrar ordem de bloqueio'),
                  (2, 'transicao', 'Encerrar pendência'), (3, 'juntada', 'Juntar PDF'),
                  (4, 'sigilo', 'Retirar sigilo'), (5, 'liberacao', 'Liberar peças'),
                  (6, 'observacao', 'Mudar observação'))
        for numero, acao, texto in linhas:
            linha = ttk.Frame(config, style='Sidebar.TFrame')
            linha.pack(fill='x', pady=1)
            linha.columnconfigure(1, weight=1)
            numero_widget = ttk.Label(linha, text=str(numero), width=2, anchor='center',
                                      style='Future.Step.TLabel' if acao == 'desdobrar' else 'Step.TLabel')
            numero_widget.grid(row=0, column=0, sticky='n', padx=(0, 7), pady=2)
            self.numeros_etapas[acao] = numero_widget
            if acao in self.subopcoes_vars:
                titulo = ttk.Label(linha, text=texto, style='Group.TLabel')
                titulo.grid(row=0, column=1, columnspan=2, sticky='w', pady=(2, 0))
                self.titulos_grupos[acao] = titulo
                filhos = ttk.Frame(linha, style='Sidebar.TFrame')
                filhos.grid(row=1, column=1, columnspan=2, sticky='w', pady=(1, 2))
                opcoes = (('transicao_fila', 'Transição de Fila', False), ('todas', 'Todas', True)) if acao == 'transicao' else (('peticao', 'Petição', False), ('decisao', 'Decisão', False))
                for chave, nome, futuro in opcoes:
                    item = ttk.Frame(filhos, style='Sidebar.TFrame')
                    item.pack(side='left', padx=(0, 8))
                    widget = caixa(item, nome, self.subopcoes_vars[acao][chave],
                                   lambda g=acao: self.alterar_subopcao(g), chave, futuro)
                    widget.pack(side='left')
                    if futuro:
                        breve(item).pack(side='left', padx=(3, 0))
                self.sincronizar_grupo(acao)
            else:
                variavel = self.desdobrar_var if acao == 'desdobrar' else self.acoes_vars[acao]
                widget = caixa(linha, texto, variavel, self.atualizar_opcoes, acao, acao == 'desdobrar')
                widget.grid(row=0, column=1, sticky='w')
                if acao == 'desdobrar':
                    breve(linha).grid(row=0, column=2, padx=(3, 0))

        ttk.Frame(config, style='Rule.TFrame', height=1).pack(fill='x', pady=(6, 6))
        ttk.Label(config, text='Arquivos', style='Section.TLabel').pack(anchor='w', pady=(0, 5))
        for titulo, variavel, diretorio in (('Planilha Excel', self.planilha, False),
                                           ('PDFs para juntada', self.pasta, True)):
            ttk.Label(config, text=titulo, style='Field.TLabel').pack(anchor='w', pady=(1, 2))
            linha = ttk.Frame(config, style='Sidebar.TFrame')
            linha.pack(fill='x', pady=(0, 4))
            linha.columnconfigure(0, weight=1)
            entrada = ttk.Entry(linha, textvariable=variavel, width=18, style='Modern.TEntry')
            entrada.grid(row=0, column=0, sticky='ew')
            botao = ttk.Button(linha, text='Escolher', width=8, style='Browse.TButton',
                               command=lambda v=variavel, d=diretorio: self.selecionar(v, d))
            botao.grid(row=0, column=1, padx=(5, 0))
            self.controles.extend((entrada, botao))
            if diretorio:
                self.entrada_pasta, self.botao_pasta = entrada, botao
        caixa_inicio = ttk.Checkbutton(config, text='Abrir tela do SAJ ao iniciar', variable=self.inicio,
                                       style='Small.Action.TCheckbutton')
        caixa_inicio.pack(anchor='w', pady=(2, 6))
        self.controles.append(caixa_inicio)
        self.caixa_ignorar_erros = ttk.Checkbutton(config, text='Ignorar erros', variable=self.ignorar_erros_var, style='Small.Action.TCheckbutton')
        self.caixa_ignorar_erros.pack(anchor='w', pady=(0, 6))
        self.controles.append(self.caixa_ignorar_erros)
        conferir = ttk.Button(config, text='Conferir planilha e ações', command=self.conferir, style='Tonal.TButton')
        conferir.pack(fill='x', pady=(0, 5))
        calibrar = ttk.Button(config, text='Calibrar imagens', command=self.calibrar, style='Quiet.TButton')
        calibrar.pack(fill='x')
        self.controles.extend((conferir, calibrar))
        self.atualizar_opcoes()

    def tema(self):
        super().tema()
        s = principal.ttk.Style(self.root)
        fundo, branco, texto, azul = '#eef3f8', '#ffffff', '#24364b', '#005a9e'
        self.root.configure(bg=fundo)
        s.configure('.', font=('Segoe UI', 9), background=fundo, foreground=texto)
        s.configure('TFrame', background=fundo)
        s.configure('TLabel', background=fundo, foreground=texto)
        s.configure('Sidebar.TFrame', background=branco)
        s.configure('Section.TLabel', background=branco, foreground='#164b73', font=('Segoe UI', 10, 'bold'))
        s.configure('Group.TLabel', background=branco, foreground=texto, font=('Segoe UI', 9, 'bold'))
        s.configure('Hint.TLabel', background=branco, foreground='#718296', font=('Segoe UI', 8))
        s.configure('Field.TLabel', background=branco, foreground='#52687e', font=('Segoe UI', 8))
        s.configure('Soon.TLabel', background='#f0f3f7', foreground='#7b8c9e', font=('Segoe UI', 7, 'bold'), padding=(4, 2))
        s.configure('Step.TLabel', background='#e9f2fb', foreground=azul, font=('Segoe UI', 8, 'bold'), padding=(2, 3))
        s.configure('Future.Step.TLabel', background='#f0f3f7', foreground='#8d9baa')
        s.configure('Action.TCheckbutton', background=branco, foreground=texto, font=('Segoe UI', 9), padding=(0, 2))
        s.map('Action.TCheckbutton', background=[('active', branco)], foreground=[('disabled', '#9aa8b6')],
              indicatorbackground=[('disabled', '#edf1f5'), ('selected', azul), ('!selected', branco)])
        s.configure('Future.Action.TCheckbutton', foreground='#8191a3')
        s.map('Future.Action.TCheckbutton', foreground=[('disabled', '#acb7c1'), ('!disabled', '#8191a3')])
        s.configure('Small.Action.TCheckbutton', font=('Segoe UI', 8))
        s.configure('Rule.TFrame', background='#e4ebf2')
        s.configure('TEntry', fieldbackground=branco, foreground=texto, bordercolor='#cfdbe7',
                    lightcolor='#cfdbe7', darkcolor='#cfdbe7', padding=(7, 5))
        s.map('TEntry', bordercolor=[('focus', '#3889c5')], fieldbackground=[('disabled', '#f3f6f9')])
        s.configure('TButton', background=branco, foreground='#36516a', bordercolor='#cfdbe7',
                    lightcolor=branco, darkcolor=branco, padding=(10, 6), font=('Segoe UI', 9))
        s.map('TButton', background=[('disabled', '#f0f3f7'), ('pressed', '#dbe9f5'), ('active', '#eaf3fb')],
              foreground=[('disabled', '#96a5b5')])
        s.configure('Browse.TButton', padding=(7, 5), font=('Segoe UI', 8))
        s.configure('Tonal.TButton', background='#e9f2fb', foreground=azul, bordercolor='#d5e5f5', font=('Segoe UI', 9, 'bold'))
        s.configure('Quiet.TButton', background=branco, foreground='#60758b', bordercolor='#e5ebf2', padding=(8, 5), font=('Segoe UI', 8))
        s.configure('Primary.TButton', background=azul, foreground=branco, bordercolor=azul,
                    font=('Segoe UI', 9, 'bold'), padding=(16, 8))
        s.map('Primary.TButton', background=[('disabled', '#dce5ee'), ('pressed', '#00467c'), ('active', '#0874b8')],
              foreground=[('disabled', '#8da0b2'), ('!disabled', branco)], bordercolor=[('disabled', '#dce5ee'), ('!disabled', azul)])
        s.configure('Stop.TButton', background='#fff8f7', foreground='#b44339', bordercolor='#eed5d1', padding=(13, 8))
        s.map('Stop.TButton', background=[('active', '#fce7e4')])
        s.configure('Treeview', background=branco, fieldbackground=branco, foreground=texto,
                    rowheight=30, bordercolor='#d9e2ec', font=('Segoe UI', 9), relief='flat')
        s.configure('Treeview.Heading', background='#f4f7fb', foreground='#526a81',
                    font=('Segoe UI', 9, 'bold'), padding=(8, 9), relief='flat')
        s.map('Treeview', background=[('selected', '#dcecf9')], foreground=[('selected', '#164b73')])
        s.configure('TNotebook', background=fundo, bordercolor='#d9e2ec', tabmargins=(0, 3, 0, 0))
        s.configure('TNotebook.Tab', background='#e6edf5', foreground='#627b93', padding=(18, 9), font=('Segoe UI', 9))
        s.map('TNotebook.Tab', background=[('selected', branco), ('active', '#edf4fb')], foreground=[('selected', azul)])
        s.configure('Status.TLabel', background=fundo, foreground=azul, font=('Segoe UI', 9, 'bold'))
        s.configure('Horizontal.TProgressbar', background='#147ebc', troughcolor='#dde7f0', borderwidth=0, thickness=5)

    def modernizar_layout(self):
        ttk = principal.ttk
        for widget in list(visitar_widgets(self.root)):
            if not isinstance(widget, tk.Label):
                continue
            if str(widget.cget('text')) != TITULO:
                continue
            cabecalho = widget.master
            cabecalho.unbind('<Configure>')
            for filho in list(cabecalho.winfo_children()):
                filho.destroy()
            cabecalho.configure(bg='#005a9e')
            marca = tk.Frame(cabecalho, bg='#005a9e')
            marca.pack(side='left', fill='x', expand=True, padx=18, pady=10)
            tk.Label(marca, text='Robô Sisbajud TJSP', font=('Segoe UI', 16, 'bold'),
                     bg='#005a9e', fg='white', anchor='w').pack(anchor='w')
            tk.Label(marca, text='Rotinas integradas · Tribunal de Justiça de São Paulo', font=('Segoe UI', 9),
                     bg='#005a9e', fg='#c9e1f4', anchor='w').pack(anchor='w')
            tk.Label(cabecalho, text='INTEGRADO  /  VERSÃO 1.3.28', font=('Segoe UI', 8, 'bold'),
                     bg='#0d6baa', fg='white', padx=10, pady=6).pack(side='right', padx=18)
            break
        self.abas.tab(self.aba_historico, text='Histórico')
        self.tabela.column('processo', width=215, minwidth=190)
        self.tabela.column('status', width=110, minwidth=85, anchor='center')
        self.tabela.column('codigo', width=70, minwidth=60, anchor='center')
        self.tabela.tag_configure('erro', foreground='#b5473c', background='#fff6f4')
        self.tabela.tag_configure('feito', foreground='#238360', background='#f2faf6')
        for barra in self.tabela.master.winfo_children():
            if not isinstance(barra, ttk.Scrollbar):
                continue
            orientacao = str(barra.cget('orient'))
            def rolagem(primeiro, ultimo, widget=barra):
                widget.set(primeiro, ultimo)
                if float(primeiro) <= 0 and float(ultimo) >= 1:
                    widget.grid_remove()
                else:
                    widget.grid()
            self.tabela.configure(**{'xscrollcommand' if orientacao == 'horizontal' else 'yscrollcommand': rolagem})
        self.log.configure(font=('Consolas', 9), bg='white', fg='#3c5268', bd=0, relief='flat', padx=12, pady=12)
        self.btn_excluir.configure(text='Remover da lista', style='Quiet.TButton')
        for botao in (self.btn_lote, self.btn_individual, self.btn_parar, self.btn_exportar):
            botao.pack_forget()
        self.btn_lote.configure(text='Iniciar lote', style='Primary.TButton')
        self.btn_individual.configure(text='Executar selecionado', style='TButton')
        self.btn_parar.configure(style='Stop.TButton')
        self.btn_exportar.configure(style='TButton')
        self.btn_lote.pack(side='left')
        self.btn_individual.pack(side='left', padx=8)
        self.btn_retomar.pack(side='left', padx=(0, 8))
        self.btn_retomar_erros.pack(side='left', padx=(0, 8))
        self.btn_parar.pack(side='left')
        self.btn_exportar.pack(side='right')
        self.progresso.configure(style='Horizontal.TProgressbar')
        self.root.update_idletasks()

    def sincronizar_grupo(self, grupo):
        # Os títulos dos grupos não possuem caixa. Cada filho é independente.
        filhos = self.subopcoes_vars[grupo]
        chave = 'decisao' if grupo == 'sigilo' else 'transicao_fila'
        self.acoes_vars[grupo].set(bool(filhos[chave].get()))

    def alterar_subopcao(self, grupo):
        self.sincronizar_grupo(grupo)
        self.atualizar_opcoes()

    def validar_acoes_disponiveis(self):
        if not hasattr(self, 'subopcoes_vars'):
            return
        pendentes = []
        if self.desdobrar_var.get():
            pendentes.append('Desdobrar ordem de bloqueio')
        if self.subopcoes_vars['transicao']['todas'].get():
            pendentes.append('Encerrar pendência: Todas')
        if pendentes:
            raise ValueError('Estas opções estão preparadas na interface e ainda não estão disponíveis para execução no integrado:\n\n'
                             + '\n'.join(pendentes)
                             + '\n\nDesmarque-as para executar as funções disponíveis.')

    def iniciar(self, lote, retomar=False):
        if self.executando:
            return
        try:
            self.validar_acoes_disponiveis()
        except ValueError as exc:
            principal.messagebox.showinfo('Opções em preparação', str(exc), parent=self.root)
            return
        if self.acoes_vars['peticoes'].get():
            try:
                validar_calibracao_peticoes()
            except Exception as exc:
                principal.messagebox.showerror('Preparação de petições', str(exc), parent=self.root)
                return
        if hasattr(self, 'calibrador_peticoes'):
            for janela in self.calibrador_peticoes.janelas_calibragem:
                if janela.winfo_exists():
                    janela.destroy()
            self.calibrador_peticoes.janelas_calibragem.clear()
        return self.executar_interface(lote, retomar)

    def compactar_lateral(self):
        ttk = principal.ttk
        estilo = ttk.Style(self.root)
        estilo.configure('Compact.TButton', padding=(6, 3), font=('Tahoma', 9))
        estilo.configure('Compact.TCheckbutton', font=('Tahoma', 9), padding=0)
        for widget in list(visitar_widgets(self.root)):
            try:
                texto = str(widget.cget('text'))
            except tk.TclError:
                continue
            if texto.startswith('  BETA:'):
                widget.pack_forget()
            if texto == TITULO:
                widget.configure(pady=6)
        for canvas in list(visitar_widgets(self.root)):
            if not isinstance(canvas, tk.Canvas):
                continue
            quadros = [widget for widget in canvas.winfo_children() if isinstance(widget, ttk.Frame)]
            if not quadros:
                continue
            config = quadros[0]
            for irmao in canvas.master.winfo_children():
                if isinstance(irmao, ttk.Scrollbar):
                    irmao.pack_forget()
            config.configure(padding=4)
            for widget in config.winfo_children():
                try:
                    texto = str(widget.cget('text'))
                except tk.TclError:
                    texto = ''
                ocultar = texto == 'Códigos dos documentos' or texto.startswith('Padrões:') or texto.startswith('Sem juntada, PDFs') or texto.startswith('Sem Juntar PDF,') or texto.startswith('A ordem é sempre') or (texto == 'Configurações da execução') or isinstance(widget, ttk.Separator)
                if ocultar:
                    widget.pack_forget()
                    continue
                if widget.winfo_manager() == 'pack':
                    widget.pack_configure(pady=2)
                if isinstance(widget, ttk.Checkbutton):
                    widget.configure(style='Compact.TCheckbutton')
                    if texto.startswith('1. '):
                        widget.configure(text='1. Encerrar pendência de transição de fila')
                elif isinstance(widget, ttk.Button):
                    widget.configure(style='Compact.TButton')
            canvas.yview_moveto(0)
        self.root.update_idletasks()

    def conferir(self):
        if self.executando or not self.salvar_edicao_codigo():
            return
        try:
            self.validar_acoes_disponiveis()
        except ValueError as exc:
            principal.messagebox.showinfo('Opções em preparação', str(exc), parent=self.root)
            return
        try:
            caminho = str(Path(self.planilha.get()).resolve())
            if caminho != self.planilha_carregada:
                self.status_manuais.clear()
                self.edicoes_manuais.clear()
        except Exception:
            pass
        leitor_anterior = principal.ler_planilha

        def ler_editados(caminho, pasta='', acoes=ACOES):
            registros = ler_planilha(caminho, pasta, acoes)
            for indice, registro in enumerate(registros):
                editados = self.edicoes_manuais.get(registro['linha'], {})
                if editados:
                    registro.update(editados)
                    registros[indice] = registro = self.validar_registro_editado(registro, acoes)
                chave = (registro['linha'], principal.digitos(registro['processo']))
                if chave in self.status_manuais:
                    registros[indice] = aplicar_status(registro, self.status_manuais[chave], acoes, self.codigos_manuais.get(chave))
            return registros
        principal.ler_planilha = ler_editados
        try:
            super().conferir()
            self.lote_retomavel = None
            for iid, registro in self.registros.items():
                edits = self.edicoes_manuais.get(registro['linha'], {})
                if 'resultado' in edits:
                    registro['resultado'] = edits['resultado']
                    self.tabela.set(iid, 'resultado', edits['resultado'])
            self.atualizar_botao_retomar()
        finally:
            principal.ler_planilha = leitor_anterior

    def atualizar_botao_retomar(self):
        if not hasattr(self, 'btn_retomar'):
            return
        lote = self.lote_retomavel
        disponivel = not self.executando and lote is not None and bool(lote.pendentes(self.registros))
        self.btn_retomar.configure(state='normal' if disponivel else 'disabled')
        if hasattr(self, 'btn_retomar_erros'):
            erros = not self.executando and lote is not None and bool(lote.somente_erros(self.registros))
            self.btn_retomar_erros.configure(state='normal' if erros else 'disabled')

    def retomar_lote(self):
        return self.iniciar(True, retomar=True)

    def retomar_erros(self):
        return self.iniciar(True, retomar='erros')

    def preparar_tarefas_interface(self, lote, retomar, acoes):
        assinatura = self.assinatura_conferencia(acoes)
        if self.conferencia != assinatura:
            raise ValueError('As ações, a planilha ou a pasta mudaram. Clique em Conferir planilha e ações novamente.')
        plano = self.lote_retomavel
        if retomar:
            if plano is None or plano.assinatura != assinatura or plano.acoes != tuple(acoes):
                raise ValueError('Não há lote compatível para retomar nesta sessão. Confira a planilha e inicie um novo lote.')
            ids = plano.somente_erros(self.registros) if retomar == 'erros' else plano.pendentes(self.registros)
        else:
            ids = list(self.tabela.get_children() if lote else self.tabela.selection())
            if not lote and len(ids) != 1:
                raise ValueError('Selecione exatamente um processo para Executar selecionado.')
        anteriores = principal.ler_historico() if 'juntada' in acoes else set()
        tarefas = []
        for iid in ids:
            registro = self.registros[iid]
            if registro['erro']:
                if retomar or not lote:
                    raise ValueError(f'{registro["processo"]}: {registro["erro"]}')
                continue
            copia = dict(registro)
            feitas = plano.concluidas.get(iid, set()) if retomar else set()
            tentativa_incerta = retomar and 'juntada' in plano.tentadas.get(iid, set()) and 'juntada' not in feitas
            if 'juntada' in acoes and 'juntada' not in feitas and (principal.digitos(registro['processo']) in anteriores or tentativa_incerta):
                if lote and not retomar:
                    self.tabela.set(iid, 'resultado', 'Juntada já tentada no histórico — revisar; nenhuma ação iniciada')
                    continue
                if not principal.messagebox.askyesno('Juntada já tentada',
                        f'{registro["processo"]}: há uma tentativa anterior de juntada sem conclusão confirmada nesta sessão. '
                        'Confira o SAJ para evitar PDF duplicado. Deseja executar a juntada novamente?', parent=self.root):
                    return None
            if 'juntada' in acoes:
                principal.validar_codigo(registro['codigo'])
            copia['_iid_lote'] = iid
            copia['_retomada_concluidas'] = tuple(feitas)
            copia['_retomada_resumos'] = {a: dict(r) for a, r in plano.resumos.get(iid, {}).items()} if retomar else {}
            tarefas.append((iid, copia))
        if not tarefas:
            raise ValueError('Não há processos pendentes elegíveis para esta execução.')
        return tarefas, assinatura

    def executar_interface(self, lote, retomar=False):
        if self.executando or not self.salvar_edicao_codigo():
            return
        try:
            acoes = self.opcoes_execucao()
            # Mesmas dependências e preparação do início aprovado.
            import pyautogui, pyperclip, cv2, pywinauto
            preparado = self.preparar_tarefas_interface(lote, retomar, acoes)
            if preparado is None:
                return
            tarefas, assinatura = preparado
            erros = principal.validar_referencias(principal.imagens_necessarias(acoes, self.inicio.get()))
            if erros:
                raise ValueError('Calibre ou substitua estas imagens antes de iniciar:\n\n' + '\n\n'.join(erros))
        except Exception as exc:
            principal.messagebox.showerror('Preparação', str(exc), parent=self.root)
            return
        # Troca o estado somente depois que toda a preparação foi aceita.
        self.consumir_metricas()
        if not retomar:
            self.lote_retomavel = LoteRetomavel([iid for iid, _ in tarefas], assinatura, acoes)
        ordem = [iid for iid in self.lote_retomavel.ids if iid in self.registros]
        self.posicoes_execucao = tuple(ordem.index(iid) + 1 for iid, _ in tarefas)
        self.total_execucao = len(ordem)
        self.retomando = retomar
        self.definir_executando(True)
        self.retomando = False
        self.parar.clear()
        self.progresso['value'] = (self.posicoes_execucao[0]-1) / self.total_execucao * 100
        self.estado.set('Retomando somente erros' if retomar == 'erros' else 'Retomando lote' if retomar else 'Preparando execução')
        inicio = self.inicio.get()
        self.root.iconify()
        ignorar_erros = self.ignorar_erros_var.get()
        def trabalho():
            try:
                motor = MotorIntegrado(self.parar, self.evento)
                motor.ignorar_erros = ignorar_erros
                motor.executar(tarefas, acoes, inicio)
            except Exception as exc:
                self.evento('fase', 'Execução interrompida')
                self.evento('log', str(exc))
            finally:
                self.evento('fim', None)
        threading.Thread(target=trabalho, daemon=True).start()

    def selecionar_todos_processos(self, event=None):
        if not self.executando and self.salvar_edicao_codigo():
            self.tabela.selection_set(self.tabela.get_children())
        return 'break'

    def guardar_coluna(self, event):
        coluna = self.tabela.identify_column(event.x)
        if coluna in ('#1', '#2', '#3', '#4'):
            self.ultima_coluna = ('processo', 'status', 'codigo', 'resultado')[int(coluna[1:])-1]

    def editar_celula(self, event):
        if self.tabela.identify_region(event.x, event.y) != 'cell':
            return 'break'
        coluna = self.tabela.identify_column(event.x)
        if coluna not in ('#1', '#2', '#3', '#4'):
            return 'break'
        return self.editar_coluna(('processo', 'status', 'codigo', 'resultado')[int(coluna[1:])-1], event)

    def editar_status(self, event=None):
        return self.editar_coluna('status', event)

    def editar_codigo(self, event=None):
        return self.editar_coluna('codigo', event)

    def editar_coluna(self, coluna, event=None):
        if self.executando or not self.salvar_edicao_codigo():
            return 'break'
        selecionadas = self.tabela.selection()
        iid = self.tabela.identify_row(event.y) if event is not None else self.tabela.focus() or (selecionadas[0] if selecionadas else '')
        if iid not in self.registros:
            return 'break'
        self.ultima_coluna = coluna
        self.tabela.focus(iid)
        if iid not in selecionadas:
            self.tabela.selection_set(iid)
        self.tabela.see(iid)
        self.tabela.update_idletasks()
        caixa = self.tabela.bbox(iid, coluna)
        if not caixa:
            return 'break'
        x, y, largura, altura = caixa
        editor = principal.ttk.Entry(self.tabela)
        editor.insert(0, self.tabela.set(iid, coluna))
        editor.place(x=x, y=y, width=largura, height=altura)
        self.editor_codigo, self.editor_codigo_iid, self.coluna_editor = editor, iid, coluna
        self.editando_status = coluna == 'status'
        def confirmar(evento=None):
            if self.salvar_edicao_codigo():
                self.tabela.focus_set()
            return 'break'
        editor.bind('<Return>', confirmar)
        editor.bind('<Tab>', confirmar)
        editor.bind('<Escape>', self.cancelar_edicao_codigo)
        editor.select_range(0, 'end')
        editor.focus_set()
        return 'break'

    def cancelar_edicao_codigo(self, event=None):
        self.coluna_editor = None
        self.editando_status = False
        return super().cancelar_edicao_codigo(event)

    def validar_registro_editado(self, registro, acoes):
        novo = dict(registro)
        chave = principal.digitos(novo['processo'])
        erro = ''
        if len(chave) != 20:
            erro = 'Processo deve ser Texto com 20 dígitos'
        elif any(r['linha'] != novo['linha'] and principal.digitos(r['processo']) == chave for r in self.registros.values()):
            erro = 'Processo repetido na planilha'
        novo['observacao'] = novo.get('status', '')
        if 'juntada' in acoes:
            pdfs = [p for p in Path(self.pasta.get()).glob('*') if p.is_file() and p.suffix.lower() == '.pdf' and principal.digitos(p.stem) == chave]
            novo['pdf'] = str(pdfs[0].resolve()) if len(pdfs) == 1 else ''
            if not erro and principal.normalizar(novo.get('status', '')) not in ('IRRISORIO', 'PARCIAL', 'INTEGRAL'):
                erro = 'Status inválido para Juntar PDF'
            if not erro and len(pdfs) != 1:
                erro = 'PDF ausente ou mais de um correspondente'
        if 'observacao' in acoes and not novo.get('status', '').strip() and not erro:
            erro = 'Status vazio para mudar observação'
        novo['erro'] = erro
        return novo

    def salvar_edicao_codigo(self, event=None):
        editor = getattr(self, 'editor_codigo', None)
        if editor is None:
            return True
        iid, coluna = self.editor_codigo_iid, self.coluna_editor
        original = self.registros[iid]
        texto = editor.get()
        try:
            acoes = self.opcoes_execucao()
            if coluna == 'processo':
                texto = texto.strip()
                if len(principal.digitos(texto)) != 20:
                    raise ValueError('O número do processo precisa conter 20 dígitos.')
                if any(k != iid and principal.digitos(r['processo']) == principal.digitos(texto) for k,r in self.registros.items()):
                    raise ValueError('Este processo já existe na lista.')
            elif coluna == 'codigo' and (texto.strip() or 'juntada' in acoes):
                texto = principal.validar_codigo(texto)
            novo = dict(original)
            novo[coluna] = texto
            if coluna == 'status':
                novo['codigo'] = {'IRRISORIO': '938', 'PARCIAL': '939', 'INTEGRAL': '939'}.get(principal.normalizar(texto), novo.get('codigo', ''))
                manual = self.codigos_manuais.get((novo['linha'], principal.digitos(novo['processo'])))
                if manual is not None:
                    novo['codigo'] = manual
            if coluna != 'resultado':
                novo = self.validar_registro_editado(novo, acoes)
        except ValueError as exc:
            principal.messagebox.showerror('Valor inválido', str(exc), parent=self.root)
            editor.focus_set()
            return False
        self.registros[iid] = novo
        edits = self.edicoes_manuais.setdefault(novo['linha'], {})
        edits[coluna] = texto
        chave = (novo['linha'], principal.digitos(novo['processo']))
        if coluna == 'status':
            self.status_manuais[chave] = texto
            edits['codigo'] = novo.get('codigo', '')
        elif coluna == 'codigo':
            self.codigos_manuais[chave] = texto
        if coluna == 'processo' and texto != original['processo']:
            novo['resultado'] = ''
            novo['tentado'] = False
            edits.pop('resultado', None)
            self.metricas.resultados.pop(iid, None)
            if self.lote_retomavel is not None:
                for mapa in (self.lote_retomavel.resultados, self.lote_retomavel.concluidas, self.lote_retomavel.tentadas, self.lote_retomavel.resumos):
                    mapa.pop(iid, None)
                self.lote_retomavel.falhas.discard(iid)
        # Resultado é uma anotação editável, sem fabricar execução ou sucesso.
        resultado = novo['erro'] or novo.get('resultado') or 'Pronto para as ações selecionadas'
        if coluna == 'resultado':
            resultado = texto
        for nome in ('processo', 'status', 'codigo'):
            self.tabela.set(iid, nome, novo.get(nome, ''))
        self.tabela.set(iid, 'resultado', resultado)
        self.tabela.item(iid, tags=('erro',) if novo['erro'] or resultado.startswith(('Erro','Interrompido')) else ())
        self.cancelar_edicao_codigo()
        self.atualizar_resumo()
        self.exibir_metricas()
        self.atualizar_botao_retomar()
        self.estado.set(f'{coluna.upper()} atualizado nesta sessão')
        self.evento('log', f'{coluna.upper()} editado para o processo {novo["processo"]}')
        return True

    def excluir_selecionados(self, event=None):
        resultado = super().excluir_selecionados(event)
        self.atualizar_botao_retomar()
        return resultado

    def exportar_relatorio(self):
        if self.executando or not self.salvar_edicao_codigo():
            return
        ids = self.tabela.get_children()
        if not ids:
            principal.messagebox.showinfo('Relatório', 'Não há processos na lista.', parent=self.root)
            return
        caminho = principal.filedialog.asksaveasfilename(parent=self.root, title='Exportar relatório de resultados', defaultextension='.xlsx', initialfile='relatorio_sisbajud_' + time.strftime('%Y%m%d_%H%M%S') + '.xlsx', filetypes=[('Excel', '*.xlsx'), ('CSV', '*.csv')])
        if not caminho:
            return
        cabecalhos = ['Linha na planilha', 'Processo', 'STATUS', 'Código', 'Resultado']
        linhas = []
        for iid in ids:
            registro = self.registros[iid]
            linhas.append([str(registro['linha']), registro['processo'], registro.get('status', ''), registro.get('codigo', ''), str(self.tabela.set(iid, 'resultado'))])
        try:
            if Path(caminho).suffix.lower() == '.csv':
                import csv

                def seguro(valor):
                    texto = str(valor)
                    if texto.lstrip().startswith(('=', '+', '-', '@')):
                        return "'" + texto
                    return texto
                with open(caminho, 'w', encoding='utf-8-sig', newline='') as arquivo:
                    escritor = csv.writer(arquivo, delimiter=';')
                    escritor.writerow(cabecalhos)
                    escritor.writerows([[seguro(valor) for valor in linha] for linha in linhas])
            else:
                from openpyxl import Workbook
                from openpyxl.styles import Font, PatternFill, Alignment
                livro = Workbook()
                folha = livro.active
                folha.title = 'Resultados'
                for numero, linha in enumerate([cabecalhos] + linhas, 1):
                    for coluna, valor in enumerate(linha, 1):
                        celula = folha.cell(numero, coluna, str(valor))
                        celula.data_type = 's'
                        celula.alignment = Alignment(vertical='top', wrap_text=True)
                for celula in folha[1]:
                    celula.font = Font(bold=True, color='FFFFFF')
                    celula.fill = PatternFill('solid', fgColor='005A9E')
                larguras = {'A': 18, 'B': 30, 'C': 38, 'D': 12, 'E': 100}
                for coluna, largura in larguras.items():
                    folha.column_dimensions[coluna].width = largura
                folha.freeze_panes = 'A2'
                folha.auto_filter.ref = folha.dimensions
                livro.save(caminho)
                livro.close()
            self.estado.set('Relatório exportado')
            self.evento('log', 'Relatório exportado: ' + caminho)
            principal.messagebox.showinfo('Relatório', 'Relatório exportado com sucesso.', parent=self.root)
        except Exception as exc:
            principal.messagebox.showerror('Exportar relatório', str(exc), parent=self.root)
class AplicativoVisual(AplicativoVersao11):
    """Apresentação moderna sobre os mesmos controles e motores aprovados."""

    def __init__(self, root):
        self.icones_visuais = {}
        self.badges_status = {}
        self._selecao_ancora = None
        self._caixas_desenhadas = {}
        super().__init__(root)
        self.aplicar_visual()

    def icone(self, nome, cor='#12579b', tamanho=20):
        chave = nome, cor, tamanho
        if chave in self.icones_visuais:
            return self.icones_visuais[chave]
        from PIL import Image, ImageDraw, ImageTk
        escala = 4
        im = Image.new('RGBA', (24*escala,24*escala))
        d = ImageDraw.Draw(im)
        def linha(pontos, largura=1.7):
            d.line([(int(x*escala),int(y*escala)) for x,y in pontos],fill=cor,width=max(1,int(largura*escala)),joint='curve')
        def rect(caixa,raio=2):
            d.rounded_rectangle(tuple(int(v*escala) for v in caixa),radius=raio*escala,outline=cor,width=2*escala)
        def circulo(caixa):d.ellipse(tuple(int(v*escala) for v in caixa),outline=cor,width=2*escala)
        if nome=='play':linha([(6,3),(21,12),(6,21),(6,3)])
        elif nome=='clock':circulo((3,3,21,21));linha([(12,6),(12,12),(17,15)])
        elif nome=='check':circulo((2,2,22,22));linha([(6,12),(10,16),(18,8)],2)
        elif nome=='warn':linha([(12,2),(23,21),(1,21),(12,2)]);linha([(12,8),(12,14)],2);circulo((11,17,13,19))
        elif nome=='stop':rect((4,4,20,20),1)
        elif nome=='retry':linha([(20,8),(20,3),(15,3)]);linha([(20,4),(17,2),(9,2),(3,7),(2,15),(7,21),(15,22),(21,18)])
        elif nome=='list':
            for y in (5,12,19):rect((2,y-1,4,y+1),0);linha([(8,y),(22,y)])
        elif nome=='layers':
            for y in (7,12,17):linha([(2,y),(12,y-5),(22,y),(12,y+5),(2,y)])
        elif nome=='folder':linha([(2,20),(2,5),(10,5),(12,8),(22,8),(22,20),(2,20)]);linha([(2,11),(22,11)])
        elif nome=='trash':linha([(4,6),(20,6)]);rect((7,2,17,6),1);linha([(6,7),(7,22),(17,22),(18,7)]);linha([(10,10),(10,18)]);linha([(14,10),(14,18)])
        elif nome=='file':linha([(5,2),(15,2),(21,8),(21,22),(5,22),(5,2)]);linha([(15,2),(15,8),(21,8)]);linha([(9,12),(17,12)]);linha([(9,16),(17,16)])
        elif nome=='lock':rect((5,10,19,22),2);d.arc((8*escala,1*escala,16*escala,15*escala),180,360,fill=cor,width=2*escala);linha([(8,7),(8,11)]);linha([(16,7),(16,11)])
        elif nome=='report':
            linha([(3,2),(3,22),(22,22)]);rect((7,13,9,19),0);rect((13,8,15,19),0);rect((19,3,21,19),0)
        elif nome=='gear':
            circulo((5,5,19,19));circulo((9,9,15,15))
            for pontos in ([(12,1),(12,5)],[(12,19),(12,23)],[(1,12),(5,12)],[(19,12),(23,12)],[(4,4),(7,7)],[(17,17),(20,20)],[(4,20),(7,17)],[(17,7),(20,4)]):linha(pontos,2)
        elif nome=='help':circulo((2,2,22,22));linha([(8,8),(10,5),(15,5),(17,8),(16,11),(12,13),(12,15)]);circulo((11,18,13,20))
        elif nome=='justice':
            linha([(12,2),(12,22)]);linha([(5,22),(19,22)]);linha([(3,6),(21,6)]);linha([(6,6),(2,15),(10,15),(6,6)]);linha([(18,6),(14,15),(22,15),(18,6)])
        elif nome in ('box','box_checked'):
            rect((4,4,20,20),3)
            if nome=='box_checked':linha([(7,12),(11,16),(18,8)],2)
        else:circulo((3,3,21,21));linha([(8,12),(16,12)])
        im=im.resize((tamanho,tamanho),Image.Resampling.LANCZOS)
        foto=ImageTk.PhotoImage(im,master=self.root)
        self.icones_visuais[chave]=foto
        return foto

    def tema(self):
        super().tema()
        s=principal.ttk.Style(self.root)
        s.configure('.',font=('Segoe UI',9),background='#eef4fc',foreground='#13283e')
        s.configure('TFrame',background='#eef4fc')
        s.configure('TLabel',background='#eef4fc')
        s.configure('Sidebar.TFrame',background='#ffffff')
        s.configure('Group.TLabel',font=('Segoe UI',9,'bold'),foreground='#152d47')
        s.configure('Section.TLabel',font=('Segoe UI',11,'bold'),foreground='#102d4e')
        s.configure('Future.Action.TCheckbutton',font=('Segoe UI',8),padding=0)
        s.configure('Treeview',font=('Segoe UI',9),rowheight=38,background='#ffffff',fieldbackground='#ffffff',bordercolor='#e0e8f3',relief='flat')
        s.configure('Treeview.Heading',font=('Segoe UI',9,'bold'),foreground='#193753',background='#eaf1fc',padding=(8,11),relief='flat')
        s.map('Treeview',background=[('selected','#dcecff')],foreground=[('selected','#123d66')])
        s.configure('TNotebook',background='#eef4fc',bordercolor='#dbe5f3')
        s.configure('TNotebook.Tab',font=('Segoe UI',10,'bold'),padding=(20,11),background='#e4edfb')
        s.map('TNotebook.Tab',background=[('selected','#ffffff')],foreground=[('selected','#075fbb')])
        s.configure('TButton',font=('Segoe UI',9),padding=(12,8),background='#ffffff',bordercolor='#d3deed',foreground='#183653')
        s.map('TButton',background=[('active','#e6f0ff'),('pressed','#d4e5fc')])
        s.configure('Primary.TButton',font=('Segoe UI',9,'bold'),background='#0867c9',bordercolor='#0867c9',padding=(14,9))
        s.map('Primary.TButton',background=[('disabled','#dce6f2'),('pressed','#074e98'),('active','#0879e4')],foreground=[('disabled','#8c9cb2'),('!disabled','#ffffff')])
        s.configure('Stop.TButton',background='#fff0f1',foreground='#c13246',bordercolor='#f0c8ce',padding=(13,9))
        s.configure('Horizontal.TProgressbar',background='#0877ed',troughcolor='#cfdbec',bordercolor='#cfdbec',thickness=12)
        s.configure('Field.TLabel',font=('Segoe UI',8),foreground='#50657f')
        s.configure('Action.TCheckbutton',font=('Segoe UI',9),padding=(0,2))
        s.configure('Status.TLabel',font=('Segoe UI',9,'bold'),foreground='#123d6d')

    def aplicar_visual(self):
        ttk=principal.ttk
        self.root.configure(bg='#eef4fc')
        self.root.minsize(1000,640)
        cabecalho=next(w for w in self.root.winfo_children() if isinstance(w,tk.Frame) and w.winfo_manager()=='pack')
        for filho in cabecalho.winfo_children():filho.destroy()
        cabecalho.configure(bg='#062c60',height=76)
        cabecalho.pack_propagate(False)
        fundo=tk.Canvas(cabecalho,height=76,highlightthickness=0,bd=0)
        fundo.place(x=0,y=0,relwidth=1,relheight=1)
        def desenhar(e):
            fundo.delete('all')
            for x in range(0,e.width,4):
                f=max(0,x-600)/max(1,e.width-600)
                cor='#%02x%02x%02x'%(7,int(55+36*f),int(110+53*f))
                fundo.create_rectangle(x,0,x+4,e.height,fill=cor,outline=cor)
            # Geometria discreta no cabeçalho, sem imagem externa ou brasão oficial.
            for i in range(8):fundo.create_line(e.width-360+i*35,0,e.width-440+i*35,76,fill='#17528b',width=10)
        fundo.bind('<Configure>',desenhar)
        marca=tk.Label(cabecalho,image=self.icone('justice','#ffffff',37),bg='#07376e')
        marca.place(x=26,y=12)
        tk.Label(cabecalho,text='TJSP',bg='#07376e',fg='#cde5ff',font=('Segoe UI',8,'bold')).place(x=29,y=51)
        tk.Frame(cabecalho,bg='#91b3d7',width=1,height=43).place(x=87,y=16)
        tk.Label(cabecalho,text='Robô Sisbajud TJSP',bg='#07376e',fg='#ffffff',font=('Segoe UI',17,'bold')).place(x=108,y=11)
        tk.Label(cabecalho,text='Rotinas integradas · Tribunal de Justiça de São Paulo',bg='#07376e',fg='#d6e8fc',font=('Segoe UI',9)).place(x=110,y=42)
        status=tk.Label(cabecalho,text='●  Integrado',bg='#0b4d8d',fg='#57e5ad',font=('Segoe UI',9))
        status.place(relx=1,x=-345,y=26,anchor='w')
        tk.Label(cabecalho,text='Versão 1.3.28',bg='#255b93',fg='#ffffff',font=('Segoe UI',9),padx=12,pady=5).place(relx=1,x=-237,y=20,anchor='w')
        for nome,x,comando in [('gear',-75,self.calibrar),('help',-34,self.ajuda_visual)]:
            botao=tk.Button(cabecalho,image=self.icone(nome,'#e0edff',20),command=comando,bg='#0c4785',activebackground='#2466a9',bd=0,highlightthickness=0,cursor='hand2')
            botao.place(relx=1,x=x,y=26,width=24,height=24)
            self.controles.append(botao)
        corpo=self.abas.master
        rodape=self.progresso.master
        corpo.pack_configure(padx=(106,4),pady=(4,0))
        rodape.pack_configure(padx=(106,4))
        corpo.columnconfigure(0,minsize=286)
        lateral=self.caixa_ignorar_erros.master
        lateral.configure(padding=(10,10))
        canvas=lateral.master
        canvas.configure(width=276,bg='#ffffff',highlightbackground='#d8e3f1')
        for numero in self.numeros_etapas.values():numero.configure(width=2)
        for chave,widget in self.titulos_grupos.items():
            widget.configure(image=self.icone('lock' if chave=='sigilo' else 'check',tamanho=18),compound='left',padding=(0,0,4,0))
        for chave,nome in [('desdobrar','layers'),('juntada','file'),('liberacao','layers'),('observacao','list')]:
            self.caixas_acoes_interface[chave].configure(image=self.icone(nome,tamanho=17),compound='left')
        self.caixas_acoes_interface['desdobrar'].configure(text='Desdobrar ordem\nde bloqueio')
        self.criar_navegacao_visual(cabecalho)
        self.abas.tab(0,text='Processos',image=self.icone('list'),compound='left')
        self.abas.tab(self.aba_historico,text='Histórico',image=self.icone('clock'),compound='left')
        self.abas.bind('<<NotebookTabChanged>>',lambda e:self.realcar_navegacao(),add='+')
        self.criar_resumo_visual()
        self.tabela.configure(show='tree headings')
        self.tabela.column('#0',width=34,minwidth=34,stretch=False,anchor='center')
        self.tabela.heading('#0',text='',image=self.icone('box',tamanho=17),command=self.alternar_todos_visual)
        self.tabela.column('processo',width=205,minwidth=185)
        self.tabela.column('status',width=108,minwidth=100)
        self.tabela.column('codigo',width=58,minwidth=50)
        self.tabela.tag_configure('erro',foreground='#c22e42',background='#fff5f5')
        self.tabela.tag_configure('feito',foreground='#25764f',background='#ffffff')
        self.tabela.tag_configure('alternada',background='#f6f9ff')
        self.tabela.bind('<Button-1>',self.clique_caixa_visual,add='+')
        self.tabela.bind('<ButtonRelease-1>',self.registrar_ancora_visual,add='+')
        self.tabela.bind('<<TreeviewSelect>>',lambda e:self.root.after_idle(self.atualizar_caixas_visuais),add='+')
        for botao,nome in [(self.btn_lote,'play'),(self.btn_individual,'play'),(self.btn_retomar,'retry'),(self.btn_retomar_erros,'warn'),(self.btn_parar,'stop'),(self.btn_exportar,'report'),(self.btn_excluir,'trash')]:
            botao.configure(image=self.icone(nome,'#ffffff' if botao==self.btn_lote else '#c13246' if botao==self.btn_parar else '#294a70',17),compound='left')
        for botao in (self.btn_lote,self.btn_individual,self.btn_retomar,self.btn_retomar_erros,self.btn_parar):botao.pack_configure(padx=(0,7))
        self.btn_excluir.configure(text='Remover da lista')
        painel=self.rotulo_resumo.master
        self.rotulo_resumo.grid_configure(row=0,column=0)
        self.rotulo_tempos.grid_configure(row=0,column=3,padx=(12,0))
        painel.columnconfigure(0,weight=0)
        painel.columnconfigure(1,weight=1)
        self.progresso.destroy()
        self.progresso=ttk.Progressbar(painel,maximum=100,style='Horizontal.TProgressbar',length=180)
        self.progresso.grid(row=0,column=1,sticky='ew',padx=(14,4))
        self.percentual_visual=tk.StringVar(value='0%')
        ttk.Label(painel,textvariable=self.percentual_visual,font=('Segoe UI',8,'bold'),foreground='#0664c4').grid(row=0,column=2,padx=(2,0))
        painel.unbind('<Configure>')
        def ajustar(e):
            self.rotulo_resumo.configure(wraplength=0)
            self.rotulo_tempos.configure(wraplength=max(200,min(395,int(e.width*.35))))
        painel.bind('<Configure>',ajustar)
        self.atualizar_visual_periodicamente()

    def ajuda_visual(self):
        principal.messagebox.showinfo('Como usar',
            'Confira a planilha e marque as ações desejadas.\n\n'
            'Dois cliques ou F2 editam uma célula. Use as caixas, Ctrl ou Shift para selecionar linhas.\n\n'
            'Retomar lote continua os pendentes. Retomar erros executa somente os processos que falharam.\n'
            'Ignorar erros tenta seguir após preparar a próxima consulta.\n\n'
            'Os relatórios preservam os resultados e o histórico reúne os detalhes da execução.',parent=self.root)

    def criar_navegacao_visual(self,cabecalho):
        rail=tk.Frame(self.root,bg='#062b5b',width=106)
        self.rail_visual=rail
        rail.place(x=0,y=76,width=106,relheight=1,height=-76)
        self.botoes_navegacao={}
        for chave,texto,icone,comando in [('execucao','Execução','play',lambda:self.abas.select(0)),('historico','Histórico','clock',self.mostrar_historico),('relatorios','Relatórios','report',self.exportar_relatorio),('configuracoes','Configurações','gear',self.calibrar)]:
            botao=tk.Button(rail,text=texto,image=self.icone(icone,'#dceaff',17),compound='left',command=comando,
                bg='#062b5b',fg='#e4efff',activebackground='#0a66bc',activeforeground='#ffffff',bd=0,highlightthickness=0,
                anchor='w',padx=7,pady=14,font=('Segoe UI',8),cursor='hand2',disabledforeground='#607b9e')
            botao.pack(fill='x',pady=(4,0));self.botoes_navegacao[chave]=botao
            if chave in ('relatorios','configuracoes'):self.controles.append(botao)
        tk.Label(rail,text='TJSP\nAUTOMAÇÃO',bg='#062b5b',fg='#7899c2',font=('Segoe UI',7,'bold'),justify='center').pack(side='bottom',pady=20)
        self.realcar_navegacao()

    def realcar_navegacao(self):
        ativo='historico' if self.abas.select()==str(self.aba_historico) else 'execucao'
        for chave,botao in self.botoes_navegacao.items():botao.configure(bg='#0868bd' if chave==ativo else '#062b5b')

    def criar_resumo_visual(self):
        barra=self.btn_excluir.master
        barra.configure(style='Sidebar.TFrame',padding=(10,9))
        for w in barra.winfo_children():
            if isinstance(w,principal.ttk.Label):w.pack_forget()
        self.cartoes_resumo=[]
        for nome,cor,icone,subtitulo in [('processos','#1675cb','layers','Total da lista'),('validos','#269852','check','Prontos para execução'),('pendencias','#d83c51','warn','Conferência da planilha')]:
            card=tk.Frame(barra,bg='#ffffff')
            card.pack(side='left',padx=(2,18),fill='y')
            tk.Label(card,image=self.icone(icone,cor,27),bg='#ffffff').pack(side='left',padx=(2,8))
            textos=tk.Frame(card,bg='#ffffff');textos.pack(side='left')
            titulo_card=tk.Label(textos,text='',bg='#ffffff',fg='#193650',font=('Segoe UI',11,'bold'),anchor='w')
            titulo_card.pack(anchor='w')
            tk.Label(textos,text=subtitulo,bg='#ffffff',fg='#71839a',font=('Segoe UI',8),anchor='w').pack(anchor='w')
            self.cartoes_resumo.append(titulo_card)
        self.resumo.trace_add('write',lambda *args:self.atualizar_cartoes_visuais())
        self.atualizar_cartoes_visuais()

    def atualizar_cartoes_visuais(self):
        total=len(self.registros)
        validos=sum(not r.get('erro') for r in self.registros.values())
        for widget,texto in zip(self.cartoes_resumo,(f'{total} processos',f'{validos} válidos',f'{total-validos} com pendência')):widget.configure(text=texto)

    def alternar_todos_visual(self):
        if self.executando:return
        if not self.salvar_edicao_codigo():return
        ids=self.tabela.get_children()
        if ids and len(self.tabela.selection())==len(ids):self.tabela.selection_remove(*ids)
        else:self.tabela.selection_set(ids)

    def clique_caixa_visual(self,event):
        if self.tabela.identify_column(event.x)!='#0':return
        iid=self.tabela.identify_row(event.y)
        if not iid:return
        if not self.executando:
            if not self.salvar_edicao_codigo():return 'break'
            ids=list(self.tabela.get_children())
            if getattr(event,'state',0)&1 and self._selecao_ancora in ids:
                a,b=sorted((ids.index(self._selecao_ancora),ids.index(iid)))
                self.tabela.selection_add(ids[a:b+1])
            else:
                if iid in self.tabela.selection():self.tabela.selection_remove(iid)
                else:self.tabela.selection_add(iid)
                self._selecao_ancora=iid
            self.tabela.focus(iid)
        return 'break'

    def registrar_ancora_visual(self,event):
        iid=self.tabela.identify_row(event.y)
        if iid and not getattr(event,'state',0)&1:self._selecao_ancora=iid

    def atualizar_caixas_visuais(self):
        if not self.root.winfo_exists():return
        selecionadas=set(self.tabela.selection())
        ids=self.tabela.get_children()
        ids_presentes=set(ids)
        self._caixas_desenhadas={i:v for i,v in self._caixas_desenhadas.items() if i in ids_presentes}
        for iid in ids:
            marcado=iid in selecionadas
            if self._caixas_desenhadas.get(iid) is not marcado:
                foto=self.icone('box_checked' if marcado else 'box','#0876dc' if marcado else '#a1afc2',17)
                self.tabela.item(iid,image=foto)
                self._caixas_desenhadas[iid]=marcado
        self.tabela.heading('#0',image=self.icone('box_checked' if ids and len(selecionadas)==len(ids) else 'box','#7189a4',17))

    def selecionar_badge_visual(self,event,iid):
        if self.executando:return 'break'
        if not self.salvar_edicao_codigo():return 'break'
        ids=list(self.tabela.get_children())
        if event.state&4:
            if iid in self.tabela.selection():self.tabela.selection_remove(iid)
            else:self.tabela.selection_add(iid)
        elif event.state&1 and self._selecao_ancora in ids:
            a,b=sorted((ids.index(self._selecao_ancora),ids.index(iid)))
            self.tabela.selection_set(ids[a:b+1])
        else:self.tabela.selection_set(iid)
        self.tabela.focus(iid);self._selecao_ancora=iid;self.ultima_coluna='status'
        return 'break'

    def editar_badge_visual(self,event,iid):
        if not self.executando:
            self.tabela.focus(iid);self.ultima_coluna='status';self.editar_status()
        return 'break'

    def atualizar_badges_visuais(self):
        visiveis={self.tabela.identify_row(y) for y in range(30,max(30,self.tabela.winfo_height()),16)}-{''}
        for iid in tuple(self.badges_status):
            if iid not in visiveis or not self.tabela.exists(iid):self.badges_status.pop(iid).destroy()
        for iid in visiveis:
            status=self.tabela.set(iid,'status');normal=principal.normalizar(status)
            caixa=self.tabela.bbox(iid,'status')
            if not caixa:continue
            if getattr(self,'editor_codigo_iid',None)==iid and getattr(self,'coluna_editor',None)=='status':
                if iid in self.badges_status:self.badges_status[iid].place_forget()
                continue
            if normal not in ('INTEGRAL','PARCIAL','IRRISORIO'):
                if iid in self.badges_status:self.badges_status.pop(iid).destroy()
                continue
            cor,fundo,icone={'INTEGRAL':('#237d42','#e0f3e5','check'),'PARCIAL':('#215aa7','#e2edff','clock'),'IRRISORIO':('#91620d','#fff1c9','warn')}[normal]
            if iid not in self.badges_status:
                badge=tk.Canvas(self.tabela,bd=0,highlightthickness=0,cursor='hand2')
                badge.bind('<Button-1>',lambda e,i=iid:self.selecionar_badge_visual(e,i))
                badge.bind('<Double-1>',lambda e,i=iid:self.editar_badge_visual(e,i))
                self.badges_status[iid]=badge
            badge=self.badges_status[iid]
            x,y,w,h=caixa
            bw,bh=min(98,w-6),23
            tags=self.tabela.item(iid,'tags')
            fundo_linha='#dcecff' if iid in self.tabela.selection() else '#fff5f5' if 'erro' in tags else '#f6f9ff' if 'alternada' in tags else '#ffffff'
            aparencia=(status,cor,fundo,fundo_linha,bw,bh)
            if getattr(badge,'_aparencia',None)!=aparencia:
                badge.configure(width=bw,height=bh,bg=fundo_linha)
                badge.delete('all')
                badge.create_polygon(0,7,7,0,bw-7,0,bw,7,bw,bh-7,bw-7,bh,7,bh,0,bh-7,smooth=True,fill=fundo,outline='')
                badge.create_image(13,bh//2,image=self.icone(icone,cor,13))
                badge.create_text(bw//2+8,bh//2,text=status.upper(),font=('Segoe UI',8,'bold'),fill=cor)
                badge._aparencia=aparencia
            badge.place(x=x+(w-bw)//2,y=y+(h-bh)//2)
            badge.tk.call('raise', badge._w)

    def exibir_metricas(self):
        super().exibir_metricas()
        if hasattr(self,'percentual_visual'):
            _,sucessos,erros,_=self.metricas.valores(time.monotonic())
            self.resumo_execucao.set(f'{self.atual.get()}\nConcluídos com sucesso: {sucessos}  |  Erros: {erros}')

    def atualizar_visual_periodicamente(self):
        self.atualizar_cartoes_visuais()
        self.atualizar_caixas_visuais()
        self.atualizar_badges_visuais()
        self.percentual_visual.set(f'{float(self.progresso["value"]):.0f}%')
        self.root.after(180,self.atualizar_visual_periodicamente)


principal.Motor = MotorIntegrado
principal.Aplicativo = AplicativoVisual
if __name__ == '__main__':
    janela = tk.Tk()
    AplicativoVisual(janela)
    janela.mainloop()
