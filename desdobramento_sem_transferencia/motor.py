"""Consulta e exportação de ordens. Não seleciona ações bancárias nem salva ordens."""
import base64
import copy
import io
import hashlib
import json
import os
import re
import time
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit
from pypdf import PdfReader
if __package__:
    from .navegador import URL_ORDENS,preparar_pagina,pagina_sisbajud
    from .regras import normalizar,dinheiro,classificar,periodo_valido,validar_filtro_periodo
    from .planilhas import exportar_excel,salvar_estado
else:
    from navegador import URL_ORDENS,preparar_pagina,pagina_sisbajud
    from regras import normalizar,dinheiro,classificar,periodo_valido,validar_filtro_periodo
    from planilhas import exportar_excel,salvar_estado

TABELAS='table, mat-table, [role="table"]'
LINHAS='tbody tr, tr.mat-row, mat-row, [role="row"]'
MOEDA=r'(?:\d{1,3}(?:\.\d{3})+|\d+),\d{2}'

class Interrompido(Exception):pass
class RecuperacaoInsegura(Exception):pass
class LimiteConsultas(Exception):pass
class DadosAindaCarregando(RuntimeError):pass


def conferir_parada(cancelar):
    if cancelar():raise Interrompido('Parada solicitada pelo operador.')


def aguardar(page,funcao,cancelar,mensagem,segundos=30):
    fim=time.monotonic()+segundos
    while time.monotonic()<fim:
        conferir_parada(cancelar)
        valor=funcao()
        if valor:return valor
        page.wait_for_timeout(100)
    raise RuntimeError(mensagem)


def unico(locator,nome):
    alvos=[v for v in locator.all() if v.is_visible()]
    if len(alvos)!=1:raise RuntimeError(f'{nome}: esperava um alvo visível, encontrei {len(alvos)}. Nenhum clique realizado.')
    return locator if locator.count()==1 else alvos[0]


def campo_processo(page):
    for loc in (page.get_by_label(re.compile(r'N[uú]mero do Processo',re.I)),page.get_by_placeholder(re.compile(r'N[uú]mero do Processo',re.I))):
        alvos=[v for v in loc.all() if v.is_visible()]
        if len(alvos)==1:return alvos[0]
        if len(alvos)>1:raise RuntimeError('Mais de um campo Número do Processo.')
    return None


def esperar_unico(page,locator,nome,cancelar,segundos=20):
    def pronto():
        alvos=[x for x in locator.all() if x.is_visible()]
        if len(alvos)>1:raise RuntimeError(nome+': mais de um alvo visível.')
        if len(alvos)==1:return locator if locator.count()==1 else alvos[0]
        return None
    return aguardar(page,pronto,cancelar,nome+' não ficou disponível.',segundos)


def clicar_estavel(page,locator,nome,cancelar,concluido=lambda:False):
    """Reconsulta o DOM durante animações; mantém as verificações de ação do Playwright."""
    from playwright.sync_api import Error
    fim=time.monotonic()+20;anterior=None;desde=time.monotonic();ultimo=''
    while time.monotonic()<fim:
        conferir_parada(cancelar)
        if concluido():return
        alvos=[x for x in locator.all() if x.is_visible()]
        if len(alvos)>1:raise RuntimeError(nome+': mais de um alvo visível.')
        if not alvos:anterior=None;page.wait_for_timeout(100);continue
        alvo=locator if locator.count()==1 else alvos[0]
        try:
            caixa=alvo.bounding_box(timeout=1000)
            animando=alvo.evaluate('(e)=>e.getAnimations({subtree:true}).some(a=>a.playState==="running"||a.playState==="pending")')
            if not caixa or caixa!=anterior or animando:
                anterior=caixa;desde=time.monotonic();page.wait_for_timeout(100);continue
            if time.monotonic()-desde<.35:page.wait_for_timeout(100);continue
            if not habilitado(alvo):raise RuntimeError(nome+' está indisponível.')
            alvo.click(timeout=2000)
            return
        except Error as exc:
            if page.is_closed():raise
            ultimo=str(exc).split('Call log:')[0].strip();anterior=None;desde=time.monotonic()
            page.wait_for_timeout(100)
    raise RuntimeError(nome+' não ficou estável para o clique.'+(' '+ultimo if ultimo else ''))


def fechar_calendario(page,cancelar):
    if page.locator('mat-calendar:visible').count():
        page.keyboard.press('Escape')
        aguardar(page,lambda:page.locator('mat-calendar:visible').count()==0,cancelar,'O calendário anterior não fechou.')


def selecionar_filtros(page,cancelar):
    conferir_parada(cancelar)
    if campo_processo(page) is not None:return
    nome=re.compile(r'^\s*Busca por filtros de pesquisa\s*$',re.I)
    def aba_pronta():
        if campo_processo(page) is not None:return True
        for loc in (page.get_by_role('tab',name=nome),page.get_by_text(nome,exact=True)):
            v=[x for x in loc.all() if x.is_visible()]
            if len(v)>1:raise RuntimeError('Mais de uma aba Busca por filtros de pesquisa.')
            if len(v)==1:return loc if loc.count()==1 else v[0]
        return None
    alvo=aguardar(page,aba_pronta,cancelar,'Aba Busca por filtros de pesquisa não terminou de carregar.')
    if alvo is not True:clicar_estavel(page,alvo,'Aba Busca por filtros de pesquisa',cancelar,lambda:campo_processo(page) is not None)
    aguardar(page,lambda:campo_processo(page),cancelar,'Campo Número do Processo não apareceu.')


def limpar(page,cancelar):
    conferir_parada(cancelar);fechar_calendario(page,cancelar)
    alvo=page.get_by_role('button',name=re.compile(r'^Limpar$',re.I))
    esperar_unico(page,alvo,'Limpar',cancelar)
    clicar_estavel(page,alvo,'Limpar',cancelar)
    selecionar_filtros(page,cancelar)
    aguardar(page,lambda:campo_processo(page) is not None and campo_processo(page).input_value().strip()=='',cancelar,'Limpar não esvaziou o número do processo.')


