"""Motor independente SISBAJUD, derivado da v5.0.27.
Dependências: playwright, pypdf. Recebe Page síncrona autenticada em Minutas Pendentes.
Não abre/fecha o navegador, não acessa SAJ. Use apenas em sessão autorizada.
"""
import re, csv, time, base64, os, shutil
from pathlib import Path
if not __package__:
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from datetime import datetime
from collections import defaultdict
URL = 'https://sisbajud.cnj.jus.br/'
INTERVALO_TENTATIVAS_SEGUNDOS = 3
LIMITE_TENTATIVAS = 20
COL_PROCESSO = ('num_proc', 'processo', 'numero_processo', 'numero do processo', 'número do processo')
COL_DOC = ('doc_exec', 'cpf_cnpj', 'cpf/cnpj', 'cpf', 'cnpj', 'documento', 'cpf/cnpj do executado', 'documento do executado', 'documento_executado')
def normalizar_cabecalho(s):
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFKD', s.strip().lower()) if not unicodedata.combining(c)).replace(' ', '_')

def ler_csv(caminho):
    with open(caminho, 'r', encoding='utf-8-sig', newline='') as f:
        amostra = f.read(4096)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(amostra, delimiters=',;\t')
            delimitador = dialect.delimiter
        except csv.Error:
            delimitador = ';' if amostra.count(';') > amostra.count(',') else ','
        leitor = csv.DictReader(f, delimiter=delimitador)
        if not leitor.fieldnames:
            raise ValueError('Planilha sem cabecalho.')
        cols = {normalizar_cabecalho(c): c for c in leitor.fieldnames if c}
        proc_col = next((cols[normalizar_cabecalho(k)] for k in COL_PROCESSO if normalizar_cabecalho(k) in cols), None)
        doc_col = next((cols[normalizar_cabecalho(k)] for k in COL_DOC if normalizar_cabecalho(k) in cols), None)
        if not proc_col or not doc_col:
            raise ValueError('Cabecalhos obrigatorios: processo e cpf_cnpj.')
        registros = []
        for num, row in enumerate(leitor, start=2):
            proc = formatar_cnj((row.get(proc_col) or '').strip()) if (row.get(proc_col) or '').strip() else ''
            doc = re.sub(r'\D', '', (row.get(doc_col) or ''))
            if not proc and not doc:
                continue
            if not proc or len(doc) not in (11, 14):
                raise ValueError(f'Linha {num}: processo vazio ou CPF/CNPJ sem 11/14 digitos.')
            registros.append((proc, doc))
    grupos = defaultdict(set)
    for proc, doc in registros:
        grupos[proc].add(doc)
    elegiveis = [(proc, next(iter(docs))) for proc, docs in grupos.items() if len(docs) == 1]
    multiplos = [(proc, len(docs)) for proc, docs in grupos.items() if len(docs) > 1]
    return elegiveis, multiplos, len(registros)

def botao_adicionar(page, campo):
    caixa = campo.bounding_box()
    if not caixa:
        raise RuntimeError('Campo CPF/CNPJ nao visivel.')
    botoes = page.locator('button.btn-adicionar')
    candidatos = []
    for i in range(botoes.count()):
        botao = botoes.nth(i)
        b = botao.bounding_box()
        if not b or not botao.is_visible():
            continue
        distancia = abs(b['x'] - (caixa['x'] + caixa['width'])) + abs(b['y'] - caixa['y'])
        candidatos.append((distancia, i))
    if not candidatos:
        raise RuntimeError('Botao de adicionar nao localizado.')
    candidatos.sort()
    if candidatos[0][0] > 150:
        raise RuntimeError('Botao de adicionar longe do campo; revisao necessaria.')
    return botoes.nth(candidatos[0][1])

class DocumentoTruncado(RuntimeError):
    pass

class FalhaRegistro(RuntimeError):
    pass

def _abrir_nova_minuta(page, log=print, timeout=15000, cancelar=lambda: False):
    """Espera cooperativa, com identificação contextual do aviso."""
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    prazo = time.monotonic() + timeout / 1000
    titulo = re.compile(r'Ordens de bloqueio sem desdobramento após 5 dias', re.I)
    nova = page.get_by_role('button', name=re.compile(r'^\s*(?:\+|add)?\s*Nova\s*$', re.I))
    while time.monotonic() < prazo:
        if cancelar(): raise RuntimeError('Execução interrompida pelo operador.')
        # O título pode estar em um modal sem role=dialog. Subir até o
        # ancestral mais próximo que contenha os dois botões da pergunta.
        textos = page.get_by_text(titulo, exact=False)
        visiveis = [t for t in textos.all() if t.is_visible()]
        if visiveis:
            alvo = None
            for t in visiveis:
                painel = t.locator('xpath=ancestor-or-self::*[.//button[normalize-space(.)="Não"] and .//button[normalize-space(.)="Sim"]][1]')
                if painel.count() != 1 or not painel.is_visible(): continue
                nao = painel.get_by_role('button', name='Não', exact=True)
                sim = painel.get_by_role('button', name='Sim', exact=True)
                if nao.count() == 1 and sim.count() == 1 and nao.is_visible() and sim.is_visible():
                    alvo = nao
                    break
            if alvo is not None:
                try:
                    alvo.click(timeout=700)
                    log('v5.0.12 | Aviso de desdobramento: clique em Não.')
                    limite = time.monotonic() + 5
                    while time.monotonic() < limite:
                        if cancelar(): raise RuntimeError('Execução interrompida pelo operador.')
                        if not any(t.is_visible() for t in textos.all()):
                            log('v5.0.12 | Aviso fechado e confirmado.')
                            break
                        page.wait_for_timeout(100)
                    else: raise RuntimeError('Aviso não desapareceu após clicar em Não.')
                except PlaywrightTimeout:
                    pass
            page.wait_for_timeout(150)
            continue
        if nova.count() == 1 and nova.is_visible():
            try:
                url_minutas = page.url
                nova.click(timeout=500)
                return url_minutas
            except PlaywrightTimeout:
                pass
        page.wait_for_timeout(150)
    raise RuntimeError('Não foi possível abrir Nova minuta com segurança; confira os avisos da tela.')

