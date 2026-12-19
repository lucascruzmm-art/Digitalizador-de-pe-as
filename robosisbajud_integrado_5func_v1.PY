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
from icone_aplicativo import preparar_windows
preparar_windows()
ARQUIVO_PRINCIPAL = 'robo_sisbajud_v9.py'
ARQUIVO_OBSERVACAO = 'robo_observacao_v12.py'
ARQUIVO_TRANSICAO = 'robo_transicao_fila_v1.py'
from versao_aplicativo import TITULO,VERSAO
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
continuidade = carregar_modulo('saj_continuidade', 'saj_continuidade.py')
navegacao = carregar_modulo('saj_recuperacao', 'recuperacao_saj.py')
relatorio_tempos = carregar_modulo('saj_metricas_relatorio', 'metricas_relatorio_saj.py')
consulta_fluxo = carregar_modulo('saj_consulta_fluxo', 'consulta_saj.py')
editor_observacao = carregar_modulo('saj_editor_observacao', 'editor_observacao.py')
cnj_digitalizacao = carregar_modulo('saj_cnj_digitalizacao', 'cnj_digitalizacao.py')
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
        if not any(n in nomes for n in ('OBSERVACAO', 'STATUS')):
            raise ValueError('Para Mudar observação, inclua a coluna Observação.')
        propria = 'OBSERVACAO' in nomes
        coluna = nomes.index('OBSERVACAO') if propria else nomes.index('STATUS')
        originais = {}
        for numero, linha in enumerate(linhas, 2):
            valor = linha[coluna] if coluna < len(linha) else None
            originais[numero] = '' if valor is None else str(valor)
    finally:
        livro.close()
    for registro in registros:
        texto = originais.get(registro['linha'], '')
        registro['observacao'] = texto
        registro['_observacao_propria'] = propria
        if 'juntada' not in acoes or not propria:
            registro['status'] = texto
        if not texto.strip() and (not registro['erro']):
            registro['erro'] = 'Observação vazia para mudar observação'
    return registros
principal.ler_planilha = ler_planilha

class ObservadorIntegrado(editor_observacao.EditorConferido, consulta_fluxo.ConsultaConferida, observacao.Motor):
    api_consulta = observacao

    def clicar(self,chave,regiao=None,pausa=1):
        if chave not in ('obs_salvar','obs_fechar'):
            return super().clicar(chave,regiao=regiao,pausa=pausa)
        import atalhos_saj as atalhos
        titulo=self.localizar('obs_titulo',tempo=2)
        wrapper=observacao.janela_saj_no_ponto(titulo)
        pagina=self.leitor_editor.editor() or int(wrapper.handle)
        nome='Salvar' if chave=='obs_salvar' else 'Fechar'
        def buscar():
            if pagina!=int(wrapper.handle):
                nativo=atalhos.botao_nativo(self,pagina,nome)
                if nativo is not None:return nativo
            return self.localizar(chave,regiao=regiao,tempo=1,opcional=True)
        def antes(via):
            if nome=='Salvar' and getattr(self,'integrador',None) is not None:self.integrador._acao_gravacao_incerta='observacao'
        return atalhos.acionar(self,nome,pagina,buscar,pid=getattr(self,'pid_saj',None),ancora=titulo,
            validar_clique=lambda caixa:observacao.janela_saj_no_ponto(caixa),pausa=pausa,antes=antes)

    def ler_ocr_consulta(self, imagem):
        return ler_arvore_com_ocr_windows(imagem, self.verificar, tempo=6)


    def verificar(self):
        super().verificar()
        if getattr(self.integrador, '_limite_recuperacao', None) is not None:
            self.integrador.conferir_prazo_recuperacao()
        self.integrador.conferir_continuidade()
        self.integrador.conferir_pendencia()

    def aguardar_grade_limpa(self,tempo=5):
        if getattr(self,'_consulta_abertura_autos',False):return
        return super().aguardar_grade_limpa(tempo=tempo)

    def aguardar_consulta(self):
        self.integrador.monitorar_pendencias = True
        if getattr(self,'_consulta_abertura_autos',False):
            self.etapa('aguardar resultado único da consulta para F12, sem marcar caixa')
            limite=time.monotonic()+20
            anterior=None
            while time.monotonic()<limite:
                self.verificar()
                self.verificar_foco_consulta()
                rodape=self.localizar('obs_rodape',tempo=0,opcional=True)
                atual=tuple(rodape) if rodape is not None else None
                if atual is not None and atual==anterior:
                    self.log('Resultado único confirmado; seguir diretamente para F12, sem exigir caixa marcada.')
                    return True
                anterior=atual
                self.aguardar(.2)
            return False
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


def campos_cnj_visuais(palavras, esperado):
    """Confere 13+7 dígitos exatos; separador vertical não integra o CNJ."""
    if len(esperado)!=20:
        return []
    for primeiro in palavras:
        if (principal.digitos(primeiro['text']) != esperado[:13]
                or primeiro['left']>=160 or not 20<=primeiro['top']<=140):
            continue
        direita=primeiro['left']+primeiro['width']
        for foro in palavras:
            if (principal.digitos(foro['text']) != esperado[13:]
                    or not 0<=foro['left']-direita<=40
                    or abs(foro['top']+foro['height']/2-primeiro['top']-primeiro['height']/2)>6):
                continue
            entre=[p for p in palavras if p is not primeiro and p is not foro
                   and direita<=p['left']<foro['left']
                   and abs(p['top']+p['height']/2-primeiro['top']-primeiro['height']/2)<=6]
            if all(str(p['text']).strip() in ('1','I','l','|','¦')
                   and p['width']<=max(4,p['height']*.45) for p in entre):
                return [primeiro,foro]
    return []


def reconhecer_autos_visiveis(linhas, processo, origem=(0, 80)):
    """Prova visual da página e do CNJ; rótulo ajustado à fonte real da máquina."""
    titulos = [l for l in linhas if 'VISUALIZACAO DE AUTOS' in principal.normalizar(l['text']) and l['top'] < 100]
    contexto = ' '.join(principal.normalizar(l['text']) for l in linhas)
    if not titulos and not ('DOCUMENTOS' in contexto and 'VISUALIZACAO DO PROCESSO' in contexto):
        return None
    palavras = [p for l in linhas for p in (l.get('words') or [l])]
    esperado = principal.digitos(processo)
    campos_visuais = campos_cnj_visuais(palavras,esperado)
    if not campos_visuais and not any(esperado in principal.digitos(l['text']) for l in linhas):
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
        # O rótulo pequeno pode falhar no OCR mesmo com o CNJ legível. Exigir
        # o número COMPLETO na faixa do cabeçalho, não na árvore ou no PDF.
        candidatos = [(p['left'],p['top'],p['text'],p) for p in palavras
                      if p['left']<400 and 20<=p['top']<=140
                      and re.fullmatch(r'[0-9.\-\s]+',str(p['text']).strip())]
        campos = cnj_digitalizacao.encontrar_campos(candidatos,esperado)
        if not campos and campos_visuais:
            campos=[(p['left'],p['top'],p['text'],p) for p in campos_visuais]
        if not campos or campos[0][0]>=160:
            return None
        from pyscreeze import Box
        primeiro=campos[0][3]
        altura=max(8,int(primeiro['height']))
        return Box(int(origem[0]+primeiro['left']),int(origem[1]+primeiro['top']-altura-max(8,round(altura*.65))),
                   min(40,max(25,int(primeiro['width']))),altura)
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