def tabelas(page):
    return page.locator(TABELAS).evaluate_all(r'''els=>els.map((t,indice)=>({indice,
      cabecalhos:Array.from(t.querySelectorAll('th,mat-header-cell,[role="columnheader"]')).map(x=>x.innerText.trim()),
      linhas:Array.from(t.querySelectorAll('tbody tr,tr.mat-row,mat-row,[role="row"]')).map(r=>Array.from(r.querySelectorAll('td,mat-cell,[role="cell"]')).map(c=>c.innerText.trim())).filter(r=>r.length)
    }))''')


def tabela_ordens(page,processo):
    encontrados=[]
    for t in tabelas(page):
        h=[normalizar(v) for v in t['cabecalhos']]
        ip=next((i for i,v in enumerate(h) if v in ('NUMEROPROTOCOLO','NUMERODOPROTOCOLO','PROTOCOLO')),None)
        ic=next((i for i,v in enumerate(h) if v in ('PROCESSO','NUMERODOPROCESSO')),None)
        it=next((i for i,v in enumerate(h) if v=='SITUACAO'),None)
        if None in (ip,ic,it):continue
        ordens=[]
        for linha in t['linhas']:
            if len(linha)<=max(ip,ic,it):continue
            if re.sub(r'\D','',linha[ic])!=re.sub(r'\D','',processo):
                raise RuntimeError('A tabela contém processo diferente do consultado. Consulta não confirmada.')
            protocolo=linha[ip].strip()
            if not re.fullmatch(r'\d{8,30}',protocolo,flags=re.ASCII):raise RuntimeError('Protocolo não reconhecido: '+protocolo)
            idate=next((i for i,v in enumerate(h) if v.startswith('DATAPROTOCOLAMENTO')),None)
            data_protocolo=linha[idate] if idate is not None and idate<len(linha) else ''
            ordens.append(dict(protocolo=protocolo,situacao=linha[it],data_protocolo=data_protocolo,estado='PENDENTE',classificacao='',pdf=''))
        encontrados.append((t['indice'],ordens))
    if len(encontrados)>1:raise RuntimeError('Mais de uma tabela de ordens encontrada.')
    return encontrados[0] if encontrados else None


def aviso_limite(page):
    avisos=page.locator('[role="alert"],[role="alertdialog"],.swal2-popup,mat-dialog-container')
    for aviso in avisos.all():
        if aviso.is_visible() and re.search(r'limite de requisi|excesso de requisi|muitas requisi|too many requests',aviso.inner_text(),re.I):
            raise LimiteConsultas(aviso.inner_text().strip())


def carregando(page):
    return any(x.is_visible() for x in page.locator('mat-spinner,mat-progress-spinner,mat-progress-bar,[role="progressbar"]').all())



def campo_data(page,nome):
    for loc in (page.get_by_label(re.compile('^Data '+nome+'$',re.I)),page.get_by_placeholder(re.compile('^Data '+nome+'$',re.I))):
        v=[x for x in loc.all() if x.is_visible()]
        if len(v)==1:return v[0]
        if len(v)>1:raise RuntimeError('Campo de data ambíguo: '+nome)
    raise RuntimeError('Campo Data '+nome+' não identificado.')


def selecionar_data(page,nome,data,cancelar,log=lambda t:None):
    """Seleciona ano/mês/dia no datepicker Material; não digita no input."""
    from datetime import datetime
    desejada=datetime.strptime(data,'%d/%m/%Y').date()
    log('Etapa: selecionar Data '+nome+' no calendário: '+data)
    fechar_calendario(page,cancelar)
    campo=campo_data(page,nome);botao=None
    for nivel in range(1,7):
        pai=campo.locator('xpath='+('/'.join(['..']*nivel)))
        loc=pai.locator('mat-datepicker-toggle button,button[aria-label="Abrir calendário"],button[aria-label="Open calendar"]')
        v=[x for x in loc.all() if x.is_visible()]
        if len(v)==1:botao=loc if loc.count()==1 else v[0];break
        if len(v)>1:break
    if botao is None:raise RuntimeError('Ícone de calendário da Data '+nome+' não identificado de forma única.')
    clicar_estavel(page,botao,'Ícone do calendário da Data '+nome,cancelar)
    calendario=page.locator('mat-calendar:visible')
    ident=campo.get_attribute('data-mat-calendar')
    if ident and re.fullmatch(r'[A-Za-z0-9_-]+',ident):calendario=page.locator('mat-calendar[id="'+ident+'"]:visible')
    esperar_unico(page,calendario,'Calendário da Data '+nome,cancelar)
    celulas=calendario.locator('.mat-calendar-body-cell:visible')
    def anos_visiveis():
        return [int(t.strip()) for t in celulas.all_inner_texts() if re.fullmatch(r'\d{4}',t.strip())]
    log('Etapa: selecionar ano '+str(desejada.year)+' da Data '+nome)
    cabecalho=calendario.locator('.mat-calendar-period-button:visible')
    clicar_estavel(page,cabecalho,'Seletor de ano do calendário',cancelar,lambda:bool(anos_visiveis()))
    aguardar(page,lambda:bool(anos_visiveis()),cancelar,'Grade de anos do calendário não abriu.')
    for _ in range(100):
        conferir_parada(cancelar)
        anos=aguardar(page,anos_visiveis,cancelar,'A grade de anos ainda não ficou disponível.')
        alvo=celulas.filter(has_text=re.compile(r'^\s*'+str(desejada.year)+r'\s*$'))
        if desejada.year in anos:
            clicar_estavel(page,alvo,'Ano '+str(desejada.year),cancelar);break
        anterior=desejada.year<min(anos)
        comando=calendario.locator('.mat-calendar-previous-button' if anterior else '.mat-calendar-next-button')
        esperar_unico(page,comando,'Navegação dos anos',cancelar)
        antes=calendario.inner_text();clicar_estavel(page,comando,'Navegação dos anos',cancelar)
        aguardar(page,lambda:calendario.inner_text()!=antes,cancelar,'Calendário não mudou o intervalo de anos.')
    else:raise RuntimeError('Ano não encontrado no calendário.')
    meses=(('JAN','JANEIRO','JANUARY'),('FEV','FEVEREIRO','FEB','FEBRUARY'),('MAR','MARCO','MARCH'),('ABR','ABRIL','APR','APRIL'),('MAI','MAIO','MAY'),('JUN','JUNHO','JUNE'),('JUL','JULHO','JULY'),('AGO','AGOSTO','AUG','AUGUST'),('SET','SETEMBRO','SEP','SEPTEMBER'),('OUT','OUTUBRO','OCT','OCTOBER'),('NOV','NOVEMBRO','NOVEMBER'),('DEZ','DEZEMBRO','DEC','DECEMBER'))
    def mes_alvo():
        textos=[t.strip() for t in celulas.all_inner_texts() if normalizar(t) in meses[desejada.month-1]]
        return celulas.filter(has_text=re.compile(r'^\s*'+re.escape(textos[0])+r'\s*$')) if len(textos)==1 else None
    log('Etapa: selecionar mês '+str(desejada.month)+' da Data '+nome)
    mes=aguardar(page,mes_alvo,cancelar,'Mês não identificado no calendário.')
    clicar_estavel(page,mes,'Mês do calendário',cancelar)
    log('Etapa: selecionar dia '+str(desejada.day)+' da Data '+nome)
    dia=celulas.filter(has_text=re.compile(r'^\s*'+str(desejada.day)+r'\s*$'))
    esperar_unico(page,dia,'Dia do calendário',cancelar)
    clicar_estavel(page,dia,'Dia '+str(desejada.day),cancelar)
    def confirmado():
        valor=campo.input_value().strip()
        for formato in ('%d/%m/%Y','%Y-%m-%d'):
            try:
                if datetime.strptime(valor,formato).date()==desejada:return True
            except ValueError:pass
        return False
    aguardar(page,confirmado,cancelar,'O calendário não preencheu a Data '+nome+' corretamente.')
    log('Data '+nome+' confirmada: '+data)

    aguardar(page,lambda:page.locator('mat-calendar:visible').count()==0,cancelar,'Calendário não fechou após selecionar a data.')