def _reiniciar_pesquisa(page, url_minutas, log=print, cancelar=lambda: False):
    from urllib.parse import urlsplit
    atual, destino = urlsplit(page.url), urlsplit(url_minutas)
    if (atual.scheme, atual.netloc) != (destino.scheme, destino.netloc) or destino.scheme != 'https' or destino.hostname != 'sisbajud.cnj.jus.br' or '/minuta/cadastrar' in destino.path:
        raise RecuperacaoInsegura('Endereço de retorno às Minutas Pendentes não confirmado.')
    if cancelar(): raise RuntimeError('Execução interrompida pelo operador.')
    log('Recuperação: retornando às Minutas Pendentes, independentemente da tabela anterior.')
    page.goto(url_minutas, wait_until='domcontentloaded', timeout=30000)
    _abrir_nova_minuta(page, log, cancelar=cancelar)
    page.wait_for_url('**/minuta/cadastrar**', timeout=15000)
    campo = page.get_by_placeholder('CPF/CNPJ do réu/executado', exact=True)
    aguardar_cancelavel(lambda t:campo.wait_for(state='visible',timeout=t),cancelar,15000)
    linhas = page.locator('table, mat-table, [role="table"]').first.locator('tr.mat-row, mat-row')
    # Validar somente a nova minuta, após a navegação.
    for _ in range(5):
        if cancelar(): raise RuntimeError('Execução interrompida pelo operador.')
        if linhas.count() or campo.input_value().strip():
            raise RecuperacaoInsegura('Nova pesquisa não está vazia; recuperação cancelada.')
        page.wait_for_timeout(200)
    log('Recuperação concluída: nova minuta vazia, pronta para consulta.')


def documento_consulta(documento):
    """CPF integral; CNPJ somente raiz. Nunca converte para inteiro."""
    if not isinstance(documento, str):
        raise ValueError('Documento deve ser texto para preservar zeros à esquerda.')
    digitos = re.sub(r'[.\-/\s]', '', documento)
    if not re.fullmatch(r'[0-9]{8}|[0-9]{11}|[0-9]{14}', digitos):
        raise ValueError('Documento inválido: esperado CPF, CNPJ ou raiz de CNPJ.')
    return digitos[:8] if len(digitos) == 14 else digitos


def certidao_corresponde(texto, documento):
    """Aceita raiz isolada ou CNPJ completo com a mesma raiz; CPF integral."""
    alvo = documento_consulta(documento)
    if not re.search(r'impossibilidade\s+de\s+protocolo', texto, re.I):
        return False
    # Não concatenar números de campos distintos do PDF.
    padroes = (r'(?<![0-9])[0-9]{2}\s*\.\s*[0-9]{3}\s*\.\s*[0-9]{3}(?:\s*/\s*[0-9]{4}\s*-\s*[0-9]{2})?(?![0-9])',
               r'(?<![0-9])[0-9]{3}\s*\.\s*[0-9]{3}\s*\.\s*[0-9]{3}\s*-\s*[0-9]{2}(?![0-9])',
               r'(?<![0-9])[0-9]{8,14}(?![0-9])')
    for padrao in padroes:
        for m in re.finditer(padrao, texto):
            d = re.sub(r'[^0-9]', '', m.group())
            if len(alvo) == 8 and len(d) in (8, 14) and d[:8] == alvo:
                return True
            if len(alvo) == 11 and d == alvo:
                return True
    return False


class AvisoConsulta(RuntimeError):
    pass


class ConsultaSemResposta(RuntimeError):
    pass


class ErroCadastroRFB(AvisoConsulta):
    pass


class DocumentoInexistente(ErroCadastroRFB):
    pass


class DocumentoInvalido(AvisoConsulta):
    pass


class RecuperacaoInsegura(Exception):
    pass


class ConsultaEsgotada(RuntimeError):
    pass


PADRAO_LIMITE = re.compile(r'excesso de requisi[cç][oõ]es|muitas requisi[cç][oõ]es|too many requests|limite de requisi[cç][oõ]es|\b429\b', re.I)
PAINEIS_AVISO = 'mat-dialog-container, .mat-mdc-dialog-container, [role="alertdialog"], [role="dialog"], .swal2-popup, mat-snack-bar-container, .mat-mdc-snack-bar-container, [role="alert"]'


class LimiteConsultas(AvisoConsulta):
    def __init__(self, espera=0, mensagem='Excesso de requisições'):
        super().__init__(mensagem)
        self.espera = espera


def _normalizar_aviso(texto):
    import unicodedata
    normal = ''.join(c for c in unicodedata.normalize('NFKD', texto.lower()) if not unicodedata.combining(c))
    return re.sub(r'\s+', ' ', normal)


