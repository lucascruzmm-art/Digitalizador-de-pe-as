import ast
import importlib.util
import sys
import time
from pathlib import Path
import tkinter as tk
BASE = Path(__file__).resolve().parent
ARQUIVO_PRINCIPAL = 'robo_sisbajud_v9.py'
ARQUIVO_OBSERVACAO = 'robo_observacao_v12.py'
ARQUIVO_TRANSICAO = 'robo_transicao_fila_v1.py'
TITULO = 'Robô Sisbajud TJSP - Integrado - Versão 1.1'
DIGITAIS = ('juntada', 'sigilo', 'liberacao')
ACOES = ('transicao',) + DIGITAIS + ('observacao',)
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
principal.NOMES_ACOES = {'transicao': 'Encerrar pendência', 'juntada': 'Juntar PDF', 'sigilo': 'Retirar sigilo', 'liberacao': 'Liberar peças', 'observacao': 'Mudar observação'}
principal.ALVOS.update(observacao.ALVOS)
principal.ALVOS.update(NAVEGACAO)
principal.ALVOS.update(transicao.ALVOS)

def normalizar_acoes(acoes):
    escolhidas = set(acoes or ())
    if not escolhidas or escolhidas - set(ACOES):
        raise ValueError('Marque pelo menos uma ação disponível.')
    return tuple((acao for acao in ACOES if acao in escolhidas))
principal.normalizar_acoes = normalizar_acoes