def aplicar_periodo(page,periodo,cancelar,log=lambda t:None):
    validar_filtro_periodo(periodo)
    if not any(periodo):
        # Limpar deve remover também filtros de data de consultas anteriores.
        for nome in ('inicial','final'):
            conferir_parada(cancelar)
            campo=campo_data(page,nome)
            if campo.input_value().strip():
                if not campo.is_editable():raise RuntimeError('Limpar manteve filtro de data não editável; consulta sem período não realizada.')
                campo.fill('',timeout=10000);campo.press('Tab')
        aguardar(page,lambda:all(not campo_data(page,n).input_value().strip() for n in ('inicial','final')),cancelar,'Filtro de data anterior não foi removido.')
        return
    selecionar_data(page,'inicial',periodo[0],cancelar,log)
    selecionar_data(page,'final',periodo[1],cancelar,log)


def conferir_periodo_ordens(ordens,periodo):
    from datetime import datetime
    datas=validar_filtro_periodo(periodo)
    if datas is None:return
    inicio,fim=datas
    for ordem in ordens:
        match=re.search(r'\b(\d{2}/\d{2}/\d{4})\b',ordem.get('data_protocolo',''))
        if not match:raise RuntimeError('Data de protocolamento não identificada na ordem '+ordem['protocolo'])
        valor=datetime.strptime(match.group(1),'%d/%m/%Y').date()
        if not inicio<=valor<=fim:raise RuntimeError('O Sisbajud retornou uma ordem fora do período escolhido: '+ordem['protocolo'])


def consultar(page,processo,cancelar,periodo,log=lambda t:None):
    if not pagina_sisbajud(page.url):raise RecuperacaoInsegura('A página não está na consulta de Ordens Judiciais.')
    selecionar_filtros(page,cancelar);limpar(page,cancelar)
    log('Etapa: pesquisar sem restrição de período' if not any(periodo) else 'Etapa: preencher período do protocolamento')
    aplicar_periodo(page,periodo,cancelar,log)
    campo=campo_processo(page);campo.fill(processo,timeout=10000)
    if re.sub(r'\D','',campo.input_value())!=re.sub(r'\D','',processo):raise RuntimeError('Número do processo truncado ou alterado pelo campo.')
    log('Etapa: consultar o processo '+processo)
    unico(page.get_by_role('button',name=re.compile(r'^Consultar$',re.I)),'Consultar').click(timeout=10000)
    def resposta():
        aviso_limite(page)
        if carregando(page):return None
        t=tabela_ordens(page,processo)
        if t and t[1]:return {'ordens':t[1]}
        texto=page.locator('body').inner_text()
        if re.search(r'nenhum(?:a)? (?:registro|resultado|ordem)|n[aã]o foram encontrad|nenhuma ordem judicial',texto,re.I):return {'ordens':[]}
        return None
    return aguardar(page,resposta,cancelar,'A consulta não apresentou ordens nem confirmação de resultado vazio.')['ordens']


def paginador(page,direcao):
    nomes=r'Pr[oó]xima p[aá]gina|Pr[oó]ximo|Next page' if direcao=='proxima' else r'P[aá]gina anterior|Anterior|Previous page'
    css='.mat-paginator-navigation-next,.mat-mdc-paginator-navigation-next' if direcao=='proxima' else '.mat-paginator-navigation-previous,.mat-mdc-paginator-navigation-previous'
    for loc in (page.locator(css),page.get_by_role('button',name=re.compile(nomes,re.I))):
        visiveis=[v for v in loc.all() if v.is_visible()]
        if len(visiveis)>1:raise RuntimeError('Paginação ambígua.')
        if len(visiveis)==1:return visiveis[0]
    texto=r'^\s*(chevron_right|keyboard_arrow_right|navigate_next)\s*$' if direcao=='proxima' else r'^\s*(chevron_left|keyboard_arrow_left|navigate_before)\s*$'
    loc=page.locator('button').filter(has=page.locator('mat-icon').filter(has_text=re.compile(texto)))
    v=[x for x in loc.all() if x.is_visible()]
    if len(v)>1:raise RuntimeError('Mais de um botão de paginação.')
    return v[0] if v else None


def habilitado(botao):
    return botao is not None and botao.is_enabled() and botao.get_attribute('aria-disabled')!='true' and 'disabled' not in (botao.get_attribute('class') or '')