def _situacao_cadastral_informativa(normal):
    """Situação não regular/ativa não impede a consulta de relacionamentos."""
    return bool(
        re.search(r'\b(?:cpf|cnpj|cpnj)\b', normal)
        and re.search(r'\brfb\b|receita\s+federal', normal)
        and re.search(r'\bsituacao\s+cadastral\b', normal)
        and (re.search(r'\bnao\b.{0,120}\b(?:regular|ativ[oa])\b', normal)
             or re.search(r'\b(?:irregular|inativ[oa])\b', normal))
    )


def _erro_aviso(texto):
    normal = _normalizar_aviso(texto)
    if re.search(r'\b(?:cpf|cnpj|cpnj)\b.{0,80}\binvalid[oa]s?\b', normal):
        return DocumentoInvalido('Aviso SISBAJUD: '+texto.strip())
    if (re.search(r'\brfb\b|receita\s+federal', normal)
            and re.search(r'\b(?:cpf|cnpj|cpnj)\b.{0,160}\b(?:inexistentes?|nao\s+existe(?:m)?)\b', normal)):
        return DocumentoInexistente('Aviso SISBAJUD: '+texto.strip())
    if PADRAO_LIMITE.search(texto):
        espera=0
        for n,unidade in re.findall(r'(\d+)\s*(segundos?|minutos?|horas?)',texto,re.I):
            espera=max(espera,int(n)*(3600 if unidade.lower().startswith('hora') else 60 if unidade.lower().startswith('minuto') else 1))
        return LimiteConsultas(espera,texto.strip())
    if _situacao_cadastral_informativa(normal):
        return None
    if re.search(r'\brfb\b|receita\s+federal', normal) and re.search(r'cadastr|base\s+de\s+dados', normal):
        return ErroCadastroRFB('Aviso SISBAJUD: '+texto.strip())
    return AvisoConsulta('Aviso SISBAJUD: '+texto.strip())


def _fechar_avisos_consulta(page,log=print):
    """Dispensa apenas confirmações de aviso; nunca escolhe Sim ou ações de ordem."""
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    for aviso in page.locator(PAINEIS_AVISO).all():
        if not aviso.is_visible():continue
        botoes=aviso.get_by_role('button',name=re.compile(r'^\s*(?:OK|Fechar|Entendi|Close)\s*$',re.I))
        visiveis=[b for b in botoes.all() if b.is_visible() and b.is_enabled()]
        if len(visiveis)==1:
            try:
                visiveis[0].click(timeout=1500)
                log('Aviso de consulta fechado.')
            except PlaywrightTimeout:pass
    # Avisos sem botão seguro desaparecem ao reconstruir a pesquisa, sem aceitar perguntas.


def _esperar_nova_tentativa(page,segundos,cancelar,log=print):
    log(f'Aguardando {segundos:g} segundos antes de repetir o mesmo processo. Parar permanece disponível.')
    fim=time.monotonic()+segundos
    while time.monotonic()<fim:
        if cancelar():raise RuntimeError('Execução interrompida pelo operador.')
        page.wait_for_timeout(min(200,max(1,(fim-time.monotonic())*1000)))
    if cancelar():raise RuntimeError('Execução interrompida pelo operador.')


def consultar(page, documento, log=print, cancelar=lambda: False, url_minutas=None, documento_completo=False):
    """Até 20 tentativas por processo; erros cadastrais não são repetidos."""
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    from urllib.parse import urlsplit
    documento=re.sub(r'\D','',documento) if documento_completo else documento_consulta(documento)
    retorno=url_minutas or URL+'minuta'
    tentativa=0;avisos_nativos=[];reconstruir=False
    def dialogo(d):
        avisos_nativos.append(d.message)
        d.dismiss()  # Cancela confirmações; não aceita ações ou perguntas do sistema.
    page.on('dialog',dialogo)
    try:
        while True:
            if cancelar():raise RuntimeError('Execução interrompida pelo operador.')
            u=urlsplit(page.url)
            if u.scheme!='https' or u.hostname!='sisbajud.cnj.jus.br' or not (u.path.rstrip('/')=='/minuta' or u.path.startswith('/minuta/cadastrar')):
                raise RecuperacaoInsegura('A consulta saiu da rotina Minutas. Confira o login e a aba antes de retomar.')
            tentativa+=1
            try:
                if reconstruir:
                    try:_reiniciar_pesquisa(page,retorno,log,cancelar)
                    except RecuperacaoInsegura:raise
                    except (RuntimeError,PlaywrightTimeout) as falha:
                        if cancelar():raise RuntimeError('Execução interrompida pelo operador.') from falha
                        raise ConsultaSemResposta('Pesquisa ainda indisponível: '+str(falha)) from falha
                    avisos_nativos.clear()
                return _consultar_uma_vez(page,documento,log,cancelar,avisos_nativos,documento_completo=True) if documento_completo else _consultar_uma_vez(page,documento,log,cancelar,avisos_nativos)
            except (ErroCadastroRFB,DocumentoInvalido) as exc:
                if cancelar():raise RuntimeError('Execução interrompida pelo operador.') from exc
                log(f'Consulta não repetida: {exc}. Registrar ocorrência e seguir ao próximo processo.')
                try:_fechar_avisos_consulta(page,log)
                except PlaywrightTimeout:log('Aviso em atualização; a pesquisa será reconstruída para o próximo processo.')
                raise
            except (AvisoConsulta,ConsultaSemResposta,PlaywrightTimeout) as exc:
                if cancelar():raise RuntimeError('Execução interrompida pelo operador.') from exc
                log(f'Tentativa {tentativa}/{LIMITE_TENTATIVAS} sem resultado confirmado: {exc}')
                try:_fechar_avisos_consulta(page,log)
                except PlaywrightTimeout:log('Aviso em atualização; a pesquisa será reconstruída.')
                if tentativa>=LIMITE_TENTATIVAS:
                    raise ConsultaEsgotada(f'Limite de {LIMITE_TENTATIVAS} tentativas atingido sem resultado confirmado. Último erro: {exc}') from exc
                _esperar_nova_tentativa(page,INTERVALO_TENTATIVAS_SEGUNDOS,cancelar,log)
                reconstruir=True
    finally:page.remove_listener('dialog',dialogo)


