"""Consulta e exportação de ordens. Não seleciona ações bancárias nem salva ordens."""
import base64
import copy
import io
import os
import re
import time
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit
from pypdf import PdfReader,PdfWriter
from navegador import URL_ORDENS,preparar_pagina,pagina_sisbajud
from regras import normalizar,dinheiro,classificar,periodo_valido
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
    return alvos[0]


def campo_processo(page):
    for loc in (page.get_by_label(re.compile(r'N[uú]mero do Processo',re.I)),page.get_by_placeholder(re.compile(r'N[uú]mero do Processo',re.I))):
        alvos=[v for v in loc.all() if v.is_visible()]
        if len(alvos)==1:return alvos[0]
        if len(alvos)>1:raise RuntimeError('Mais de um campo Número do Processo.')
    return None


def selecionar_filtros(page,cancelar):
    conferir_parada(cancelar)
    if campo_processo(page) is not None:return
    nome=re.compile(r'^Busca por filtros de pesquisa$',re.I)
    alvos=page.get_by_role('tab',name=nome)
    if not alvos.count():alvos=page.get_by_text(nome,exact=True)
    unico(alvos,'Aba Busca por filtros de pesquisa').click(timeout=10000)
    aguardar(page,lambda:campo_processo(page),cancelar,'Campo Número do Processo não apareceu.')


def limpar(page,cancelar):
    conferir_parada(cancelar)
    unico(page.get_by_role('button',name=re.compile(r'^Limpar$',re.I)),'Limpar').click(timeout=10000)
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


def selecionar_data(page,nome,data,cancelar):
    """Seleciona ano/mês/dia no datepicker Material; não digita no input."""
    from datetime import datetime
    desejada=datetime.strptime(data,'%d/%m/%Y').date()
    campo=campo_data(page,nome);botao=None
    for nivel in range(1,7):
        pai=campo.locator('xpath='+('/'.join(['..']*nivel)))
        loc=pai.locator('mat-datepicker-toggle button,button[aria-label="Abrir calendário"],button[aria-label="Open calendar"]')
        v=[x for x in loc.all() if x.is_visible()]
        if len(v)==1:botao=v[0];break
        if len(v)>1:break
    if botao is None:raise RuntimeError('Ícone de calendário da Data '+nome+' não identificado de forma única.')
    conferir_parada(cancelar);botao.click(timeout=10000)
    calendario=aguardar(page,lambda:next((x for x in page.locator('mat-calendar').all() if x.is_visible()),None),cancelar,'Calendário não abriu.')
    unico(calendario.locator('.mat-calendar-period-button'),'Seletor de ano do calendário').click(timeout=10000)
    celulas=calendario.locator('.mat-calendar-body-cell')
    for _ in range(100):
        conferir_parada(cancelar)
        alvo=celulas.filter(has_text=re.compile(r'^\s*'+str(desejada.year)+r'\s*$'))
        v=[x for x in alvo.all() if x.is_visible()]
        if len(v)==1:
            if not habilitado(v[0]):raise RuntimeError('Ano indisponível no calendário.')
            v[0].click(timeout=10000);break
        anos=[]
        for c in celulas.all():
            txt=c.inner_text().strip()
            if re.fullmatch(r'\d{4}',txt):anos.append(int(txt))
        if not anos:raise RuntimeError('A seleção de anos do calendário não foi reconhecida.')
        anterior=desejada.year<min(anos)
        comando=calendario.locator('.mat-calendar-previous-button' if anterior else '.mat-calendar-next-button')
        b=unico(comando,'Navegação dos anos')
        if not habilitado(b):raise RuntimeError('Ano fora do período permitido pelo calendário.')
        antes=calendario.inner_text();b.click(timeout=10000)
        aguardar(page,lambda:calendario.inner_text()!=antes,cancelar,'Calendário não mudou o intervalo de anos.')
    else:raise RuntimeError('Ano não encontrado no calendário.')
    meses=(('JAN','JANEIRO','JANUARY'),('FEV','FEVEREIRO','FEB','FEBRUARY'),('MAR','MARCO','MARCH'),('ABR','ABRIL','APR','APRIL'),('MAI','MAIO','MAY'),('JUN','JUNHO','JUNE'),('JUL','JULHO','JULY'),('AGO','AGOSTO','AUG','AUGUST'),('SET','SETEMBRO','SEP','SEPTEMBER'),('OUT','OUTUBRO','OCT','OCTOBER'),('NOV','NOVEMBRO','NOVEMBER'),('DEZ','DEZEMBRO','DEC','DECEMBER'))
    def mes_alvo():
        v=[c for c in celulas.all() if c.is_visible() and normalizar(c.inner_text()) in meses[desejada.month-1]]
        return v[0] if len(v)==1 else None
    mes=aguardar(page,mes_alvo,cancelar,'Mês não identificado no calendário.')
    if not habilitado(mes):raise RuntimeError('Mês indisponível no calendário.')
    mes.click(timeout=10000)
    dia=aguardar(page,lambda:next((c for c in celulas.all() if c.is_visible() and c.inner_text().strip()==str(desejada.day)),None),cancelar,'Dia não identificado no calendário.')
    if not habilitado(dia):raise RuntimeError('Data indisponível no calendário: '+data)
    dia.click(timeout=10000)
    def confirmado():
        valor=campo.input_value().strip()
        for formato in ('%d/%m/%Y','%Y-%m-%d'):
            try:
                if datetime.strptime(valor,formato).date()==desejada:return True
            except ValueError:pass
        return False
    aguardar(page,confirmado,cancelar,'O calendário não preencheu a Data '+nome+' corretamente.')