def trocar_pagina(page,processo,direcao,cancelar):
    botao=paginador(page,direcao)
    if not habilitado(botao):return False
    t=tabela_ordens(page,processo);antes=[o['protocolo'] for o in t[1]] if t else []
    botao.click(timeout=10000)
    def mudou():
        if carregando(page):return False
        atual=tabela_ordens(page,processo)
        return atual and [o['protocolo'] for o in atual[1]]!=antes
    aguardar(page,mudou,cancelar,'A paginação não apresentou outra página.')
    return True


def coletar_ordens(page,processo,primeiras,cancelar):
    ordens=list(primeiras);vistas={o['protocolo'] for o in ordens}
    for _ in range(1000):
        if not trocar_pagina(page,processo,'proxima',cancelar):
            if paginador(page,'proxima') is None:
                texto=page.locator('body').inner_text()
                ranges=re.findall(r'(\d+)\s*[-–]\s*(\d+)\s+de\s+(\d+)',texto,re.I)
                if any(int(fim)<int(total) for _,fim,total in ranges):raise RuntimeError('Há mais resultados, mas o botão da próxima página não foi identificado.')
            return ordens
        t=tabela_ordens(page,processo)
        for o in t[1]:
            if o['protocolo'] in vistas:raise RuntimeError('Paginação repetiu um protocolo; listagem incompleta.')
            vistas.add(o['protocolo']);ordens.append(o)
    raise RuntimeError('Limite de páginas atingido; listagem incompleta.')


def localizar_ordem(page,processo,protocolo,cancelar):
    for _ in range(1000):
        if not trocar_pagina(page,processo,'anterior',cancelar):break
    else:raise RuntimeError('Não foi possível voltar à primeira página da lista.')
    for _ in range(1000):
        conferir_parada(cancelar);t=tabela_ordens(page,processo)
        if t:
            o=next((o for o in t[1] if o['protocolo']==protocolo),None)
            if o:
                tabela=page.locator(TABELAS).nth(t[0])
                celula=page.locator('td,mat-cell,[role="cell"]').filter(has_text=re.compile(r'^\s*'+re.escape(protocolo)+r'\s*$'))
                linha=unico(tabela.locator(LINHAS).filter(has=celula),'Linha do protocolo '+protocolo)
                return linha,o['situacao']
        if not trocar_pagina(page,processo,'proxima',cancelar):break
    raise RuntimeError('Protocolo não encontrado após retornar à lista: '+protocolo)


def ler_identidade(page):
    """Extrai valores associados aos rótulos, inclusive inputs que inner_text não lê."""
    bruto=page.evaluate(r'''()=>{
      const norm=s=>(s||'').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toUpperCase().replace(/[^A-Z0-9]/g,'');
      const valores=[];
      for(const el of document.querySelectorAll('input,textarea')){
        if(!el.getClientRects().length||getComputedStyle(el).visibility==='hidden')continue;
        const nomes=[el.getAttribute('aria-label'),el.getAttribute('placeholder'),el.name,el.id,...Array.from(el.labels||[]).map(x=>x.innerText)];
        for(const n of nomes){const nome=norm(n);if(['NUMERODOPROCESSO','NUMEROPROCESSO','NUMERODOPROTOCOLO','NUMEROPROTOCOLO'].includes(nome))valores.push({nome,valor:el.value||''});}
      }
      return {texto:document.body.innerText,valores};
    }''')
    texto=normalizar(bruto['texto'])
    processos=set(re.findall(r'NUMERO(?:DO)?PROCESSO([0-9]{20})(?![0-9])',texto))
    protocolos=set(re.findall(r'NUMERO(?:DO)?PROTOCOLO([0-9]{8,30})(?![0-9])',texto))
    for campo in bruto['valores']:
        valor=normalizar(campo['valor'])
        if campo['nome'] in ('NUMERODOPROCESSO','NUMEROPROCESSO') and re.fullmatch(r'[0-9]{20}',valor):processos.add(valor)
        if campo['nome'] in ('NUMERODOPROTOCOLO','NUMEROPROTOCOLO') and re.fullmatch(r'[0-9]{8,30}',valor):protocolos.add(valor)
    return dict(processos=sorted(processos),protocolos=sorted(protocolos))


def conferir_identidade(page,processo,protocolo):
    identidade=ler_identidade(page)
    if identidade['processos']!=[normalizar(processo)]:
        raise RuntimeError('Número do processo não confirmado no detalhamento. Esperado: '+processo+'; lido: '+(', '.join(identidade['processos']) or 'ainda não disponível')+'.')
    if identidade['protocolos']!=[str(protocolo)]:
        raise RuntimeError('Protocolo não confirmado no detalhamento. Esperado: '+str(protocolo)+'; lido: '+(', '.join(identidade['protocolos']) or 'ainda não disponível')+'.')
    return True


def aguardar_identidade(page,processo,protocolo,cancelar,segundos=30):
    fim=time.monotonic()+segundos;desde=None;ultimo='Dados de identificação ainda indisponíveis.'
    while time.monotonic()<fim:
        conferir_parada(cancelar);aviso_limite(page)
        try:
            conferir_identidade(page,processo,protocolo)
            if desde is None:desde=time.monotonic()
            if time.monotonic()-desde>=.3:return True
        except RuntimeError as exc:ultimo=str(exc);desde=None
        page.wait_for_timeout(100)
    raise RuntimeError('A identificação do detalhamento não foi confirmada em '+str(segundos)+' segundos. '+ultimo)


def abrir_ordem(page,processo,ordem,cancelar,log=lambda t:None):
    linha,situacao=localizar_ordem(page,processo,ordem['protocolo'],cancelar)
    ordem['situacao']=situacao
    if normalizar(situacao)!='RESPONDIDA':return False
    menu=linha.get_by_role('button',name=re.compile(r'a[cç][oõ]es|mais|more',re.I))
    v=[x for x in menu.all() if x.is_visible()]
    if not v:
        # Coluna Ações é a última coluna; nunca escolher botões de outra ordem.
        menu=linha.locator('td,mat-cell,[role="cell"]').last.locator('button')
    unico(menu,'Menu Ações da ordem').click(timeout=10000)
    alvo=page.get_by_role('menuitem',name=re.compile(r'^Detalhar$',re.I))
    if not alvo.count():alvo=page.get_by_text('Detalhar',exact=True)
    unico(alvo,'Detalhar').click(timeout=10000)
    page.wait_for_url(re.compile(r'^https://sisbajud\.cnj\.jus\.br/ordem-judicial/[^/]+/desdobrar/?(?:\?.*)?$'),timeout=20000)
    log('Etapa: aguardar processo e protocolo no detalhamento da ordem '+ordem['protocolo'])
    aguardar_identidade(page,processo,ordem['protocolo'],cancelar);return True