def _cor_aviso(aviso):
    """Classifica cores computadas do painel e seus elementos de destaque."""
    return aviso.evaluate(r"""el => {
      const cores = new Set();
      const nodes = [el, ...el.querySelectorAll('*')];
      for (const n of nodes) {
        const st = getComputedStyle(n);
        if (st.display === 'none' || st.visibility === 'hidden') continue;
        for (const prop of ['backgroundColor','borderTopColor','borderLeftColor','color','fill','stroke']) {
          if (prop.startsWith('border') && parseFloat(st[prop.replace('Color','Width')]) === 0) continue;
          const m = st[prop]?.match(/^rgba?\(([^)]+)\)$/);
          if (!m) continue;
          const [r,g,b,a=1] = m[1].split(',').map(Number);
          if (a < .2) continue;
          if (r > g+25 && r > b+25) cores.add('vermelho');
          if (b > r+25 && b > g+12) cores.add('azul');
        }
      }
      // Vermelho tem precedência sobre botões/links azuis em caixas de erro.
      return cores.has('vermelho') ? 'vermelho' : cores.has('azul') ? 'azul' : 'desconhecido';
    }""")


def aguardar_cancelavel(operacao, cancelar, timeout=15000):
    """Espera do Playwright em fatias; uma pausa não espera o timeout completo."""
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    limite=time.monotonic()+timeout/1000
    while True:
        if cancelar():raise RuntimeError('Execução interrompida pelo operador.')
        try:
            retorno=operacao(max(1,min(200,int((limite-time.monotonic())*1000))))
            if cancelar():raise RuntimeError('Execução interrompida pelo operador.')
            return retorno
        except PlaywrightTimeout:
            if time.monotonic()>=limite:raise


def abrir_certidao_cancelavel(page, opc, cancelar):
    abas=[]
    def aberta(aba):abas.append(aba)
    page.context.on('page',aberta)
    try:
        if cancelar():raise RuntimeError('Execução interrompida pelo operador.')
        opc.click(timeout=1000)
        limite=time.monotonic()+20
        while not abas:
            if cancelar():raise RuntimeError('Execução interrompida pelo operador.')
            if time.monotonic()>=limite:raise RuntimeError('A certidão não abriu em vinte segundos.')
            page.wait_for_timeout(100)
        if cancelar():raise RuntimeError('Execução interrompida pelo operador.')
        return abas[0]
    except Exception:
        for aba in abas:
            try:aba.close()
            except Exception:pass
        raise
    finally:page.context.remove_listener('page',aberta)


def _consultar_uma_vez(page, documento, log=print, cancelar=lambda: False, avisos_nativos=None, documento_completo=False):
    documento = re.sub(r'\D','',documento) if documento_completo else documento_consulta(documento)
    campo = page.get_by_placeholder('CPF/CNPJ do réu/executado', exact=True)
    aguardar_cancelavel(lambda t:campo.wait_for(state='visible',timeout=t),cancelar,15000)
    # Campos com mascara podem truncar CNPJ quando preenchidos de uma vez.
    # Digita gradualmente e confere os digitos efetivamente aceitos.
    campo.fill('')
    campo.press_sequentially(documento, delay=110,timeout=3000)
    valor_campo = re.sub(r'\D', '', campo.input_value())
    if valor_campo != documento:
        raise DocumentoTruncado(
            'Documento truncado ou alterado pela mascara do SISBAJUD; '
            'nenhuma inclusao foi realizada.'
        )
    if campo.get_attribute('aria-invalid') == 'true':
        raise DocumentoInvalido('SISBAJUD sinalizou CPF/CNPJ inválido; inclusão cancelada.')
    if cancelar():raise RuntimeError('Execução interrompida pelo operador.')
    botao_adicionar(page, campo).click(timeout=1000)
    tabela = page.locator('table, mat-table, [role="table"]').first
    linhas = tabela.locator('tr.mat-row, mat-row')
    limite = time.monotonic() + 30
    informativos = set()
    while True:
        if cancelar(): raise RuntimeError('Execução interrompida pelo operador.')
        while avisos_nativos:
            texto_aviso = avisos_nativos.pop(0)
            erro_aviso = _erro_aviso(texto_aviso)
            if erro_aviso is not None:raise erro_aviso
            if texto_aviso not in informativos:
                log('Aviso cadastral informativo; consulta de relacionamento mantida.')
                informativos.add(texto_aviso)
        avisos = page.locator(PAINEIS_AVISO)
        for aviso in avisos.all():
            if not aviso.is_visible():
                continue
            texto_aviso = aviso.inner_text()
            if not texto_aviso.strip():
                continue
            erro_aviso = _erro_aviso(texto_aviso)
            if isinstance(erro_aviso,(ErroCadastroRFB,DocumentoInvalido,LimiteConsultas)):raise erro_aviso
            cor = 'informativo' if erro_aviso is None else _cor_aviso(aviso)
            if erro_aviso is None or cor == 'azul':
                if texto_aviso not in informativos:
                    log('Aviso cadastral informativo; consulta de relacionamento mantida.' if erro_aviso is None else 'Aviso azul informativo: '+texto_aviso.strip())
                    informativos.add(texto_aviso)
                # Dispensar apenas botão inequívoco de confirmação, se presente.
                botoes = aviso.get_by_role('button', name=re.compile(r'^\s*(OK|Fechar|Entendi|Close)\s*$', re.I))
                visiveis = [b for b in botoes.all() if b.is_visible() and b.is_enabled()]
                if len(visiveis) == 1:
                    visiveis[0].click(timeout=2000)
                continue
            raise erro_aviso
        if linhas.first.is_visible():
            break
        if time.monotonic() >= limite:
            raise ConsultaSemResposta('Tabela de relacionamentos não apareceu no prazo.')
        page.wait_for_timeout(350)
    if linhas.count() != 1:
        raise RuntimeError('Quantidade inesperada de linhas na tabela; nao prosseguir.')
    linha = linhas.first
    celula = linha.locator('td.mat-column-qtdeRelacionamentos')
    aguardar_cancelavel(lambda t:celula.wait_for(state='visible',timeout=t),cancelar,10000)
    texto = celula.locator('button').inner_text().strip()
    if not re.fullmatch(r'\d+', texto):
        raise ConsultaSemResposta('Numero de relacionamentos nao reconhecido.')
    return int(texto), linha