def aplicar_periodo(page,periodo,cancelar):
    periodo_valido(*periodo)
    selecionar_data(page,'inicial',periodo[0],cancelar)
    selecionar_data(page,'final',periodo[1],cancelar)


def conferir_periodo_ordens(ordens,periodo):
    from datetime import datetime
    inicio,fim=periodo_valido(*periodo)
    for ordem in ordens:
        match=re.search(r'\b(\d{2}/\d{2}/\d{4})\b',ordem.get('data_protocolo',''))
        if not match:raise RuntimeError('Data de protocolamento não identificada na ordem '+ordem['protocolo'])
        valor=datetime.strptime(match.group(1),'%d/%m/%Y').date()
        if not inicio<=valor<=fim:raise RuntimeError('O Sisbajud retornou uma ordem fora do período escolhido: '+ordem['protocolo'])


def consultar(page,processo,cancelar,periodo):
    if not pagina_sisbajud(page.url):raise RecuperacaoInsegura('A página não está na consulta de Ordens Judiciais.')
    selecionar_filtros(page,cancelar);limpar(page,cancelar)
    aplicar_periodo(page,periodo,cancelar)
    campo=campo_processo(page);campo.fill(processo,timeout=10000)
    if re.sub(r'\D','',campo.input_value())!=re.sub(r'\D','',processo):raise RuntimeError('Número do processo truncado ou alterado pelo campo.')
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


def conferir_identidade(page,processo,protocolo):
    texto=page.locator('body').inner_text();n=normalizar(texto)
    if normalizar(processo) not in n:raise RuntimeError('Número do processo não confirmado no detalhamento.')
    encontrados=re.findall(r'N[uú]mero do Protocolo\s*:\s*(\d+)',texto,re.I)
    if encontrados!=[protocolo]:raise RuntimeError('Protocolo do detalhamento não corresponde à ordem escolhida.')


def abrir_ordem(page,processo,ordem,cancelar):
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
    aguardar(page,lambda:re.search(r'N[uú]mero do Protocolo\s*:',page.locator('body').inner_text(),re.I),cancelar,'Detalhamento não terminou de carregar.')
    conferir_identidade(page,processo,ordem['protocolo']);return True


def ler_valores(page):
    texto=page.locator('body').inner_text()
    totais=re.findall(r'Valor bloqueado\s*\(bloqueio original e reitera[cç][oõ]es\)\s*:\s*R\$\s*('+MOEDA+r')',texto,re.I)
    if not totais:raise DadosAindaCarregando('Valor bloqueado total não encontrado; não será presumido como zero.')
    bloqueado=sum((dinheiro(v) for v in totais),Decimal('0'))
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
    unicos=set(valores)
    if len(unicos)>1:raise RuntimeError('As linhas de bloqueio mostram dívidas diferentes; conferir manualmente.')
    divida=next(iter(unicos),None)
    if bloqueado>=Decimal('150') and divida is None:raise DadosAindaCarregando('Valor da dívida ainda não apareceu nas linhas de bloqueio.')
    categoria=classificar(bloqueado,divida)
    detalhe='Bloqueio acima da dívida (integral com excesso).' if divida is not None and bloqueado>divida else ''
    return dict(bloqueado=str(bloqueado),divida=str(divida) if divida is not None else '',classificacao=categoria,detalhe=detalhe)


def aguardar_valores(page,cancelar):
    anterior=None;desde=time.monotonic()
    def pronto():
        nonlocal anterior,desde
        aviso_limite(page)
        if carregando(page):desde=time.monotonic();return None
        try:valores=ler_valores(page)
        except DadosAindaCarregando:return None
        if valores!=anterior:anterior=valores;desde=time.monotonic();return None
        return valores if time.monotonic()-desde>=.6 else None
    return aguardar(page,pronto,cancelar,'Valores do bloqueio/dívida não ficaram disponíveis e estáveis em 30 segundos.')