def imagens_necessarias(acoes, inicio=False):
    acoes = normalizar_acoes(acoes)
    digitais = tuple((a for a in DIGITAIS if a in acoes))
    chaves = set()
    if digitais:
        chaves.update(imagens_necessarias_aprovadas(digitais, inicio))
    if 'transicao' in acoes:
        chaves.update((chave for chave in transicao.ALVOS if chave != 'digitalizacao'))
        chaves.discard('pendencias')
        if inicio:
            chaves.add('digitalizacao')
    if 'observacao' in acoes:
        chaves.update((chave for chave in observacao.ALVOS if chave not in ('obs_fluxo', 'obs_barra_pesquisa')))
        if inicio or digitais or 'transicao' in acoes:
            chaves.add('obs_fluxo')
        if digitais or 'transicao' in acoes:
            chaves.update(NAVEGACAO)
            chaves.add('digitalizacao')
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
        self.integrador.conferir_pendencia()

    def aguardar_consulta(self):
        self.integrador.monitorar_pendencias = True
        return super().aguardar_consulta()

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
        self.tecla('tab', pausa=principal.ESPERA_APOS_BUSCAR_PROCESSO)
        self.etapa('verificar pendências de transição de fila')
        limite = time.monotonic() + transicao.TEMPO_PENDENCIAS
        while self.pendencias_vistas == 0:
            self.verificar()
            if self.conferir_pendencia(forcar=True):
                break
            if time.monotonic() >= limite:
                break
            self.aguardar(0.25)
        if not self.pendencias_vistas:
            self.executar_acao(registro, self.acoes_integradas, 'transicao', lambda: 'sem janela de Pendências e Prazos')

    def evento_observacao(self, tipo, dados):
        if tipo == 'fase':
            self.fase = dados
        self.evento(tipo, dados)

    def executar(self, tarefas, acoes, inicio):
        self.acoes_integradas = normalizar_acoes(acoes)
        self.abrir_tela_inicial = bool(inicio)
        self.primeiro_processo = True
        self.tela_atual = 'desconhecida'
        return super().executar(tarefas, self.acoes_integradas, False)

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
        self.etapa('abrir Fluxo de Trabalho para mudar observação')
        self.tela_atual = 'abrindo_fluxo'
        self.observador.clicar('obs_fluxo')
        self.observador.garantir_pesquisar()
        self.tela_atual = 'fluxo'

    def preparar_tela(self, acoes):
        precisa_digitalizacao = 'transicao' in acoes or any((acao in acoes for acao in DIGITAIS))
        if self.primeiro_processo:
            self.primeiro_processo = False
            if precisa_digitalizacao:
                if self.abrir_tela_inicial:
                    self.abrir_digitalizacao()
                else:
                    self.tela_atual = 'digitalizacao'
            elif self.abrir_tela_inicial:
                self.garantir_fluxo()
            else:
                self.tela_atual = 'fluxo'
        elif precisa_digitalizacao and self.tela_atual != 'digitalizacao':
            self.abrir_digitalizacao()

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

    def processo(self, registro, acoes):
        self.registro_corrente = registro
        self.monitorar_pendencias = False
        self.pendencias_vistas = 0
        try:
            return self.processo_integrado(registro, acoes)
        finally:
            self.monitorar_pendencias = False
            self.registro_corrente = None

    def processo_integrado(self, registro, acoes):
        acoes = normalizar_acoes(acoes)
        self.sem_pecas_sigilosas = False
        self.acao_atual = ''
        self.tentadas = []
        self.concluidas = []
        self.resultados_acoes = []
        self.preparar_tela(acoes)
        digitais = tuple((acao for acao in DIGITAIS if acao in acoes))
        if digitais or 'transicao' in acoes:
            self.carregar_processo(registro)
        if 'juntada' in acoes:
            self.executar_acao(registro, acoes, 'juntada', lambda: self.juntar_pdf(registro))
        if 'sigilo' in acoes:

            def sigilo():
                return 'Sigilo da Decisão removido' if self.tratar_sigilo() else 'sem decisão sigilosa'
            self.executar_acao(registro, acoes, 'sigilo', sigilo)
        if 'liberacao' in acoes:
            self.executar_acao(registro, acoes, 'liberacao', self.liberar_pecas)
        if 'sem decisão sigilosa' in self.resultados_acoes and 'sem peças ag. liberação' in self.resultados_acoes:
            aviso = 'sem decisão sigilosa e sem peças aguardando liberação'
            self.resultados_acoes = [detalhe for detalhe in self.resultados_acoes if detalhe not in ('sem decisão sigilosa', 'sem peças ag. liberação')]
            self.resultados_acoes.append(aviso)
            self.log(aviso)
        if digitais or 'transicao' in acoes:
            self.limpar_para_proximo()
        if 'observacao' in acoes:
            self.executar_acao(registro, acoes, 'observacao', lambda: self.mudar_observacao(registro))
        complemento = ' | Pesquisa preparada' if 'observacao' in acoes else ' | Tela limpa'
        return 'Concluído: ' + ' | '.join(self.resultados_acoes) + complemento

    def recuperar_apos_erro(self):
        while True:
            self.verificar()
            try:
                if self.tela_atual == 'abrindo_digitalizacao':
                    self.abrir_digitalizacao()
                if self.tela_atual == 'digitalizacao':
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
        self.evento('log', 'Integração carregada: principal aprovado v9 + observações aprovadas Beta 12 + transição de fila aprovada v1.')

    def calibrar(self):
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
                    widget.configure(text=texto + '\n\nMUDAR OBSERVAÇÃO:\nReaproveite as imagens obs_ da Beta 12.\nLinha: somente a caixa DESMARCADA da primeira linha, antes dos dois Espaços.\nRodapé: Mostrando 1 de 1.\nTítulo Observação: somente a barra de título; o robô clica na área branca abaixo.\nobs_titulo_digital: título Digitalização de Peças Processuais.\nobs_fechar_digital: X dessa janela, na mesma altura do título.\nNão capture o X que encerra todo o SAJ.\n\nENCERRAR TRANSIÇÃO:\nUse as imagens pend_ do robô aprovado.\nSem a pendência procurada, Enter fecha a janela.\nCom a transição marcada, Alt+C confirma.\nA barra da pesquisa continua opcional quando o campo está visível ou o Windows informa sua posição.')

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