def excluir(page, linha, cancelar=lambda:False):
    if cancelar():raise RuntimeError('Execução interrompida pelo operador.')
    menu = linha.locator('td.mat-column-acoes button')
    if menu.count() != 1:
        raise RuntimeError('Menu Acoes ambiguo.')
    menu.click(timeout=1000)
    opcoes = page.locator('.mat-menu-item').filter(has_text=re.compile(r'^\s*Excluir\s*$'))
    visiveis = [opcoes.nth(i) for i in range(opcoes.count()) if opcoes.nth(i).is_visible()]
    if len(visiveis) != 1:
        raise RuntimeError('Opcao Excluir nao identificada unicamente.')
    if cancelar():raise RuntimeError('Execução interrompida pelo operador.')
    visiveis[0].click(timeout=1000)
    aguardar_cancelavel(lambda t:linha.wait_for(state='detached',timeout=t),cancelar,15000)

def pdf_valido(caminho):
    try:
        if not caminho.is_file() or caminho.suffix.lower() != '.pdf' or caminho.stat().st_size <= 100:
            return False
        with caminho.open('rb') as arquivo:
            return arquivo.read(5) == b'%PDF-'
    except OSError:
        return False


def obter_pdf_blob(aba_origem, aba_pdf):
    """Le os bytes do blob no navegador; nao usa o download temporario do Edge."""
    codigo = r"""async (url) => {
        const resposta = await fetch(url);
        if (!resposta.ok) throw new Error('Falha ao ler blob: HTTP ' + resposta.status);
        const dados = new Uint8Array(await resposta.arrayBuffer());
        if (dados.length < 100 || String.fromCharCode(...dados.slice(0, 5)) !== '%PDF-')
            throw new Error('Conteudo obtido nao e PDF valido');
        // Converte em blocos para evitar limite de argumentos de String.fromCharCode.
        let binario = '';
        for (let i = 0; i < dados.length; i += 8192)
            binario += String.fromCharCode(...dados.subarray(i, i + 8192));
        return btoa(binario);
    }"""
    url = aba_pdf.url
    if not url.startswith('blob:'):
        raise RuntimeError('A nova aba nao possui endereco blob; captura automatica interrompida.')
    erros = []
    # Blob URLs normalmente pertencem a origem do SISBAJUD; tentar na aba
    # original e depois na nova aba, caso o visualizador permita.
    for pagina in (aba_origem, aba_pdf):
        try:
            dados = base64.b64decode(pagina.evaluate(codigo, url), validate=True)
            if len(dados) > 100 and dados.startswith(b'%PDF-'):
                return dados
        except Exception as e:
            erros.append(type(e).__name__)
    raise RuntimeError('Nao foi possivel capturar o blob (' + ', '.join(erros) + ').')

def criar_pasta(base):
    base.mkdir(parents=True, exist_ok=True)
    for i in range(1, 10000):
        p = base / f'Execucao_{i:03d}'
        try:
            p.mkdir(exist_ok=False)
            return p
        except FileExistsError:
            pass
    raise RuntimeError('Limite de pastas de execucao atingido.')

def registrar(writer, arquivo, processo, status, qtd='', detalhe=''):
    writer.writerow([processo, status, qtd, detalhe, datetime.now().isoformat(timespec='seconds')])
    arquivo.flush()
    import os
    os.fsync(arquivo.fileno())