def validar_pdf(dados,processo,protocolo):
    if not dados.startswith(b'%PDF-'):raise RuntimeError('Arquivo recebido não é PDF.')
    with io.BytesIO(dados) as arquivo:
        reader=PdfReader(arquivo)
        if reader.is_encrypted or not reader.pages:raise RuntimeError('PDF vazio ou protegido.')
        texto='\n'.join(p.extract_text() or '' for p in reader.pages)
    n=normalizar(texto)
    if 'DETALHAMENTODAORDEMJUDICIALDEBLOQUEIODEVALORES' not in n:raise RuntimeError('Título do PDF não corresponde ao detalhamento de bloqueio.')
    if normalizar(processo) not in n or normalizar(protocolo) not in n:raise RuntimeError('PDF não corresponde ao processo/protocolo consultado.')


def exportar_pdf(page,processo,protocolo,destino,cancelar):
    conferir_parada(cancelar)
    aba=None
    try:
        with page.context.expect_page(timeout=20000) as evento:
            unico(page.get_by_role('button',name=re.compile(r'^Exportar PDF$',re.I)),'Exportar PDF').click(timeout=10000)
        aba=evento.value;aba.wait_for_url('blob:https://sisbajud.cnj.jus.br/**',timeout=20000)
        codigo=r'''async url=>{const r=await fetch(url);if(!r.ok)throw Error('Falha no PDF');const a=new Uint8Array(await r.arrayBuffer());let s='';for(let i=0;i<a.length;i+=8192)s+=String.fromCharCode(...a.subarray(i,i+8192));return btoa(s);}'''
        erros=[];dados=None
        for origem in (page,aba):
            try:
                candidato=base64.b64decode(origem.evaluate(codigo,aba.url),validate=True)
                validar_pdf(candidato,processo,protocolo);dados=candidato;break
            except Exception as exc:erros.append(str(exc))
        if dados is None:raise RuntimeError('PDF não validado: '+' | '.join(erros))
        conferir_parada(cancelar)
        destino=Path(destino);destino.parent.mkdir(parents=True,exist_ok=True)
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


def voltar(page,processo,cancelar):
    conferir_parada(cancelar)
    if pagina_sisbajud(page.url):return
    loc=page.locator('[aria-label="Voltar"],[title="Voltar"],[mattooltip="Voltar"]')
    v=[x for x in loc.all() if x.is_visible()]
    if not v:
        loc=page.locator('button,a').filter(has=page.locator('mat-icon').filter(has_text=re.compile(r'^\s*(keyboard_arrow_left|chevron_left|arrow_back)\s*$')))
        v=[x for x in loc.all() if x.is_visible()]
    if not v:
        # Mesmo retorno interno, pelo link do breadcrumb quando a seta não tem nome acessível.
        loc=page.get_by_role('link',name=re.compile(r'^Ordens Judiciais$',re.I))
    unico(loc,'Voltar à lista de Ordens Judiciais').click(timeout=10000)
    page.wait_for_url(URL_ORDENS,timeout=20000)
    selecionar_filtros(page,cancelar)
    aguardar(page,lambda:tabela_ordens(page,processo),cancelar,'Lista de ordens não reapareceu após voltar.')


def recuperar(page,cancelar,log):
    conferir_parada(cancelar)
    u=urlsplit(page.url)
    if u.scheme!='https' or u.hostname!='sisbajud.cnj.jus.br':raise RecuperacaoInsegura('A sessão saiu do Sisbajud; confira o login.')
    log('Recuperando a consulta de Ordens Judiciais, sem salvar nem alterar ordens.')
    page.goto(URL_ORDENS,wait_until='domcontentloaded',timeout=30000)
    if not pagina_sisbajud(page.url):raise RecuperacaoInsegura('Não foi possível recuperar a consulta. Confira a sessão.')
    selecionar_filtros(page,cancelar);limpar(page,cancelar)