def reconsultar_para_ordem(page,processo,ordem,periodo,cancelar,log=lambda t:None):
    """Cada ordem seguinte começa com página e consulta reconstruídas do zero."""
    conferir_parada(cancelar)
    u=urlsplit(page.url)
    if u.scheme!='https' or u.hostname!='sisbajud.cnj.jus.br' or not (pagina_sisbajud(page.url) or re.fullmatch(r'/ordem-judicial/[^/]+/desdobrar/?',u.path)):
        raise RecuperacaoInsegura('A aba saiu da rotina Ordens Judiciais; confira a sessão antes de reconsultar.')
    log('Etapa: nova consulta independente do processo '+processo+' para a ordem '+ordem['protocolo'])
    page.goto(URL_ORDENS,wait_until='domcontentloaded',timeout=30000)
    if not pagina_sisbajud(page.url):raise RecuperacaoInsegura('Não foi possível reabrir Ordens Judiciais. Confira o login.')
    primeiras=consultar(page,processo,cancelar,periodo,log)
    novas=coletar_ordens(page,processo,primeiras,cancelar)
    conferir_periodo_ordens(novas,periodo)
    alvos=[o for o in novas if o['protocolo']==ordem['protocolo']]
    if len(alvos)!=1:raise RuntimeError('O protocolo '+ordem['protocolo']+' não foi encontrado de forma única na nova consulta do mesmo processo/período.')
    ordem['situacao']=alvos[0]['situacao'];ordem['data_protocolo']=alvos[0]['data_protocolo']
    log('Nova consulta confirmada. Próxima ordem: '+ordem['protocolo'])


def valores_divida(page):
    valores=[]
    for t in tabelas(page):
        h=[normalizar(v) for v in t['cabecalhos']]
        if 'VALOR' not in h:continue
        ic=h.index('VALOR');it=h.index('TIPODEORDEM') if 'TIPODEORDEM' in h else None
        if it is None:continue
        for linha in t['linhas']:
            if len(linha)<=max(ic,it):continue
            if normalizar(linha[it])!='BLOQUEIODEVALORES':continue
            valores.append(dinheiro(linha[ic]))
    return valores


def ler_valores(page,dividas_adicionais=()):
    texto=page.locator('body').inner_text()
    totais=re.findall(r'Valor bloqueado\s*\(bloqueio original e reitera[cç][oõ]es\)\s*:?\s*(?:R\$\s*)?('+MOEDA+r')',texto,re.I)
    if not totais:raise DadosAindaCarregando('O total Valor bloqueado desta ordem não foi identificado; não será presumido como zero.')
    bloqueado=sum((dinheiro(v) for v in totais),Decimal('0'))
    unicos=set(valores_divida(page))|set(dividas_adicionais)
    if len(unicos)>1:raise RuntimeError('As linhas de bloqueio mostram dívidas diferentes; conferir manualmente.')
    divida=next(iter(unicos),None)
    if bloqueado>=Decimal('150') and divida is None:raise DadosAindaCarregando('O valor da dívida não foi identificado nas linhas de Bloqueio de valores desta ordem.')
    categoria=classificar(bloqueado,divida)
    detalhe='Bloqueio acima da dívida (integral com excesso).' if divida is not None and bloqueado>divida else ''
    return dict(bloqueado=str(bloqueado),divida=str(divida) if divida is not None else '',classificacao=categoria,detalhe=detalhe)


def aguardar_valores(page,cancelar,dividas_adicionais=(),segundos=30):
    anterior=None;desde=time.monotonic();fim=desde+segundos;ultimo='A tela ainda está carregando.'
    while time.monotonic()<fim:
        conferir_parada(cancelar);aviso_limite(page)
        if carregando(page):desde=time.monotonic();page.wait_for_timeout(100);continue
        try:valores=ler_valores(page,dividas_adicionais)
        except DadosAindaCarregando as exc:
            ultimo=str(exc);desde=time.monotonic();page.wait_for_timeout(100);continue
        if valores!=anterior:anterior=valores;desde=time.monotonic()
        elif time.monotonic()-desde>=.6:return valores
        page.wait_for_timeout(100)
    raise DadosAindaCarregando('Valores não ficaram disponíveis e estáveis em '+str(segundos)+' segundos. '+ultimo)


def ler_valores_da_ordem(page,cancelar,log=lambda t:None):
    """Quando necessário, abre apenas painéis de consulta para expor as respostas."""
    try:return aguardar_valores(page,cancelar,segundos=3)
    except DadosAindaCarregando as exc:log('Leitura dos valores: '+str(exc))
    vistas=set();dividas=set(valores_divida(page))
    for _ in range(100):
        conferir_parada(cancelar)
        paineis=page.locator('mat-expansion-panel-header[aria-expanded="false"]:visible,.mat-expansion-panel-header[aria-expanded="false"]:visible')
        escolhido=None
        for i,header in enumerate(paineis.all()):
            chave=header.get_attribute('id') or header.get_attribute('aria-controls') or str(i)+':'+header.inner_text()
            if chave not in vistas:
                vistas.add(chave);escolhido=header
                ident=header.get_attribute('id')
                if ident and re.fullmatch(r'[A-Za-z0-9_-]+',ident):escolhido=page.locator('[id="'+ident+'"]:visible')
                break
        if escolhido is None:break
        log('Etapa: abrir painel de respostas da ordem para conferir os valores')
        clicar_estavel(page,escolhido,'Painel de respostas da ordem',cancelar)
        page.wait_for_timeout(200)
        dividas.update(valores_divida(page))
        try:return aguardar_valores(page,cancelar,dividas,segundos=2)
        except DadosAindaCarregando:continue
    return aguardar_valores(page,cancelar,dividas,segundos=8)


def nome_pdf_ordem(processo,indice):
    return processo+('' if indice==0 else ' ('+str(indice)+')')+'.pdf'