def formatar_cnj(valor):
    if not isinstance(valor, str): raise ValueError('CNJ deve ser texto.')
    from processos import corrigir_processo
    valor = corrigir_processo(valor).strip()
    if not re.fullmatch(r'[0-9]{20}|[0-9]{7}-[0-9]{2}\.[0-9]{4}\.[0-9]\.[0-9]{2}\.[0-9]{4}', valor):
        raise ValueError('Formato CNJ inválido: '+valor)
    d = re.sub(r'\D', '', valor)
    return f'{d[:7]}-{d[7:9]}.{d[9:13]}.{d[13]}.{d[14:16]}.{d[16:]}'


def caminho_certidao(pasta, processo, *, parcial=False):
    """O nome final é sempre o CNJ formatado, sem prefixo do navegador."""
    nome = formatar_cnj(processo)
    return Path(pasta) / (nome + ('.parcial.pdf' if parcial else '.pdf'))


def nome_historico_certidao_compativel(pdf, processo):
    # Aceita a certidão de versão antiga na importação, conservando seu original.
    import unicodedata
    nome = ''.join(c for c in unicodedata.normalize('NFD', Path(pdf).stem)
                   if unicodedata.category(c) != 'Mn')
    nome = re.sub(r'^CERTIDAO_', '', nome, flags=re.I)
    try:
        return formatar_cnj(nome) == formatar_cnj(processo)
    except ValueError:
        return False


def validar_certidao(pdf, doc):
    from pypdf import PdfReader
    if not pdf_valido(pdf): raise ValueError('PDF inválido.')
    texto = ' '.join(x.extract_text() or '' for x in PdfReader(str(pdf)).pages)
    if not certidao_corresponde(texto, doc): raise ValueError('Certidão exige conferência manual.')


def _csv_atomico(path, header, rows):
    tmp = path.with_suffix('.tmp')
    with tmp.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter=';'); w.writerow(header); w.writerows(rows)
        f.flush(); os.fsync(f.fileno())
    tmp.replace(path)


def _xlsx_atomico(path, header, rows):
    from openpyxl import Workbook
    from openpyxl.cell import WriteOnlyCell
    from openpyxl.styles import Font, PatternFill
    path = Path(path); tmp = path.with_name(path.stem+'.tmp.xlsx')
    wb = Workbook(write_only=True); ws = wb.create_sheet('Relatório')
    ws.freeze_panes='A2'
    for i,nome in enumerate(header,1):
        from openpyxl.utils import get_column_letter
        ws.column_dimensions[get_column_letter(i)].width = 70 if nome == 'DETALHE' else 30
    cells=[]
    for value in header:
        cell=WriteOnlyCell(ws,value=str(value));cell.data_type='s';cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='0B3B70');cells.append(cell)
    ws.append(cells)
    for row in rows:
        cells=[]
        for value in row:
            cell=WriteOnlyCell(ws,value='' if value is None else str(value));cell.data_type='s';cell.number_format='@';cells.append(cell)
        ws.append(cells)
    try:
        wb.save(tmp);wb.close()
        with tmp.open('rb') as f:os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        wb.close()
        if tmp.exists():tmp.unlink()


def ler_relatorio(path):
    if Path(path).suffix.lower()=='.xlsx':
        from openpyxl import load_workbook
        wb=load_workbook(path,read_only=True,data_only=True)
        try:
            if 'Detalhes' in wb.sheetnames:
                linhas=wb['Detalhes'].iter_rows(values_only=True);next(linhas,None)
                campos=['PROCESSO','DOCUMENTO','STATUS','RELACIONAMENTOS','DETALHE','DATA_HORA']
                return campos,[dict(zip(campos,('' if v is None else str(v) for v in linha[1:7]))) for linha in linhas]
            linhas=wb.active.iter_rows(values_only=True);campos=[str(v or '') for v in next(linhas,())]
            return campos,[dict(zip(campos,('' if v is None else str(v) for v in linha))) for linha in linhas]
        finally:wb.close()
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        leitor=csv.DictReader(f,delimiter=';');return leitor.fieldnames,list(leitor)