def unir_pdfs(ordens,destino):
    fontes=[o for o in ordens if o.get('estado')=='CONCLUIDO' and o.get('pdf')]
    if not fontes:return ''
    writer=PdfWriter();destino=Path(destino);tmp=destino.with_suffix('.parcial.pdf')
    try:
        for o in fontes:
            dados=Path(o['pdf']).read_bytes();validar_pdf(dados,destino.stem,o['protocolo'])
            with io.BytesIO(dados) as f:
                reader=PdfReader(f)
                for pagina in reader.pages:writer.add_page(pagina)
        with tmp.open('wb') as f:writer.write(f);f.flush();os.fsync(f.fileno())
        os.replace(tmp,destino)
    finally:writer.close();tmp.unlink(missing_ok=True)
    return str(destino.resolve())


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
    periodo_valido(*periodo)
    preparar_pagina(page);page.set_default_timeout(10000)
    dados=copy.deepcopy(registros);escolhidos=set(processos) if processos is not None else {r['processo'] for r in dados}
    lista=list(dict.fromkeys(r['processo'] for r in dados if r['processo'] in escolhidos))
    if not lista:raise ValueError('Selecione pelo menos um processo.')
    pasta=criar_pasta(pasta_base);evento('pasta',str(pasta.resolve()));motivo='CONCLUIDO';pesquisados=0
    def salvar():
        exportar_excel(pasta/'RESULTADO.xlsx',dados);salvar_estado(pasta/'estado_execucao.json',dados);evento('linhas',copy.deepcopy(dados))
    def atualizar(processo,reg):
        for r in dados:
            if r['processo']==processo and r is not reg:r.update({k:copy.deepcopy(v) for k,v in reg.items() if k!='linha'})
        salvar()
    salvar_estado(pasta/'PARAMETROS.json',dict(data_inicial=periodo[0],data_final=periodo[1],limite_irrisorio='150.00',versao='0.1.0'))
    exportar_excel(pasta/'ENTRADA_CONSULTADA.xlsx',[r for r in dados if r['processo'] in escolhidos]);salvar()
    try:
        for processo in lista:
            conferir_parada(cancelar);reg=next(r for r in dados if r['processo']==processo)
            reg.update(observacao='',ordens=[],pdf='',estado='EM EXECUCAO',resultado='Consultando ordens...',data_hora=datetime.now().isoformat(timespec='seconds'),data_inicial=periodo[0],data_final=periodo[1]);atualizar(processo,reg)
            evento('log','Consultando '+processo)
            try:
                primeiras=consultar(page,processo,cancelar,periodo);ordens=coletar_ordens(page,processo,primeiras,cancelar)
                conferir_periodo_ordens(ordens,periodo)
                reg['ordens']=ordens;atualizar(processo,reg)
                for ordem in ordens:
                    conferir_parada(cancelar)
                    if normalizar(ordem['situacao'])!='RESPONDIDA':
                        ordem.update(estado='AGUARDANDO',detalhe=ordem['situacao']);resumir(reg);atualizar(processo,reg);continue
                    try:
                        if not abrir_ordem(page,processo,ordem,cancelar):
                            ordem.update(estado='AGUARDANDO',detalhe=ordem['situacao'])
                        else:
                            ordem.update(aguardar_valores(page,cancelar));resumir(reg);atualizar(processo,reg)
                            destino=pasta/'ordens'/processo/(ordem['protocolo']+'.pdf')
                            ordem['pdf']=exportar_pdf(page,processo,ordem['protocolo'],destino,cancelar);ordem['estado']='CONCLUIDO'
                            voltar(page,processo,cancelar)
                    except (Interrompido,LimiteConsultas):raise
                    except Exception as exc:
                        ordem.update(estado='ERRO',detalhe=str(exc));evento('log','Erro na ordem '+ordem['protocolo']+': '+str(exc))
                        recuperar(page,cancelar,lambda t:evento('log',t))
                        consultar(page,processo,cancelar,periodo)
                    resumir(reg);atualizar(processo,reg)
                if not any(o['estado']=='ERRO' for o in ordens):reg['pdf']=unir_pdfs(ordens,pasta/(processo+'.pdf'))
                resumir(reg);atualizar(processo,reg)
                limpar(page,cancelar)
            except (Interrompido,LimiteConsultas,RecuperacaoInsegura):raise
            except Exception as exc:
                reg.update(estado='ERRO',resultado='Erro! '+str(exc));atualizar(processo,reg);evento('log',reg['resultado'])
                try:recuperar(page,cancelar,lambda t:evento('log',t))
                except Exception as rec:raise RecuperacaoInsegura(str(rec)) from rec
            pesquisados+=1;evento('progresso',dict(pesquisados=pesquisados,total=len(lista)))
    except (Interrompido,LimiteConsultas,RecuperacaoInsegura) as exc:
        if 'reg' in locals() and reg['estado'] not in ('CONCLUIDO','SEM ORDENS'):
            reg.update(estado='INTERROMPIDO' if isinstance(exc,Interrompido) else 'ERRO',resultado='Interrompido: '+str(exc))
            atualizar(processo,reg)
        motivo='INTERROMPIDO: '+str(exc);evento('log',motivo)
        for r in dados:
            if r['estado']=='EM EXECUCAO':r.update(estado='INTERROMPIDO',resultado=motivo)
    finally:salvar()
    return dict(pasta=pasta,resultado_excel=pasta/'RESULTADO.xlsx',motivo=motivo,total=len(lista),pesquisados=pesquisados)