def atualizar_arquivos(registro):
    registro['pdfs']=[o['pdf'] for o in registro.get('ordens',[]) if o.get('pdf')]
    registro['pdf']=' | '.join(registro['pdfs'])


def validar_pdf(dados,processo,protocolo):
    if not dados.startswith(b'%PDF-'):raise RuntimeError('Arquivo recebido não é PDF.')
    with io.BytesIO(dados) as arquivo:
        reader=PdfReader(arquivo)
        if reader.is_encrypted or not reader.pages:raise RuntimeError('PDF vazio ou protegido.')
        texto='\n'.join(p.extract_text() or '' for p in reader.pages)
    n=normalizar(texto)
    # O Sisbajud usa ambos os títulos, inclusive em ordens com desdobramentos anteriores.
    titulos=('DETALHAMENTODAORDEMJUDICIALDEBLOQUEIODEVALORES',
             'DETALHAMENTODAORDEMJUDICIALDEDESDOBRAMENTODEBLOQUEIODEVALORES')
    if not any(titulo in n for titulo in titulos):raise RuntimeError('Título do PDF não corresponde ao detalhamento de bloqueio.')
    if normalizar(processo) not in n or normalizar(protocolo) not in n:raise RuntimeError('PDF não corresponde ao processo/protocolo consultado.')


def preservar_pdf_rejeitado(dados,processo,protocolo,destino,motivo):
    """Guarda evidência fora dos PDFs válidos, sem substituir arquivos anteriores."""
    if not dados.startswith(b'%PDF-'):return None
    pasta=Path(destino).parent/'_diagnostico_pdf'
    pasta.mkdir(parents=True,exist_ok=True)
    digest=hashlib.sha256(dados).hexdigest()
    base=Path(destino).stem
    indice=0
    while True:
        nome=base+('' if indice==0 else '.tentativa'+str(indice+1))+'.pdf'
        arquivo=pasta/nome
        try:
            with arquivo.open('xb') as f:
                f.write(dados);f.flush();os.fsync(f.fileno())
            break
        except FileExistsError:
            if arquivo.read_bytes()==dados:return str(arquivo.resolve())
            indice+=1
    info=dict(estado='REJEITADO — não é resultado concluído',processo_esperado=processo,
              protocolo_esperado=protocolo,motivo=str(motivo),sha256=digest)
    try:
        with io.BytesIO(dados) as conteudo:
            reader=PdfReader(conteudo)
            info['paginas']=len(reader.pages)
            info['inicio_texto_extraido']='\n'.join(p.extract_text() or '' for p in reader.pages)[:4000]
    except Exception as exc:info['erro_extracao']=str(exc)
    try:
        with arquivo.with_suffix('.json').open('x',encoding='utf-8') as f:
            json.dump(info,f,ensure_ascii=False,indent=2)
    except OSError:pass  # O PDF original já está preservado; metadados são auxiliares.
    return str(arquivo.resolve())


def exportar_pdf(page,processo,protocolo,destino,cancelar):
    conferir_parada(cancelar)
    aba=None
    try:
        with page.context.expect_page(timeout=20000) as evento:
            unico(page.get_by_role('button',name=re.compile(r'^Exportar PDF$',re.I)),'Exportar PDF').click(timeout=10000)
        aba=evento.value;aba.wait_for_url('blob:https://sisbajud.cnj.jus.br/**',timeout=20000)
        codigo=r'''async url=>{const r=await fetch(url);if(!r.ok)throw Error('Falha no PDF');const a=new Uint8Array(await r.arrayBuffer());let s='';for(let i=0;i<a.length;i+=8192)s+=String.fromCharCode(...a.subarray(i,i+8192));return btoa(s);}'''
        erros=[];diagnosticos=[];dados=None
        for origem in (page,aba):
            candidato=None
            try:
                candidato=base64.b64decode(origem.evaluate(codigo,aba.url),validate=True)
                validar_pdf(candidato,processo,protocolo);dados=candidato;break
            except Exception as exc:
                erros.append(str(exc))
                if candidato is not None:
                    try:
                        caminho=preservar_pdf_rejeitado(candidato,processo,protocolo,destino,exc)
                        if caminho and caminho not in diagnosticos:diagnosticos.append(caminho)
                    except Exception as falha:
                        erros.append('Não foi possível preservar o PDF rejeitado: '+str(falha))
        if dados is None:
            detalhe=(' | PDF rejeitado preservado para diagnóstico: '+'; '.join(diagnosticos)) if diagnosticos else ''
            raise RuntimeError('PDF não validado: '+' | '.join(erros)+detalhe)
        conferir_parada(cancelar)
        destino=Path(destino);destino.parent.mkdir(parents=True,exist_ok=True)
        if destino.exists():raise RuntimeError('PDF já existente; não será sobrescrito: '+str(destino))
        tmp=destino.with_suffix('.parcial.pdf')
        try:
            with tmp.open('wb') as f:f.write(dados);f.flush();os.fsync(f.fileno())
            os.replace(tmp,destino)
        finally:tmp.unlink(missing_ok=True)
        return str(destino.resolve())
    finally:
        if aba is not None:
            try:aba.close()
            except Exception:pass
        if not page.is_closed():page.bring_to_front()


def consulta_restaurada(page,processo,periodo=None):
    """Lista só é reutilizada quando processo, período e linhas correspondem."""
    if not pagina_sisbajud(page.url):return False
    campo=campo_processo(page)
    if campo is None or normalizar(campo.input_value())!=normalizar(processo):return False
    if periodo is not None:
        from datetime import datetime
        for nome,esperada in zip(('inicial','final'),periodo):
            try:valor=campo_data(page,nome).input_value().strip()
            except RuntimeError:return False
            if not esperada:
                if valor:return False
                continue
            confere=False
            for formato in ('%d/%m/%Y','%Y-%m-%d'):
                try:confere=confere or datetime.strptime(valor,formato).date()==datetime.strptime(esperada,'%d/%m/%Y').date()
                except ValueError:pass
            if not confere:return False
    try:t=tabela_ordens(page,processo)
    except RuntimeError:return False
    return bool(t and t[1])