def executar_consultas(page, origem, pasta_base, *, historicos=(), log=print,
                       cancelar=lambda: False, progresso=lambda dados: None, ao_salvar=lambda pasta, resultados: None,
                       armazenamento=None, pasta_execucao=None, conferir_nome=None, somente_nome=False):
    """Executa lote sequencial. Retorna caminhos, contadores e motivo de parada.
    historicos: relatórios RESULTADO_GERAL.xlsx deste core ou relatorio_execucao.csv
    da v5.0.27, provenientes do mesmo lote e conferidos pelo operador.
    """
    elegiveis, multiplos, _ = ler_csv(origem)
    todos = dict(elegiveis)
    pasta = Path(pasta_execucao) if pasta_execucao else criar_pasta(Path(pasta_base))
    geral = pasta/'RESULTADO_TOTAL.xlsx'; negativos = pasta/'RESULTADO_SEM RELACIONAMENTO.xlsx'
    resultados = {c: ['PENDENTE', '', '', ''] for c in todos}
    resultados.update({c: ['MULTIPLOS_EXECUTADOS', '', str(n), ''] for c,n in multiplos})
    from collections import Counter
    status_contagens = Counter(r[0] for r in resultados.values())
    def salvar():
        _xlsx_atomico(geral, ['PROCESSO','STATUS','RELACIONAMENTOS','DETALHE','DATA_HORA','DOCUMENTO'],
                     ([c,*r,todos.get(c,'')] for c,r in resultados.items()))
        _xlsx_atomico(negativos, ['PROCESSO','STATUS'],
                     ([c,r[0]] for c,r in resultados.items() if r[0]=='SEM RELACIONAMENTO'))
        _xlsx_atomico(pasta/'RESULTADO_COM RELACIONAMENTO.xlsx', ['PROCESSO','STATUS','RELACIONAMENTOS','DETALHE','DATA_HORA','DOCUMENTO'],
                     ([c,*r,todos.get(c,'')] for c,r in resultados.items() if r[0]=='COM RELACIONAMENTO'))
        ao_salvar(pasta, {c:list(r) for c,r in resultados.items()})
    def contadores():
        a=status_contagens['SEM RELACIONAMENTO']; b=status_contagens['COM RELACIONAMENTO']
        return dict(total=len(resultados), pesquisados=a+b+status_contagens['NOME VALIDADO']+status_contagens['NOME DIVERGENTE'], sem_relacionamento=a, com_relacionamento=b)
    def registrar_resultado(c, status, qtd='', detalhe=''):
        anterior=resultados[c]
        status_contagens[resultados[c][0]] -= 1
        resultados[c]=[status,qtd,detalhe,datetime.now().isoformat(timespec='seconds')]
        status_contagens[status] += 1
        if armazenamento is None:salvar()
        else:
            try:armazenamento.registrar(c,resultados[c])
            except FalhaRegistro:
                resultados[c]=anterior
                status_contagens[status]-=1;status_contagens[anterior[0]]+=1
                raise
        progresso(contadores())
    def nome_apos_relacionamento(c,doc,url_minutas):
        try:
            if cancelar():raise RuntimeError('Consulta pausada pelo operador.')
            _,linha_nome=consultar(page,doc,lambda t:log(c+' | Nome | '+t),cancelar,url_minutas,documento_completo=True)
            conferir_nome(c,doc)
            excluir(page,linha_nome,cancelar)
            if cancelar():raise RuntimeError('Consulta pausada pelo operador.')
        except Exception as exc:
            if cancelar():raise
            for r in armazenamento.indice.get(c,[]):
                r.update(resultado_nome='CONFERÊNCIA NÃO REALIZADA',erro_nome=str(exc))
            log(c+' | Nome: conferência não realizada | '+str(exc))
            # Mesmas regras de recuperação da consulta de relacionamento.
            _reiniciar_pesquisa(page,url_minutas,log,cancelar)
        armazenamento.registrar(c,resultados[c])
    def pausado():return getattr(getattr(cancelar,'__self__',None),'motivo','')=='PAUSA'
    motivo='CONCLUIDO'
    if armazenamento is None:salvar()
    else:armazenamento.iniciar(pasta,resultados,todos)
    try:
        for arquivo in historicos:
            if cancelar():motivo='INTERROMPIDO';break
            for linha in ler_relatorio(arquivo)[1]:
                if cancelar():motivo='INTERROMPIDO';break
                r={k.lower():v for k,v in linha.items()}; c=formatar_cnj(r['processo'])
                status={'CERTIDAO_SALVA':'SEM RELACIONAMENTO','COM_RELACIONAMENTOS':'COM RELACIONAMENTO'}.get(r['status'],r['status'])
                if c not in todos or status not in ('SEM RELACIONAMENTO','COM RELACIONAMENTO','NOME VALIDADO','NOME DIVERGENTE'): continue
                if r.get('documento') and re.sub(r'\D','',r['documento']) != todos[c]:
                    raise ValueError('Documento do histórico difere da planilha: '+c)
                q=int(r['relacionamentos'])
                if q<0 or (status in ('SEM RELACIONAMENTO','COM RELACIONAMENTO') and (q==0)!=(status=='SEM RELACIONAMENTO')): raise ValueError('Histórico inconsistente: '+c)
                anterior=resultados[c]
                if anterior[0]!='PENDENTE' and (anterior[0]!=status or anterior[1]!=q): raise ValueError('Históricos conflitantes: '+c)
                detalhe=''
                if q==0 and status=='SEM RELACIONAMENTO':
                    pdf=Path(r['detalhe']); validar_certidao(pdf,todos[c])
                    if not nome_historico_certidao_compativel(pdf,c): raise ValueError('Nome histórico incompatível: '+c)
                    final=caminho_certidao(pasta,c)
                    if final.exists() and final.read_bytes()!=pdf.read_bytes(): raise ValueError('Certidões históricas conflitantes: '+c)
                    if not final.exists(): shutil.copyfile(pdf,final)
                    detalhe=str(final.resolve())
                registrar_resultado(c,status,q,detalhe)
        pendentes=[(c,d) for c,d in todos.items() if resultados[c][0]=='PENDENTE' or conferir_nome and not somente_nome and any(r.get('resultado_nome') not in ('NOME VALIDADO','NOME DIVERGENTE') for r in armazenamento.indice.get(c,[]))]
        if pendentes and not cancelar():
            url_minutas=_abrir_nova_minuta(page,log,timeout=180000,cancelar=cancelar)
            aguardar_cancelavel(lambda t:page.wait_for_url('**/minuta/cadastrar**',timeout=t),cancelar,15000)
            for c,doc in pendentes:
                gancho=getattr(getattr(cancelar,'__self__',None),'antes_processo',None)
                if gancho:gancho(c)
                if cancelar(): motivo='PAUSADO' if pausado() else 'INTERROMPIDO'; break
                qtd=''; aba=None; tmp=None
                try:
                    if conferir_nome and not somente_nome and resultados[c][0] in ('COM RELACIONAMENTO','SEM RELACIONAMENTO'):
                        nome_apos_relacionamento(c,doc,url_minutas);continue
                    campo=page.get_by_placeholder('CPF/CNPJ do réu/executado',exact=True)
                    linhas=page.locator('table, mat-table, [role="table"]').first.locator('tr.mat-row, mat-row')
                    if linhas.count() or campo.input_value().strip(): raise RecuperacaoInsegura('Minuta não está vazia.')
                    log('Consultando '+c)
                    qtd,linha=consultar(page,doc,lambda texto:log(c+' | '+texto),cancelar,url_minutas,**({'documento_completo':True} if somente_nome else {}))
                    if cancelar():raise RuntimeError('Execução interrompida pelo operador.')
                    if somente_nome and conferir_nome:conferir_nome(c,doc)
                    if somente_nome:
                        status=armazenamento.indice[c][0]['resultado_nome']
                        excluir(page,linha,cancelar)
                        if cancelar():raise RuntimeError('Execução interrompida pelo operador.')
                        registrar_resultado(c,status,qtd)
                    elif qtd==0:
                        menu=linha.locator('td.mat-column-acoes button')
                        if menu.count()!=1: raise RuntimeError('Menu Ações ambíguo.')
                        menu.click(timeout=1000)
                        opc=page.locator('.mat-menu-item').filter(has_text=re.compile('Gerar Certid[aã]o de Impossibilidade de Protocolo',re.I))
                        aba=abrir_certidao_cancelavel(page,opc,cancelar)
                        aguardar_cancelavel(lambda t:aba.wait_for_url('blob:**',timeout=t),cancelar,20000)
                        final=caminho_certidao(pasta,c); tmp=caminho_certidao(pasta,c,parcial=True)
                        tmp.write_bytes(obter_pdf_blob(page,aba)); validar_certidao(tmp,doc)
                        aba.close(); aba=None; page.bring_to_front()
                        if cancelar():raise RuntimeError('Execução interrompida pelo operador.')
                        excluir(page,linha,cancelar)
                        if cancelar():raise RuntimeError('Execução interrompida pelo operador.')
                        if final.exists(): raise RuntimeError('PDF já existente.')
                        tmp.replace(final); registrar_resultado(c,'SEM RELACIONAMENTO',0,str(final.resolve()))
                        log('Certidão salva: '+str(final.resolve()))
                    else:
                        excluir(page,linha,cancelar)
                        if cancelar():raise RuntimeError('Execução interrompida pelo operador.')
                        registrar_resultado(c,'COM RELACIONAMENTO',qtd)
                    if conferir_nome and not somente_nome:
                        nome_apos_relacionamento(c,doc,url_minutas)
                except Exception as e:
                    if isinstance(e,FalhaRegistro):raise
                    if aba is not None:
                        try: aba.close()
                        except Exception: pass
                    if tmp is not None: tmp.unlink(missing_ok=True)
                    if conferir_nome and not somente_nome and resultados[c][0] in ('COM RELACIONAMENTO','SEM RELACIONAMENTO'):
                        armazenamento.registrar(c,resultados[c])
                        motivo=('PAUSADO' if pausado() else 'INTERROMPIDO') if cancelar() else 'RECUPERAÇÃO DA CONSULTA DE NOME PENDENTE: '+str(e)
                        break
                    status='ERRO_CADASTRO_RFB' if isinstance(e,ErroCadastroRFB) else 'ERRO NA CONSULTA'
                    if isinstance(e,DocumentoInexistente): status='CPF/CNPJ INEXISTENTE'
                    if isinstance(e,DocumentoInvalido): status='CPF/CNPJ INVÁLIDO'
                    if isinstance(e,ConsultaEsgotada): status='LIMITE DE TENTATIVAS'
                    if isinstance(e,LimiteConsultas): status='LIMITE DE REQUISICOES'
                    if cancelar(): status='PAUSADO' if pausado() else 'INTERROMPIDO'
                    registrar_resultado(c,status,qtd,'Consulta pausada; retomar este processo.' if status=='PAUSADO' else str(e)); log(('PAUSA — ' if status=='PAUSADO' else 'ERRO — ')+c+' | '+str(e))
                    if isinstance(e,(LimiteConsultas,RecuperacaoInsegura)) or cancelar():
                        motivo='INTERROMPIDO: '+str(e); break
                    try:
                        _reiniciar_pesquisa(page,url_minutas,log,cancelar)
                        if conferir_nome and not somente_nome:nome_apos_relacionamento(c,doc,url_minutas)
                    except Exception as rec:
                        motivo='RECUPERACAO INSEGURA: '+str(rec); break
        if cancelar(): motivo='PAUSADO' if pausado() else 'INTERROMPIDO'
    except Exception as e:
        motivo='PAUSADO' if pausado() else 'INTERROMPIDO: '+str(e); log(motivo)
    finally:
        if armazenamento is None:salvar()
        else:armazenamento.finalizar(motivo)
    return dict(pasta=pasta, sem_relacionamento_xlsx=negativos, resultado_geral_xlsx=geral, sem_relacionamento_csv=negativos, resultado_geral_csv=geral,
                com_relacionamento_xlsx=pasta/'RESULTADO_COM RELACIONAMENTO.xlsx', pendentes_xlsx=geral, pendentes_csv=geral, motivo=motivo, **contadores(),
                **(armazenamento.resumo() if armazenamento is not None else {}))
