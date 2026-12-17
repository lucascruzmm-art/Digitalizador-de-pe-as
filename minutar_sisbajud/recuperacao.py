"""Navegação de recuperação sem reenviar Salvar ou Protocolar."""
import re
from urllib.parse import urlsplit
from .controle import verificar,Interrompido,marcar
from .planilha import digits
from .preenchimento import official
from . import rotinas
LISTA='https://sisbajud.cnj.jus.br/minuta'
PROTEGIDOS={'SALVAMENTO_ENVIADO','MINUTA_SALVA','PROTOCOLO_ENVIADO','PROTOCOLO_CONFIRMADO','CONCLUIDO'}

def preparar_lista(page,log,forcar=False):
    verificar();rotinas.official_guard(page,official)
    if not forcar and rotinas.unique_button(page,'Nova') is not None:return
    # Navegar mesmo em /minuta: aplicações SPA podem conservar o cadastro nessa URL.
    log('Recuperação: abrindo lista de minutas e conferindo Nova.')
    page.goto(LISTA,wait_until='domcontentloaded',timeout=12000)
    for _ in range(30):
        verificar();rotinas.official_guard(page,official)
        if rotinas.unique_button(page,'Nova') is not None:return
        page.wait_for_timeout(100)
    raise ValueError('Lista de minutas sem botão Nova disponível após recuperação.')

def confirmar_envio(page,r,estado):
    verificar()
    if not official(page.url):return False
    titulo,botao,proximo=('Dados da Minuta de Bloqueio de Valores','Protocolar','MINUTA_SALVA') if estado=='SALVAMENTO_ENVIADO' else ('Dados da Ordem Judicial de Bloqueio de Valores','Gerar Recibo','PROTOCOLO_CONFIRMADO')
    padrao=r'(?<![0-9])'+r'[.\-/\s]*'.join(map(re.escape,digits(r['values'][1])))+r'(?![0-9])'
    heading=page.get_by_text(titulo,exact=True)
    if sum(h.is_visible() for h in heading.all())==1 and re.search(padrao,page.locator('body').inner_text()) and rotinas.unique_button(page,botao) is not None:
        marcar(proximo,page);return True
    return False

def _recuperar_envio(page,r,estado,log):
    # Apenas leituras e uma reabertura do detalhamento já identificado.
    for _ in range(8):
        verificar()
        if confirmar_envio(page,r,estado):return True
        page.wait_for_timeout(150)
    url=page.url;path=urlsplit(url).path
    if official(url) and re.fullmatch(r'/(?:minuta|ordem-judicial)/[^/?]+(?:/[^/?]+)?/?',path) and not path.endswith('/cadastrar') and path!='/minuta/cadastrar':
        log('Recuperação: reabrindo detalhamento existente; nenhum comando reenviado.')
        page.goto(url,wait_until='domcontentloaded',timeout=12000)
        for _ in range(8):
            verificar()
            if confirmar_envio(page,r,estado):return True
            page.wait_for_timeout(150)
    return False

def continuar_existente(page,r,diario,report,senha,log):
    estado=diario.obter(r).get('estado')
    if estado=='MINUTA_SALVA':
        url=diario.obter(r).get('url','')
        if not official(url) or not re.fullmatch(r'/minuta/[^/?]+(?:/[^/?]+)?/?',urlsplit(url).path) or urlsplit(url).path=='/minuta/cadastrar':raise ValueError('Endereço da minuta salva não confirmado.')
        page.goto(url,wait_until='domcontentloaded',timeout=12000);verificar()
        if not recuperar_envio(page,r,'SALVAMENTO_ENVIADO',log):raise ValueError('Detalhamento da minuta salva não confirmado; nenhum protocolo reenviado.')
        rotinas.protocol_and_receipt(page,r['values'],official,log,report,senha)
    elif estado=='PROTOCOLO_CONFIRMADO':
        url=diario.obter(r).get('url','')
        if not official(url) or not re.fullmatch(r'/(?:minuta|ordem-judicial)/[^/?]+(?:/[^/?]+)?/?',urlsplit(url).path):raise ValueError('Endereço da ordem confirmada inválido.')
        page.goto(url,wait_until='domcontentloaded',timeout=12000);verificar()
        if not recuperar_envio(page,r,'PROTOCOLO_ENVIADO',log):raise ValueError('Ordem de retomada divergente; nenhum protocolo reenviado.')
        receipt=rotinas.unique_button(page,'Gerar Recibo')
        if receipt is None:raise ValueError('Recibo ainda indisponível; não repetir protocolo.')
        pdf,before=rotinas.capture_pdf(page,r['values'],official,log,receipt,rotinas.destino(r['values'],'Com relacionamento'),True)
        report.registrar(r['values'][1],'confirmacao_enviada');rotinas.close_pdf_tab(page,pdf,before,official,log)
    else:raise ValueError('Estado da ordem não confirmado; não repetir comandos.')
    rotinas.return_to_list(page,official,log,'COM RELACIONAMENTO')


def recuperar_envio(page,r,estado,log):
    try:return _recuperar_envio(page,r,estado,log)
    except Interrompido:raise
    except Exception as exc:
        log('Conferência do comando enviado indisponível: '+type(exc).__name__)
        return False