def voltar(page,processo,cancelar,periodo=None,log=lambda t:None):
    conferir_parada(cancelar)
    u=urlsplit(page.url)
    if u.scheme!='https' or u.hostname!='sisbajud.cnj.jus.br':raise RecuperacaoInsegura('A aba saiu do Sisbajud ao retornar. Confira a sessão.')
    if not pagina_sisbajud(page.url):
        if not re.fullmatch(r'/ordem-judicial/[^/]+/desdobrar/?',u.path):raise RecuperacaoInsegura('Página inesperada no retorno à consulta: '+u.path)
        log('Etapa: voltar do detalhamento para Ordens Judiciais')
        # No Sisbajud, seta e breadcrumb podem ser elementos clicáveis sem role de botão/link.
        opcoes=(
            page.locator('[aria-label="Voltar"],[title="Voltar"],[mattooltip="Voltar"]'),
            page.get_by_role('button',name=re.compile(r'^\s*(Voltar|Voltar (?:para|à|a) (?:lista de )?Ordens Judiciais)\s*$',re.I)),
            page.locator('mat-icon,.material-icons,.material-symbols-outlined').filter(has_text=re.compile(r'^\s*(keyboard_arrow_left|chevron_left|arrow_back|arrow_back_ios|navigate_before)\s*$')),
            page.locator('i.fa-angle-left,i.fa-chevron-left,i.fa-arrow-left,svg[data-icon="angle-left"],svg[data-icon="chevron-left"],svg[data-icon="arrow-left"]'),
            page.get_by_role('link',name=re.compile(r'^\s*Ordens Judiciais\s*$',re.I)),
            page.get_by_text(re.compile(r'^\s*Ordens Judiciais\s*$',re.I),exact=True),
        )
        for alvo in opcoes:
            visiveis=[x for x in alvo.all() if x.is_visible()]
            if len(visiveis)!=1:continue
            escolhido=alvo if alvo.count()==1 else visiveis[0]
            try:
                clicar_estavel(page,escolhido,'Retorno interno a Ordens Judiciais',cancelar,lambda:pagina_sisbajud(page.url))
                aguardar(page,lambda:pagina_sisbajud(page.url),cancelar,'Controle de retorno não abriu a consulta.',segundos=8)
            except Interrompido:raise
            except Exception as exc:log('Retorno pelo controle não confirmado: '+str(exc))
            break
    if pagina_sisbajud(page.url):
        try:
            selecionar_filtros(page,cancelar)
            aguardar(page,lambda:consulta_restaurada(page,processo,periodo),cancelar,'Consulta anterior não foi preservada no retorno.',segundos=4)
            log('Retorno confirmado: consulta do mesmo processo e período.');return
        except Interrompido:raise
        except Exception as exc:log('A consulta anterior precisa ser reconstruída: '+str(exc))
    conferir_parada(cancelar)
    if periodo is None:raise RecuperacaoInsegura('É necessário o período original para reconstruir a consulta.')
    # Navegação apenas à página de consulta conhecida; nenhum controle financeiro é acionado.
    log('Etapa: reconstruir a consulta do mesmo processo e período para continuar')
    try:
        u=urlsplit(page.url)
        if u.scheme!='https' or u.hostname!='sisbajud.cnj.jus.br':raise RuntimeError('Sessão fora do Sisbajud.')
        if not pagina_sisbajud(page.url):page.goto(URL_ORDENS,wait_until='domcontentloaded',timeout=30000)
        if not pagina_sisbajud(page.url):raise RuntimeError('Não retornou à página de Ordens Judiciais. Confira o login.')
        consultar(page,processo,cancelar,periodo,log)
        log('Retorno confirmado após reconstruir a consulta.')
    except (Interrompido,LimiteConsultas):raise
    except Exception as exc:raise RecuperacaoInsegura('Não foi possível restaurar a consulta para seguir: '+str(exc)) from exc


def recuperar(page,cancelar,log):
    conferir_parada(cancelar)
    u=urlsplit(page.url)
    if u.scheme!='https' or u.hostname!='sisbajud.cnj.jus.br':raise RecuperacaoInsegura('A sessão saiu do Sisbajud; confira o login.')
    log('Recuperando a consulta de Ordens Judiciais, sem salvar nem alterar ordens.')
    page.goto(URL_ORDENS,wait_until='domcontentloaded',timeout=30000)
    if not pagina_sisbajud(page.url):raise RecuperacaoInsegura('Não foi possível recuperar a consulta. Confira a sessão.')
    selecionar_filtros(page,cancelar);limpar(page,cancelar)



def criar_pasta(base):
    base=Path(base);base.mkdir(parents=True,exist_ok=True)
    for n in range(1,10000):
        pasta=base/f'Execucao_{n:03}'
        try:pasta.mkdir();return pasta
        except FileExistsError:pass
    raise RuntimeError('Limite de pastas de execução atingido.')


def resumir(registro):
    ordens=registro['ordens'];concluidas=sum(o['estado']=='CONCLUIDO' for o in ordens)
    registro['observacao']='/'.join(o['classificacao'] for o in ordens if o.get('classificacao'))
    problemas=[f"{o['protocolo']}: {o.get('detalhe') or o['situacao']}" for o in ordens if o['estado']!='CONCLUIDO']
    if not ordens:
        registro.update(estado='SEM ORDENS',resultado='Nenhuma ordem encontrada');return
    erro=any(o['estado']=='ERRO' for o in ordens)
    registro['estado']='ERRO' if erro else 'CONCLUIDO' if concluidas==len(ordens) else 'AGUARDANDO'
    texto=f'{concluidas}/{len(ordens)} ordem(ns) concluída(s)'
    registro['resultado']=('Concluído: ' if registro['estado']=='CONCLUIDO' else 'Erro! ' if erro else 'Aguardando: ')+texto+(' | '+' | '.join(problemas) if problemas else '')