def comando_rodape_nativo(pagina, nome, pid=None):
    """Comando exato no rodapé da página conhecida, inclusive seu estado inativo."""
    import win32gui as w
    import win32process as pr
    from pyscreeze import Box
    if not pagina or not w.IsWindow(pagina):
        return None
    ativo=w.GetForegroundWindow();raiz=w.GetAncestor(pagina,2) or pagina
    esperado=pr.GetWindowThreadProcessId(pagina)[1]
    if (not ativo or (pid is not None and pid!=esperado)
            or pr.GetWindowThreadProcessId(ativo)[1]!=esperado
            or (w.GetAncestor(ativo,2) or ativo)!=raiz
            or not w.IsWindowEnabled(raiz) or not w.IsWindowEnabled(pagina)
            or not w.IsWindowVisible(pagina)):
        return None
    e,t,d,b=w.GetWindowRect(pagina);achados=[]
    def ler(h,extra):
        if not w.IsWindowVisible(h) or pr.GetWindowThreadProcessId(h)[1]!=esperado:
            return
        texto=principal.normalizar(w.GetWindowText(h).replace('&','').strip())
        if texto!=principal.normalizar(nome):
            return
        l,c,r,f=w.GetWindowRect(h)
        if not (e<=l<r<=d and max(t,b-100)<=c<f<=b and r-l<=220 and f-c<=65):
            return
        sobre=w.WindowFromPoint((int((l+r)//2),int((c+f)//2)))
        habilitado=bool(w.IsWindowEnabled(h))
        if sobre!=h and not w.IsChild(h,sobre):
            # Hit-test do Windows ignora botões desabilitados e devolve o pai.
            # Reconhecer esse estado sem autorizar clique nem atravessar irmãos.
            if habilitado or not sobre or not (sobre==pagina or w.IsChild(sobre,h)):
                return
        achados.append((int(h),Box(int(l),int(c),int(r-l),int(f-c)),habilitado))
    w.EnumChildWindows(pagina,ler,None)
    if len(achados)>1:
        raise RuntimeError('Mais de um comando '+nome+' no rodapé da página; nenhum clique enviado.')
    return achados[0] if achados else None


from peticoes_sigilosas.cadastro_adaptativo import CadastroAdaptativo

class PeticoesIntegradas(CadastroAdaptativo, peticoes.Motor):
    api_peticoes=peticoes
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
        gancho = getattr(self.integrador, 'conferir_continuidade', None)
        if gancho:
            gancho()
        if getattr(self, '_fechando_pendencias', False):
            return
        agora = time.monotonic()
        if agora-getattr(self, '_ultima_busca_pendencias', -1) < .15:
            return
        self._ultima_busca_pendencias = agora
        self.fechar_pendencias_cadastro()

    def salvar_nativo(self):
        self.contexto()
        pagina=self.localizar_cadastro_nativo()
        if pagina is None:
            return None
        from peticoes_sigilosas.cadastro_adaptativo import botao
        nativo=botao(self,pagina,'Salvar')
        return nativo[:3] if nativo is not None else None

    def localizar(self, chave, tempo=10, opcional=False):
        if chave=='salvar':
            nativo=self.salvar_nativo()
            if nativo is not None:
                if nativo[2]:
                    return nativo[1]
                if opcional:
                    return None
                raise RuntimeError('Salvar do cadastro está desabilitado; nenhuma gravação enviada.')
        return super().localizar(chave,tempo=tempo,opcional=opcional)

    def localizar_em_captura(self, chave, captura):
        if chave=='salvar':
            nativo=self.salvar_nativo()
            if nativo is not None:
                return nativo[1] if nativo[2] else None
        return super().localizar_em_captura(chave,captura)

    def clicar(self,chave,pausa=.5):
        if chave not in ('salvar','fechar'):return super().clicar(chave,pausa=pausa)
        import atalhos_saj as atalhos
        self.contexto()
        pagina=self.localizar_cadastro_nativo()
        ancora=None
        if pagina is None:
            ancora=self.localizar('titulo',tempo=2)
            if ancora is None:raise RuntimeError('Cadastro de petições não confirmado; atalho não enviado.')
            pagina=int(observacao.janela_saj_no_ponto(ancora).handle)
        nome='Salvar' if chave=='salvar' else 'Fechar'
        def conferir_peticao():
            if chave!='salvar':return
            esperado=getattr(self,'_alvo_salvar_peticao',None)
            if (esperado is None or not getattr(self,'processo_confirmado',False)
                or self.linha()!=esperado[1] or self.protocolo()!=esperado[0] or self.estado_sigilo()[0] is not False):
                raise atalhos.BotaoDesabilitado('Petição/protocolo/Sigilo externo não conferidos; Salvar não enviado.')
            nativo=self.salvar_nativo()
            if nativo is not None and not nativo[2]:raise atalhos.BotaoDesabilitado('Salvar da petição está desabilitado.')
        def buscar():
            conferir_peticao()
            from peticoes_sigilosas.cadastro_adaptativo import botao
            nativo=botao(self,pagina,nome)
            if nativo is not None:
                if not nativo[2]:raise atalhos.BotaoDesabilitado(nome+' do cadastro está desabilitado.')
                if not nativo[3]:
                    self.log('Rodapé fora da área acessível; '+nome+' por Alt+'+('S' if chave=='salvar' else 'F')+'.')
                    return None
                return nativo[1]
            return self.localizar(chave,tempo=1,opcional=True)
        def validar(caixa):
            self.contexto((int(caixa.left+caixa.width//2),int(caixa.top+caixa.height//2)));return True
        def antes(via):
            conferir_peticao()
            if chave=='salvar':
                self._salvou_por_alt_s=via=='atalho'
                self.integrador._acao_gravacao_incerta='peticoes'
        via=atalhos.acionar(self,nome,pagina,buscar,pid=getattr(self,'pid',None),ancora=ancora,validar_clique=validar,pausa=pausa,antes=antes)
        if chave=='fechar':self.confirmar_fechamento_cadastro(pagina)
        return via

    def salvar(self, protocolo):
        identidade=self.linha()
        self._alvo_salvar_peticao=(protocolo,identidade)
        self._salvou_por_alt_s=False
        try:
            resultado=super().salvar(protocolo)
            if self._salvou_por_alt_s:
                # Sem imagem do botão, ausência da imagem não prova gravação.
                # Sair da petição e recarregá-la antes de contabilizar a retirada.
                ponto=None if getattr(self,'arvore_nativa',None) else self.ponto_peticao_selecionada()
                if getattr(self,'arvore_nativa',None):
                    raiz=self.mensagem_arvore(0x110A,0,0)
                    if not raiz:raise RuntimeError('Raiz da árvore não disponível para reconferir a gravação.')
                    self.mensagem_arvore(0x110B,9,raiz)
                    self.aguardar(.1)
                    self.atualizar_lista_apos_salvar(identidade)
                else:
                    self.inicio_lista()
                    self.clicar_ponto(*ponto)
                estado,_,atual=self.esperar_dados()
                if self.linha()!=identidade or atual!=protocolo or estado is not False:
                    raise RuntimeError('Alt+S enviado, mas retirada não confirmada ao recarregar a mesma petição. Não contabilizada.')
                self.log('Alt+S confirmado: mesma petição recarregada com Sigilo externo desmarcado.')
            self.integrador._acao_gravacao_incerta=None
            return resultado
        finally:
            self._alvo_salvar_peticao=None

    def processar_item(self, numero, identidade):
        self.integrador.etapa('conferir petição ' + str(numero) + ' no cadastro do processo')
        return super().processar_item(numero, identidade)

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
                    and re.fullmatch(r'PENDENCIAS(?: E)? PRAZOS(?: DO PROCESSO)?', principal.normalizar(win32gui.GetWindowText(hwnd)))):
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

    def ler_protocolo_ocr(self, imagem):
        try:
            return ler_arvore_com_ocr_windows(imagem, self.verificar, tempo=5)
        except (principal.ParadaSolicitada, RecuperacaoBloqueada):
            raise
        except RuntimeError as exc:
            self.log('Leitura visual do protocolo indisponível: ' + str(exc))
            return []

    def tecla(self, tecla, vezes=1):
        if tecla.lower() == 'f5':
            if vezes != 1:
                raise RuntimeError('A atualização após petições deve enviar um único F5.')
            return self.integrador.atualizar_processo_apos_peticoes(self.registro)
        return super().tecla(tecla, vezes)

    def registrar(self, numero, identidade, resultado):
        if resultado.startswith('Sigilo externo desabilitado ou não identificado'):
            resultado=str(getattr(self,'_motivo_leitura',None) or 'Dados da petição não confirmados')+' — petição pendente, sem alteração'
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
            return 'Não havia pendência de transição de fila'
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


class BloqueioLiberacao(RuntimeError):
    pass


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
        self._instalar_atalho_fechar_pendencias()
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
        self.supervisor = continuidade.Supervisor(self, BASE / 'ocorrencias_saj')
        self._continuidade_preparacao = False
        self._instalar_observacao_continuidade()

    def _instalar_atalho_fechar_pendencias(self):
        import atalhos_saj as atalhos
        motor=self.pendencias;original=motor.clicar
        def clicar(chave,regiao=None,pausa=1):
            if chave!='pend_fechar':return original(chave,regiao=regiao,pausa=pausa)
            titulo=motor.localizar('pend_titulo',tempo=2)
            wrapper=transicao.janela_saj_no_ponto(titulo)
            return atalhos.acionar(motor,'Fechar',int(wrapper.handle),lambda:motor.localizar(chave,regiao=regiao,tempo=1,opcional=True),ancora=titulo,
                validar_clique=lambda caixa:transicao.janela_saj_no_ponto(caixa),pausa=pausa)
        motor.clicar=clicar

    @property
    def supervisor(self):
        if '_supervisor' not in self.__dict__:
            self._supervisor = continuidade.Supervisor(self, BASE / 'ocorrencias_saj')
        return self._supervisor

    @supervisor.setter
    def supervisor(self, valor):
        self._supervisor = valor

    def _instalar_observacao_continuidade(self):
        # Observação e transição têm esperas próprias; todos compartilham o prazo.
        for motor in (self.observador, self.pendencias):
            original = motor.verificar
            def verificar(original=original):
                original()
                self.conferir_continuidade()
            motor.verificar = verificar

    def conferir_continuidade(self):
        supervisor = getattr(self, 'supervisor', None)
        if supervisor is not None:
            try:
                supervisor.verificar()
            except continuidade.FalhaEtapa:
                if (getattr(self, 'registro_corrente', None) is None
                        and not supervisor.recuperando and getattr(self, 'acoes_integradas', ())):
                    self.recuperar_apos_erro()
                    return
                raise

    def pausar_indisponibilidade(self, motivo):
        self._bloqueio_recuperacao = True
        self.log('Pausa técnica: ' + motivo + ' Processos restantes e ações confirmadas preservados.')
        self.evento('pausa_saj', motivo)
        sinal = getattr(self.parar, 'interromper', None)
        if sinal:
            sinal('SAJ')
        raise RecuperacaoBloqueada(motivo)

    def esquecer_pagina_documentos(self):
        self.autos_hwnd=None
        self.autos_iniciados=False
        self.autos_rotulo_relativo=None
        self._origem_documentos=None
        self._arvore_abertura_ret=None
        self._arvore_abertura_hwnd=None
        self._pagina_autos_abertura=None
        self._arvore_pendente=False

    def preparar_documentos_na_digitalizacao(self,registro):
        """Adaptador: reutiliza árvore/cadeado/cadastro na página real da Digitalização."""
        pagina=navegacao.localizar_pagina(self,'Digitalização de Peças Processuais')
        if pagina is None:raise RuntimeError('Digitalização não reconhecida para continuar as ações documentais.')
        navegacao.conferir_pagina(self,pagina)
        rotulo=self.localizar_rotulo_processo(tempo=3)
        if not self.saj_disponivel(rotulo):raise RuntimeError('Campo Processo da Digitalização não está disponível.')
        self._origem_documentos='digitalizacao'
        # autos_hwnd é o contêiner usado pelos procedimentos de documentos,
        # não uma afirmação de que o título da página é Visualização de Autos.
        self.memorizar_autos(pagina,rotulo)
        self.log('Juntada confirmada; continuar sigilo e liberação na própria Digitalização, sem Fluxo/F12.')
        self.atualizar_processo_apos_peticoes(registro)

    def reconstruir_navegacao(self):
        """Fecha apenas páginas conhecidas; a ação pendente fará a nova consulta."""
        import win32gui as w
        if getattr(self,'_acao_gravacao_incerta',None):
            raise RuntimeError('Gravação sem confirmação: conferir no SAJ antes de reconstruir ou reenviar a ação.')
        navegacao.reativar_saj(self)
        if getattr(self,'_liberacao_concluida_aguarda_limpeza',False) and getattr(self,'autos_hwnd',None):
            navegacao.retornar_autos_apos_liberacao(self)
        # Cadastro/editor primeiro, pois podem bloquear a página de documentos.
        motor=getattr(self,'peticoes_correntes',None)
        if motor is not None:
            cadastro=motor.localizar_cadastro_nativo()
            if cadastro is not None:
                with self.supervisor.prazo('fechar cadastro para retomar a etapa pendente',15):
                    motor.clicar('fechar',pausa=.1)
        janela=self.supervisor.leitor.ler()
        if janela is not None:
            if not self.dispensar_janela_recuperacao(janela):
                raise RuntimeError('Janela bloqueante não dispensada; nenhuma página foi fechada por trás dela.')
        self.observador.fechar_editor_apos_erro()
        # Juntada + documentos conserva a origem também nas retentativas.
        digital_conjunto=getattr(self,'_rota_documental_digital',
                                 'juntada' in getattr(self,'acoes_integradas',()))
        if digital_conjunto and getattr(self,'_acao_retomada',None)!='observacao':
            digital=navegacao.localizar_pagina(self,'Digitalização de Peças Processuais')
            if digital is not None:navegacao.conferir_pagina(self,digital)
            self.esquecer_pagina_documentos()
            self._digitalizacao_recuperada=digital is not None
            self._usar_autos_recuperacao=False
            self._liberacao_concluida_aguarda_limpeza=False
            self.decisao_pendente=False
            self.grupo_apos_peticoes=None
            self.peticoes_correntes=None
            self.tela_atual='digitalizacao' if digital is not None else 'principal'
            self.primeiro_processo=False
            self.log('Retomar o MESMO processo na Digitalização, sem Fluxo/F12 e sem repetir a juntada confirmada. Conferir processo antes de atualizar a árvore e continuar a função pendente.')
            return
        # Falha no caminho otimizado passa a usar os Autos somente neste processo.
        self._usar_autos_recuperacao=True
        with self.supervisor.prazo('fechar páginas para recuperar o mesmo processo',30):
            digital=navegacao.localizar_pagina(self,'Digitalização de Peças Processuais')
            if digital is not None:
                self.fechar_digitalizacao()
            pagina=getattr(self,'autos_hwnd',None) or navegacao.localizar_pagina(self,'Visualização de Autos')
            if pagina and pagina!=digital and w.IsWindow(pagina) and w.IsWindowVisible(pagina):
                navegacao.fechar_pagina(self,pagina)
            fluxo=navegacao.localizar_pagina(self,'Fluxo de Trabalho')
            if fluxo is not None:navegacao.fechar_pagina(self,fluxo)
        self.esquecer_pagina_documentos()
        self._liberacao_concluida_aguarda_limpeza=False
        self.decisao_pendente=False
        self.grupo_apos_peticoes=None
        self.peticoes_correntes=None
        self.tela_atual='principal'
        self.primeiro_processo=False
        # Não consultar a próxima linha: preparar() repete a consulta desta linha.
        self.garantir_fluxo()
        self.log('Navegação reaberta. Retomar o MESMO processo na primeira ação pendente; ações concluídas preservadas.')

    def descartar_autos_fechados(self):
        hwnd = getattr(self, 'autos_hwnd', None)
        supervisor = getattr(self, 'supervisor', None)
        if hwnd and supervisor is not None and not supervisor.leitor.autos_valido(hwnd):
            self.autos_hwnd = None
            self.autos_iniciados = False
            self.autos_rotulo_relativo = None
            self.tela_atual = 'fluxo'
            self.log('Autos fechados: descartar referência antiga e reconstruir consulta pelo Fluxo.')

    def conferir_processo_recuperado(self, registro, autos):
        if autos:
            if not getattr(self,'autos_iniciados',False) or not getattr(self,'autos_hwnd',None):
                raise RuntimeError('A página documental ainda não foi reaberta para retomar a ação.')
            if self.identificar_arvore_superior() is None:
                raise RuntimeError('Árvore documental ainda indisponível após a recuperação.')
        else:
            # Na Digitalização a prova deve estar no campo Processo da própria janela.
            from pywinauto import Desktop
            rotulo = self.localizar_rotulo_processo(tempo=3)
            pagina = navegacao.localizar_pagina(self,'Digitalização de Peças Processuais')
            if pagina is None:raise RuntimeError('Digitalização não disponível para reconferir processo.')
            navegacao.conferir_pagina(self,pagina)
            numero = principal.digitos(registro['processo'])
            campos = []
            for controle in Desktop(backend='win32').window(handle=pagina).descendants():
                if not controle.is_visible() or 'EDIT' not in controle.class_name().upper():
                    continue
                r = controle.rectangle()
                if abs(r.top - rotulo.top) < 100 and abs(r.left - rotulo.left) < 400:
                    campos.append((r.left, r.top, controle.window_text()))
            if not cnj_digitalizacao.confere_campos(campos, numero):
                regiao = observacao.normalizar_regiao((max(0,rotulo.left-4),max(0,rotulo.top),640,85),self.pg.size())
                self.verificar()
                linhas = ler_arvore_com_ocr_windows(self.pg.screenshot(region=regiao),self.verificar,tempo=6)
                atual = observacao.janela_saj_no_ponto(rotulo)
                if navegacao.localizar_pagina(self,'Digitalização de Peças Processuais') != pagina:
                    raise RuntimeError('A janela mudou durante a reconferência do processo na Digitalização.')
                palavras = [p for linha in linhas for p in (linha.get('words') or [linha])]
                campos_ocr = [(p['left'],p['top'],p['text']) for p in palavras]
                if not cnj_digitalizacao.confere_campos(campos_ocr, numero):
                    raise RuntimeError('O número do processo não foi reconfirmado na Digitalização após a recuperação.')
        self._exigir_reconferencia = False
        self.log(('Página e árvore disponíveis após recuperação: ' if autos else 'Processo reconfirmado após recuperação: ') + registro['processo'])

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
        self._juntada_iniciada=True
        self.clicar('importar', pausa=.5)
        self.preencher_codigo_documento(codigo)
        self.etapa('importar o PDF correspondente')
        principal.importar_pdf(registro['pdf'], self.verificar, self.aguardar, self.log)
        self.localizar('aguardando')
        self.aguardar(.5)
        self.etapa('salvar a peça importada')
        self.clicar('salvar', pausa=.5)
        self._acao_gravacao_incerta=None
        self._juntada_iniciada=False
        return 'PDF juntado e salvo; código ' + codigo + ' informado'

    def clicar(self,chave,inferior=False,pausa=principal.INTERVALO,regiao=None):
        if chave!='salvar':return super().clicar(chave,inferior=inferior,pausa=pausa,regiao=regiao)
        import atalhos_saj as atalhos
        pagina=navegacao.localizar_pagina(self,'Digitalização de Peças Processuais')
        if pagina is None:raise RuntimeError('Digitalização não confirmada; Alt+S não enviado.')
        def buscar():
            nativo=comando_rodape_nativo(pagina,'Salvar')
            if nativo is not None:
                if not nativo[2]:raise atalhos.BotaoDesabilitado('Salvar da Digitalização está desabilitado.')
                return nativo[1]
            return self.localizar('salvar',tempo=1,opcional=True,regiao=regiao)
        via=atalhos.acionar(self,'Salvar',pagina,buscar,validar_clique=self.saj_disponivel,pausa=pausa,
            antes=lambda via:setattr(self,'_acao_gravacao_incerta','juntada'))
        if via=='atalho':
            limite=time.monotonic()+5
            while True:
                self.verificar()
                nativo=comando_rodape_nativo(pagina,'Salvar')
                if nativo is not None and not nativo[2]:break
                if time.monotonic()>=limite:raise atalhos.EnvioIncerto('Alt+S enviado na Digitalização; gravação ainda não confirmada. Não repetir a juntada.')
                self.aguardar(.1)
        return via

    def clicar_fechar_dialogo_pendencias(self,dialogo,ativo,pid):
        import atalhos_saj as atalhos
        atalhos.acionar(self,'Fechar',dialogo,lambda:atalhos.botao_nativo(self,dialogo,'Fechar'),pid=pid,
            validar_clique=self.saj_disponivel,pausa=.1)
        return True

    def verificar(self):
        super().verificar()
        self.conferir_prazo_recuperacao()
        self.conferir_continuidade()
        self.conferir_pendencia()

    def conferir_pendencia(self, forcar=False):
        if 'transicao' in getattr(self,'concluidas',()) or 'transicao' in getattr(self,'_falhas_funcoes',set()):
            self.monitorar_pendencias=False
            return False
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
        # Toda digitação nestas páginas exige confirmação de campo vazio.
        if getattr(self, 'tela_atual', None) in ('digitalizacao', 'autos'):
            self.limpar_para_proximo()
        if ('transicao' not in self.acoes_integradas or 'transicao' in getattr(self,'concluidas',())
                or 'transicao' in getattr(self,'_falhas_funcoes',set())):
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
        self.log('Consulta SAJ '+VERSAO+' | Autos por F12 sem exigir caixa marcada | Resultado único e página dos autos aberta; sem exigir leitura numérica após F12.')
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
            if tipo == 'log' and str(dados).startswith('Falha no histórico:'):
                self.pausar_indisponibilidade('Não foi possível gravar o histórico essencial do SAJ. ' + str(dados))
            if tipo == 'linha' and str(dados[1]).startswith('Erro'):
                # Só encurta a apresentação. O motor grava a causa técnica
                # original no histórico e mantém seus checkpoints de execução.
                dados = (dados[0], 'Erro SAJ | Processo pendente')
            if self._bloqueio_recuperacao:
                if tipo == 'fase' and str(dados).startswith('Interrompido'):
                    dados = 'Execução interrompida: SAJ não permite seguir ao próximo processo'
                elif tipo == 'log' and str(dados).startswith('Recuperação interrompida pelo usuário.'):
                    dados = 'Recuperação não concluída no SAJ. O resultado com o motivo do erro foi mantido.'
            callback(tipo, dados)
        self.evento = evento_execucao
        try:
            return super().executar(tarefas, self.acoes_integradas, False)
        except continuidade.FalhaEtapa as exc:
            self.pausar_indisponibilidade(str(exc))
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
        import atalhos_saj as atalhos
        import win32gui as w
        pagina=navegacao.localizar_pagina(self,'Digitalização de Peças Processuais')
        if pagina is None:raise RuntimeError('Página de Digitalização não confirmada para fechar.')
        if getattr(self,'_acao_gravacao_incerta',None):
            raise RuntimeError('Gravação pendente na Digitalização; não fechar antes da conferência.')
        self.etapa('fechar Digitalização de Peças, sem limpar')
        def buscar():
            nativo=comando_rodape_nativo(pagina,'Fechar')
            if nativo is None:return None
            if not nativo[2]:raise atalhos.BotaoDesabilitado('Fechar da Digitalização está desabilitado.')
            return nativo[1]
        atalhos.acionar(self,'Fechar',pagina,buscar,validar_clique=self.saj_disponivel,pausa=.1)
        limite=time.monotonic()+5
        while w.IsWindow(pagina) and w.IsWindowVisible(pagina):
            self.verificar()
            if time.monotonic()>=limite:raise RuntimeError('Digitalização não fechou após o comando; navegação ainda bloqueada.')
            self.aguardar(.1)
        if getattr(self,'_origem_documentos',None)=='digitalizacao':self.esquecer_pagina_documentos()
        self._liberacao_concluida_aguarda_limpeza=False
        self.tela_atual='principal'

    def fechar_autos_para_observacao(self):
        """Fecha a página concluída, sem Limpar e sem fechar a moldura do SAJ."""
        import win32gui as w
        import win32process as p
        import atalhos_saj as atalhos
        from pyscreeze import Box
        if getattr(self,'_acao_gravacao_incerta',None):
            raise RuntimeError('Há gravação pendente; os autos não serão fechados antes de confirmar a ação.')
        self.etapa('fechar Visualização de Autos para alterar observação, sem limpar')
        if getattr(self,'_liberacao_concluida_aguarda_limpeza',False):
            navegacao.retornar_autos_apos_liberacao(self)
        self.verificar()
        pagina=getattr(self,'autos_hwnd',None)
        if not pagina or not w.IsWindow(pagina):raise RuntimeError('Página dos autos não disponível para fechar.')
        raiz=w.GetAncestor(pagina,2) or pagina;pid=p.GetWindowThreadProcessId(pagina)[1]
        titulos=[]
        def ler(h,_):
            if (w.IsWindowVisible(h) and p.GetWindowThreadProcessId(h)[1]==pid
                    and principal.normalizar(w.GetWindowText(h)).startswith('VISUALIZACAO DE AUTOS')):titulos.append(h)
        ler(pagina,None);w.EnumChildWindows(pagina,ler,None)
        ancora=None
        moldura=(pagina==raiz and not principal.normalizar(w.GetWindowText(pagina)).startswith('VISUALIZACAO DE AUTOS'))
        if moldura:
            if len(titulos)!=1:raise RuntimeError('Título dos autos não é único; não fechar a moldura do SAJ.')
            e,t,d,b=w.GetWindowRect(titulos[0]);ancora=Box(e,t,min(180,d-e),min(18,b-t))
        def buscar():
            nativo=comando_rodape_nativo(pagina,'Fechar')
            if nativo is None:return None
            if not nativo[2]:raise atalhos.BotaoDesabilitado('Fechar dos autos está desabilitado.')
            return nativo[1]
        atalhos.acionar(self,'Fechar',pagina,buscar,ancora=ancora,validar_clique=self.saj_disponivel,pausa=.1)
        limite=time.monotonic()+5
        while True:
            self.verificar()
            fechada=not w.IsWindow(pagina) or not w.IsWindowVisible(pagina)
            if moldura:
                fechada=all(not w.IsWindow(h) or not w.IsWindowVisible(h) for h in titulos)
            if fechada:break
            if time.monotonic()>=limite:raise RuntimeError('Os autos não fecharam após Fechar/Alt+F; observação ainda não iniciada.')
            self.aguardar(.1)
        self.autos_hwnd=None;self.autos_rotulo_relativo=None;self.autos_iniciados=False
        self._arvore_abertura_ret=None;self._arvore_abertura_hwnd=None;self._pagina_autos_abertura=None
        self._liberacao_concluida_aguarda_limpeza=False;self._arvore_pendente=False
        self.monitorar_pendencias=False;self.tela_atual='principal'
        self.log('Autos fechados após concluir as ações; seguir diretamente para a pesquisa da observação, sem Limpar.')

    def garantir_fluxo(self):
        if self.tela_atual == 'digitalizacao' or getattr(self,'_origem_documentos',None)=='digitalizacao':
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

    def lista_liberadas_ocupa_painel(self):
        """Árvore superior ampliada nos autos confirmados: não existe painel inferior."""
        if getattr(self,'tela_atual','')!='autos' or not getattr(self,'autos_hwnd',None):
            return super().lista_liberadas_ocupa_painel()
        import win32gui as w
        from pyscreeze import Box
        achado=self.identificar_arvore_superior()
        if achado is None:
            return False
        hwnd,(e,t,d,b)=achado
        pagina=self.autos_hwnd;l,c,r,f=w.GetWindowRect(pagina)
        caixa=Box(e,t,d-e,b-t)
        if not self.saj_disponivel(caixa):
            return False
        # No layout sem aguardando, a árvore chega às opções inferiores.
        # Com painel inferior, a árvore superior é curta ou há outra árvore abaixo.
        if not (b-t>=150 and b>=max(c+int((f-c)*.65),f-160)):
            return False
        inferiores=[]
        def ler(h,extra):
            if h==hwnd or not w.IsWindowVisible(h):
                return
            x,y,z,v=w.GetWindowRect(h)
            classe=w.GetClassName(h).upper()
            texto=principal.normalizar(w.GetWindowText(h))
            if ('TREE' in classe and y>=b-15 and x<d and z>e and v-y>=35
                    or texto.startswith('PECAS AGUARDANDO LIBERACAO')):
                inferiores.append(h)
        w.EnumChildWindows(pagina,ler,None)
        if inferiores:
            return False
        self.log('Não havia peças aguardando liberação: árvore dos documentos ocupa o painel; seguir sem espera.')
        return True

    def assinar_e_liberar(self,janela):
        import win32gui as w
        import win32process as p
        if (continuidade.normalizar(janela.titulo)!='ASSINAR E LIBERAR OS DOCUMENTOS NOS AUTOS DIGITAIS'
                or not janela.pertence_saj or continuidade.classificar(janela) in ('tecnica','sessao','conexao')):
            raise RuntimeError('Janela de assinatura não confirmada; nenhum comando enviado.')
        self.etapa('assinar e liberar com Alt + A')
        self.verificar()
        if (w.GetForegroundWindow()!=janela.hwnd or not w.IsWindow(janela.hwnd)
                or not w.IsWindowVisible(janela.hwnd) or not w.IsWindowEnabled(janela.hwnd)
                or p.GetWindowThreadProcessId(janela.hwnd)[1]!=janela.pid
                or continuidade.normalizar(w.GetWindowText(janela.hwnd))!=continuidade.normalizar(janela.titulo)):
            raise RuntimeError('A janela mudou antes de assinar e liberar; Alt+A não enviado.')
        botoes=[b for b in janela.botoes if continuidade.normalizar(b.texto)=='ASSINAR E LIBERAR']
        if len(botoes)>1 or botoes and not botoes[0].habilitado:
            raise RuntimeError('Assinar e liberar está ambíguo ou desabilitado; comando não enviado.')
        self._acao_gravacao_incerta='liberacao'
        if botoes:
            if not self.supervisor.leitor.dispensar(janela,botoes[0]):
                raise RuntimeError('O botão Assinar e liberar mudou antes do clique; liberação não confirmada.')
            self.log('Assinar e liberar acionado no botão nativo da janela conferida.')
        else:
            self.pg.hotkey('alt','a')
            self.log('Janela Assinar e Liberar reconhecida; Alt+A enviado uma única vez.')

    def selecionar_todas(self):
        self.etapa('conferir o topo de Peças aguardando liberação')
        painel=self.subir_aguardando_ate_topo()
        if painel is None:return None
        self.etapa('selecionar todas as peças aguardando liberação')
        titulo=self.localizar('aguardando')
        largura,altura=self.pg.size();x=max(0,titulo.left)
        altura_caixa=max(principal.carregar_referencia('caixa_desmarcada').height,principal.carregar_referencia('caixa_marcada').height)
        regiao=principal.normalizar_regiao((painel[0],painel[1],min(350,painel[2]-painel[0]),min(painel[3]-painel[1],max(26,altura_caixa*2))),self.pg.size())
        limite=time.monotonic()+2
        while True:
            self.verificar()
            vazia=self.localizar('caixa_desmarcada',tempo=0,opcional=True,regiao=regiao)
            marcada=self.localizar('caixa_marcada',tempo=0,opcional=True,regiao=regiao)
            caixas=[(c,estado) for c,estado in ((vazia,False),(marcada,True)) if c is not None]
            if caixas:break
            if time.monotonic()>=limite:raise RuntimeError('Caixa de selecionar todas não localizada na primeira linha; nenhuma peça individual marcada.')
            self.aguardar(.1)
        caixa,selecionada=min(caixas,key=lambda item:(item[0].top,item[0].left))
        if not selecionada:
            self.verificar();self.pg.click(self.pg.center(caixa))
        rx=max(0,caixa.left-4);ry=max(0,caixa.top-4)
        self.localizar('caixa_marcada',tempo=5,regiao=(rx,ry,min(caixa.width+8,largura-rx),min(caixa.height+8,altura-ry)))
        return (x,max(0,titulo.top),min(450,largura-x),min(190,altura-max(0,titulo.top)))

    def liberar_pecas(self):
        if not getattr(self,'sem_pecas_sigilosas',False):
            self.preparar_foco_arvore()
        else:
            self.verificar()
        regiao = self.selecionar_todas()

        if regiao is None:
            return 'sem peças ag. liberação'

        self.etapa('clicar no botão de liberação')
        self.clicar('liberar', pausa=1, regiao=regiao)

        limite = time.monotonic()+5
        while True:
            janela = self.supervisor.leitor.ler()
            if not janela or continuidade.normalizar(janela.titulo) != 'SPFORM' or janela.texto.strip() or janela.botoes:
                break
            if time.monotonic() >= limite:
                raise RuntimeError('O formulário transitório spForm não terminou de abrir em 5 segundos.')
            self.aguardar(.2)

        assinou=False
        if janela and continuidade.normalizar(janela.titulo)=='ASSINAR E LIBERAR OS DOCUMENTOS NOS AUTOS DIGITAIS':
            self.assinar_e_liberar(janela)
            assinou=True
        else:
            self.etapa('liberar com Alt + L')
            self.verificar()
            self._acao_gravacao_incerta='liberacao'
            self.pg.hotkey('alt', 'l')

        self.aguardar_gravacao_liberacao(assinou=assinou,tempo=15)

        self._acao_gravacao_incerta=None
        self._liberacao_concluida_aguarda_limpeza=bool(getattr(self,'autos_hwnd',None))
        return 'Peças liberadas; gravação automática confirmada'

    def autos_disponiveis_apos_liberacao(self):
        import win32gui as w
        import win32process as p
        pagina=getattr(self,'autos_hwnd',None)
        if not pagina or not w.IsWindow(pagina):return False
        ativo=w.GetForegroundWindow();raiz=w.GetAncestor(pagina,2) or pagina
        if (not ativo or not w.IsWindowVisible(pagina) or not w.IsWindowEnabled(pagina)
                or not w.IsWindowEnabled(raiz)
                or p.GetWindowThreadProcessId(ativo)[1]!=p.GetWindowThreadProcessId(pagina)[1]):return False
        # spForm pode ser a casca residual não modal; o retorno aos autos já
        # possui tratamento próprio antes de Limpar. Um modal bloqueia a raiz.
        return ((w.GetAncestor(ativo,2) or ativo)==raiz
                or continuidade.normalizar(w.GetWindowText(ativo))=='SPFORM')

    def aguardar_gravacao_liberacao(self,assinou=False,tempo=15):
        fase='aguardar gravação automática da liberação, limite de 15 segundos'
        self.etapa(fase)
        limite=time.monotonic()+tempo
        estavel=0
        while True:
            self.verificar()
            janela=self.supervisor.leitor.ler()
            if janela and continuidade.normalizar(janela.titulo)=='ASSINAR E LIBERAR OS DOCUMENTOS NOS AUTOS DIGITAIS' and not assinou:
                self.assinar_e_liberar(janela)
                assinou=True
                self.etapa(fase)
                estavel=0
            elif janela is None and self.autos_disponiveis_apos_liberacao():
                estavel+=1
                if estavel>=2:
                    self.log('Janela de liberação encerrada e autos disponíveis; gravação confirmada sem pausa fixa de 8 segundos.')
                    return
            else:
                estavel=0
            restante=limite-time.monotonic()
            if restante<=0:
                raise RuntimeError('Gravação da liberação não confirmada em 15 segundos; não repetir o comando de liberação.')
            self.aguardar(min(.2,restante))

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
        self._acao_gravacao_incerta='sigilo'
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
        self._acao_gravacao_incerta=None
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
        self.autos_rotulo_relativo = None if rotulo is None else (int(rotulo.left - esquerda), int(rotulo.top - topo), min(40,int(rotulo.width)), int(rotulo.height))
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

    def localizar_campo_processo_autos(self,rotulo):
        """Primeira caixa abaixo do rótulo; nunca a caixa do foro ou Outro nº."""
        import win32gui as w
        import win32process as p
        from pyscreeze import Box
        pagina=getattr(self,'autos_hwnd',None)
        if getattr(self,'tela_atual','')!='autos' or not pagina or rotulo is None:return None
        self.verificar()
        ativo=w.GetForegroundWindow()
        if not ativo or not w.IsWindow(pagina):return None
        pid=p.GetWindowThreadProcessId(pagina)[1]
        if ((w.GetAncestor(ativo,2) or ativo)!=(w.GetAncestor(pagina,2) or pagina)
                or p.GetWindowThreadProcessId(ativo)[1]!=pid or not w.IsWindowEnabled(pagina)):return None
        caixas=[]
        def ler(h,_):
            if ('EDIT' not in w.GetClassName(h).upper() or not w.IsWindowVisible(h)
                    or p.GetWindowThreadProcessId(h)[1]!=pid):return
            l,t,r,b=w.GetWindowRect(h)
            if not (abs(l-rotulo.left)<=25 and rotulo.top+rotulo.height-3<=t<=rotulo.top+rotulo.height+35
                    and 35<=r-l<=300 and 12<=b-t<=40):return
            sobre=w.WindowFromPoint(((l+r)//2,(t+b)//2))
            if sobre==h or w.IsChild(h,sobre):caixas.append((h,Box(l,t,r-l,b-t)))
        w.EnumChildWindows(pagina,ler,None)
        if len(caixas)!=1:return None
        h,caixa=caixas[0]
        if not w.IsWindowEnabled(h):return None
        return caixa

    def clicar_campo_processo(self,pausa=.5):
        if getattr(self,'tela_atual','')=='autos':
            rotulo=self.localizar_rotulo_processo()
            campo=self.localizar_campo_processo_autos(rotulo)
            if campo is not None:
                self.verificar()
                if not self.saj_disponivel(campo):raise RuntimeError('Campo Processo dos autos encoberto; número não preenchido.')
                self.pg.click(int(campo.left+min(20,campo.width//2)),int(campo.top+campo.height//2))
                self.aguardar(pausa)
                return
        return super().clicar_campo_processo(pausa=pausa)

    def verificar_campo_limpo_visual(self,rotulo):
        if getattr(self,'tela_atual','')=='autos':
            campo=self.localizar_campo_processo_autos(rotulo)
            if campo is not None:
                if not self.saj_disponivel(campo):return None
                self.verificar()
                captura=self.pg.screenshot(region=tuple(map(int,campo)))
                return principal.campo_limpo_visual(captura,(min(20,int(campo.width)//2),int(campo.height)//2))
        return super().verificar_campo_limpo_visual(rotulo)

    def reconhecer_autos_pelo_cabecalho(self, registro):
        """Confere título e CNJ nativo, sem depender da raiz rolada."""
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
                if not texto and any(t in win32gui.GetClassName(hwnd).upper() for t in ('EDIT','MEMO','RICH')):
                    from pywinauto import Desktop
                    try:
                        texto = Desktop(backend='win32').window(handle=hwnd).wrapper_object().window_text().strip()
                    except (OSError, RuntimeError):
                        texto = ''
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
        # Outros layouts usam um, três ou quatro campos em vez de 13+7.
        for titulo,_,rt in titulos:
            candidatos=[]
            for hwnd,txt,r in controles:
                if (not re.fullmatch(r'[0-9.\-\s]+',txt) or not rt[1]<=r[1]<=rt[1]+140
                        or not rt[0]-40<=r[0]<=rt[0]+680
                        or not 0<r[2]-r[0]<=400 or not 8<=r[3]-r[1]<=40):
                    continue
                sobre=win32gui.WindowFromPoint(((r[0]+r[2])//2,(r[1]+r[3])//2))
                if sobre==hwnd or win32gui.IsChild(hwnd,sobre):
                    candidatos.append((r[0],(r[1]+r[3])//2,txt,hwnd,r))
            campos=cnj_digitalizacao.encontrar_campos(candidatos,numero)
            if not campos:
                continue
            pagina,vistos=campos[0][3],set()
            while pagina and pagina not in vistos:
                vistos.add(pagina)
                if (pagina==titulo or win32gui.IsChild(pagina,titulo)) and all(pagina==c[3] or win32gui.IsChild(pagina,c[3]) for c in campos):
                    e,t,d,b=win32gui.GetWindowRect(pagina)
                    if (d-e>=300 and b-t>=150 and win32gui.IsWindowEnabled(pagina)
                            and (pagina!=raiz or principal.normalizar(win32gui.GetWindowText(raiz)).startswith('VISUALIZACAO DE AUTOS'))):
                        r=campos[0][4]
                        achados.append((int(pagina),Box(r[0],r[1]-18,min(40,r[2]-r[0]),10)))
                        break
                if pagina==raiz:
                    break
                pagina=win32gui.GetParent(pagina)
        achados=list(dict.fromkeys(achados))
        if len(achados)>1:
            raise RuntimeError('Mais de um cabeçalho dos autos corresponde ao processo. Nenhuma ação foi iniciada.')
        if achados and win32gui.GetForegroundWindow()==ativo:
            self.log('Autos confirmados pelo título, contêiner e CNJ completo em campos segmentados.')
            return achados[0]
        agora=time.monotonic()
        if agora-getattr(self,'_ultimo_diagnostico_autos',-10)>=3:
            self._ultimo_diagnostico_autos=agora
            numericos=[c for c in controles if re.fullmatch(r'[0-9.\-\s]+',c[1])]
            self.log('Reconhecimento dos autos: '+str(len(titulos))+' título(s) nativo(s); '+str(len(numericos))+' campo(s) numérico(s); tentar leitura visual do cabeçalho.')
        return None

    def reler_campos_cnj_sem_bordas(self, linhas, registro, origem):
        """Releitura dos interiores dos controles, sem cortar dígitos do texto OCR."""
        import win32gui as w
        import win32process as p
        from pyscreeze import Box
        esperado=principal.digitos(registro['processo'])
        if len(esperado)!=20 or not any('VISUALIZACAO DE AUTOS' in principal.normalizar(l['text']) and l['top']<100 for l in linhas):
            return None
        palavras=[v for l in linhas for v in (l.get('words') or [l])]
        prefixos=[v for v in palavras if principal.digitos(v['text'])==esperado[:13] and v['left']<160 and 20<=v['top']<=140]
        ativo=w.GetForegroundWindow();pid=getattr(self.observador,'pid_saj',None)
        if not ativo or not pid or p.GetWindowThreadProcessId(ativo)[1]!=pid:
            return None
        for primeiro in prefixos:
            seguintes=[v for v in palavras if v['left']>=primeiro['left']+primeiro['width']
                       and v['left']-primeiro['left']-primeiro['width']<=45
                       and abs(v['top']-primeiro['top'])<=6
                       and principal.digitos(v['text']) in (esperado[13:],'1'+esperado[13:])]
            for foro in seguintes:
                controles=[]
                for palavra in (primeiro,foro):
                    ponto=(int(origem[0]+palavra['left']+palavra['width']/2),int(origem[1]+palavra['top']+palavra['height']/2))
                    h=w.WindowFromPoint(ponto)
                    if not h or p.GetWindowThreadProcessId(h)[1]!=pid or w.GetAncestor(h,2)!=w.GetAncestor(ativo,2):
                        break
                    e,t,d,b=w.GetWindowRect(h)
                    if not (35<=d-e<=350 and 12<=b-t<=55 and w.IsWindowVisible(h)):
                        self.log('Releitura do CNJ: controle não corresponde a um campo do cabeçalho; dimensões '+str((d-e,b-t))+'.')
                        break
                    controles.append((h,(e,t,d,b)))
                if len(controles)!=2 or controles[0][0]==controles[1][0]:
                    continue
                partes=[]
                for (h,r),numero in zip(controles,(esperado[:13],esperado[13:])):
                    self.verificar()
                    if w.GetForegroundWindow()!=ativo:
                        raise RuntimeError('O SAJ perdeu o foco durante a releitura dos campos do CNJ.')
                    if not w.IsWindowVisible(h) or tuple(w.GetWindowRect(h))!=tuple(r):
                        raise RuntimeError('O campo do CNJ mudou durante a releitura.')
                    e,t,d,b=r
                    imagem=self.pg.screenshot(region=(e+2,t+2,d-e-4,b-t-4))
                    imagem=imagem.resize((imagem.width*2,imagem.height*2))
                    lidas=ler_arvore_com_ocr_windows(imagem,self.verificar,tempo=4)
                    texto=' '.join(l['text'] for l in lidas)
                    if principal.digitos(texto)!=numero:
                        self.log('Releitura do campo do cabeçalho não conferida: '+texto[:100])
                        partes=[]
                        break
                    partes.append(numero)
                if ''.join(partes)==esperado and w.GetForegroundWindow()==ativo:
                    e,t,d,b=controles[0][1]
                    self.log('CNJ completo conferido pela releitura dos dois campos sem as bordas.')
                    return Box(e,(t+b)//2-18,min(40,d-e),10)
        return None

    def reler_cnj_raiz_arvore(self, linhas, registro, origem):
        """Confere o CNJ exato na raiz exposta; não corrige dígitos do cabeçalho."""
        import win32gui as w
        import win32process as p
        from pyscreeze import Box
        arvore=getattr(self,'_arvore_abertura_hwnd',None)
        ret=getattr(self,'_arvore_abertura_ret',None)
        if not arvore or ret is None:return None
        esperado=principal.digitos(registro['processo'])
        palavras=[v for l in linhas for v in (l.get('words') or [l])]
        rotulos=[v for v in palavras if principal.normalizar(v['text'])=='PROCESSO'
                 and v['left']<160 and 20<=v['top']<=130]
        if (len(esperado)!=20 or len(rotulos)!=1 or not any(
                'VISUALIZACAO DE AUTOS' in principal.normalizar(l['text']) and l['top']<100 for l in linhas)):
            return None
        ativo=w.GetForegroundWindow();pid=getattr(self.observador,'pid_saj',None)
        if (not ativo or not pid or not w.IsWindow(arvore) or not w.IsWindowVisible(arvore)
                or not w.IsWindowEnabled(arvore) or 'TREE' not in w.GetClassName(arvore).upper()
                or tuple(w.GetWindowRect(arvore))!=tuple(ret)
                or p.GetWindowThreadProcessId(ativo)[1]!=pid or p.GetWindowThreadProcessId(arvore)[1]!=pid
                or w.GetAncestor(arvore,2)!=w.GetAncestor(ativo,2)):
            return None
        e,t,d,b=ret;altura=min(32,b-t)
        if d-e<90 or altura<16:return None
        # Só a primeira linha da árvore, sem conteúdo do PDF ou documentos abaixo.
        ponto=(int(e+min(80,(d-e)//2)),int(t+8));sobre=w.WindowFromPoint(ponto)
        if sobre!=arvore and not w.IsChild(arvore,sobre):return None
        self.verificar()
        imagem=self.pg.screenshot(region=(int(e+1),int(t+1),int(d-e-2),int(altura)))
        imagem=imagem.resize((imagem.width*3,imagem.height*3))
        lidas=ler_arvore_com_ocr_windows(imagem,self.verificar,tempo=4)
        candidatos=[l for l in lidas if l['top']<60 and re.search(
            r'(?<![0-9])'+re.escape(str(registro['processo']))+r'(?![0-9])',str(l['text']))]
        if len(candidatos)!=1 or principal.digitos(candidatos[0]['text'])!=esperado:return None
        if (w.GetForegroundWindow()!=ativo or not w.IsWindowVisible(arvore)
                or tuple(w.GetWindowRect(arvore))!=tuple(ret)):
            return None
        self.log('CNJ completo conferido por releitura ampliada da primeira linha da árvore; não usar dígitos incertos do cabeçalho.')
        r=rotulos[0]
        return Box(int(origem[0]+r['left']),int(origem[1]+r['top']),
                   int(min(r['width'],max(25,r['height']*4))),max(8,int(r['height'])))

    def reconhecer_autos_na_tela(self, registro):
        import win32gui
        import win32process
        self.verificar()
        largura, altura = self.pg.size()
        regiao = (0, 80, min(600, largura), min(300, altura-80))
        arvore=getattr(self,'_arvore_abertura_ret',None)
        if arvore is not None:
            regiao=(0,80,min(600,largura),min(altura-80,max(300,int(arvore[1])+60-80)))
        linhas = ler_arvore_com_ocr_windows(self.pg.screenshot(region=regiao), self.verificar)
        rotulo = reconhecer_autos_visiveis(linhas, registro['processo'], regiao[:2])
        if rotulo is None:
            rotulo = self.reler_cnj_raiz_arvore(linhas,registro,regiao[:2])
        if rotulo is None:
            rotulo = self.reler_campos_cnj_sem_bordas(linhas,registro,regiao[:2])
        if rotulo is None:
            self.log('Cabeçalho por OCR não confirmado: '+ ' | '.join(str(l['text']) for l in linhas if l['top']<145)[:700])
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

    def focar_arvore_antes_de_confirmar_autos(self):
        """Só navega a árvore da página visível; ainda não autoriza ações documentais."""
        if not any(a in (*ACOES_AUTOS,'transicao') for a in self.acoes_integradas):
            return False
        import win32gui as w
        import win32process as p
        consulta=getattr(self.observador,'janela_consulta',None)
        base=int(getattr(consulta,'handle',0) or 0)
        pid=getattr(self.observador,'pid_saj',None)
        ativo=w.GetForegroundWindow()
        if not base or not pid or not ativo or not w.IsWindow(base):
            return False
        raiz=w.GetAncestor(base,2) or base
        if (p.GetWindowThreadProcessId(ativo)[1]!=pid or (w.GetAncestor(ativo,2) or ativo)!=raiz
                or not w.IsWindowEnabled(raiz)):
            return False
        titulos=[];arvores=[]
        def ler(h,extra):
            if not w.IsWindowVisible(h) or p.GetWindowThreadProcessId(h)[1]!=pid:
                return
            if principal.normalizar(w.GetWindowText(h)).startswith('VISUALIZACAO DE AUTOS'):
                titulos.append(h)
            if 'TREE' in w.GetClassName(h).upper() and w.IsWindowEnabled(h):
                e,t,d,b=w.GetWindowRect(h)
                if 90<=d-e<=500 and b-t>60:
                    sobre=w.WindowFromPoint((e+min(60,(d-e)//2),t+10))
                    if sobre==h or w.IsChild(h,sobre):
                        arvores.append(h)
        ler(raiz,None);w.EnumChildWindows(raiz,ler,None)
        paginas=set()
        for arvore in arvores:
            pagina=arvore;vistos=set()
            while pagina and pagina not in vistos:
                vistos.add(pagina)
                e,t,d,b=w.GetWindowRect(pagina)
                if (d-e>=400 and b-t>=250 and 'MDICLIENT' not in w.GetClassName(pagina).upper()
                        and any(pagina==titulo or w.IsChild(pagina,titulo) for titulo in titulos)
                        and (pagina!=raiz or principal.normalizar(w.GetWindowText(raiz)).startswith('VISUALIZACAO DE AUTOS'))):
                    paginas.add(pagina);break
                if pagina==raiz:
                    break
                pagina=w.GetParent(pagina)
        if not paginas and titulos and arvores:
            # Algumas versões desenham a legenda fora do contêiner MDI. A
            # moldura conhecida serve só de âncora para o clique não mutante.
            paginas.add(raiz)
        if len(paginas)!=1:
            return False
        pagina=next(iter(paginas));anterior=getattr(self,'autos_hwnd',None)
        try:
            self.autos_hwnd=pagina  # Âncora temporária exclusivamente para foco/rolagem.
            achado=self.preparar_foco_arvore()
            if achado is None:
                return False
            hwnd,ret=achado
            self.verificar()
            if (w.GetForegroundWindow()!=ativo or not w.IsWindowVisible(hwnd)
                    or not w.IsWindowEnabled(hwnd) or not w.IsChild(pagina,hwnd)):
                return False
            w.PostMessage(hwnd,0x0115,6,0)  # WM_VSCROLL / SB_TOP: expõe o número da raiz.
            self.aguardar(.2)
            self._arvore_abertura_ret=ret
            self._arvore_abertura_hwnd=hwnd
            self._pagina_autos_abertura=pagina
            self.log('Árvore dos autos preparada; conferir a página aberta e iniciar procura de sigilo, sem leitura numérica adicional.')
            return True
        finally:
            self.autos_hwnd=anterior

    def reconhecer_pagina_autos_aberta(self):
        """Título, árvore e contexto SAJ confirmam a abertura; não lê o CNJ."""
        import win32gui as w
        import win32process as p
        from pyscreeze import Box
        self.verificar()
        pagina=getattr(self,'_pagina_autos_abertura',None)
        arvore=getattr(self,'_arvore_abertura_hwnd',None)
        ret=getattr(self,'_arvore_abertura_ret',None)
        pid=getattr(self.observador,'pid_saj',None)
        ativo=w.GetForegroundWindow()
        if not pagina or not arvore or ret is None or not pid or not ativo:return None
        if not w.IsWindow(pagina) or not w.IsWindow(arvore):return None
        raiz=w.GetAncestor(pagina,2) or pagina
        if ((w.GetAncestor(ativo,2) or ativo)!=raiz or p.GetWindowThreadProcessId(ativo)[1]!=pid
                or p.GetWindowThreadProcessId(pagina)[1]!=pid or p.GetWindowThreadProcessId(arvore)[1]!=pid
                or not w.IsWindowVisible(pagina) or not w.IsWindowEnabled(pagina) or not w.IsWindowEnabled(raiz)
                or not w.IsWindowVisible(arvore) or not w.IsWindowEnabled(arvore) or not w.IsChild(pagina,arvore)
                or tuple(w.GetWindowRect(arvore))!=tuple(ret)):
            return None
        e,t,d,b=ret
        sobre=w.WindowFromPoint((int(e+min(60,(d-e)//2)),int(t+10)))
        if sobre!=arvore and not w.IsChild(arvore,sobre):return None
        titulos=[];rotulos=[]
        pe,pt,pd,pb=w.GetWindowRect(pagina)
        def ler(h,_):
            if not w.IsWindowVisible(h) or p.GetWindowThreadProcessId(h)[1]!=pid:return
            texto=principal.normalizar(w.GetWindowText(h).replace('&','').strip())
            if texto.startswith('VISUALIZACAO DE AUTOS'):titulos.append(h)
            if texto=='PROCESSO':
                l,c,r,f=w.GetWindowRect(h)
                if pe<=l<r<=min(pd,pe+400) and pt<=c<f<=min(pb,pt+180):
                    sobre=w.WindowFromPoint(((l+r)//2,(c+f)//2))
                    if sobre==h or w.IsChild(h,sobre):rotulos.append(Box(l,c,min(40,r-l),f-c))
        ler(pagina,None);w.EnumChildWindows(pagina,ler,None)
        if len(titulos)!=1:return None
        if w.GetForegroundWindow()!=ativo:return None
        # O rótulo serve somente para próximas consultas, nunca como condição de abertura.
        rotulo=rotulos[0] if len(rotulos)==1 else None
        self.log('Visualização de Autos aberta e árvore disponível. Seguir para conferir peças sigilosas, sem exigir confirmação numérica.')
        return int(pagina),rotulo

    def consultar_fluxo_e_abrir_autos(self, registro):
        self.garantir_fluxo()
        self.etapa('consultar o primeiro processo pelo Fluxo → Pesquisar → Alt+C')
        anterior=getattr(self.observador,'_consulta_abertura_autos',False)
        self.observador._consulta_abertura_autos=True
        try:
            self.observador.consultar_processo(registro)
            self.observador.verificar_foco_consulta()
        finally:
            self.observador._consulta_abertura_autos=anterior
        self.etapa('abrir Visualização de Autos com F12, somente na primeira consulta')
        self.monitorar_pendencias = True
        limite_pendencias = time.monotonic() + TEMPO_BUSCA_PENDENCIAS_INTEGRADO
        self.tecla('f12', pausa=0)
        self.tela_atual = 'abrindo_autos'
        limite = time.monotonic() + 20
        inicio_abertura = time.monotonic()
        self.log('Aguardar pelo menos 2 segundos após F12 para os autos terminarem de abrir antes da conferência.')
        for _ in range(10):
            self.verificar()
            if self.transicao_isolada_concluida():
                return
            if 'transicao' not in self.acoes_integradas and time.monotonic() < limite_pendencias:
                if self.localizar('pendencias',tempo=0,opcional=True):
                    self.tecla('enter',pausa=.25)
            self.aguardar(.2)

        foco_inicial_preparado=False
        self._arvore_abertura_ret=None
        self._arvore_abertura_hwnd=None
        self._pagina_autos_abertura=None
        while time.monotonic() < limite:
            self.verificar()
            if self.transicao_isolada_concluida():
                return
            if not foco_inicial_preparado:
                foco_inicial_preparado=self.focar_arvore_antes_de_confirmar_autos()
            if time.monotonic()-inicio_abertura >= TEMPO_BUSCA_PENDENCIAS_INTEGRADO and self.confirmar_ausencia_transicao_isolada(registro):
                return
            if 'transicao' not in self.acoes_integradas and time.monotonic() < limite_pendencias:
                if self.localizar('pendencias', tempo=0, opcional=True):
                    self.tecla('enter', pausa=.25)
            abertura=self.reconhecer_pagina_autos_aberta()
            if abertura is not None:
                self.memorizar_autos(*abertura)
                # A consulta deste processo acabou de ser refeita pelo Fluxo.
                # Não recolocar uma exigência numérica pendente da recuperação anterior.
                self._exigir_reconferencia=False
                break
            self.aguardar(.1)
        else:
            raise RuntimeError('A página dos autos e a árvore não ficaram disponíveis após F12; nenhuma busca foi concluída e ausência de sigilo não foi presumida.')
        if 'transicao' in self.acoes_integradas and 'transicao' not in self.concluidas and 'transicao' not in getattr(self,'_falhas_funcoes',set()):
            while not self.pendencias_vistas and time.monotonic() < limite_pendencias:
                self.verificar()
                self.conferir_pendencia(forcar=True)
                self.aguardar(min(.1, max(0, limite_pendencias - time.monotonic())))
            if not self.pendencias_vistas:
                self.executar_acao(registro, self.acoes_integradas, 'transicao', lambda: 'sem janela de Pendências e Prazos')
        self.log('Primeira consulta concluída. Manter esta página dos autos; próximos processos usarão Limpar e o campo Processo.')

    def transicao_isolada_concluida(self):
        return (tuple(self.acoes_integradas) == ('transicao',)
                and 'transicao' in self.concluidas and
                (self.pendencias_vistas > 0 or getattr(self, '_ausencia_transicao_confirmada', False)))

    def confirmar_ausencia_transicao_isolada(self, registro):
        if tuple(self.acoes_integradas) != ('transicao',) or 'transicao' in self.concluidas:
            return False
        # A consulta já foi confirmada antes de F12. Não voltar a exigir os
        # autos/campo Processo para constatar que não surgiu uma pendência.
        import win32gui as w
        import win32process as p
        ativo = w.GetForegroundWindow()
        base = int(getattr(getattr(self.observador, 'janela_consulta', None), 'handle', 0) or 0)
        pid = getattr(self.observador, 'pid_saj', None)
        if (not ativo or not base or not pid or not w.IsWindow(base)
                or not w.IsWindowVisible(ativo) or not w.IsWindowEnabled(ativo)
                or p.GetWindowThreadProcessId(ativo)[1] != pid
                or (w.GetAncestor(ativo,2) or ativo) != (w.GetAncestor(base,2) or base)):
            return False
        janela = self.supervisor.leitor.ler()
        if janela is not None and not continuidade.normalizar(janela.titulo).startswith(('VISUALIZACAO DE AUTOS','FLUXO DE TRABALHO')):
            return False
        self.conferir_pendencia(forcar=True)
        if 'transicao' in self.concluidas:
            return self.transicao_isolada_concluida()
        self.executar_acao(registro, self.acoes_integradas, 'transicao',
                           lambda: 'sem pendência de transição de fila')
        self._ausencia_transicao_confirmada = True
        self.log('Não havia pendência de transição de fila; seguir para a próxima consulta.')
        return True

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
            self.sem_pecas_sigilosas=True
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
            raise ValueError('Observação vazia para mudar observação.')
        if getattr(self,'_origem_documentos',None)=='digitalizacao':
            self.fechar_digitalizacao()
        elif getattr(self,'autos_iniciados',False) and getattr(self,'autos_hwnd',None):
            self.fechar_autos_para_observacao()
        self.garantir_fluxo()
        copia = dict(registro)
        copia['status'] = texto
        self.observador.processar(copia)
        self._acao_gravacao_incerta=None
        self.tela_atual = 'fluxo'
        return 'Observação atualizada com o texto da planilha; nova pesquisa preparada'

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

    def registrar_resultado_funcao(self,registro,acao,estado,detalhe=''):
        payload={'estado':estado,'detalhe':str(detalhe)}
        registro.setdefault('_resultados_funcoes',{})[acao]=payload
        iid=registro.get('_iid_lote')
        if iid is not None:self.evento('checkpoint_resultado',(iid,acao,payload))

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
            self.registrar_resultado_funcao(registro,acao,'Concluído',texto_resumo_acao(acao,self.resumos_acoes.get(acao,{})))
            return
        iid = registro.get('_iid_lote')
        if iid is not None:
            self.evento('checkpoint_acao', (iid, acao, False))
        def executar_com_resumo():
            detalhe = funcao()
            self.atualizar_resumo_acao(registro, acao, detalhe, anterior)
            if acao=='peticoes' and self.resumos_acoes.get(acao,{}).get('nao_identificadas',0):
                raise RuntimeError('Há petições sem estado de sigilo identificado; função pendente.')
            return detalhe
        try:
            return super().executar_acao(registro, acoes, acao, executar_com_resumo)
        finally:
            # Contabilizar retiradas já salvas mesmo se a etapa falhou depois.
            motor = getattr(self, 'peticoes_correntes', None)
            if acao == 'peticoes' and motor is not None and getattr(motor, 'registro', None) is registro and getattr(motor, 'salvas', None) is not None:
                self.atualizar_resumo_acao(registro, acao, None, anterior)
            if iid is not None:
                incerta=getattr(self,'_acao_gravacao_incerta',None)==acao or (acao=='juntada' and getattr(self,'_juntada_iniciada',False))
                self.evento('checkpoint_incerto',(iid,acao,incerta and acao not in self.concluidas))
            # A ação pode ter terminado antes de uma falha no histórico.
            if iid is not None and acao in self.concluidas:
                self.evento('checkpoint_acao', (iid, acao, True))
                self.registrar_resultado_funcao(registro,acao,'Concluído',texto_resumo_acao(acao,self.resumos_acoes.get(acao,{})))

    def processo(self, registro, acoes):
        self.resumos_acoes = {a: dict(r) for a, r in registro.get('_retomada_resumos', {}).items()}
        self.registro_corrente = registro
        if hasattr(self, 'supervisor'):
            self.supervisor.fase_observada = None
        self._dispensar_pendencias = 'transicao' not in acoes
        self.monitorar_pendencias = False
        self.pendencias_vistas = 0
        self._ausencia_transicao_confirmada = False
        self.falhas_acoes = []
        try:
            self.processo_integrado(registro, acoes)
            if self.falhas_acoes:
                raise RuntimeError('Erro SAJ | Processo pendente | ' + ' | '.join(self.falhas_acoes))
            resultado=resultado_concluido(acoes,self.resumos_acoes)
            if getattr(self,'ocorrencias_navegacao',None):
                resultado+=' | '+ ' | '.join(self.ocorrencias_navegacao)
            return resultado
        except continuidade.FalhaEtapa as exc:
            raise RuntimeError('Erro SAJ | Processo pendente | ' + str(exc)) from None
        finally:
            self.monitorar_pendencias = False
            self._dispensar_pendencias = False
            self.registro_corrente = None

    def processo_integrado(self, registro, acoes):
        acoes = normalizar_acoes(acoes)
        # Resultado anterior é apresentação; só checkpoints confirmados autorizam retomada.
        registro['_resultados_funcoes']={}
        self.sem_pecas_sigilosas = False
        self._liberacao_concluida_aguarda_limpeza=False
        self.decisao_pendente = False
        self.grupo_apos_peticoes = None
        self.acao_atual = ''
        self.tentadas, self.concluidas, self.resultados_acoes = [], [], []
        self.falhas_acoes = []
        self.ocorrencias_navegacao=[]
        self._acao_gravacao_incerta=None
        self._juntada_iniciada=False
        self._usar_autos_recuperacao=False
        self._rota_documental_digital='juntada' in acoes
        self._digitalizacao_recuperada=False
        self._acao_retomada=None
        self._falhas_funcoes=set()
        contexto = {'autos': False, 'digitalizacao': False, 'recuperar': False, 'tem_sigilo': None, 'reconsultas': 0}

        def preparar(acao):
            self.descartar_autos_fechados()
            if acao == 'juntada' or acao=='transicao' and 'juntada' in acoes:
                if not contexto['digitalizacao']:
                    self.preparar_tela(('juntada',))
                    self.carregar_processo(registro)
                    contexto['digitalizacao'] = True
                if getattr(self, '_exigir_reconferencia', False):
                    self.conferir_processo_recuperado(registro, autos=False)
            elif acao in ACOES_AUTOS and 'juntada' in acoes and not contexto['autos']:
                if not contexto['digitalizacao']:
                    self.preparar_tela(('juntada',))
                    self.carregar_processo(registro)
                    contexto['digitalizacao']=True
                if getattr(self,'_exigir_reconferencia',False):
                    self.conferir_processo_recuperado(registro,autos=False)
                self.preparar_documentos_na_digitalizacao(registro)
                contexto['autos']=True
            elif acao != 'observacao' and not contexto['autos']:
                if contexto['digitalizacao']:
                    self.fechar_digitalizacao()
                    contexto['digitalizacao'] = False
                self.preparar_tela(tuple(a for a in acoes if a != 'juntada'))
                self.preparar_autos_do_processo(registro)
                contexto['autos'] = True
                if getattr(self, '_exigir_reconferencia', False):
                    self.conferir_processo_recuperado(registro, autos=True)

        def rodar(acao, funcao):
            if acao not in acoes:return
            # A incerteza anterior continua registrada no checkpoint. Só a
            # navegação é liberada para outra função, nunca o reenvio anterior.
            incerta=getattr(self,'_acao_gravacao_incerta',None)
            if incerta and incerta!=acao:
                self.log('Resultado de '+principal.NOMES_ACOES[incerta]+' permanece incerto; recuperar apenas a navegação para '+principal.NOMES_ACOES[acao]+'.')
                self._acao_gravacao_incerta=None
            falhas_recuperacao=0
            self.registrar_resultado_funcao(registro,acao,'Em andamento')
            def trabalho():
                preparar(acao)
                return funcao()
            for tentativa in range(1,4):
                recuperando=False
                try:
                    if contexto['recuperar']:
                        recuperando=True
                        self._acao_retomada = acao
                        self._digitalizacao_recuperada = False
                        self.recuperar_apos_erro()
                        recuperando=False
                        falhas_recuperacao=0
                        contexto.update(autos=False, digitalizacao=self._digitalizacao_recuperada,
                                        recuperar=False, tem_sigilo=None)
                    if acao not in self.concluidas:
                        if acao=='transicao' and acao not in registro.get('_retomada_concluidas',()):
                            preparar(acao)
                            funcao()
                            if acao not in self.concluidas:raise RuntimeError('Encerramento de pendências não confirmado.')
                        else:self.executar_acao(registro,acoes,acao,trabalho)
                    detalhe=texto_resumo_acao(acao,self.resumos_acoes.get(acao,{}))
                    self.registrar_resultado_funcao(registro,acao,'Concluído',detalhe)
                    return True
                except principal.ParadaSolicitada:
                    self.registrar_resultado_funcao(registro,acao,'Pendente','Execução pausada; retomar esta função.')
                    raise
                except (Exception,continuidade.FalhaEtapa) as exc:
                    if isinstance(exc,getattr(self.pg,'FailSafeException',principal.ParadaSolicitada)):
                        self.registrar_resultado_funcao(registro,acao,'Pendente','Pausado pelo mouse; retomar esta função.')
                        raise principal.ParadaSolicitada('Parada de emergência pelo mouse') from exc
                    contexto['recuperar']=not isinstance(exc,BloqueioLiberacao)
                    self.monitorar_pendencias=False
                    if recuperando:falhas_recuperacao+=1
                    parcial=(acao=='juntada' and getattr(self,'_juntada_iniciada',False))
                    incerta=getattr(self,'_acao_gravacao_incerta',None)==acao or parcial
                    if falhas_recuperacao<2 and tentativa<3 and not incerta and not isinstance(exc,BloqueioLiberacao):
                        self.log(principal.NOMES_ACOES[acao]+': tentativa '+str(tentativa)+'/3 não concluída: '+str(exc)+'. Recuperar o MESMO processo e preservar outras funções concluídas.')
                        if hasattr(self,'supervisor'):self.supervisor.registrar(None,'retentativa',principal.NOMES_ACOES[acao]+': '+str(exc))
                        continue
                    detalhe=principal.NOMES_ACOES[acao]+': '+str(exc)
                    if incerta:detalhe+=' | Resultado incerto; conferir no SAJ antes de repetir esta função.'
                    self.falhas_acoes.append(detalhe)
                    self._falhas_funcoes.add(acao)
                    self.registrar_resultado_funcao(registro,acao,'Não concluído',detalhe)
                    self.log(detalhe+' Preservar as outras funções e seguir quando a navegação estiver disponível.')
                    if hasattr(self,'supervisor'):self.supervisor.registrar(None,'acao_pendente',detalhe)
                    if falhas_recuperacao>=2:
                        self.pausar_indisponibilidade('Não foi possível restabelecer uma tela segura após duas recuperações. Resultados por função preservados; use Continuar.')
                    return False

        if 'transicao' in acoes:
            def transicao_acao():
                if self.transicao_isolada_concluida():
                    self.monitorar_pendencias=False
                    self.etapa('transição encerrada; preparar a próxima consulta pelo Fluxo')
                    self.garantir_fluxo()
                    self.observador.nova_pesquisa()
                    self.autos_iniciados=False
                    self.autos_hwnd=None
                    self.autos_rotulo_relativo=None
                    contexto['autos']=False
            rodar('transicao',transicao_acao)
            # Depois desta função, pendências tardias podem ser fechadas sem
            # reenviar o encerramento confirmado ou repetir a função frustrada.
            self._dispensar_pendencias=True
        rodar('juntada', lambda: self.juntar_pdf(registro))
        def tem_sigilo():
            if contexto['tem_sigilo'] is None:
                contexto['tem_sigilo'] = self.ha_pecas_sigilosas()
                if contexto['tem_sigilo'] is not True and contexto['tem_sigilo'] is not False:
                    raise RuntimeError('Existência de sigilo inconclusiva; ausência não confirmada.')
            return contexto['tem_sigilo']
        def peticoes_acao():
            return self.retirar_sigilo_peticoes(registro) if tem_sigilo() else 'Sem peças sigilosas; Cadastro dispensado'
        rodar('peticoes', peticoes_acao)
        def sigilo_acao():
            if not tem_sigilo():
                return 'sem decisão sigilosa'
            return 'Sigilo da Decisão removido' if self.tratar_sigilo() else 'sem decisão sigilosa'
        rodar('sigilo', sigilo_acao)
        def liberacao_acao():
            # Mesmo com funções selecionadas concluídas, não liberar com peças
            # sigilosas residuais (inclusive de um tipo não selecionado).
            restante=self.ha_pecas_sigilosas()
            if restante is not False:
                raise BloqueioLiberacao('Liberação bloqueada: ainda há peças sigilosas ou a ausência não foi confirmada.')
            return self.liberar_pecas()
        pendencias_sigilo=[a for a in ('peticoes','sigilo') if a in acoes and a not in self.concluidas]
        if 'liberacao' in acoes and pendencias_sigilo:
            motivo='Liberação bloqueada por retirada de sigilo pendente: '+', '.join(principal.NOMES_ACOES[a] for a in pendencias_sigilo)
            self.falhas_acoes.append(motivo)
            self.registrar_resultado_funcao(registro,'liberacao','Não concluído',motivo)
            self.log(motivo+'; seguir para as funções independentes.')
        else:rodar('liberacao',liberacao_acao)

        # Limpar só em contexto conhecido; a recuperação da próxima ação/linha
        # cuida das telas que falharam. Observação consulta o próprio processo.
        if 'observacao' not in acoes and not contexto['recuperar'] and (contexto['autos'] or contexto['digitalizacao']):
            try:
                self.limpar_para_proximo()
            except principal.ParadaSolicitada:
                raise
            except (Exception,continuidade.FalhaEtapa) as exc:
                if isinstance(exc,getattr(self.pg,'FailSafeException',principal.ParadaSolicitada)):
                    raise principal.ParadaSolicitada('Parada de emergência pelo mouse') from exc
                self.log('Ações confirmadas preservadas; recuperar somente a navegação: '+str(exc))
                self.recuperar_apos_erro()
                self.ocorrencias_navegacao.append('Navegação recuperada após falha ao limpar')
        rodar('observacao', lambda: self.mudar_observacao(registro))
        for acao in acoes:
            if acao not in registro.get('_resultados_funcoes',{}):
                if acao in self.concluidas:self.registrar_resultado_funcao(registro,acao,'Concluído',texto_resumo_acao(acao,self.resumos_acoes.get(acao,{})))
                else:
                    detalhe=principal.NOMES_ACOES[acao]+': execução não confirmada.'
                    self.falhas_acoes.append(detalhe)
                    self._falhas_funcoes.add(acao)
                    self.registrar_resultado_funcao(registro,acao,'Não concluído',detalhe)
        self._acao_gravacao_incerta=None
        self._juntada_iniciada=False
        return 'Concluído: ' + ' | '.join(self.resultados_acoes)

    def conferir_prazo_recuperacao(self):
        # O supervisor limita também as esperas normais e os motores auxiliares.
        self.conferir_continuidade()

    def fechar_liberacao_apos_erro(self):
        janela = self.supervisor.leitor.ler()
        if not janela or continuidade.normalizar(janela.titulo) not in continuidade.FORMULARIOS_LIBERACAO:
            return False
        import win32gui as w
        import win32process as p
        # Equivale ao X apenas do formulário reconhecido, nunca ao dos autos.
        if (w.GetForegroundWindow() != janela.hwnd or not janela.pertence_saj
                or p.GetWindowThreadProcessId(janela.hwnd)[1] != janela.pid):
            raise RuntimeError('A janela mudou antes de fechar o formulário de liberação.')
        w.PostMessage(janela.hwnd, 0x0010, 0, 0)
        inicio=time.monotonic();atalho_enviado=False
        limite = inicio+3
        while w.IsWindow(janela.hwnd) and w.IsWindowVisible(janela.hwnd):
            self.verificar()
            if not atalho_enviado and time.monotonic()-inicio>=1:
                import atalhos_saj
                atalhos_saj.enviar(self,'Fechar',janela.hwnd,pid=janela.pid)
                atalho_enviado=True
            if time.monotonic() >= limite:
                raise RuntimeError('O formulário de liberação não fechou pelo X.')
            self.aguardar(.1)
        self.log('Formulário de liberação fechado pelo X; ocorrência preservada.')
        return True

    def preparar_proximo_apos_erro(self):
        """Reutiliza Fechar/Limpar aprovados e exige confirmação da limpeza."""
        navegacao.reativar_saj(self)
        janela=self.supervisor.leitor.ler()
        if janela is not None:
            self.dispensar_janela_recuperacao(janela)
        dispensar_anterior = getattr(self, '_dispensar_pendencias', False)
        self._dispensar_pendencias = True
        try:
            self.fechar_dialogo_pendencias_sem_encerrar()
        finally:
            self._dispensar_pendencias = dispensar_anterior
        self.fechar_liberacao_apos_erro()
        self.observador.fechar_editor_apos_erro()
        self.descartar_autos_fechados()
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
            with self.supervisor.prazo('recuperar pesquisa do Fluxo', 30):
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
            if getattr(self,'_liberacao_concluida_aguarda_limpeza',False):
                self.etapa('retornar aos autos após liberação')
                navegacao.retornar_autos_apos_liberacao(self)
            self.ativar_autos()
            self.tela_atual = 'autos'
            self.limpar_para_proximo(recuperar=True)
        # Só liberar os próximos processos depois do retorno da limpeza conferida.
        self._arvore_pendente = False
        self.decisao_pendente = False
        self.grupo_apos_peticoes = None
        self.peticoes_correntes = None
        self.log('Tela preparada e conferida. Ocorrência preservada; continuar o lote.')

    def dispensar_janela_recuperacao(self,janela):
        supervisor=self.supervisor
        anterior=supervisor.ocupado
        supervisor.ocupado=True
        try:
            return navegacao.dispensar_dialogo(self,janela)
        finally:
            supervisor.ocupado=anterior

    def reiniciar_consulta_fluxo(self):
        """Última alternativa de navegação: fechar só autos e reabrir a pesquisa."""
        pagina=getattr(self,'autos_hwnd',None)
        if pagina:
            navegacao.fechar_pagina(self,pagina)
        fluxo=navegacao.localizar_pagina(self,'Fluxo de Trabalho')
        if fluxo is not None:
            navegacao.fechar_pagina(self,fluxo)
        self.autos_hwnd=None
        self.autos_rotulo_relativo=None
        self.autos_iniciados=False
        self._arvore_abertura_ret=None
        self.tela_atual='principal'
        self.garantir_fluxo()
        self.observador.nova_pesquisa()
        self.tela_atual='fluxo'
        self.log('Consulta restabelecida pelo Fluxo de Trabalho. Próxima consulta confirma novamente o número completo.')

    def recuperar_ignorando_erros(self):
        return self.recuperar_apos_erro()

    def recuperar_apos_erro(self):
        supervisor=self.supervisor
        supervisor.recuperando=True
        self.monitorar_pendencias=False
        self._limite_recuperacao=None
        tentativas_sem_processo=0
        try:
            while True:
                try:
                    self.verificar()
                    self.reconstruir_navegacao()
                    supervisor.recuperou()
                    # Autos: F12/title/tree remains the accepted confirmation.
                    # Digitalização: reconfirm process in its own field after recovery.
                    self._exigir_reconferencia=True
                    return
                except principal.ParadaSolicitada:raise
                except (Exception,continuidade.FalhaEtapa) as exc:
                    if isinstance(exc,getattr(self.pg,'FailSafeException',principal.ParadaSolicitada)):
                        raise principal.ParadaSolicitada('Parada de emergência pelo mouse') from exc
                    supervisor.registrar(None,'recuperacao',str(exc))
                    if supervisor.conexao_desde is None:
                        if getattr(self,'registro_corrente',None) is not None:raise
                        tentativas_sem_processo+=1
                        if tentativas_sem_processo>=2:
                            self.pausar_indisponibilidade('Não foi possível reabrir a navegação após duas recuperações; use Continuar. Ações confirmadas preservadas.')
                        continue
                    # A conexão conserva o limite próprio de 180 s, sem repetir gravação.
                    self.evento('fase','Aguardando conexão do SAJ; mesmo processo e etapas preservados')
                    try:self.aguardar(1)
                    except continuidade.FalhaEtapa:pass
        finally:
            supervisor.recuperando=False
            self.monitorar_pendencias=False
            self._limite_recuperacao=None

    def limpar_para_proximo(self, recuperar=False):
        import limpeza_saj
        documental_digital=getattr(self,'_origem_documentos',None)=='digitalizacao'
        if documental_digital:
            if getattr(self,'_liberacao_concluida_aguarda_limpeza',False):navegacao.retornar_autos_apos_liberacao(self)
            self.tela_atual='digitalizacao'
        tela=getattr(self,'tela_atual','')
        if tela not in ('autos','digitalizacao'):
            raise RuntimeError('Tela de limpeza não reconhecida; próximo número ainda não preenchido.')
        with self.supervisor.prazo('limpar e conferir campo Processo',15):
            if tela=='autos':
                if getattr(self,'_liberacao_concluida_aguarda_limpeza',False):
                    self.etapa('retornar aos autos após liberação')
                    navegacao.retornar_autos_apos_liberacao(self)
                pagina=getattr(self,'autos_hwnd',None)
            else:
                if recuperar:self.cancelar_importacao_aberta()
                pagina=navegacao.localizar_pagina(self,'Digitalização de Peças Processuais')
            self.etapa('limpar o campo Processo para o próximo número')
            def conferir():
                if getattr(self,'tela_atual','')!=tela:
                    raise RuntimeError('A tela mudou durante a limpeza; próximo número ainda não preenchido.')
                navegacao.conferir_limpeza(self,pagina,tela)
            def ler_vazio():
                rotulo=self.localizar_rotulo_processo(tempo=0,opcional=True)
                if rotulo is not None and self.saj_disponivel(rotulo):
                    return self.verificar_campo_limpo_visual(rotulo)
                return None
            def atalho():
                conferir()
                if tela=='autos':return navegacao.limpar_autos(self)
                import atalhos_saj
                return atalhos_saj.enviar(self,'Limpar',pagina)
            def clicar():
                if tela=='digitalizacao':
                    return self.clicar_quando_disponivel('limpar',pausa=0)
                import atalhos_saj
                nativo=comando_rodape_nativo(pagina,'Limpar')
                if nativo is not None and not nativo[2]:
                    raise atalhos_saj.BotaoDesabilitado('Limpar dos autos está desabilitado.')
                caixa=nativo[1] if nativo else None
                if caixa is None or not self.saj_disponivel(caixa):
                    atalho()
                    return 'atalho'
                conferir()
                try:
                    retorno=self.pg.click(int(caixa.left+caixa.width//2),int(caixa.top+caixa.height//2))
                except Exception as exc:
                    if atalhos_saj.interrupcao(self,exc):raise
                    if not isinstance(exc,atalhos_saj.CliqueNaoEnviado):
                        raise atalhos_saj.EnvioIncerto('Limpar: clique iniciado sem confirmação; recuperar a tela antes de repetir.') from exc
                    retorno=False
                if retorno is False:
                    atalho()
                    return 'atalho'
                return 'clique'
            limpeza_saj.limpar_processo(self,conferir=conferir,ler_vazio=ler_vazio,clicar=clicar,atalho=atalho)
            if tela=='autos':
                self._arvore_abertura_ret=None
                self._liberacao_concluida_aguarda_limpeza=False
            if documental_digital:
                self.esquecer_pagina_documentos()
                self._liberacao_concluida_aguarda_limpeza=False

    def localizar_limpar_autos_visual(self):
        # Texto no rodapé dos autos; não usa a imagem do Limpar da Digitalização.
        import win32gui as w
        from pyscreeze import Box
        e,t,d,b=w.GetWindowRect(self.autos_hwnd)
        regiao=(e,max(t,b-65),min(500,d-e),min(65,b-t))
        linhas=ler_arvore_com_ocr_windows(self.pg.screenshot(region=regiao),self.verificar)
        caixas=[]
        for linha in linhas:
            for palavra in linha.get('words',[]):
                if principal.normalizar(palavra['text'])=='LIMPAR':
                    caixa=Box(int(regiao[0]+palavra['left']),int(regiao[1]+palavra['top']),int(palavra['width']),int(palavra['height']))
                    if self.saj_disponivel(caixa):
                        caixas.append(caixa)
        if len(caixas)>1:
            raise RuntimeError('Mais de um Limpar no rodapé dos autos; nenhum clique enviado.')
        return caixas[0] if caixas else None

    def clicar_quando_disponivel(self, chave, pausa=principal.INTERVALO, recuperar=False):
        with self.supervisor.prazo('aguardar botão ' + chave, 30):
            if chave=='limpar' and getattr(self,'tela_atual','')=='digitalizacao':
                import atalhos_saj as atalhos
                if recuperar:self.cancelar_importacao_aberta()
                pagina=navegacao.localizar_pagina(self,'Digitalização de Peças Processuais')
                if pagina is None:raise RuntimeError('Digitalização não confirmada; Limpar/Alt+L não enviado.')
                navegacao.conferir_limpeza(self,pagina,'digitalizacao')
                def buscar():
                    nativo=comando_rodape_nativo(pagina,'Limpar')
                    if nativo is not None:
                        if not nativo[2]:raise atalhos.BotaoDesabilitado('Limpar da Digitalização está desabilitado.')
                        return nativo[1]
                    return self.localizar('limpar',tempo=1,opcional=True)
                return atalhos.acionar(self,'Limpar',pagina,buscar,validar_clique=self.saj_disponivel,pausa=pausa)
            return super().clicar_quando_disponivel(chave, pausa=pausa, recuperar=recuperar)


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
                widget.configure(text='Sem juntada, PDFs não são necessários.\nPara Mudar observação, use Processo e Observação.\nA Observação será copiada com seu texto original.')
        self.atualizar_opcoes()
        self.evento('log', 'Integração carregada: principal aprovado v9 + observações Beta 12 + transição v1 + petições Beta 14 aprovada (integração em validação).')
        self.evento('log', 'Navegação SAJ: juntada, sigilo e liberação juntos na Digitalização; fechar a página documental antes de Observação. Recuperação retoma o mesmo processo na etapa pendente.')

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
    if not copia.get('_observacao_propria') or 'juntada' not in acoes:
        copia['observacao'] = texto
    erro = copia.get('erro', '')
    if erro in ('Status inválido para Juntar PDF', 'Observação vazia para mudar observação'):
        erro = ''
    categoria = principal.normalizar(texto)
    if 'juntada' in acoes:
        copia['codigo'] = codigo_manual or {'NEGATIVO': '938', 'IRRISORIO': '938', 'SEM RELACIONAMENTO': '938', 'PARCIAL': '939', 'INTEGRAL': '939'}.get(categoria, '')
        if not erro and categoria not in ('NEGATIVO', 'IRRISORIO', 'PARCIAL', 'INTEGRAL', 'SEM RELACIONAMENTO'):
            erro = 'Status inválido para Juntar PDF'
        if not erro and (not copia.get('pdf')):
            erro = 'PDF ausente ou mais de um correspondente'
    if 'observacao' in acoes and (not copia.get('observacao', texto).strip()) and (not erro):
        erro = 'Observação vazia para mudar observação'
    copia['erro'] = erro
    return copia

MetricasExecucao = relatorio_tempos.MetricasExecucao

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
        self.incertas = {}
        self.resultados_funcoes = {}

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
        elif tipo == 'checkpoint_resultado':
            iid,acao,payload=dados
            self.resultados_funcoes.setdefault(iid,{})[acao]=dict(payload)
        elif tipo == 'checkpoint_incerto':
            iid,acao,incerta=dados
            if incerta:self.incertas.setdefault(iid,set()).add(acao)
            else:self.incertas.setdefault(iid,set()).discard(acao)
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
        self.ignorar_erros_var = tk.BooleanVar(master=root, value=True)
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

    def atualizar_opcoes(self):
        super().atualizar_opcoes()
        if hasattr(self, 'tabela'):
            somente_observacao = self.acoes_vars['observacao'].get() and not self.acoes_vars['juntada'].get()
            titulo = 'Observação' if somente_observacao else 'Status'
            if str(self.tabela.heading('status', 'text')) != titulo:
                self.tabela.heading('status', text=titulo)
                self.tabela.column('status', width=260 if somente_observacao else 180)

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
        if tipo in ('linha','fim','fase','pausa_saj','checkpoint_acao','checkpoint_resumo','checkpoint_incerto','checkpoint_resultado'):
            dados_metricas={'motivo':getattr(getattr(self,'parar',None),'motivo','')} if tipo=='fim' else dados
            self.eventos_metricas.put((tipo,dados_metricas,time.monotonic()))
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
            if tipo=='checkpoint_resultado' and hasattr(self,'receber_resultado_funcao'):
                self.receber_resultado_funcao(*dados)

    def exibir_metricas(self):
        if not hasattr(self, 'resumo_execucao'):
            return
        segundos, sucessos, erros, media = self.metricas.valores(time.monotonic())
        self.resumo_execucao.set(f'{self.atual.get()}  |  Concluídos com sucesso: {sucessos}  |  Erros: {erros}')
        media_texto = '—' if media is None else formatar_duracao(media)
        self.tempos_execucao.set(f'Tempo: {formatar_duracao(segundos)}  |  Média por processo: {media_texto}')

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
        for nome in ('desdobrar_transferencia',):
            widget = getattr(self,'caixas_acoes_interface',{}).get(nome)
            if widget is not None:widget.configure(state='disabled' if ativo else 'normal')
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
        config.configure(style='Sidebar.TFrame', padding=(10, 8))
        canvas = config.master
        canvas.configure(bg='#ffffff', width=310, highlightthickness=1,
                         highlightbackground='#d9e2ec', highlightcolor='#d9e2ec')
        for irmao in canvas.master.winfo_children():
            if isinstance(irmao, ttk.Scrollbar):
                irmao.pack_forget()
        canvas.master.master.columnconfigure(0, minsize=328)
        self.sisbajud_vars = {chave: tk.BooleanVar(master=self.root, value=False)
                             for chave in ('minutar', 'desdobrar', 'relacionamento')}
        self.desdobrar_var = self.sisbajud_vars['desdobrar']
        self.desdobrar_opcoes_vars = {
            'resultado': tk.BooleanVar(master=self.root, value=False),
            'transferencia': tk.BooleanVar(master=self.root, value=False),
            'desbloqueio': tk.BooleanVar(master=self.root, value=False),
        }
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
        self.grupos_vars = {chave: tk.BooleanVar(master=self.root) for chave in ('transicao', 'sigilo')}
        self.titulos_grupos, self.caixas_acoes_interface = {}, {}
        self.numeros_etapas = {}  # Compatibilidade; a interface aprovada não possui números.
        self.icones_funcoes, self.linhas_funcoes, self.cabecalhos_rotinas = {}, {}, {}
        ttk.Label(config, text='Funções', style='Section.TLabel').pack(anchor='w', pady=(0, 5))

        def cabecalho(chave, texto):
            cab = tk.Canvas(config, height=26, bg='#ffffff', bd=0, highlightthickness=0)
            cab.pack(fill='x', pady=(0, 4))
            self.cabecalhos_rotinas[chave] = cab
            def desenhar(evento):
                cab.delete('all')
                w = evento.width
                def arredondado(x1,y1,x2,y2,r,cor):
                    pontos=(x1+r,y1,x2-r,y1,x2,y1,x2,y1+r,x2,y2-r,x2,y2,x2-r,y2,x1+r,y2,x1,y2,x1,y2-r,x1,y1+r,x1,y1)
                    cab.create_polygon(pontos, smooth=True, fill=cor, outline=cor)
                arredondado(0,0,w,26,6,'#d6e8ff')
                cab.create_text(10,13,text=texto,anchor='w',font=('Segoe UI',9,'bold'),fill='#112b4e',tags='titulo')
            cab.bind('<Configure>', desenhar)

        def caixa(pai, texto, variavel, comando, chave, pequeno=False):
            widget = ttk.Checkbutton(pai, text=texto, variable=variavel, command=comando,
                                     style='Small.Action.TCheckbutton' if pequeno else 'Function.Action.TCheckbutton')
            self.controles.append(widget)
            self.caixas_acoes_interface[chave] = widget
            return widget

        def linha_funcao(chave, texto, variavel, comando):
            linha = ttk.Frame(config, style='Sidebar.TFrame')
            linha.pack(fill='x')
            linha.columnconfigure(1, weight=1)
            icone = ttk.Label(linha, style='Function.Icon.TLabel', width=2)
            icone.grid(row=0,column=0,padx=(0,6))
            titulo = ttk.Label(linha, text=texto, style='Function.TLabel')
            titulo.grid(row=0,column=1,sticky='w')
            widget = caixa(linha, '', variavel, comando, chave)
            widget.grid(row=0,column=2,sticky='e')
            def alternar(evento):
                if not self.executando:
                    widget.invoke()
                return 'break'
            titulo.bind('<Button-1>',alternar)
            icone.bind('<Button-1>',alternar)
            self.icones_funcoes[chave] = icone
            self.titulos_grupos[chave] = titulo
            self.linhas_funcoes[chave] = linha
            return linha

        cabecalho('sisbajud', 'ROTINA SISBAJUD')
        for chave,texto in (('minutar','Minutar ordem'),('desdobrar','Desdobrar ordem'),('relacionamento','Consultas')):
            linha = linha_funcao(chave,texto,self.sisbajud_vars[chave],self.alternar_desdobrar if chave=='desdobrar' else self.atualizar_opcoes)
            if chave == 'desdobrar':
                filhos = ttk.Frame(linha,style='Sidebar.TFrame')
                filhos.grid(row=1,column=1,columnspan=2,sticky='w',pady=(0,1))
                for nome,rotulo in (('resultado','Resultado'),('transferencia','Transferência'),('desbloqueio','Desbloqueio')):
                    item = ttk.Frame(filhos,style='Sidebar.TFrame')
                    item.pack(anchor='w')
                    opcao = caixa(item,rotulo,self.desdobrar_opcoes_vars[nome],
                                  self.alterar_desdobrar_opcao,'desdobrar_'+nome,pequeno=True)
                    opcao.pack(anchor='w')
                    # Transferência disponível no desdobramento integrado.
            ttk.Frame(config,style='Rule.TFrame',height=1).pack(fill='x',pady=1)

        ttk.Frame(config,style='Rule.TFrame',height=1).pack(fill='x',pady=(4,5))
        cabecalho('saj', 'ROTINA SAJ')
        for chave, texto in (('transicao','Encerrar pendências'), ('juntada','Juntar documento'),
                             ('sigilo','Retirar sigilo'), ('liberacao','Liberar peças'),
                             ('observacao','Alterar observação')):
            if chave in self.subopcoes_vars:
                linha = linha_funcao(chave,texto,self.grupos_vars[chave],lambda g=chave:self.alternar_grupo_interface(g))
                filhos = ttk.Frame(linha,style='Sidebar.TFrame')
                filhos.grid(row=1,column=1,columnspan=2,sticky='w',pady=(0,1))
                opcoes = (('transicao_fila','Transição de fila'),) if chave=='transicao' else (('peticao','Petições'),('decisao','Decisão'))
                for nome,rotulo in opcoes:
                    item = ttk.Frame(filhos,style='Sidebar.TFrame')
                    item.pack(anchor='w')
                    caixa(item,rotulo,self.subopcoes_vars[chave][nome],
                          lambda g=chave:self.alterar_subopcao(g),nome,pequeno=True).pack(anchor='w')
                self.sincronizar_grupo(chave)
            else:
                linha_funcao(chave,texto,self.acoes_vars[chave],self.atualizar_opcoes)
            ttk.Frame(config,style='Rule.TFrame',height=1).pack(fill='x',pady=1)
        # Mantém a variável antiga por compatibilidade, sem exibir a opção Todas não implementada.
        oculto = ttk.Frame(config,style='Sidebar.TFrame')
        caixa(oculto,'Todas',self.subopcoes_vars['transicao']['todas'],lambda:self.alterar_subopcao('transicao'),'todas',pequeno=True)
        ttk.Frame(config,style='Rule.TFrame',height=1).pack(fill='x',pady=(4,5))
        ttk.Label(config,text='Arquivos',style='Section.TLabel').pack(anchor='w',pady=(0,3))
        for titulo,variavel,diretorio in (('Planilha Excel',self.planilha,False),('PDFs para juntada',self.pasta,True)):
            ttk.Label(config,text=titulo,style='Field.TLabel').pack(anchor='w')
            linha = ttk.Frame(config,style='Sidebar.TFrame')
            linha.pack(fill='x',pady=(0,3));linha.columnconfigure(0,weight=1)
            entrada = ttk.Entry(linha,textvariable=variavel,width=18,style='Modern.TEntry')
            entrada.grid(row=0,column=0,sticky='ew')
            botao = ttk.Button(linha,text='Escolher',width=8,style='Browse.TButton',command=lambda v=variavel,d=diretorio:self.selecionar(v,d))
            botao.grid(row=0,column=1,padx=(4,0))
            self.controles.extend((entrada,botao))
            if diretorio:self.entrada_pasta,self.botao_pasta=entrada,botao
        caixa_inicio=ttk.Checkbutton(config,text='Abrir tela do SAJ ao iniciar',variable=self.inicio,style='Small.Action.TCheckbutton')
        caixa_inicio.pack(anchor='w',pady=(1,2));self.controles.append(caixa_inicio)
        self.caixa_ignorar_erros=ttk.Label(config,text='Ocorrências: anotar e continuar',style='Sidebar.TLabel')
        self.caixa_ignorar_erros.pack(anchor='w',pady=(0,4));self.controles.append(self.caixa_ignorar_erros)
        botoes=ttk.Frame(config,style='Sidebar.TFrame');botoes.pack(fill='x',pady=(2,0))
        botoes.columnconfigure(0,weight=3);botoes.columnconfigure(1,weight=2)
        conferir=ttk.Button(botoes,text='Conferir planilha e ações',command=self.conferir,style='Sidebar.Primary.TButton')
        conferir.grid(row=0,column=0,sticky='ew',padx=(0,4))
        calibrar=ttk.Button(botoes,text='Calibrar imagens',command=self.calibrar,style='Sidebar.Quiet.TButton')
        calibrar.grid(row=0,column=1,sticky='ew')
        self.controles.extend((conferir,calibrar))
        self.atualizar_opcoes()

    def alternar_desdobrar(self):
        # O pai ativa somente a consulta. Desbloqueio requer seleção explícita.
        marcado=self.sisbajud_vars['desdobrar'].get()
        for k,v in self.desdobrar_opcoes_vars.items():v.set(marcado if k=='resultado' else False)
        self.atualizar_opcoes()

    def alterar_desdobrar_opcao(self):
        self.sisbajud_vars['desdobrar'].set(any(v.get() for v in self.desdobrar_opcoes_vars.values()))
        self.atualizar_opcoes()

    def alternar_grupo_interface(self,grupo):
        marcado=self.grupos_vars[grupo].get()
        nomes=('peticao','decisao') if grupo=='sigilo' else ('transicao_fila',)
        for nome in nomes:self.subopcoes_vars[grupo][nome].set(marcado)
        self.alterar_subopcao(grupo)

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
            tk.Label(cabecalho, text='INTEGRADO  /  VERSÃO '+VERSAO, font=('Segoe UI', 8, 'bold'),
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
        # Mantém as subopções independentes e resume a seleção na caixa do grupo.
        filhos = self.subopcoes_vars[grupo]
        chave = 'decisao' if grupo == 'sigilo' else 'transicao_fila'
        self.acoes_vars[grupo].set(bool(filhos[chave].get()))
        if hasattr(self, 'grupos_vars'):
            nomes = ('peticao', 'decisao') if grupo == 'sigilo' else ('transicao_fila',)
            self.grupos_vars[grupo].set(any(filhos[nome].get() for nome in nomes))

    def alterar_subopcao(self, grupo):
        self.sincronizar_grupo(grupo)
        self.atualizar_opcoes()

    def validar_acoes_disponiveis(self):
        if not hasattr(self, 'subopcoes_vars'):
            return
        pendentes = []
        for chave, texto in (('minutar', 'Minutar ordem'), ('desdobrar', 'Desdobrar ordem'), ('relacionamento', 'Verificar relacionamento')):
            if self.sisbajud_vars[chave].get():
                pendentes.append(texto)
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
            if not lote and not ids:
                raise ValueError('Selecione pelo menos um processo para Executar seleção.')
        if hasattr(self,'ajustar_ids_continuacao'):
            ids=self.ajustar_ids_continuacao(ids,retomar)
        anteriores = principal.ler_historico() if 'juntada' in acoes else set()
        tarefas = []
        for iid in ids:
            registro = self.registros[iid]
            if registro['erro']:
                self.tabela.set(iid, 'resultado', 'Erro de entrada | Processo pendente')
                self.evento('log', str(registro['processo']) + ': ' + str(registro['erro']))
                continue
            copia = dict(registro)
            repetir_explicito=iid in getattr(self,'_repetir_explicitos',set())
            feitas = plano.concluidas.get(iid, set()) if retomar and not repetir_explicito else set()
            incertas=(getattr(plano,'incertas',{}).get(iid,set())-set(feitas)) if retomar and not repetir_explicito else set()
            if incertas:
                nomes=', '.join(principal.NOMES_ACOES[a] for a in acoes if a in incertas)
                if not principal.messagebox.askyesno('Conferir operação no SAJ',f'{registro["processo"]}: resultado não confirmado em {nomes}. Confira o SAJ antes de continuar. Confirma que a operação NÃO foi concluída e que deseja repeti-la?',parent=self.root):
                    return None
            tentativa_incerta = retomar and 'juntada' in plano.tentadas.get(iid, set()) and 'juntada' not in feitas
            if not repetir_explicito and 'juntada' not in incertas and 'juntada' in acoes and 'juntada' not in feitas and (principal.digitos(registro['processo']) in anteriores or tentativa_incerta):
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
            copia['_retomada_resumos'] = {a: dict(r) for a, r in plano.resumos.get(iid, {}).items()} if retomar and not repetir_explicito else {}
            tarefas.append((iid, copia))
        if not tarefas:
            raise ValueError('Não há processos pendentes elegíveis para esta execução.')
        if hasattr(self,'preparar_controle'):
            self.preparar_controle((iid,r['processo']) for iid,r in tarefas)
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
        # O controle já ativou o sinal; não apagar uma pausa recebida nesse intervalo.
        if not getattr(self.parar,'ativo',False):self.parar.clear()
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
        if not novo.get('_observacao_propria') or 'juntada' not in acoes:
            novo['observacao'] = novo.get('status', '')
        if 'juntada' in acoes:
            pdfs = [p for p in Path(self.pasta.get()).glob('*') if p.is_file() and p.suffix.lower() == '.pdf' and principal.digitos(p.stem) == chave]
            novo['pdf'] = str(pdfs[0].resolve()) if len(pdfs) == 1 else ''
            if not erro and principal.normalizar(novo.get('status', '')) not in ('NEGATIVO', 'IRRISORIO', 'PARCIAL', 'INTEGRAL', 'SEM RELACIONAMENTO'):
                erro = 'Status inválido para Juntar PDF'
            if not erro and len(pdfs) != 1:
                erro = 'PDF ausente ou mais de um correspondente'
        if 'observacao' in acoes and not novo.get('observacao', novo.get('status', '')).strip() and not erro:
            erro = 'Observação vazia para mudar observação'
        novo['erro'] = erro
        return novo

    def salvar_edicao_codigo(self, event=None):
        editor = getattr(self, 'editor_codigo', None)
        if editor is None:
            return True
        iid, coluna = self.editor_codigo_iid, self.coluna_editor
        original = self.registros[iid]
        texto = editor.get()
        if texto==str(original.get(coluna,'')):
            self.cancelar_edicao_codigo();return True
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
                novo['codigo'] = {'NEGATIVO': '938', 'IRRISORIO': '938', 'SEM RELACIONAMENTO': '938', 'PARCIAL': '939', 'INTEGRAL': '939'}.get(principal.normalizar(texto), novo.get('codigo', ''))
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
        caminho = principal.filedialog.asksaveasfilename(parent=self.root, title='Exportar relatório de resultados', defaultextension='.xlsx', initialfile='relatorio_sisbajud_' + time.strftime('%Y%m%d_%H%M%S') + '.xlsx', filetypes=[('Excel', '*.xlsx')])
        if not caminho:
            return
        caminho=str(Path(caminho).with_suffix('.xlsx'))
        entrada=getattr(self,'planilha',None)
        if entrada is not None and entrada.get() and Path(caminho).resolve()==Path(entrada.get()).resolve():
            principal.messagebox.showerror('Exportar relatório','Escolha outro arquivo para preservar a planilha de entrada.',parent=self.root)
            return
        cabecalhos = ['Linha na planilha', 'Processo', 'Observação' if self.acoes_vars['observacao'].get() and not self.acoes_vars['juntada'].get() else 'STATUS', 'Código', 'Resultado']
        linhas = []
        for iid in ids:
            registro = self.registros[iid]
            linhas.append([str(registro['linha']), registro['processo'], registro.get('status', ''), registro.get('codigo', ''), str(self.tabela.set(iid, 'resultado'))])
        if self.acoes_vars['observacao'].get() and self.acoes_vars['juntada'].get():
            cabecalhos.append('Observação')
            for linha, iid in zip(linhas, ids):
                linha.append(self.registros[iid].get('observacao', self.registros[iid].get('status', '')))
        try:
            self.consumir_metricas()
            resumo=self.metricas.resumo(time.monotonic())
            lote=getattr(self,'lote_retomavel',None)
            acoes=getattr(lote,'acoes',()) or tuple(a for a in ACOES if self.acoes_vars[a].get())
            nomes=[principal.NOMES_ACOES[a] for a in acoes]
            from resultados_saj import completar_relatorio
            completar_relatorio(cabecalhos,linhas,ids,self.registros,acoes)
            relatorio_tempos.exportar(caminho,cabecalhos,linhas,resumo,nomes)
            self.estado.set('Relatório exportado')
            self.evento('log', 'Relatório exportado: ' + caminho)
            principal.messagebox.showinfo('Relatório', 'Relatório exportado com sucesso.', parent=self.root)
        except Exception as exc:
            principal.messagebox.showerror('Exportar relatório', str(exc), parent=self.root)
# Ícones Lucide — SVGs rasterizados preservando seus traços originais.
# Fonte: https://github.com/lucide-icons/lucide/tree/8e3f283942b76e31d97515695d2cc250db1f2fa4
LICENCA_ICONES_LUCIDE = 'ISC License\n\nCopyright (c) 2026 Lucide Icons and Contributors\n\nPermission to use, copy, modify, and/or distribute this software for any\npurpose with or without fee is hereby granted, provided that the above\ncopyright notice and this permission notice appear in all copies.\n\nTHE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES\nWITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF\nMERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR\nANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES\nWHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN\nACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF\nOR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.\n\n---\n\nThe following Lucide icons are derived from the Feather project:\n\nairplay, alert-circle, alert-octagon, alert-triangle, aperture, arrow-down-circle, arrow-down-left, arrow-down-right, arrow-down, arrow-left-circle, arrow-left, arrow-right-circle, arrow-right, arrow-up-circle, arrow-up-left, arrow-up-right, arrow-up, at-sign, calendar, cast, check, chevron-down, chevron-left, chevron-right, chevron-up, chevrons-down, chevrons-left, chevrons-right, chevrons-up, circle, clipboard, clock, code, columns, command, compass, corner-down-left, corner-down-right, corner-left-down, corner-left-up, corner-right-down, corner-right-up, corner-up-left, corner-up-right, crosshair, database, divide-circle, divide-square, dollar-sign, download, external-link, feather, frown, hash, headphones, help-circle, info, italic, key, layout, life-buoy, link-2, link, loader, lock, log-in, log-out, maximize, meh, minimize, minimize-2, minus-circle, minus-square, minus, monitor, moon, more-horizontal, more-vertical, move, music, navigation-2, navigation, octagon, pause-circle, percent, plus-circle, plus-square, plus, power, radio, rss, search, server, share, shopping-bag, sidebar, smartphone, smile, square, table-2, tablet, target, terminal, trash-2, trash, triangle, tv, type, upload, x-circle, x-octagon, x-square, x, zoom-in, zoom-out\n\nThe MIT License (MIT) (for the icons listed above)\n\nCopyright (c) 2013-present Cole Bemis\n\nPermission is hereby granted, free of charge, to any person obtaining a copy\nof this software and associated documentation files (the "Software"), to deal\nin the Software without restriction, including without limitation the rights\nto use, copy, modify, merge, publish, distribute, sublicense, and/or sell\ncopies of the Software, and to permit persons to whom the Software is\nfurnished to do so, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in all\ncopies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\nIMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\nFITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\nAUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\nLIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\nOUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE\nSOFTWARE.\n'
ICONES_INTERFACE = {'robot': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAADnklEQVR42u2dzU7UYBSGnyNLdcCtovEnIVwCa11q+Evc6TWIS5a64RrcGOPSZExMFDdcgNyAGuLPAtAdygyuBI6LVgVmaKH9Op2275t0VXMyfZ+efv1OOUdzd6TydEYWCIAASAIgAJIACIAkAAIgCYAASDUHYGYTZtY2s46Zec6jE8eaqCIAG3QxLjbqHXAhcOgfwJS7rykDkrVUgPnEMZeUAekZsA20CgrfcfdRZUB5alXtB5cBYEXvPvVchAFwd1MGJBu0BkwBL4GuMqBi34TNzJUBkgAIgCQAAiAJgABIw7MPMLPLwAxwG7gGjANnK+7RL2AD+Aq8AV65+3rInWnuIzb6CbALeM2PPeAFcDWIdwHMnwd2GmD80aMLzJYKAHgI7DfQ/IPZsFAKAGAu/gHe8GMfuJvVx0yLsJmNAx9rsMCGUheYdPdvg3oNfSzzD+k88Gggr6FmdgX4AozI90Pai9+MNorOgJkTmP8BmAVa7m5VPoi+M8/Fj9wkjQDThe8DgLcpi9J7YDTEO/IwHcBYDCHp2l+fNm6WDLiecn7R3bfr9nxx95/AYso/uzGINaATLzrHadTdO7Ws25i1gKSbq+vuraIB1OqbbAYIQa9f1VCVowVAEgABkARAAKSmAjjSMxa856vo+Hm32KetiSR+oMgQbwLY6hNrC5gIUMMJGj/49Q8BgHZCvHYAAEHjh77+0ksRKT1juXu+QscfSCkiqY+3gKdgK+O5YYnfA+g0fcw9GZC3hShDBhRa3CsgY7PehH37mPtlQFF9vE1X3z7mfhmQq49XGZConjVHG7Eh3Iipj7c4rWgRHvZFWH28wdWNvew7yUUbsWHciJX9XAy8HhUdX8U4FeNy/IADJrWBTny0Q5hfRPzaFeOqJv1dUAM2YpIACIAkAAIgCYAAHFdcSnpPbtXVLDMbzeNNKADfU87frPENeyvl/ED6hD+nnF86wZ1Sxbt/jPTZ1J8GAWA55fwksGpmc3V4HJlZy8zmgVWimlIeb3rjZ6gFXSaanaNG7cPaJWrU3iw0A+JhRc/kd4+entb8TBkQZ8E4UTf8Ofn+7+1ncMM64nkI94lGtTRd+8C9LOb/NTPPh44Fmj0zaA94UPbIshmir0xNM78DTJc+My6GcIloaN/vhtz1z4GLIbwLPbZynGhkyx3+j62s+kK9A6wTzUhaJhpbuRnMM/2f8tUrxkkCIACSAAiAJAACIAmAAEgCIABSRv0BdVWbasjHJfsAAAAASUVORK5CYII=', 'play': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAFIUlEQVR42u2dTWgdVRSAv5M+AqGmvhQ11CdoW7DtxvoDKiiNVcEf6EKNINHWVQWxJLqQKnahC1G0C4UuBHHRgFUQacGfiFXUuPEHS4sLbWqzaiuxxdQmUKzlHRdzQ2Psy8y7c+e9NzPnwIVA5t65c753zj137rl3RFUxaZ90mQoMgAEwMQAGwMQAGACT1ksly8ZF5FJgC3AncI0rAky6Mg7sVtW/ygpAspiIicgK4CVgCFgac/ks8C7wmqpOGoD0yh8A3gNWNFn1HPAWsENVZ2wM8FP+NuBLD+UDdAPDwC8iMiQiYhbQnPI3AvuBJYH69iMwrKrfGYB45deAA8AVgftXB94BXlDVk+aCGsuLGSh/rn9bgQkR2S4i3WYB///1V4FjCaKdEDIBPKOqn5oFXJDHEyj/N2AQqLoyCBzyuNe1wCcisldEVhWCgKqmKsAHgC5SJoDqReotAZ4ETsXUb1TOAi8DS9M+QztLCAA/xSjqwZj6y4FdwD+eII65CZ+UFcB0jIKqCdtZC4x5QlDgB+DWMgJYVDEe7W1y74l8INSBUaDfAHgCcG32ANuBGU8Q065+twFI13bN/aLrniAOA/cbgPT3GAAOphgfPgJWG4B09+lyawtTnhDOAW8CvQYg3f36nCJ9w9bjDqQYgHT3LUTYmlsARQlbcw8g72FrIQDkOWwtFIB5fdqQl7C1kAACh63LDECBw9bCA5jXzzWdGLaWBkCnhq2lA7AgbD3jCWLGJSJ0G4Cch62lBhAwbN0H1HzuHSItRWMW/XORYigiXcBjwOueOU6ngCFV3d+23NCcZ4fUVXUUWOeSBM432cRlwJiIPNXqxKxCWMBFnmsN8AZwr0c65X2q+rkBCAPiIWAn0eaSpDIF3KiqJ8wFpXdNH7pJ3NMu/Ewi/UQbVMwCAltDDXjFDdZxz3UWuEpV/zQLCGcNx1V1C3CHy3ddTHqAzeaCsgExDtycAMLtBiA7CNPA8zGXxWZw2xiQ7tmrbjmzkZxW1T6zgA4WA5BO7o75/6QByM79LAdeNQDtUf4A8D2wOubSb2wQbt9EbNZNxBY9B6Niv+dEiu8h2sW/A7gkYbU9SQ4hMQuIf75BopdxVzdRbQq4QVV/j7vQLKCx4tcSvY6+p8mqdWBzEuXbINwguhGRXcDPHso/D2xrZlXMLOCC4ueWJHcCl3s0cZJoSfILm4j5hZUHgN2eyt8HXN+s8ksPQERqIjIKfAWs92hiLi3lgSSrX42ilDInZrV9P0GlhL/6TUTJuis9qteJzrd7VlWnQvSnUiLF+4aVc5LNCV6Wnm7p6Vlv0PjDU/F/04J9xZWCupsBp7z1nk18DIy05BxT26T3n/IrUVabbdIryzbVSgHcTUeFlaUJQzs2rCz6GIAd1tH242o6Oqws5BiQq7CySC4oj2GlHdqXs0P7Kh3obnIdVrbDBYU8uPUzSnZwa4gVsbiB7a4MF8FxYeWjwC25/NhDCw7vPgL02eHd2Q3CwwmUdQR42E2i+tzfB1O4m73AqjwrPuRO+V7nBnpbYLCHiT7gMFaUV+ddAVzYDLAn436eBp4DriuS8iHcR3yuJMqr6Q/cP/uIT0IrOAE8QvPnK8S9rbxNVZ8oqvKDAXAQvgZGAkDId1jZDhe0wB1tAN7HPmXYWguYZwnjwE3A20S7ROJk1il+naqOlEn5mVjAAmtYRrRdf6N7t7OSaGvPUVe+BUZV9QwllUwBmLTBBZkYAANgYgAMgIkBMAAm8fIvfmQ2akt8AgIAAAAASUVORK5CYII=', 'clock': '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', 'check': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAInUlEQVR42u2dWWxWRRTHf9MiaAQriMYlimD9igu4oILGuKKocQE1cUGNa2JiVF5MNO4+KFHivoeYCC6gqT4qYVMRFU1ATExsqaXuD0o3UFRox4d7GprP77szc9f5lkkmbdLbuWf+586c/5w5c0ZpramX/EpDHYK6AuoKqJf8yghfBVNKNQItwGSgIL8XgDHAnsBY+QnwJ9AjP/uBdqltwHdAu9Z6wMt++mSElVKTgJlSzwbGJdT0NuALYIXUDVrrwboCAtAPAa4CbgEOy+i1PwFvAa9prdtzBUBrnXmVqe9aYC2gc65rRZYRuWCRMfAjgetkftae1c3AncDuVacAQAE3Ar96CHxx/Vk+ElUVCgCmAp9WAPDF9RNgSsUqABgFPA7sqEDwh+q/wHxgZFo4pcKChE4uBU6I2dQAsB7YOIzXby7i/RStCyYNWzMcAxwHNMaU40vgCq11l/csCLgM6I05Bz8NXATslYA8TcDFwDPALzHk6gHmeD0FAQ9E7NxfwCJZgDWkOC02AucCi4HtEeQcBO7zTgHCcp6M0KGt8mUemMNaZF/goYij9fmkPpSkuP07EYzbE8C4PBY/RfKPAxaITC59WJKEcY4rfIMYW1d6d3TewJfoS4v4iVz68j7QmKcCXnAQ9m/gtqwWODGm0jtEVtt+PZeLAoAHHZf5030FvkTfjgc2OfTvvkwVIFTTVrjlSdDJHJSwN7DKgR3NzkQBwARgi6Vg72Xt3ErBebjEYZ0wMVUFiHvhK0uBXk2T02eohAbpi02f17kyI1dhHrcUZGk1gF+kBFuqPT8VBQBHW3LllcCoagG/aDpaZtH/HcDURBUg9GyNxcvbK9HgOvqVOixw+NiWbtuGpdwAnGp45h/gSq11f7WGkGit+4QB/m149DTgmkS8oWJ4bbyIt1Xrl18Ck9st8PjRxiDbvOxWS/eCqiEFKGC1BS43x9qQkeCo74DmkEG0E5imtf6mliLalFJHARuA3UIe6wRatNY7o4YmXm0AH+CpWgNfpu5vxS0dViYBV0YOzFJKfQacHPL/W4EJWuueWozrVErtA3QBo0MeW6u1PtV5BCilmoEZBhlerETwlVIFpVSrUqpfaqtSqhBhFGwBXjE8dopS6jBnFgQ8YjAw24EDKtCATi+zC9YNFCK0t79sqYZh9aATCxIr32lodFEVgT9UWyO2+6YBq03lWGK5BqdYUKyZVQa+Bvoitn2eBV5HuqyEzzLMa78ID66UOX+6+HGaUnrFcuA3wzNnuRjhMw2NvevrgYeY4K+ISEkHgNYoCigXO9NtGE4XVtG0E8sID3vXHEP7W0q56Es1dKSFu7WpAsCfZvEhDdXeuHvWEhq50/CeyTY2oMUwlDaIV9DnaWeazMtjLR7vA2ZprdfFXBn3AF8bHmuxsQGTDY1srINftphcMgUbBZhGQFsd/MjYWI0A00G59jr4kRXQbKOAvQ2NdPniiymimitzBh+CALSwMtaGhnYZLPmEmGyhUIadRGIijlQzNtsxyDLR8P5OGxpqCroaF1PI1qQA8gl8kWe8QYbfbRTwj6GRkTGF7EsCKN/AH7Z/HhqgHDUqIsvSBCyTeT0J90Kac37sUkoB2wz/MzrmO1fEUYLn4I8x/H2rz0bYOHX4OO3ENcINVlr6/9cZZ8neTnAYr9thJMwQnv+B59NOk+sIKKWAXkMjE+NKqbVeD1wgQNl06kNPeD4xsem1UUCHqz8johLWiY/cdiRUgsE1uXE6bBTQFvMlriPhHEslVALbcfajRVHA1CQldpyOfKeaU10VEGVDZicpbMgQHIyzPfqUK9sJOW88QAIbMm0E553KlUbg9KQ/nYgjwadF1hmEh3p2l/IkN5QAYoDggEFYOTuNHjgaZt9WuCZMPiqVKLCcxj4yNHa5RE6T0kgwGWavwFdKjQAuNTy2qlyHowZmnZNBREMPpY+DTvcsAOB8C7yOcA1N/N7Q4OIMOtYs7ut+qa1As4cRGKbQxHbnEzLAw5iDcw+slVMxMYNz749ySG+x/HO5sjswj3q5C9gjzKzJCCltPwwHNNYCp4Q0/idwqNb6j1pE3vKAxhqt9Wku+wHDy0uGv+8J3FPDX/8DmPdHXg5VYkKH9E7QWm+ssa9/CkFGx7AM9N/L6jfaIT1ZlC0wyDICeF4ppWoIfEVwQM+U/v+xMPDLrgNKbDT/bMFz76gh5jOPrA5qywuvxy4R34waAP9EzJEjGpibdLKOTyxe2kEFhK7HDEHvtMBhNZaZA1xefhR26WpWU8FZsgzpapZjl67GOum3qxDzLX3071BdCZsaCY/oG14fTTNj1kiCtFy1lLKsEVho2efPgd3STtp3CPAH9olNKzlp3yjsE9N2k3bSvmGCzSZI1Wgj2MpKNMwEYfqrsU9beUnWiVvvddi37aokikpwwK/DoX/35JW6+FncUhffjv+pi+dZ8vyh+kyeuaMV8LpjFMMaHLIKZgh+lLtu3o5LNLLOLjucKz8JjPcA+PEEN3bsiAB+vunri0bCgggxPdsILnA4KAfg9yO4wKEvgtzP4csFDiUM82CEDm0H3gBmETMfvwWnP192qKJeYXK319dYCUXtIfplOb/KFzYbGJuQ/2YOwV0Hv8WQawtwcaVcY3WoLGBOitnUAMHJ/K/ZdUXtZomQ6GXXaZ7RwtvHECTKK0g9luAqq7gxTF8QJKX9IY1AqDSdV/Nxv5vFt4vcHnV1L/h2lWHB0ovoW/2YDO66yXKBcx3BPb6+A/8DMJdqucyzzHW2bR4C30m1Xmdb5kLnubIqHswR9EGR4eo06W/mLMiRMR0sANwEHJ7Ra3+UlexCrXVHrv3PWwFFyphEcIR1ppwT2CehprfKRtIKqeu1Jx33SgFFymgQBjWZXdfTFoTrjxHePxSVtk3WBf0C9tCaoU0CyzaVOhxRV0C9eJmso66AeqkroGbKf9qQy4d2H1/sAAAAAElFTkSuQmCC', 'warn': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAFeUlEQVR42u2dT2gdVRTGfzcxjUVsaltSbUGa1NaFgkVBEIRY6UJEUauIC0VQaHHjslRBkFIVKii68l9F1I2UtLpQhIJVV4JWXYnYNopI/0mrSQSNaXpcvLuw6cvcM+/deXPv5By4q8ycmTnfnHu++537Mk5EMKvP+iwEBoABYGYAGABmBoABkJs55/qdc3k/Q07rAOfcWmAbcAswClwNCPALMAF8AewVkd8NgLiBvxbYDdwLXBI4fAb4AHhGRH41ALoP/j3AO8DykqeeAR4WkU+tBnQe/F3AgQ6CD7AS+Ng596RlQGfBfwDYF8HVeeAOETloAOiDvx44DAxFcnkKuFFEjtsUpLPXIgYfYDXwimWA7u3fCowrD58DXIkXaUxEvrQMWDj4g8AexaHfALcDS/24E/hRcd7LyS3cRCSZAezwC6ui8S1waZtzlwNHFOc/ltIzJzMFOeeGgZ8Cc/954GYRObyAj83AZ4FLnQY2iMiUTUEX2nOKwvvWQsH32XzIrxuKbBjYaUX4wjd3k5/X+wsOmwY2isjJgK9R4AdgsOCwf4HrROSoZUDLXgwEH2B3KPg+CyaAVwOHLQFesCLcyr77FYXzGDBYwuflwAmF37Han7/m4C/xhTcUqPs68L1N4fc7oH8xA7BTEaRDHfru83Ul5P/xRUlDY9BOxTWSp6V1FuGuaaeiviVPS2vJgJi0U3GtpGlpXRkQjXZmT0ubQDtzpqWNoZ250tLG0M5caWkvgz8M/Bl4+DngJoWvjb5pM+XHuC/YofM2KwA4BSxrIgBvKh7+dWXwz7Y596wShP2K+3i+UQAAm4BzgYeeAq5U+Bov8DGuOH8U+CdwLzPANU0C4KDirduh9DVZ4GNS6WOP4n72NQKA2LQz5Cs3Wpod7YwBQEq0NDvaGRGAJGhpZVpQVWqnc04CK3uXk1papRZUudoZQYapXS2tJAOqVDtjZkAKamlVGdAztTN7tTQ3tTNWEU6FlmandlYBQJ20NDu1s0IAaqGl0YpwL5rsVRThumlpzCKcPO1MkZZGyYAeN9kry4A6aGmsDMiGdiZHS3NrsldVhOuipdk12XsBQC9paXZN9hgNmZRoaRJN9pLX7aolWfJalTfxa2+yd3DdrpryHVyv0iZ+7U32LkAovS2lw2tV2sSvvcmew6iyiZ/F3s4EAKiMlmaztzMBECqhpdns7UwAgEpoqVoL6pXambJVoZaW0YKyVztTVEtVGdBLtTODLIiqlmozoDFqZ3JqaY60c95C7C/gI//GZUdLs6OdBVLEJHB9brQ0O9oZEOM+yY2WJqd2dilHzwB9PbyXrtXSvi5p59tNpp1KWvqhgpY+VaoIK9XOSWB1DSvSJKag/93PeoVa+jcwop6CaP3H2iTVzlSKcAdq6RsqAIA1wGzA2dE61c66aWib+xnyc32oP7JMA8CzCjS3NlFw6wEtfUJThMcCReVzEdmP2XzbC3wfOOY2jRQxEnCyy2LdlszMeeZYZCOFYpxzbsBX7IV0n1lgqb+Y2cVC3Sqg6PMpZ0RkVRVbE82UiVI4BYnILPBbgYMBRY1YzLYl8PcJTQ04FnDyknPuMov1RdPPCkUN+FkDQOj/698AfOWcu9s5N2SBdyuccw8CX9PaQ1TIIIMdMefcGlrf5Rqw9zqqTQNrRWS6MAP8d1YOWLyi2/vzg982A3wWbPApNWRxi2InaH1E6KSmBiAiR4BH2tEms9J2DnhowX55QN94mtZeH7HR0ZgFtne1Mw64i9ZnAS2g5cZpYEuUrYnAOuBdL1NYcIvHNK3voF0V/YfazrmVwKPArR6UdcAVi3yO/8MvXif8Guq9Mj/izup7wk00E+MMAAPAzAAwAMwMAAPArAb7D6+dr7c4jjxqAAAAAElFTkSuQmCC', 'stop': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAACk0lEQVR42u2du24TQRhGz0/oACc1JIiLhPIcUIJyk+jgGQhlSmjyDDQIUdIhQXiGvACk4FIkIS3YoSLJT+FFFBGetdcOwnuONNX4In1nZme9hb/ITOTfcc4IFKAAUYACRAEKkLPnfJM3R8QCsAzcBa4D88CFKc/sB7AHfAHeAq8zc3fkT8vMoUcV9DPgCMiWj2PgFXBtpCxHCH8NODT4U6MHrExUAPAYODHsgbthfSICgNXqCwx68DgB7tfNNeo8jIuIeWCnBQfsuOgBi5n5dVy3oU8NfyguAU9q3UmWdkBEXAU+AzPmOhTH1Z3RXtMdsFwj/A/ACtDJzJjmAXSq83CnkMkMsNT4dwDwrnDovAdmR7kH/p8HMFdJGJTNm9Ln1NkBNwrzG5n5vW3Xl8z8BmwUXnZzHGdAtzpU/sZsZnbbeJGPiA4waPH1MrPTVEAWVkK0+aRtmo9PQ30crQBRgAJEAQoQBShAFKAAUYACRAEKEAUoQBSgAFGAAkQBChAFKEAUoABRgAJEAQoQBShAFKAAUYACRAEKEAUoQBSgAFGAAkQBChAFKEAUoABRgAJEAQqQEQX0Bk1Wf17aSiJitkl2dQUcFOZvt3gB3ynMj6U/4FNhfrPGSpjG1T8HbBZe9nEcArYK84vAdkSstuFyFBGdiFgDtoFbDbOr9d/RC/Q7syxwGI4j+gUO+412QFVS9sI8h+Z5KfxaO6DaBfP0WzIummstxlviU/WgPKRf0SSDOQEe1An/d7jD1HasY5dYqcjt0aSrDJeBrmGfGl1gaeJdkpWEK/TLPH8aPMfAS+DyKFnWOoQLh/MScI8/dbbTflAfArv0u9W26NfZ7o+cYRMBcjYP40QBChAFKEAUoAAZM78AkI/4O2LycRUAAAAASUVORK5CYII=', 'retry': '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', 'list': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAABWElEQVR42u3aPU7DQBSF0Tt0NLCLNLB1FzRUsCVLsagoeDTQIIgHS+FnfD7JVRRHmRPFY/m1qop+rwtLAACAAAAQAAACAEAAAAgAAAEAoB+oqlaPJIckU5IlyVOSuyQ3Pe/tOF8Ndixv3+3QtRadizV/8kHHJLcbF38ecOE/HnMPQs+CTSc+5H4DwLSDxX8/prX1aGuPJFtrxyRXX7z8nOSyql56//JWzjdaS1Vduwj/813Qw4nXHr/z6+8432itf1cX4T9+EbYNPe82tJkLcicMQAAACAAAAQAgAAAEAIAAABAAAAIAQADGzUN5s6HGUsyGmg0dNbOhI+yCzIZuz2xozIbahpoNdScsAAAEAIAAABAAAAIAQAAACAAAAAIAQAB2mofyZkONpZgNNRs6amZDR9gFmQ3dntnQmA21DTUb6k5YAAAIAAABACAAAAQAgAAAEAAA++4Via4kRTPxAFsAAAAASUVORK5CYII=', 'layers': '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', 'folder': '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', 'trash': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAADfklEQVR42u2dPU9UQRSGn6N2yiImFgaMX3GN/4BeO2IQLGz0J6ixpNOK2tLCmGhnspoghoYfwD9AjYoJCB0fi1YIx2KnA/cue+fund37vslUszNz5zwzO2fm3swxd0cqTydkAgEQAKk8nUrpYczsIjAJTABXgDHgdM5q/wBrwAowD8y5+2oynXb30hMwCrwE9gAvOO0D74BLKfTdyvaCzOwu8BY40+Omd4EH7j5X2TXAzJ4AjRKMDzAEfDCzR6XaoKwZEEZ+IwFH4ACYKmsmlALAzMaA5ZJG/lFqAjfdfb0qf0HPEzI+QA14VokZEFzNFeBkYi75X+Cyu/8a9Bkw2YHxPwNTQM3dLU8ChoFp4EsHe6LJgd8HAAsZfvoycLaAdkcChHZtz/faHmXMgKsZ+TPuvl3AQNsCZjJ+dq0Ka0Az+OD/07C7NwtquwbstNucuXtt0AF4xki1QW4/qZ2wJAACUHl16MLVw7lNk+KPi/s9NYOt6lGOo82sDiwFP1rqXFvAuLt/zfsXNCvjd6WRYLt8bqiZ7YTDKun4arr7sBbhPveCFmWmrpVpOy3CqS/CoYJx4D2tF9lSe+0GW2Uav6MZ0G9nK7FVdP+0COsoQgAkARAASQAEQBIAAZAEQACkqgMws7qZNcysGVIjnMr2pHxPFeGby7Yvqbuorw5sHlHXJh286M5bvuj+Hao/QQCNNvU1ii7fawDJHUdnvIPOfMeat3zR/TtUf4IActWX2vPIC5IXJAmAAEgCIACSAAiAJAACIAmAAEgCIACSAAiAJAACIACSAAiAJAACIAkA0Lpvp5u8WOUrD2Cxy7xY5XsrfZyrj3Ozrkg71hVgMcpX+uPc1KRvQ+UFSQIgAJIACIAkAAJwpHYz/Oi+vfTVzIbz9L1XADYy8m/18QC9nZG/ngKA7xn5s2Y20oej/xzZdz9/SwHAp4z8G8CSmU33w9+RmdXM7B6ty2qv5+x7dnsRzoLGgJ+kF5itaEUJ/JZ7Brj7GvC6gg7MqxhR96JEUTKzUVoB2IYqYvwdWsE/N/JWFGUfEEbCfVrRqgddB8DDGMaPuhFz9wXgaXjAQTb+Y3f/SETDxY7ZeIfBDPazDUxEt1dBATvPAy+AvQEw/D7wBrhQhK0KDWUYFudJYIJWEM8x0grkfJR+A6vAj+DnzxUZY7i0mPJS5EVYEgABkI6vf11kccrCGvwuAAAAAElFTkSuQmCC', 'file': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAEGElEQVR42u2du4tdVRTGf18MNjFzEzGFZIQx4BUhaRRxbH2NOOpERazsBRGxtLNy6pQWJpB+RIxCEv0DRkQQIirBqPhKl0zuRJsYl8W5AXFkzvPefR7fB7s67/U766y919r3bkUEVjrtsQkMwACsdNrb5Mkk3QOsAavAvcAisC/xMwbwB/AN8DFwJiK+ag2BiKjdgMPAe8CN6QO3vX0NvNzEs9e2XQPGPw5sd8Tw/21ngbs6CwB4E7jZUePfapeAY6kAqOo4QNJxYKMngfwasBIRn8/7wpUASFoEvgXu6FGHZAt4KiK+6EI39J2eGR/gAHBe0sOt9oBpV/NH4Laeds3n6glVPGCtgPG/A14AFiJC82xd84QqAFYLGP/RiPgwIrZb+IZP2gShCoAjOdvfjoitFn9iVtoEoUoMmAD7d9llFBGTVNaVFDkjf0laBs4BC6ljQhUAuQ+Y8vUuen+SHgI+BQ6mHCcMNhsaEV8CTwJXC+w+As5JesQAegZh8PWA1BBckEkMwQASQzCAnRCeKThOGAFnJR01gGYhbAKPFfSEA8AZSYcMIJ0nLAGnDWA2nlA0bfG0pBUDSAvhXQNIGxMelHSs7Pn39tBm19mlWpeXK6qp54ELQ/eAnxNe+1l/guB8wmsfNQA4STZXKYX2dQKApLGkDUkTSZHTJtN9xwWD5gWyaZJJHq1KlC87G27XmWYFjh8DVyg/g+0KMC54j7eTVbzmPtNu5lMTGwCwUeMBN0rc5x7gLeDPNgOYe0lS0jWK1WL/T5OIGJX93AGvkWU6l5jxhLKyJdneA5hB/Gq0Jp4iCH+W6NhWKoUHjIFNis1G+LeuAssRcdEeUO8beRFYBj4g+2FHnran+yY3fi88oPMG60EMsAzAACwDMADLAAzAABL1pcvUA2bdStUbhpyKmLUKpTr6MBBbb6Hxmd7T+hA8oE46etbKTXc7FeEgXFttzunP/d4chIcWhCvUA2atpPUG1wPKj2EchB2ELQMwAMsADMAyAAOo1pd2PcCpiIGmInA9ILkHuB7gIDzsIOx6gIPwgIOw6wGJPaDrchB2ELYMwAAsAzAAywAGCmA7p5+80FdjSRrVsU1TAC7nbH+8xy/sEznbf58HgEs529clHezh238n+fWC7+cB4JOc7fcDm5Je7MPnSNKCpJfIEoj31bTNzvNXyAUtAj/R34XcquovYCkifpupB0TEr8Ap23uH3i9r/EoeMPWCw2SLee633YFslaUHIuJy2QMrjQOmpF8h3f9ztkl/A69WMf4tY9ZZ0PkNur+gc512E3g99ZLmz5H9vfvQjL8FrCZfU34K4RBwArgxkLf+NHB30iXNdwnOa2Qrrh4BFun+ws/XgV+AH6b9/I+q9HYa7QVZaZNxlgEYgNWQ/gE+5N4PaIqbRQAAAABJRU5ErkJggg==', 'lock': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAFk0lEQVR42u2dW2geRRTHfydtgjVpEvEGNq21tklAqxWUtm/WW1uUJK0VLVgQRa2+tNWI5sXbSykI+iKioIiCN3xQTCtVMK+tt1gNtU2q1V4ULYL5chFskuPDjg8K+WY3u9/ufvudP8zTzO7Mnv+emTlnZs6IqmLIDnUmAiPACDBkh/nV0EgRuRhYB6wBOoFlwAVAE6DABHAGOA4cAQ4AA6r6W+6/La+DsIicD2wFtgHXARLxFQp8AbwJvK2qfxgB4QS/COgF7gcaE3rtBPAK8Jyq/pKrD1bVXCSgHtgBlNzfW4k0ATwNNOTlu3OhASLSAbwLXJ1SlYPAnao6UvOzIBG5HfgyReEDXAN8JSI9NU2AiNwDvONmM2ljIfC+iGyvyTEA2F7Bvj5qeqCmxgAR2eL6/CgaWAL6gQHgkJvzj7q8VmApsMrZC7e5PzwspoEtqvpB4TUA6ADGIvydR4F7gQUR6jgXuA8YjlDPKLAidXmkLPwG4JuQApkEHgXmx5zaPubeFabOr4H6IhPweIS//soE610JjISsu7eQY4CzcI+GsG4HgfWqeibh+i8C9rtxohzGgXZV/bVo09DeEMIfATYkLXw31v0OrAeOeYo2ubYWxxfkHGsn3OA4GyaB1ao6VOG2XAUcBM7x+I4uTcOBl5YGbPUIH+DJSgvfacK3wFOeYo3AXUXSgM+dS3k2DANXqOpUSuNRPXAYWF6m2AFVXVv1GuAWU671FNuTlvCdFpwF9niKrRaRC4vQBa2j/GJKyfmD0sZbziCc9d8Bri8CAWs8+f2qOpmBB2AS2OcptrYIBHR68gcy9EV+FrPtVUHAck/+oQwJ8NW9oggEtHryf8yQgOOe/POKQIDPLVzKkIDRmG3Pvx0gIuoZDCVDAjJvn+2MyxhGgBFgBBiMACPAYATUJmLZASKyGOgGbgUuA9pIbkdzXjEBnHJW9F7gQ1U9Oee3zXGXQRvwMjBFfna3ZZWmgfeApalsSwE2E+wcUEv/SWNAT0UJAHYBMybsstqwsyIEAJtcBSbo8mkGuCPRjVki0kZw+K3R5i2hMAZ0hjkOFXYa+qwJPxIWAs8kMg0VkSUEiybzTK6RMO1mRqfiakB3COF/D/QAzaoqRU5AsxsPj3hkMg/oim0HAB97Bp3DQEteTh2muNO71ZFQTjb9vveE0YBlnvw+VR2ttf5FVf8E+jzFLk9iDChRfm20RVVLtdjJi0gz5deVx1S1OS4BuV7TzQEJseRj3lBzRxsBBiPACDAYAUaAwQgINe/uEJEXRGRIRMZdGhKR50VkZTWa1D6fR9kFiBR9L3XAI5QPOzANvEiKEbHiyqcqLGERqSOIlLIx5COfABtVdcYs4WSwK4LwAW4hiD+X/y417xrg4skNAgsiPvoXsEpVh00D4uHhOQgf98xDNguKj5syetYIcFiS0bNGQBJdtBEQHydiPPuzERAfn8Z4dr8REB+vOgs3KiYJdnAbATFdJd/NUZB9eYgNXfWGmGtDA/CRs3DDYC/QZa6I5LTgb2AD8CDBCZVy1u8TQHcawq8ZDfhfe9oJ4k7fTBCuGOAnN1i/lHa3E1c+ti/IuqDahhFgBBgBBiPACDAYAUbAbBjzzIOba9gGaIkju7AE+C4yuKGGf+AbPfmJnBP+wZO/O8SfUMS/vxXY7Sl2LAkCfPGVO4GDIrKpFrojEWkWkc0El0C0x5RdKF/QYoLYOHZQOxqmCA5qn46lAS4Y0esmz8h4zSf8UBrgtKCN4DR8k8k1FJIN1uHiHWwjCMViKI8Z4O7QF0dH3Iq9E4sZ5AvYtKPSIcu6qeyt19WaSgTr0JW/yhBYRLBT4awJnmngDeCS1K8ydINzF8H1sf+GrSz6QD0OnCSIobSPIGzl6TnLMA93ypszzmAEGAGGTPAPdxlernlHlxkAAAAASUVORK5CYII=', 'chart': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAABbElEQVR42u3d4UnDQBzG4fccQHGJzOCGnaYbOIAzOIRiFvj7JV8s1UKbi+Z8fhCQBnr2Hi+k5MBWVdHvdWcKAAAQAAACAEAA/mSttam1dmytzctxbK1Nq7y3L2KXJz/JS5LHk1PvSZ6q6tUK6NvhzORnee1gBfRfAR9J7r85PVfVA4C+AD9OUFU1lyB3QQIAQAAACAAAAQAgAAAEAIAAABAAAAIAYL167tPZ/LPs7aF87306Z8bzUP6krvt0rIDLf5Fd9+lsvQL2CNB1QlyC3AUJAAABACAAAAQAgAAAEAAAAgBAAAAIAICvjbRPZ+tufig/2j6drcdbYwUMtU9njytgqH06W4+3BsBQE7LHS5AAABAAAAIAQAAACAAAAQAgAAAEAIAAABAAAAIAQB0A5ivPGW8lgOcrzxkvSarqpiPJlOQtSZ0cb0mmW99/9PHW/CWPy5Kcl59Xn4wRx/O/JN0FARAAAAIAQAD+X587/WhvmksINAAAAABJRU5ErkJggg==', 'report': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAEGElEQVR42u2du4tdVRTGf18MNjFzEzGFZIQx4BUhaRRxbH2NOOpERazsBRGxtLNy6pQWJpB+RIxCEv0DRkQQIirBqPhKl0zuRJsYl8W5AXFkzvPefR7fB7s67/U766y919r3bkUEVjrtsQkMwACsdNrb5Mkk3QOsAavAvcAisC/xMwbwB/AN8DFwJiK+ag2BiKjdgMPAe8CN6QO3vX0NvNzEs9e2XQPGPw5sd8Tw/21ngbs6CwB4E7jZUePfapeAY6kAqOo4QNJxYKMngfwasBIRn8/7wpUASFoEvgXu6FGHZAt4KiK+6EI39J2eGR/gAHBe0sOt9oBpV/NH4Laeds3n6glVPGCtgPG/A14AFiJC82xd84QqAFYLGP/RiPgwIrZb+IZP2gShCoAjOdvfjoitFn9iVtoEoUoMmAD7d9llFBGTVNaVFDkjf0laBs4BC6ljQhUAuQ+Y8vUuen+SHgI+BQ6mHCcMNhsaEV8CTwJXC+w+As5JesQAegZh8PWA1BBckEkMwQASQzCAnRCeKThOGAFnJR01gGYhbAKPFfSEA8AZSYcMIJ0nLAGnDWA2nlA0bfG0pBUDSAvhXQNIGxMelHSs7Pn39tBm19mlWpeXK6qp54ELQ/eAnxNe+1l/guB8wmsfNQA4STZXKYX2dQKApLGkDUkTSZHTJtN9xwWD5gWyaZJJHq1KlC87G27XmWYFjh8DVyg/g+0KMC54j7eTVbzmPtNu5lMTGwCwUeMBN0rc5x7gLeDPNgOYe0lS0jWK1WL/T5OIGJX93AGvkWU6l5jxhLKyJdneA5hB/Gq0Jp4iCH+W6NhWKoUHjIFNis1G+LeuAssRcdEeUO8beRFYBj4g+2FHnran+yY3fi88oPMG60EMsAzAACwDMADLAAzAABL1pcvUA2bdStUbhpyKmLUKpTr6MBBbb6Hxmd7T+hA8oE46etbKTXc7FeEgXFttzunP/d4chIcWhCvUA2atpPUG1wPKj2EchB2ELQMwAMsADMAyAAOo1pd2PcCpiIGmInA9ILkHuB7gIDzsIOx6gIPwgIOw6wGJPaDrchB2ELYMwAAsAzAAywAGCmA7p5+80FdjSRrVsU1TAC7nbH+8xy/sEznbf58HgEs529clHezh238n+fWC7+cB4JOc7fcDm5Je7MPnSNKCpJfIEoj31bTNzvNXyAUtAj/R34XcquovYCkifpupB0TEr8Ap23uH3i9r/EoeMPWCw2SLee633YFslaUHIuJy2QMrjQOmpF8h3f9ztkl/A69WMf4tY9ZZ0PkNur+gc512E3g99ZLmz5H9vfvQjL8FrCZfU34K4RBwArgxkLf+NHB30iXNdwnOa2Qrrh4BFun+ws/XgV+AH6b9/I+q9HYa7QVZaZNxlgEYgNWQ/gE+5N4PaIqbRQAAAABJRU5ErkJggg==', 'gear': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAKV0lEQVR42u2de4xXxRXHP7OAu7C8FVhAHipJLQiIioAF7WJVVheohUqsDabGAoUq2mdqSYuPNGma1tKWR2OamAqlTf8qr6qg0sqzglC0D4tWXsvLJuxLXKC7p3/cswk0/n5z7v3de/cu/E5yk18yd86cM2fuzJnvOTM/JyIUqe2opNgFRQMUDVCktqOO7UlY59wQ4G7gM8BAYIAWHQVqgE3ABhE52G50ag+LsHNuFLAImAk4Q5VNwBMi8kbRAIV1fBnwE+ArEaoLsBz4moicKRogfOdXAOuBGwpktQuoFpETRQPYO78nsBkYHRPLPUCliNQVvSB/5zvgdzF2PsAYYHXRDbXRbODOBPhWOeceKE5B+Ud/Z+AA0DehJk4CQ0SkqfgFfDzNNHb+emAaMBgYBEwHNhjq9QVmZEpjEcnMA7ym7mOupxmYk6f+XKDFw+OVTOmcoc7vCHzk6bwfGPj80MPjNNAxK3pnZg1wzo0E9uV55UNgoM+VVBe2BuiS57WRIvJ2cQ24kHwbrh0WP15EaoGdBbZ1SRpgsmEzZSUfBlRZNMCF08bVwCzPa9tCsPyLp/x+59xVF80+wDlXCtwITFBXryfQBLwL/BN4PZfv7ZzrB2wERnqauVJEaozyDAIOeV7bB9whIifzAIG3AdcC1wClQK3uJXYAu2PZTxTouYxQxLHB43nUAs8TYPmlWrcPAcp51FNXgC0RZNtu4FsDzAP6aJ1SlfHXQJ2nboPqPiJ1NxQoB5aoXy4RnoaQ71dFkLE6YZnO35ssAcpTMQAwTKcWSenZ1TpVhpTTAW+mKOe7wLBEDQB8Uj/btJSqB64rYIocWcDIjvIcBYYnYgCgB/B+iso0A9Nj2GHfa4An4nzeB3okYYAXUlTiDDA3RphjnvJMS/5VsRoAmJjyCBqbANZ0c8pf8K2xYUHOuTXAVOMOdC1wArgcqAI+ZdzwnQSeA34sIqcS2vD1Ar4BPGyEvVuALQp1n9I604CxhrrrRGRqwfsAxdt9c+iHwH056leov78ROAg0nldnN7AS+GLr/iAl5LVUI2+r1FM6rTI1qowv6bRVkaP+fSp/vj5pAQYXPAWpoL6GqkN2QBlQkiEovAQoC1nnHsPAnO3jY5kaJnnK14jIupC77yYRaclQUKolLKwgIuuBP3heuzUOMO5KT3kmsw1Sot96ygf6GFhyQ3t6yt9LCTEtVRh5mmJQ/c4bHEd04X9bnYDXUsqG8+neI45FeKtnnqtMeH4eAKzQXbHVBaxToKx/wrJVFgoiWqagA57y2xIa8WXOuWeA/Rps7xaienf1YvY7555SaDkJ+rSn/FAcX8CTHiufAHrGPLL6K+Ye16Zoe9xfA9BL9y752n0yDjd0gkHBjVHh2I9pb7TO6XHvTA8Do2KSsZwgBd7X5oQ4DFBiDJrsbA1sFKBYhXZUUvBAjWZWFCJjHw15WtoqiQsL+pZRwfeiYOLnbc62k058oXNEGa8C3jG28/U4wbjOIeIAh4DeEZR7OkWgbHEE+S4PMTUesRo5jABTQoQgV0VwNRuNvPcBjwLDdS4u198LgbdChB8rQsq4OkQcY0pSEbFFIUbZzBB8Vxj4NSmoV+JZrxYYsf9lIeT7fAi9v5t0THihMcL0Zghkst7Q+ZUhZJxsMEIdcJmR316Dvi2RpraIi9Fs4yi73sCrysBnXgQZFxj43mXgM8YYwZudana0wrG+NeFZA59lhjm/JIJ8HQxrwi8MfH5qmPOrovZj5NREhWN/6XntRgOrEZ7y56JA1yLSDPzK89pwA6ubPOUrROSPbZUb6jPAEAOPCk/5pgLk2+gpH2DgMdhTvrzNckOdcx0IDlV0yvFKs/rD5/LwaAC65mmmm4g0RpSvq7qcuahRRLrlqd9J9euQ45Vzql9zW30BWSeffi1ZF9BH1+UZ/QA1+Ua/0tECp4B8NMhTfsyzjpzzyNfJsIYlaoB5nnLLrSXHPOV3FCDfXZ5yS7r7wQL7IBkDOOemAnM8r+0ysPq7p/xhXWuirE8PeV77h4HVbk/5XOfcPZEtEHEP8CBw1rBBGW3EmHx8FkSQ8RED3ztj2oidBR5MfCNGkPK9OAEowncY4gwwOYSctxt26rUhoIg9RhxoCSFT6cMaYHEIUOpzIfguN273vwp08Ox+HzHCJEtDyDcjhN7fSyo9vToEHP1ChBiwFY5+C3hMvY+u+owAHte0lKTg6N+EgKPvjjs7uly9FYsAB4FeGQ/IfD+CfL1DhEuPAl3iNMB3SPCYTsohya1ETAQGhhKc+rS08+1YDKDz6nFjUP6KGILyhxIOyg+IISi/0/gVlMRhAMvhjBdjTEsZlVBmxCGCOyLiSkt52dDmLXEY4BlPI8cIcSYqxCj7U4ydvy3somuQsacmpeVr9+k44gHDPOXL4r4MT0Q+UBjhKYKDEFGpUV3nShE5HrOMtQYo+po4UhN9C+NtCSfA9teoWV2IEV8LLAX6tXFy7lYfD0t6uu+m2vok4VoROQbMd849psmwrenpFVyYnn4c+BuwBtgsImdTQJMbCmVgMUCd4TPbk7Sm2qEv65MVGlZg35nWAB9k+wUuXZpVYN+ZDPBnT/lnw8KxzrnyKBBzUuSc6+Cc6xIBjp/uee31OBbhIdiOqc7Kk3a4AHhV/fvWi/magL8SnLN6iJCnFAtcPMuAL2nbe1WW1gv9DgOvAPPJcaZAv/rTBkxoUFwHtdcqGOejXcA63Rv0VVfyFuOX9h+Cg9o/SvCgdm+Cg9pfBq4wVGnRPcRLBIcx+hMcWLek26wVkWmxBGQIjlumBZQdAMYnMOrHK++09JgUNxy9MkXhz0aJguWRfb4xghfXs/JiuK6mJUxQxxNMSfO6mn8D3S+WC5saKOBclwJ7aV7YdAT4RBpXlu1PUak9RL+ybE+Kcv4LuLo9XNrXrFhNmDrVEWScGrKN2ohTVTPwrDUCFuvl3QTZxUsNn/kpgmsrpwCdzjtnOwfbuavtEWTbYZwy5qJn2oDLCM4rPG8YJPWq+7Vtfnm33uNwAzBOQbLu6nXs1xDellx3Nzjn+ii+c70vRVFEDhvlGWzIaNureUEf5NFpEsHFrcMUN2tU0G+Hpt0UDvhl5L6eofivrp8RYxrJR8DQLOieiexoETmA/9qbcSFY3uwpX61ttjllKT19s6f8phC8xhbY1iVpAF8S7DjnnPf+Hb2Yb3yBbV2SBnhH5+Zc1AV4wsBnEcHJ/lx0WtsqGuD/1oH/avw5H33TOTc/z+hfQJCimI+2aVuZUTxLf+TzgHHz8yLBlcRDCE7Q3KuQsaXu/VnSOWt/5FamkHG/hJo4oe5n8Y/ccnyNTRowSYoez1LnQ3b/TXWDQgJx0noRqc6crhk1QHf11cfE6OJOFpH6rOmayXPC2lFV2A75+egNggMT9VnUNbMHtfUfsCcCP1fvJTQL4GfAxFz/lFQ0gN8IZ0TkUYLI1u9DGGITwX8QLEwpRfHiWgPyrA2DdGq6neAUfOvdzDUE+f+vAhtE5Ei70ak9GeBipJJiFxQNUDRAkdqO/gcPBpkfD5seJAAAAABJRU5ErkJggg==', 'help': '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', 'justice': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAFWUlEQVR42u2dTWhdRRTHf+dp00BN2qI00lYXSiO0ulAhDRUqiF8LFT9ooVAjroRu3HWvC6OLLiu4EkEQlOdC7S6CrRWtiyBiBQU30g99SmPSVIU2PS7eBEN8eXfuu3Nn5sZzYHghb+6d85//PXM+5t17RVUxSSctmwIjwAgwMQKMABMjwAgwMQK8RETGRaQtIguutUVkvJFYmpaIuYn+Cti66qs5YFJVfzQLqFeme0w+7n/TZgH1W8A8MLrG1wuqutkIqJeAvgqrqtgSZGIEGAEmRoAREN4BP+DR5yEjIOykbxCRAyJyCjjtccinIvKZiDwnIjdaGDr4xO8EXgReAnYMeJpzwFvA26p63ggonvStwJPAAeBxINQVfB34EvgAeE9VO0bAv5N+h5v0J4D9wFDNQy4B3wCfAB8Ds5pwEqISICKjwP3AJLDXfY4lvgh/pVvcW26zqrrQKAJEZAsgwAjdOs2tro0BdwJ3ubaDZsg54AfXfgI6wEVH1gJwuVv10D8qj6SqhQ0YB9pucLXWty24uRr3mdtCC+hTfzfpL177Ez55wHQmk38ReMWj36vALxno67c/4bH8zCc05z+B94FngA1On77HuD5DwLMu7Pwrof7zhfObIQGLwEfA88BID30KCVjVfxSYciHnlSYS0K5ZySXgO+AY8AiwsUCfUgSsOnbYjXHMjXm9ZmztHJ3wzw78GXfeM6o6XyLkDbYj5sLnvStykruB22I64Rhh6BvAIeA+YJPPeHVZgOf5b3K6HnK61xqGVlX2qIdCR6tOSkwCYuOrlAmLyFlgd0G371V1T8ByRrRN+Rj4WhWUm/BQDmC369soiYWvyobMCzX1zUWi4BtoCRKRIeACcHOJiGC7qv7dhCUoJr5BLeDpEsotp+VPNejqj4avFcE8m7gMRcNXegkSkTFXLy+7XbgE3K6qF3JegmLjaw3I9CB7tTcAhxty9UfDNwgBhyObdmyJiq9V0jwngHsqKJh1TpACXysww3OuNdUKouPzdsKesfGb7vNIXTlBXU44Gb4ShamDFBemJlwr6ncwt2JcKnxlFDxRMOjZFX2/Leh7IkMCkuBreZrnGPBoQbd3Vvz9bkHfx0Rke0bONx2+QHXxa27dW+4/Blylhjp6HRaQEp+vgqVNroxJZ0BAMnw+yg3kdHydWmoCUuPzUfB4wSCXgOEexw0BvxccezwDApLiK1Ku0iCDgotFQA74gsTGoc07IgHJ8QWLjUM6uIgEJMfXChgbryVZ5gTZ4AsVG/c5T9CcIJQF5IIvytIRMicISEAW+KI4z5A5QQgCcsIXJXwMmRMEIiAbfGv9hPtSDQlUENBVCcgNHxFLCEHMPgABWeHrFYZOFYRV14B9IrK5RMi3Bdjnju0nUxEi0Kzw/WdLsuCZbCtlEZgBTgJfA+fdOghwC7DTXRUPAg8DmzzOWfjMt6pbkrnhq0JAHZITAVHw9VqCZhJuTs2skzH8x+7hTHbRvTU/9i2dHWBXBCecFb5+94SdiqjcSXzvqQqTB2SDr5+S4rz2bzUqNge8DLQSlCKywIdnsen1wIp2gNeAbRnsiCXFV0bRYfezu9Me1b9e7SrwubvqNmb4u6Ak+Aa9RWnEJR77gXtdXLzNfeLi5Y77nHWKfaGqiwHq+DFuUYqGz54dnVjswa1GgBFgYgQYASZGgBFgsl4JWPXeL63SfPKEii3qe8lqT8Qa/NzRKO8li2EB0zTzoa9R3ksWwwJSbgFWldrfS2ZO+H/ghGcaPD+1625OeL07YQdgEviQ7nP3c5fLTtcob2Zt3H6A+QATI8AIMDECjAATI8AIMKks/wC0UXs+N+tq8AAAAABJRU5ErkJggg==', 'box': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAACk0lEQVR42u2du24TQRhGz0/oACc1JIiLhPIcUIJyk+jgGQhlSmjyDDQIUdIhQXiGvACk4FIkIS3YoSLJT+FFFBGetdcOwnuONNX4In1nZme9hb/ITOTfcc4IFKAAUYACRAEKkLPnfJM3R8QCsAzcBa4D88CFKc/sB7AHfAHeAq8zc3fkT8vMoUcV9DPgCMiWj2PgFXBtpCxHCH8NODT4U6MHrExUAPAYODHsgbthfSICgNXqCwx68DgB7tfNNeo8jIuIeWCnBQfsuOgBi5n5dVy3oU8NfyguAU9q3UmWdkBEXAU+AzPmOhTH1Z3RXtMdsFwj/A/ACtDJzJjmAXSq83CnkMkMsNT4dwDwrnDovAdmR7kH/p8HMFdJGJTNm9Ln1NkBNwrzG5n5vW3Xl8z8BmwUXnZzHGdAtzpU/sZsZnbbeJGPiA4waPH1MrPTVEAWVkK0+aRtmo9PQ30crQBRgAJEAQoQBShAFKAAUYACRAEKEAUoQBSgAFGAAkQBChAFKEAUoABRgAJEAQoQBShAFKAAUYACRAEKEAUoQBSgAFGAAkQBChAFKEAUoABRgAJEAQqQEQX0Bk1Wf17aSiJitkl2dQUcFOZvt3gB3ynMj6U/4FNhfrPGSpjG1T8HbBZe9nEcArYK84vAdkSstuFyFBGdiFgDtoFbDbOr9d/RC/Q7syxwGI4j+gUO+412QFVS9sI8h+Z5KfxaO6DaBfP0WzIummstxlviU/WgPKRf0SSDOQEe1An/d7jD1HasY5dYqcjt0aSrDJeBrmGfGl1gaeJdkpWEK/TLPH8aPMfAS+DyKFnWOoQLh/MScI8/dbbTflAfArv0u9W26NfZ7o+cYRMBcjYP40QBChAFKEAUoAAZM78AkI/4O2LycRUAAAAASUVORK5CYII=', 'box_checked': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAD20lEQVR42u2dTWtUSRSGn6PudLqjy5kofkBwrUhcOwziKIkK7vQ3qEuX48bf4EbEpRBhYEaR0R+QjUuVYdSFOrNSk+640uTM4lZQTLx1vzr3632hIFDp6uZ5b9Wpe+7HMXdHqk/bhEAGyABJBsgASQbIAGnrtaPMh81sLzAPnAYOANPAzo4z+wi8AV4BfwK/u/vrwqO5e+4WQN8EPgPe87YK3AX2F2JZAP55YEXgN7QxcHaiBgBXgTXBTp0NVyZiAHAufIFAp7c14EJWrpYlGWdm08DzHgTYqjQGDrv7v1VtQ68Lfi79APyWaScZmwFmtg94CWwX11xaDTujN2VnwHwG+M+As8DA3a3LDRiEePg8wmQ7MFf6PAB4EAk6T4FhkT1wmxswFUxIY/NHbJwsM+BgpP+auy/3bX1x9yXgWuTfDlURA0YhqHxPQ3cf9XGRN7MBkHbwjd19UNYAjxwJ1udIW5aPsqFKR8sASQbIAEkGyABJBsgASQbIAEkGTFZmNmNmC2Y2Cm3BzGZq+S19S8aZ2SzwEBh+0/UBOO7uf+ccT8m4CuAD7AZuaAbUA39dI3cfagbUA19BuAHwH2kJqg++gnDF8I+S3NGRBf4ycCovfC1B6fD/CjubLPBPuvuiYkDP4HfOgLbB75QBbYRfmwFV52LCbudx2+Cvb5Ni90CmPpBQ4J7KGeD9JmMtAbMFxpsNn83y8ESh75gknzoMWKgKUN3w22rAchWgmgC/qwZEgTUFfheXoCi4JsFvqwHfC8JRgE2D30oDwphHgHc5QB4HjhY1rskG1JYNzZmpXH8IYti0fX5ZPrWmo83sSDh73VMRjy0/yWp1OtrdnwC/hKWldfA7kQsKJvxK+rNWnYTfmGRcAHei4ExoLfxGZUMLzoRWw29cOjrnTGg9/EZeD8gYmDsBv7EXZL5ajpY26V7qCvzGGvDVcnQMuEfy/p1x+PtYV+DXfiLWCYC6L0hLkCQDZIAkA2SAJANkgCQDZIAkA2SAJAO6Y8A4rTO8vLSXMrNhGXZZDfgv0n+ixwfwz5H+SuoHvIj038hwJHTx6J8i/m6Jf6ow4H6k/zCwaGbn+rAcmdnAzM4DiyQ3Gpdhl+mK2F6Smlkq4JBPn0kKOLwtNQNCkbLb4plbt2LwM82AMAumSapk7BLXTKq2iE+og3KJpESTlK414GIW+Otw8zyMcAXVEosVcrs86VKG88BIsDe0ETA38VqSwYSfSIp5fhJ4VoE7wI9FWGYKwpHgPAec4Us5264H6hXgNUlttfsk5WzfFmZYxgBpa5JxkgyQAZIMkAGSDJABUsX6HwawcHjpCet1AAAAAElFTkSuQmCC', 'message': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAJM0lEQVR42u2de3BfRRXHPydp0kLpA6UQELA2JfSRiqkjiAPVWgcGldBCFcdBHfGP1nZ0Rv/zjQODDxwFFcT2D2HUqVZDCQqjAoJRClZrx4FiU0jscwCLNE1bSNMmxz92S2N67z17f+/k3jNz5/fHb+/e3e/ZPWfP7jlnRVXJqXpUl0OQMyBnQE7Vowm12jAREWAO0AY0A7P8bxMw2T/TgGPAQWDA/+4BdvqnG/i7qj5fs/2sJSUsInOBduAy4FLgjSWq+r/A34BHgQdUdXvOgBOgLwA+Ciz1I74StB24H/iJqm7LHANEpAFYBqwGFlWx/wp0AWuADlU9UvkWqFbsARo96Ht852vp2QWsBBorikmFgK8DPgb01iDwo58dwI1A3bhgALAA2DQGgB/9PAEsGLMM8OLmJuDIGAT/+DMIfBOYWC6cyqKERWQ28GvgoiKrGgKeBp70K5de//QBh1S1T0TqganAJG8jnA+82c+8i4H5QH2R7dgMfFhVe2teCQNXA/uLGHV7gbuAK4EpJWjPZOD9wN1FKv8+4NqaFUGAADcDwwV07gjwc2+ASRnFogCLgXXeci6EEV+pOQb4Kb62gM4c9ExrquTSz7d5BnCrb0Padt8F1NcEA7yy/WXKDgwAtwMzKg18RPvPAG7zCjdNHzpKYTMU2/gJ3qRPu7ybW23gI/oyz1vFafqyrlh7odhGr0nR2FeBz1bKwClCR6wGXksjjqrCAOBrKRrZC7TVKvARfVsIPJ+ifzdVlAHAR1I07nfAG8YK+CP6OM1vX4f0cRhorwgDgNnAgRQysmGsgT9qgbEusK/7geayMgCY6K3CkAatqWV5n3IjMVTXbQEmlZMBtwU25GflNKiqxIRfBPb95rIwwO/rHA1owMOV3lOvoDj6faBV31pSBvgRsDHg493A1PEG/ggcpgM9ATg8GSp+Q91SbvSH5Ek0AFyvqv3j1YVEVfuA5b6vSfRO4IaS7IZ6xbszgOurxuvIj8BkdQAePSErwJCPrQr4WNd4UrqBIvnPAbisLOpARkQmAs8B5yVMokHgbar6ryx5tInIPL/sbEwotgeYpapHC3VNXG6AD3B71sD3ovtZ4EdGsXO9v1NhfkEi8ifDb+eQ5/C+LPp1isgML+unJBR7TFXfm3oGiMgc4HKjDT/IKvh+FuwDvm8Ue48XV6lF0Cf99mwcHQG+R04/9Howdix718vUDFhqfPi+LI/+EbPgRWCDUWxZKgaISAvQYlS6Nh/8r9Pdxv/zROTCNDPgaqPCvcDjOe6vUxfwolGmPQ0DlhiV/Vbz6L6RYmgY6DSKXRbEAB+ZcrFR2W9y2E8iiwGXemyT7QARacadh8bREDBdVQ/lmP8fblNxp2JJC5sLRodLRRW2Rv/WHPxIMdQPbDWKvT1EB1irn0053LH0V+P/5hAGzDQqeTrHOZa6K8GAHTnOsdRTCgaca1SyqwQKq0VEOkSkX0QOiUiniMwfK+8nkBU/cFaU8hh92PACyYcMTUUeZrQAr0TUe4CAw+xqv2/UfZ6B3W7zRAzb6WpKkY3sSKj7oVp/36j7dAO7/eaJmIgMAg0J06hBVY8VIX4O4EKKomgQOMVbljX5vtG3BpJ3Ro+qaqOlA5LyRxz3g8wpmqxYtKEQJXw4icnAqUU28pGE/x4NGH3Vfj+JTjH+fy1ECe815Ng5uRKOrfscA7u9IUp4m1FJawncOlq8MuzHnSt3AvPHyvsJ9bYZ2HWHMMAK02nPiv9PAQxYZmD3SIhrYmprLqfCdxGiGGBll7owxzmWWkvBAGsGXJLjHEvvMP5/LoQBW4xK3ioi03KsTzLCTsOFuqbayo9iwHbg5YRK6rBd1bNIiwxD7OUgEeQP2zcaH2vP8T6JrrFGf5QjQ9z55RNGZctEJM85ekL8CPBBo9hjceIkiiyvhyZsv9Es0WJvBSfRA8EM8O7mzxoVrsxxD8ZiW1yu0iQx0mFUep2IvCkXP9KE7Ud7f9KKJo7WG5U25LMAgM+RfH6iwD2xDDQCNB4H3p1k2anqWzI8+s/yhuvkhGJ/VNUlhcwAsIMPZopIa4ZH/xcM8AF+jGFUJVEnthfERRkd/a24CNIk2pUk/00GqOoQttPpzAyCX+dHdoNR9BZVHSxmBmBsS0AN30FQRvo08C6jTE+S8k3DgDbj//6Mjf6FwHcCin49KT44iAF+h+/KAE5nBfzTcRmBJxlF/4JL2UOxM+Aqkk/6h3CZQbIAfqO3jaxl9yCwIjSCyGLAdcb/XVmIlPRK96fA+wKKf8tH0YdRwgHzJC/fkw6ZP5ORxByhKcs2kzJlWdIK5gqSQ/DVWuOOE7FzLy5LpEV9wIdUdSDNN5IYcK3x7lOqunscgz/dK9wlIYIE+Hgh6e3jArUbsGOF7xvnS83NgeCDS9xaWORojNy7IkDezRqn8j5t6uI7i/nmhAJXP/8oy20S1R31F/jthcUpXtuAy4ddME2IaEg99gHzhpSdq8dFj5yPyzD1CrC9FsJdReRM3K7mKpKzX42mXwE3+P2ywiliGi4KmHZzA6bzGbjMgeuI9kYexl0v+EXg7CqIm7OBb+Ccc9Ne4HAnJcoKHNWwO4yPb01I/d4GfMlbx0Oku61ovZ/+dWUEvd4r1vWkv7Dh+KD5almvMMHFAQel5gVOw3kEr8WOKwh9XvCy+CpKc4nPVNwlPmuAl4po137gmrJfYyUiLwFnJkit63EuGB/AuaZMLKOIHsJ5Z2zCpQHYAfwb2Ie7EOKwH5VTcOnmp3Pi2tsWXALVeRR/b/IWb2SVfOMxigEH/cjOyeXK/jbuYGWgHB+IGhnbctwB5565UFW/XC7w4xiwMePA9wKfAC5X1WfK/rWYGzKOUfp7GYeBf+J8JPdRe/dG7gZWUOEbP+JWDneUqFP9OA+7T41c6+MOs5fj7mgZriLow74Ny6nSVStJ94P9ocBOdQPf9YcXjQHLxDm4G+22VhD4Z4BbgDnV3n+K9Yzze+G3Ap/HTuDaBTwIPDg6JVcB+zFLvTV+Ce66wVLQf4CncGe1nXGOslXZCrGOLn0O0RXeSm32S7Odfrv2IeBhVT1cpn2aZlzc1WzcWexMXDqdybiI/VP9bO33z6u49JE9/ukFNpdj/V4xBuRUXsqjXHIG5AzIqYr0P2RwPElO6QXBAAAAAElFTkSuQmCC', 'partial': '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', 'tick': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAACZElEQVR42u2bQU4bMRSGf/cCUXuIHACEwhoJFbhYTxO2FQIOwKYH4A4tAZYsHhtXQhFCM47t57G/X/Iq0mj8fXnPydgTzEzEL99AgAAEEAQggCAAAQQBCCAIQABBAAIIAhBAEIAAggAEEAQ0lRDCOoSwDSG8xLENIayTrsWm/Gz4G0k3klZ7Hz1JOjWzRyqgPnxJ+i7pFxXgA/9/XsxsRQX4wGcRbgD+HS3IDz6LcGb4x5J+T4T/LOlyLnwEfA3/Nv6ymQL/p5k9sAYsDD4CnOEjwBk+ApzhI8AZ/vACvOEPLaAF+MMKaAX+kAJagj+cgNbgDyWgRfjDCGgV/hACWobfvYDW4XctYAnwkwXkPBdTCP5G0n3r8CVJZjZrSFpL+ifJ9sZO0mbu9XIPSZt4LzZhuN9zygS3rU5oafBTBTy3OLElwjezIovwStJN7MM1e/7U0wu+PT/DInzXkoQlw8+9CFcv9aW2nYPWgDjxI0l/Z0z8tAD841a+CNUFeEvoBf5BArwk9AT/YAG1JfQGP4uAWhJ6hJ9NQGkJvcLPKqCUhJ7hZxeQW0Lv8IsIyCVhBPjFBBwqYRT4Zlb2FaUQwlHclfox8TnNhaS3JexkZWNU+h2xhIdlWuyDtRYFJFSCRoFfbVPezP5IOo99HfgepyKihKsPbWZ4+NWPpURwZ4mV0B18l3NBiZXQJXwXAQmV0C18NwEzFuau4bsK2GtHu08+3vUO313Ah3Z0Iula0msc15JOeodf7Y8YabgCEEAQgACCAAQQBCCAIAABBAEIIAhAAEEAAggCEEAQgACCAAQQBPSYd+PM3G2pfSo1AAAAAElFTkSuQmCC', 'relationship': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAFmUlEQVR42u2dS2xWRRTHf9OatoAPNkgfPlYupAiJxkeCSaUEW+Jj4VIXJMoCBRTduPBBRePSlRSikugClqIYJQZCfYTWgCtaMNEVlPKQDcVqWhI5Lu6YlEc7891v7nfPfN+c5G46t+f+5/xzZ+b859z5jIiQrDxrSiFIBCQCkiUCEgHJEgGJgGS1t1tiAWqMaQVWA88C3cBS4C7bfAa4AIwB3wBDIjITRb+0J2LGmE7gXeB54DbPf7sM7AW2i8i5REC+wLcBbwOvAwtzuvkb+Aj4UESmEwH+we8A9gGPBnL5C/CcxrdBHQHGmJXAt0BXYNdngKdE5HgiYO7gtwPHZk2uoe0s8IiITKRl6M3H/H0FBh+gE/jaGLMgEXCjvQU8VoPnPAS8mYagG5eavwOLPG4fBT4DDgGn7N/uBdYCG4DlHj6mgPtE5HzpnReR0i9gFyCOaxp4GWiax08TsAmY8fA3qKHvpb8BNsO96EiyZoB1IjLk6bMXOAC0OJK1JSJypdHngF6PDHerb/DtW30YeMNx2+1W2mj4SfgZjzH/kxx+d1ltqJpnNwQB3Y72T0Xkao657V9gt+O2ZYkAaHe0H6rC90GPvKDhCXAFYbwK36cc7V2JgHL7dzURkOkz89k9Vfi+29F+LhHgDsLaKnz3OdonEgFw0tG+wRjTnCPBawZedNz2WyIA9jvalwMbc/h9xWOJu7/szmuRIv60melcdsVKEYc9fa4BvnNIEZPAnQ0vRdjqhb2O21qAA8aYzfMNR8aYZmPMFo/gA+wpO/gq3gAbuA7gD/zk6DGb4R7kWjn6SeAlj2EHkhx9Uyn5fdwScqhrm5Z+q9kTtluSQxS/KzYM9Gop3NK4KX/UI4GqJul7WETOaumzKinCjslPk5WQhLZxoF9T8FVqQbZu50Hgp4BuR8jKUUZjE6vKIuGilRG2k5UX5rUpYABYrWLFo30OmGeJ+g7wgiNZuz7J2kNWnHtBdf9i+UzVGNMCPAF877i1D/hBQ5JVVwTMIkIcw5eJqT/pC5lEQCIgWT3PAcaYx4H1QA/ZJvhC5TH5xyaCPwJfiMiRotfcRYlri4GvqJ3AVtT1JXBHVGKcMWYxmeh1f52MFCeBVSJyKZY54PM6Cj5kFXS7i3Ac/A2wY/7PdTpnrhKRYe1vwPo6XrQE71sRBPTUMQE9MRDQWccEBK8lLWIOiFqrqTX+lAknKSIRkKweCDDGtBpj+j3u67fliNrG/nLwB9B8Osk+iLtcgb4yCewEOhQUhJWKvxrgbcAHZJvmeYWuKbKN97YSAq8Cf17wHWRn8IRSHEdq+TZowp8H/EoyvTy07DsOrKhB8FXhrxR8u31QUdr7BNBVYPDV4a90zByh+A2QX4EFBY356vBrLR8fiLz8fSAoAXapNuX58OPAq3YTY5G9lgGvkZ374OPjL6A98FJTJf6GOM9HM34f8K0eSco0WQGsb0B6PToxCbQECL5q/D4PW+fB9sYcgdnk4bcvAAGq8fs8aNBjzGzK0YFmjzH14wAEqMbvI8bFfp6Pavw+BMR+no9q/D4ExH6ej2r8ZW/IqD/Pp2j8PgTEfp6Pavw+BMR+no9q/D4ExH6ej2r8PgTEfp6PbvyeqfykI+GYITt/wTeJWeORyl8KKEWoxe/7wJ0eafcMsBlodmSPWzzFrB0BxTi1+CvZQ/WVc0eBrfb1vNVe3WQ/xjNWkhytFn/DnOejFb/GLb0jQGvEW5IV4c+zqX264E3tzoI35VXhz9OJFQVVFpwGHqhBWYoq/Hk7sYTsO9pQ4IdDTrox4a92TH2vgtXFXKuFbUWM+bHgD7XEG/RIdq5PUnYASxUU55aKP9gnSrPO8/n/52bbufbnZs8DJ2x6ru48n7LwR3deUL1Z+kImEZAISJYISAQkSwQkApKVYP8BCKn3jqNwpbMAAAAASUVORK5CYII=', 'file_plain': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAADa0lEQVR42u2dPWsUURSGn6PBRrObiCkkK8SAipA0iqitH4kaNVERK3tBRLCzszK1pYUK6QUxCkn8AxERhIhaGBW/UhqTiGCMx2I3TQI7u7Oze2dn3xdudWdn577PPTP3Y5hj7o4UThtkgQAIgBRObUmezMx2AMPAELATKACbA7fRgV/AG+AJMO7ur1JDwN1rLkA3cBdYLjU47eU1cDGJttfsXQLmjwCLTWL82jIBbGtaAMB1YKVJzV8ts0B/KAAWdx5gZiPAw4w8yH8Cg+7+vNF/HAuAmRWAt8CWDA1I5oEBd3/RDMPQWxkzH6ADmDKzA6mOgNJQ8yOwMaND84ZGQpwIGK7A/HfAOSDn7tbI0myREAfAUAXmH3b3R+6+mMIevpAmCHEA9EbU33T3+RTfYgbTBCHOM2ABaC9zSN7dF0K5a2YeMfM3MzsETAK50M+EOAAiGxiye1d6fWa2H3gGdIacJ7Tsaqi7vwSOAz8qODwPTJrZQQHIGISW3w8IDUEbMoEhCEBgCAKwHsKpCucJeWDCzPoEIFkI08CRCiOhAxg3sy4BCBcJPcCYANQnEipdtjhhZoMCEBbCbQEI+0zYZ2b91Z6/LYOeLVFmty5qrahGnQVmWj0CPgf879O6BcFUwP/uEwC4T/FdpRDa3PIA3H2G4muSIVT1XkjmNmRK17gJGAcGAnQAa+kIKJnwBzgJ3AB+p/laMxkBa653N3CF4kpnD3V+oaza9mceQB2AJtp+zYQDSwAEQAAkARAASQAEQBIAAZAEQAAkARAASQAEQBIAAZAEQAAkARAASQAEQBIAAZAEQAAkARAASQAEQBIAAZAEQAAkARAASQAEQBIAAZAEIPsAyqYlMbNcVs0ys3wt3iQFYC6i/miGO+yxiPrvjQAwG1E/amadGez9W4HRiMPeNwLA04j6PcC0mZ3Pwu3IzHJmdgGYBnbV6M3688f4XlAB+ER2E7nF1V+gx92/1TUC3P0r8EB+r9O9as2PFQGlKOimmMyzXb4DxSxLe919rtofxpoHlEhfItz3OdOkf8DlOOavmllLQudrNH9C51rKCnA1dErzMxQ/795q5s8DQ8FzypcgdAF3gOUW6fVjwPagKc3LPJyHKWZc7QUKNH/i5yXgC/ChNM5/HGe0k+goSAq7GCcJgABICek/52hzJ4eKJRgAAAAASUVORK5CYII=', 'file_plus': 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAED0lEQVR42u2dPYxVRRTHf0fINsgSCBaya1wpHo0EtXGpMBBdZBNBEztCbWgwdkBjt5U0VFBoxHoJYSFZlEK7pTFrMK4h8SNGQ7ewbyEkbOBQvDGaB+x7b+69b+7H/59M8Xby7syc3z3zcWb2jbk7Ujq9IBMIgABI6bQxz4eZ2SvAYWAaeA0YBzYlbqMD94FfgCvAnLsvloaAu2dOwBhwDlgLDS57+hn4OI+2Z7ZdDsY/AqxWxPDdaR7YXlkAwAngUUWN/2/6HdidCoDFrgPM7AgwW5OBfAU46O4Lwy44CoCZjQNLwIs1mpCsAFPufqMK09DPa2Z8gC3ANTN7u9QeEKaafwAbajo1H6onxHjA4T6M/yvwITDq7jbMVDVPiAEw3Yfx97r7JXdfLekbXhoIMQB29sg/6e53S9zFTJUJQswY0AY2r1dxd2+nsq6ZeY+VvwWjXgtGTjomxADo2cCUr3e/9TOzt4DvgG0p1wmNjYa6+4/Au8Byn93RvJlNCkDNIDR+PyA1BG3IJIYgAIkhCMDTEA4NsE6YN7PdApAvhBvA/gE8Yc7MXhKAdJ7wKvCNABTjCf2GLabM7KBWwgXUb4CwxaK7vykPSDcmvGFmewZ9/sYa2uwe6+zW9fKQjPoA+KnpHvBXwrIPqQuCbxOW/boAwJd0ziql0KbGA3D3m3SOSSaZhDV+GhrqOALMAe8leAGs0R4QjPAQeB/4DHhQ5rrW0gO66tsCPqET6Zyg4ANlAy/06g6g7CttrYQTSwAEQAAkARAASQAEQBIAAZAEQAAkARAASQAEQBKAUmotMk8ActJSZJ4A5KQvIvMEIA+5+wXgdFd3swacDnkDSZvykTKzl4F3wsfv3f121HMEQLMgAWi6zKxlZrNm1g5pNhzoKr7spndBwdALwNaurDvApLvfkgcUq5lnGJ/wtxl5QPEesAKMPie77e5bBKBYAEnboy5IsyABkARAACQBEABJAPILL/wvtuPrpX7WCT1SpthRHX+u5nmxnaIVFTuqowfMJDA+RMaO6ugB68V2itbAsSMNwhqEc9f1KpWtQViDcL4KBpgELtK5YK5orYayonbPaneBQ4THVG4/oNf5lwMaWosF8FuvebiZbZVpiwNwtUf+LmDBzD4ys1GZOP8xYBz4k7QXuT0GbgJnYs5jVnoMcPe/ga9K4Ll7gK/N7FSjPCC8NWN0zsJvLkEbHgIT0Ydjq3gqwt3/AY6GriC1RoB9jQtFuPtl4NOSQMiidmReWgABwln+u9I8ZRf0Q4bvX4/My23pnse98juA83T+U2TYV5Kfylj3Fp2fpu9+7jLQKvWd8s9ozBhwPKwVloJnFGH0R8AicCynerfoXM/eDml2GMbPdKe8VIIxQBIAAZCy6Qmmmd/GmLIcvAAAAABJRU5ErkJggg=='}
ICONES_INTERFACE['globe'] = 'iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAC8klEQVR4nO2d3XEDIQyEcSZFpIX0knLdi1twF8mTZ26IfaDfFWa/d4PQIlnHHdAaIYQQQgghZDcuaANm+fr++ZX+5n67lh9fWQM1Dh9RUZBSBkU4/RVVxIAbken0VyDFgHVcwfE9CCHSO6zo+J5MIT6yOmptDee3lmtnitJZFc2KlVN4BGQ6JcJZ0dEQKgBiRq4mQkh4SQ1+OG30O4lzZ9vS2uqFewREDUg68Kh2vaPBVQCJcffb9XIcfHaFdOyvt0XyWytuAkidL2lbG/aR/XiJ8OnRyCxV1l/O0P43aHGJgBljz5x/9nuraJH9eohkFsDq/MpkiGASwMP5kbN/ph2P0tciQuiD2KozvydyHGoBPB+aVsASyWeoBMioELwFzJgQGr+EpKDZwVZZnp61I0JEsQC7pZ4e71SU+kKG/EckwO6z/4FnFLhFgOeqYpSQlucBSVsSmILATAtQpWJZhVl/uUTALrm/x2PcTEFgpgRg+tEx4zdzBGjCEFEBzbSP+ASeKQgMBQAzFID538bIf6YI2LX87LH4gSkITMqb/905ixBGABgKAIYCgKEAYCgAGAoAxvR1tPYBBLkYF9V/6odZxI/wj3N3IPTjXK732Bj5jykIDAUAk7JDpsf7taAE7wooZYcM/wd0zPiNKQhM2i7JdyR1lyTTkIxZfzEFgYEcVdAaphLyrIC8bBQJELVTcDU8N6owBYERC7B7FHhv0wqJAOS2Tw3IbbUqAdAvTSq09wyNX9QRsFsqitohutypiQgixxH+ca5l5ngN3FL/R5+HlLJDZtVIyDiMKm2XpHYWWsWL7NejGEk9tO8xqCrl5zOyoxVyVIF0kFqnRPZT8qgCqQj94ametozoD41FOL+1gDI0alUxajajz44OnXWo8/xXukdguVMTR85dyfmtJSxHZ4qwmvNbS77EZ6UHsqyiIPWFTOX6/0imnbxH7MAW94j1VBBiy5v0nsG7JAuxYkWjoZxBr3jX+4QJIYQQQggB8AchHeSoqtAS3QAAAABJRU5ErkJggg=='

class AplicativoVisual(AplicativoVersao11):
    """Apresentação moderna sobre os mesmos controles e motores aprovados."""

    def __init__(self, root):
        self.icones_visuais = {}
        self.badges_status = {}
        self._selecao_ancora = None
        self._caixas_desenhadas = {}
        super().__init__(root)
        self.aplicar_visual()

    def imagem_icone(self, nome, cor):
        import base64, io
        from PIL import Image
        mascara = Image.open(io.BytesIO(base64.b64decode(ICONES_INTERFACE[nome]))).convert('RGBA').getchannel('A')
        im = Image.new('RGBA', mascara.size, cor)
        im.putalpha(mascara)
        return im

    def imagem_opcao(self, marcado, desabilitado=False, cor='#0878e8'):
        from PIL import Image, ImageDraw
        im = Image.new('RGBA',(96,96))
        d = ImageDraw.Draw(im)
        preenchimento = '#bac7d5' if desabilitado and marcado else cor if marcado else '#f4f7fb' if desabilitado else '#ffffff'
        borda = preenchimento if marcado else '#a9b6c8' if desabilitado else '#94a4b8'
        d.rounded_rectangle((8,8,88,88),radius=10,fill=preenchimento,outline=borda,width=5)
        if marcado:
            visto = self.imagem_icone('tick','#ffffff')
            im.alpha_composite(visto)
        return im

    def icone(self, nome, cor='#18294c', tamanho=20):
        chave = nome, cor, tamanho
        if chave in self.icones_visuais:
            return self.icones_visuais[chave]
        from PIL import Image, ImageTk
        im = self.imagem_opcao(True,cor=cor) if nome=='box_checked' else self.imagem_icone(nome,cor)
        im = im.resize((tamanho,tamanho),Image.Resampling.LANCZOS)
        foto = ImageTk.PhotoImage(im,master=self.root)
        self.icones_visuais[chave] = foto
        return foto

    def aplicar_indicadores_referencia(self):
        import copy
        from PIL import Image, ImageTk
        s=principal.ttk.Style(self.root)
        fotos={}
        for marcado in (False,True):
            for desabilitado in (False,True):
                im=self.imagem_opcao(marcado,desabilitado).resize((18,18),Image.Resampling.LANCZOS)
                foto=ImageTk.PhotoImage(im,master=self.root)
                self.icones_visuais[('indicador',marcado,desabilitado)]=foto
                fotos[marcado,desabilitado]=foto
        nome='Referencia.Check.indicator'
        if nome not in s.element_names():
            s.element_create(nome,'image',fotos[False,False],
                ('disabled','selected',fotos[True,True]),('disabled',fotos[False,True]),('selected',fotos[True,False]),sticky='w')
        def substituir(elementos):
            for indice,(elemento,opcoes) in enumerate(elementos):
                if elemento.endswith('.indicator'):elementos[indice]=(nome,opcoes)
                if 'children' in opcoes:substituir(opcoes['children'])
        for estilo in ('Action.TCheckbutton','Small.Action.TCheckbutton','Future.Action.TCheckbutton','Function.Action.TCheckbutton'):
            layout=copy.deepcopy(s.layout('TCheckbutton'))
            substituir(layout)
            s.layout(estilo,layout)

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
        s.configure('Function.Action.TCheckbutton',font=('Segoe UI',9),padding=0,background='#ffffff')
        s.configure('Small.Action.TCheckbutton',font=('Segoe UI',8),padding=0)
        s.configure('Function.TLabel',font=('Segoe UI',9),background='#ffffff',foreground='#152d47',padding=0,borderwidth=0)
        s.configure('Function.Icon.TLabel',background='#ffffff',padding=0,borderwidth=0)
        s.configure('Browse.TButton',padding=(3,2),font=('Segoe UI',8))
        s.configure('Modern.TEntry',padding=(5,2))
        s.configure('Sidebar.Quiet.TButton',padding=(4,4),font=('Segoe UI',8))
        s.configure('Sidebar.Primary.TButton',font=('Segoe UI',8,'bold'),padding=(4,4),background='#0867c9',bordercolor='#0867c9',foreground='#ffffff')
        s.map('Sidebar.Primary.TButton',background=[('disabled','#dce6f2'),('active','#0879e4')],foreground=[('disabled','#8c9cb2'),('!disabled','#ffffff')])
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
        self.aplicar_indicadores_referencia()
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
        tk.Button(cabecalho,text='Versão '+VERSAO+' ↻',command=self.verificar_atualizacoes,bg='#255b93',fg='#ffffff',activebackground='#306da9',activeforeground='#ffffff',bd=0,cursor='hand2',font=('Segoe UI',9),padx=12,pady=5).place(relx=1,x=-237,y=20,anchor='w')
        for nome,x,comando in [('gear',-75,self.calibrar),('help',-34,self.ajuda_visual)]:
            botao=tk.Button(cabecalho,image=self.icone(nome,'#e0edff',20),command=comando,bg='#0c4785',activebackground='#2466a9',bd=0,highlightthickness=0,cursor='hand2')
            botao.place(relx=1,x=x,y=26,width=24,height=24)
            self.controles.append(botao)
        corpo=self.abas.master
        rodape=self.progresso.master
        corpo.pack_configure(padx=(106,4),pady=(4,0))
        rodape.pack_configure(padx=(106,4))
        corpo.columnconfigure(0,minsize=328)
        lateral=self.caixa_ignorar_erros.master
        lateral.configure(padding=(10,6))
        canvas=lateral.master
        canvas.configure(width=314,bg='#ffffff',highlightbackground='#d8e3f1')
        for chave,nome in [('transicao','check'),('juntada','file_plain'),('sigilo','lock'),
                            ('liberacao','layers'),('observacao','message'),('minutar','file_plus'),
                            ('desdobrar','layers'),('relacionamento','relationship')]:
            self.icones_funcoes[chave].configure(image=self.icone(nome,tamanho=20),width=0)
        for widget in visitar_widgets(lateral):
            if isinstance(widget,ttk.Label):
                texto=str(widget.cget('text'))
                if texto=='Funções':widget.configure(image=self.icone('robot',tamanho=20),compound='left')
                elif texto=='Arquivos':widget.configure(image=self.icone('folder',tamanho=20),compound='left')
            elif isinstance(widget,ttk.Button) and str(widget.cget('text'))=='Escolher':
                widget.configure(image=self.icone('folder',tamanho=16),compound='left',width=7)
        for chave in ('transicao_fila','todas','peticao','decisao'):
            self.caixas_acoes_interface[chave].configure(style='Small.Action.TCheckbutton')

        barra_lateral=next(w for w in canvas.master.winfo_children() if isinstance(w,ttk.Scrollbar))
        def rolagem_lateral(primeiro,ultimo):
            barra_lateral.set(primeiro,ultimo)
            if float(primeiro)<=0 and float(ultimo)>=1:barra_lateral.pack_forget()
            elif not barra_lateral.winfo_manager():barra_lateral.pack(side='right',fill='y',before=canvas)
        canvas.configure(yscrollcommand=rolagem_lateral)
        def roda_lateral(event):
            primeiro,ultimo=canvas.yview()
            if primeiro>0 or ultimo<1:
                canvas.yview_scroll(-int(event.delta/120),'units')
                return 'break'
        for widget in [lateral]+list(visitar_widgets(lateral)):
            widget.bind('<MouseWheel>',roda_lateral,add='+')
        self.criar_navegacao_visual(cabecalho)
        self.abas.tab(0,text='Processos',image=self.icone('list','#1464b7'),compound='left')
        self.abas.tab(self.aba_historico,text='Histórico',image=self.icone('clock'),compound='left')
        self.abas.bind('<<NotebookTabChanged>>',lambda e:self.realcar_navegacao(),add='+')
        self.criar_resumo_visual()
        self.tabela.configure(show='tree headings')
        self.tabela.column('#0',width=34,minwidth=34,stretch=False,anchor='center')
        self.tabela.heading('#0',text='',image=self.icone('box',tamanho=17),command=self.alternar_todos_visual)
        self.tabela.column('processo',width=205,minwidth=185)
        self.tabela.column('status',width=180,minwidth=100)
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
        for chave,texto,icone,comando in [('execucao','Execução','play',lambda:self.abas.select(0)),('historico','Histórico','clock',self.mostrar_historico),('relatorios','Relatórios','chart',self.exportar_relatorio),('configuracoes','Configurações','gear',self.calibrar)]:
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
        from tabelas_integradas import selecionar
        selecionar(self.tabela,iid,event.state)
        self.ultima_coluna='status'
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
            cor,fundo,icone={'INTEGRAL':('#237d42','#e0f3e5','check'),'PARCIAL':('#215aa7','#e2edff','partial'),'IRRISORIO':('#91620d','#fff1c9','warn')}[normal]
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


integracao_relacionamento = carregar_modulo('saj_integracao_relacionamento', 'integracao_relacionamento.py')
AplicativoVisualSAJ = AplicativoVisual
AplicativoVisual = integracao_relacionamento.criar_aplicativo(AplicativoVisualSAJ, globals())
integracao_desdobramento = carregar_modulo('saj_integracao_desdobramento', 'integracao_desdobramento.py')
AplicativoVisual = integracao_desdobramento.criar_aplicativo(AplicativoVisual, globals())
integracao_minutar = carregar_modulo('saj_integracao_minutar', 'integracao_minutar.py')
AplicativoVisual = integracao_minutar.criar_aplicativo(AplicativoVisual, globals())
exibicao_adaptavel = carregar_modulo('saj_exibicao_adaptavel', 'exibicao_adaptavel.py')
AplicativoVisual = exibicao_adaptavel.criar_aplicativo(AplicativoVisual, globals())
controle_execucao = carregar_modulo('saj_controle_execucao', 'controle_execucao.py')
AplicativoVisual = controle_execucao.criar_aplicativo(AplicativoVisual, globals())
from resultados_saj import criar_aplicativo as criar_resultados_saj
AplicativoVisual = criar_resultados_saj(AplicativoVisual, globals())
principal.Motor = MotorIntegrado
principal.Aplicativo = AplicativoVisual
if __name__ == '__main__':
    janela = tk.Tk()
    AplicativoVisual(janela)
    janela.mainloop()