class AplicativoVersao11(AplicativoIntegrado):

    def __init__(self, root):
        self.status_manuais = {}
        super().__init__(root)
        self.compactar_lateral()
        self.organizar_acoes_interface()
        self.tabela.column('status', width=150)
        self.tabela.bind('<Double-1>', self.editar_celula)
        self.tabela.bind('<F2>', lambda evento: self.editar_status())
        self.menu_processos.insert_command(0, label='Editar STATUS da linha', command=self.editar_status)
        self.btn_exportar = principal.ttk.Button(self.btn_parar.master, text='Exportar relatório', command=self.exportar_relatorio)
        self.btn_exportar.pack(side='right')
        self.evento('log', 'Proteção sem Ctrl+A carregada: ' + str(sum(mod._atalhos_substituidos for mod in (principal, observacao, transicao))) + ' chamadas substituídas nos módulos de base.')
        self.evento('log', 'STATUS: dois cliques na célula ou F2. Enter ou Tab salva; Esc cancela. A planilha original não é modificada.')

    def organizar_acoes_interface(self):
        ttk = principal.ttk
        variaveis = {str(var) for var in self.acoes_vars.values()}
        antigas = []
        for widget in visitar_widgets(self.root):
            if isinstance(widget, ttk.Checkbutton) and str(widget.cget('variable')) in variaveis:
                antigas.append(widget)
        if len(antigas) != len(ACOES):
            raise RuntimeError('Não foi possível organizar as ações da interface.')
        quadro = ttk.Frame(antigas[0].master)
        quadro.pack(fill='x', before=antigas[0])
        for widget in antigas:
            if widget in self.controles:
                self.controles.remove(widget)
            widget.destroy()

        self.desdobrar_var = tk.BooleanVar(master=self.root, value=False)
        self.subopcoes_vars = {
            'transicao': {
                'transicao_fila': tk.BooleanVar(master=self.root, value=self.acoes_vars['transicao'].get()),
                'todas': tk.BooleanVar(master=self.root, value=False),
            },
            'sigilo': {
                'peticao': tk.BooleanVar(master=self.root, value=False),
                'decisao': tk.BooleanVar(master=self.root, value=self.acoes_vars['sigilo'].get()),
            },
        }
        self.grupos_vars = {grupo: tk.IntVar(master=self.root, value=0) for grupo in self.subopcoes_vars}
        self.grupos_caixas = {}
        self.caixas_acoes_interface = {}

        def caixa(pai, texto, variavel, comando, chave, horizontal=False):
            widget = ttk.Checkbutton(pai, text=texto, variable=variavel,
                                     command=comando, style='Compact.TCheckbutton')
            if horizontal:
                widget.pack(side='left', padx=(0, 10))
            else:
                widget.pack(anchor='w', pady=1)
            self.controles.append(widget)
            self.caixas_acoes_interface[chave] = widget
            return widget

        caixa(quadro, '1. Desdobrar ordem de bloqueio', self.desdobrar_var,
              self.atualizar_opcoes, 'desdobrar')
        for numero, acao in ((2, 'transicao'), (3, 'juntada'), (4, 'sigilo'),
                             (5, 'liberacao'), (6, 'observacao')):
            if acao not in self.subopcoes_vars:
                caixa(quadro, str(numero) + '. ' + principal.NOMES_ACOES[acao],
                      self.acoes_vars[acao], self.atualizar_opcoes, acao)
                continue
            pai = caixa(quadro, str(numero) + '. ' + principal.NOMES_ACOES[acao],
                        self.grupos_vars[acao], lambda g=acao: self.alternar_grupo(g), acao)
            self.grupos_caixas[acao] = pai
            filhos = ttk.Frame(quadro)
            filhos.pack(fill='x', padx=(20, 0), pady=(0, 2))
            descricoes = (('transicao_fila', 'Transição de Fila'), ('todas', 'Todas')) if acao == 'transicao' else (('peticao', 'Petição'), ('decisao', 'Decisão'))
            for chave, texto in descricoes:
                caixa(filhos, texto, self.subopcoes_vars[acao][chave],
                      lambda g=acao: self.alterar_subopcao(g), chave, horizontal=True)
            self.sincronizar_grupo(acao)
        ttk.Label(quadro, text='Em preparação: Desdobrar, Petição e Todas.',
                  wraplength=265, font=('Tahoma', 8)).pack(anchor='w', pady=(2, 3))
        self.atualizar_opcoes()

    def sincronizar_grupo(self, grupo):
        filhos = self.subopcoes_vars[grupo]
        marcados = sum(bool(var.get()) for var in filhos.values())
        estado = 0 if marcados == 0 else 1 if marcados == len(filhos) else 2
        self.grupos_vars[grupo].set(estado)
        self.refletir_estado_grupo(grupo)
        self.root.after_idle(lambda g=grupo: self.refletir_estado_grupo(g))
        # Apenas as rotinas já implementadas são encaminhadas ao motor.
        chave = 'decisao' if grupo == 'sigilo' else 'transicao_fila'
        self.acoes_vars[grupo].set(bool(filhos[chave].get()))

    def refletir_estado_grupo(self, grupo):
        estado = self.grupos_vars[grupo].get()
        flags = ['!selected', 'alternate'] if estado == 2 else ['selected', '!alternate'] if estado == 1 else ['!selected', '!alternate']
        self.grupos_caixas[grupo].state(flags)

    def alternar_grupo(self, grupo):
        filhos = self.subopcoes_vars[grupo]
        marcar = not all(var.get() for var in filhos.values())
        for var in filhos.values():
            var.set(marcar)
        self.sincronizar_grupo(grupo)
        self.atualizar_opcoes()

    def alterar_subopcao(self, grupo):
        self.sincronizar_grupo(grupo)
        self.atualizar_opcoes()

    def validar_acoes_disponiveis(self):
        if not hasattr(self, 'subopcoes_vars'):
            return
        pendentes = []
        if self.desdobrar_var.get():
            pendentes.append('Desdobrar ordem de bloqueio')
        if self.subopcoes_vars['sigilo']['peticao'].get():
            pendentes.append('Retirar sigilo: Petição')
        if self.subopcoes_vars['transicao']['todas'].get():
            pendentes.append('Encerrar pendência: Todas')
        if pendentes:
            raise ValueError('Estas opções estão preparadas na interface e ainda não estão disponíveis para execução no integrado:\n\n'
                             + '\n'.join(pendentes)
                             + '\n\nDesmarque-as para executar as funções disponíveis.')

    def iniciar(self, lote):
        if self.executando:
            return
        try:
            self.validar_acoes_disponiveis()
        except ValueError as exc:
            principal.messagebox.showinfo('Opções em preparação', str(exc), parent=self.root)
            return
        return super().iniciar(lote)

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
        if self.executando:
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
        except Exception:
            pass
        leitor_anterior = principal.ler_planilha

        def ler_editados(caminho, pasta='', acoes=ACOES):
            registros = ler_planilha(caminho, pasta, acoes)
            for indice, registro in enumerate(registros):
                chave = (registro['linha'], principal.digitos(registro['processo']))
                if chave in self.status_manuais:
                    registros[indice] = aplicar_status(registro, self.status_manuais[chave], acoes, self.codigos_manuais.get(chave))
            return registros
        principal.ler_planilha = ler_editados
        try:
            super().conferir()
        finally:
            principal.ler_planilha = leitor_anterior

    def editar_celula(self, event):
        if self.tabela.identify_column(event.x) == '#2':
            return self.editar_status(event)
        return self.editar_codigo(event)

    def cancelar_edicao_codigo(self, event=None):
        self.editando_status = False
        return super().cancelar_edicao_codigo(event)

    def salvar_edicao_codigo(self, event=None):
        if not getattr(self, 'editando_status', False):
            return super().salvar_edicao_codigo(event)
        editor = getattr(self, 'editor_codigo', None)
        if editor is None:
            self.editando_status = False
            return True
        iid = self.editor_codigo_iid
        registro = self.registros[iid]
        texto = editor.get()
        chave = (registro['linha'], principal.digitos(registro['processo']))
        novo = aplicar_status(registro, texto, self.opcoes_execucao(), self.codigos_manuais.get(chave))
        self.status_manuais[chave] = texto
        self.registros[iid] = novo
        self.tabela.set(iid, 'status', texto)
        self.tabela.set(iid, 'codigo', novo.get('codigo', ''))
        resultado = novo['erro'] or novo.get('resultado') or 'Pronto para as ações selecionadas'
        self.tabela.set(iid, 'resultado', resultado)
        if novo['erro'] or resultado.startswith(('Erro', 'Interrompido')):
            tags = ('erro',)
        elif resultado.startswith('Concluído'):
            tags = ('feito',)
        else:
            tags = ()
        self.tabela.item(iid, tags=tags)
        self.cancelar_edicao_codigo()
        self.atualizar_resumo()
        self.estado.set('STATUS atualizado nesta sessão')
        self.evento('log', 'STATUS editado para o processo ' + novo['processo'])
        return True

    def editar_status(self, event=None):
        if self.executando or not self.salvar_edicao_codigo():
            return 'break'
        if event is not None:
            if self.tabela.identify_region(event.x, event.y) != 'cell' or self.tabela.identify_column(event.x) != '#2':
                return 'break'
            iid = self.tabela.identify_row(event.y)
        else:
            selecionadas = self.tabela.selection()
            iid = self.tabela.focus() or (selecionadas[0] if selecionadas else '')
        if not iid or iid not in self.registros:
            return 'break'
        self.tabela.selection_set(iid)
        self.tabela.focus(iid)
        self.tabela.see(iid)
        self.tabela.update_idletasks()
        caixa = self.tabela.bbox(iid, 'status')
        if not caixa:
            return 'break'
        x, y, largura, altura = caixa
        editor = principal.ttk.Entry(self.tabela)
        editor.insert(0, self.registros[iid].get('status', ''))
        editor.place(x=x, y=y, width=largura, height=altura)
        self.editor_codigo = editor
        self.editor_codigo_iid = iid
        self.editando_status = True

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

    def definir_executando(self, ativo):
        super().definir_executando(ativo)
        if hasattr(self, 'btn_exportar'):
            self.btn_exportar.configure(state='disabled' if ativo else 'normal')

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
principal.Motor = MotorIntegrado
principal.Aplicativo = AplicativoVersao11
if __name__ == '__main__':
    janela = tk.Tk()
    AplicativoVersao11(janela)
    janela.mainloop()