def executar_com_pagina(page,registros,pasta_base,*,periodo,processos=None,cancelar=lambda:False,evento=lambda tipo,dados:None):
    validar_filtro_periodo(periodo)
    preparar_pagina(page);page.set_default_timeout(10000)
    dados=copy.deepcopy(registros)
    for r in dados:r.setdefault('pdfs',[r['pdf']] if r.get('pdf') else [])
    escolhidos=set(processos) if processos is not None else {r['processo'] for r in dados}
    lista=list(dict.fromkeys(r['processo'] for r in dados if r['processo'] in escolhidos))
    if not lista:raise ValueError('Selecione pelo menos um processo.')
    pasta=criar_pasta(pasta_base);evento('pasta',str(pasta.resolve()));motivo='CONCLUIDO';pesquisados=0
    def etapa(texto):evento('log',texto);evento('fase',texto)
    def salvar():
        exportar_excel(pasta/'RESULTADO.xlsx',dados);salvar_estado(pasta/'estado_execucao.json',dados);evento('linhas',copy.deepcopy(dados))
    def atualizar(processo,reg):
        for r in dados:
            if r['processo']==processo and r is not reg:r.update({k:copy.deepcopy(v) for k,v in reg.items() if k!='linha'})
        salvar()
    salvar_estado(pasta/'PARAMETROS.json',dict(data_inicial=periodo[0],data_final=periodo[1],limite_irrisorio='150.00',versao='0.1.7'))
    exportar_excel(pasta/'ENTRADA_CONSULTADA.xlsx',[r for r in dados if r['processo'] in escolhidos]);salvar()
    em_processo=False
    try:
        for processo in lista:
            gancho=getattr(getattr(cancelar,'__self__',None),'antes_processo',None)
            if gancho:gancho(processo)
            conferir_parada(cancelar);reg=next(r for r in dados if r['processo']==processo)
            em_processo=True
            reg.update(observacao='',ordens=[],pdf='',pdfs=[],estado='EM EXECUCAO',resultado='Consultando ordens...',data_hora=datetime.now().isoformat(timespec='seconds'),data_inicial=periodo[0],data_final=periodo[1]);atualizar(processo,reg)
            evento('log','Consultando '+processo)
            try:
                primeiras=consultar(page,processo,cancelar,periodo,etapa);ordens=coletar_ordens(page,processo,primeiras,cancelar)
                conferir_periodo_ordens(ordens,periodo)
                reg['ordens']=ordens;atualizar(processo,reg)
                for indice_ordem,ordem in enumerate(ordens):
                    ordem['sequencia']=indice_ordem+1
                    ordem['arquivo']=nome_pdf_ordem(processo,indice_ordem)
                    conferir_parada(cancelar)
                    if normalizar(ordem['situacao'])!='RESPONDIDA':
                        ordem.update(estado='AGUARDANDO',detalhe=ordem['situacao']);resumir(reg);atualizar(processo,reg);continue
                    try:
                        if indice_ordem>0:reconsultar_para_ordem(page,processo,ordem,periodo,cancelar,etapa)
                        if not abrir_ordem(page,processo,ordem,cancelar,etapa):
                            ordem.update(estado='AGUARDANDO',detalhe=ordem['situacao'])
                        else:
                            destino=pasta/ordem['arquivo']
                            etapa('Etapa: exportar e salvar PDF da ordem '+str(indice_ordem+1)+'/'+str(len(ordens))+' — '+ordem['protocolo'])
                            ordem['pdf']=exportar_pdf(page,processo,ordem['protocolo'],destino,cancelar);ordem['estado']='PDF SALVO'
                            atualizar_arquivos(reg);atualizar(processo,reg)
                            etapa('PDF da ordem salvo e validado: '+ordem['pdf'])
                            etapa('Etapa: ler valores do bloqueio da ordem '+ordem['protocolo'])
                            ordem.update(ler_valores_da_ordem(page,cancelar,etapa));ordem['estado']='CONCLUIDO'
                            resumir(reg);atualizar(processo,reg)
                            voltar(page,processo,cancelar,periodo,etapa)
                    except (Interrompido,LimiteConsultas,RecuperacaoInsegura):raise
                    except Exception as exc:
                        ordem.update(estado='ERRO',detalhe=('PDF salvo; classificação/etapa pendente: ' if ordem.get('pdf') else '')+str(exc));atualizar_arquivos(reg);evento('log','Erro na ordem '+ordem['protocolo']+': '+str(exc))
                        recuperar(page,cancelar,lambda t:evento('log',t))
                        consultar(page,processo,cancelar,periodo,etapa)
                    resumir(reg);atualizar(processo,reg)
                atualizar_arquivos(reg)
                resumir(reg);atualizar(processo,reg)
                limpar(page,cancelar)
            except (Interrompido,LimiteConsultas,RecuperacaoInsegura):raise
            except Exception as exc:
                reg.update(estado='ERRO',resultado='Erro! '+str(exc));atualizar(processo,reg);evento('log',reg['resultado'])
                try:recuperar(page,cancelar,lambda t:evento('log',t))
                except Exception as rec:raise RecuperacaoInsegura(str(rec)) from rec
            pesquisados+=1;em_processo=False;evento('progresso',dict(pesquisados=pesquisados,total=len(lista)))
    except (Interrompido,LimiteConsultas,RecuperacaoInsegura) as exc:
        if 'reg' in locals() and em_processo and reg['estado'] not in ('CONCLUIDO','SEM ORDENS'):
            reg.update(estado='PAUSADO' if getattr(getattr(cancelar,'__self__',None),'motivo','')=='PAUSA' else 'INTERROMPIDO' if isinstance(exc,Interrompido) else 'ERRO',resultado='Interrompido: '+str(exc))
            atualizar(processo,reg)
        motivo=('PAUSADO: ' if getattr(getattr(cancelar,'__self__',None),'motivo','')=='PAUSA' else 'INTERROMPIDO: ')+str(exc);evento('log',motivo)
        for r in dados:
            if r['estado']=='EM EXECUCAO':r.update(estado='INTERROMPIDO',resultado=motivo)
    finally:salvar()
    estados={r['processo']:r['estado'] for r in dados if r['processo'] in escolhidos}
    resumo=dict(concluidos=sum(v=='CONCLUIDO' for v in estados.values()),erros=sum(v=='ERRO' for v in estados.values()),aguardando=sum(v=='AGUARDANDO' for v in estados.values()),sem_ordens=sum(v=='SEM ORDENS' for v in estados.values()))
    if motivo=='CONCLUIDO' and resumo['erros']:motivo='FINALIZADO COM ERROS'
    elif motivo=='CONCLUIDO' and resumo['aguardando']:motivo='FINALIZADO COM PENDENCIAS'
    return dict(resumo=resumo,pasta=pasta,resultado_excel=pasta/'RESULTADO.xlsx',motivo=motivo,total=len(lista),pesquisados=pesquisados)
