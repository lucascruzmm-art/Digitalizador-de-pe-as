"""Primeira versão Playwright: seletores semânticos, sem imagens nem coordenadas."""
import base64,io,json,re,time,unicodedata
from pathlib import Path
from difflib import SequenceMatcher
from decimal import Decimal
from urllib.parse import urlsplit
from pypdf import PdfReader
from dados import Diario,chave
from planilha_base import digits,parse_money
from navegador import URL_ORDENS,pagina_sisbajud

class Interrompido(Exception):pass
class Conferencia(Exception):pass

def norm(v):return ' '.join(unicodedata.normalize('NFKD',str(v)).encode('ascii','ignore').decode().upper().split())
def rx(text):return re.compile(r'^\s*'+re.escape(text).replace('/',r'\/').replace(r'\ ',r'\s+')+r'\s*$',re.I)

def unico(loc):
    visiveis=[loc.nth(i) for i in range(loc.count()) if loc.nth(i).is_visible()]
    if len(visiveis)>1:raise Conferencia('Mais de um controle corresponde ao campo. Use Mapear página para conferir os rótulos.')
    return visiveis[0] if visiveis else None


def pdf_valido(dados,processo,protocolo='',documento=''):
    if not dados.startswith(b'%PDF-'):raise Conferencia('A resposta recebida não é um PDF válido.')
    try:texto=' '.join(p.extract_text() or '' for p in PdfReader(io.BytesIO(dados)).pages)
    except Exception:raise Conferencia('Não foi possível ler o PDF recebido.') from None
    if documento:
        alvo=digits(documento);alvo=alvo[:8] if len(alvo)==14 else alvo
        candidatos=[]
        for padrao in (r'(?<![0-9])[0-9]{2}\s*\.\s*[0-9]{3}\s*\.\s*[0-9]{3}(?:\s*/\s*[0-9]{4}\s*-\s*[0-9]{2})?(?![0-9])',r'(?<![0-9])[0-9]{3}\s*\.\s*[0-9]{3}\s*\.\s*[0-9]{3}\s*-\s*[0-9]{2}(?![0-9])',r'(?<![0-9])[0-9]{8,14}(?![0-9])'):
            candidatos.extend(digits(m.group()) for m in re.finditer(padrao,texto))
        confere=any(d==alvo if len(alvo)==11 else len(d) in (8,14) and d[:8]==alvo for d in candidatos)
        if not confere or 'CERTIDAO DE IMPOSSIBILIDADE' not in norm(texto):
            raise Conferencia('A certidão recebida não corresponde ao documento da linha.')
    else:
        proc=digits(processo);prot=digits(protocolo)
        segmentos=[proc[:7],proc[7:9],proc[9:13],proc[13:14],proc[14:16],proc[16:]]
        padrao=r'(?<!\d)'+r'[\s.\-/]*'.join(segmentos)+r'(?!\d)'
        padrao_prot=r'(?<!\d)'+r'[\s.\-/]*'.join(prot)+r'(?!\d)'
        if len(proc)!=20 or not prot or not re.search(padrao,texto) or not re.search(padrao_prot,texto):
            raise Conferencia('PDF sem confirmação do processo e do protocolo esperados.')



class Portal:
    def __init__(self,page,cancelar=lambda:False,log=lambda t:None,senha='',teste=False):
        self.page=page;self.cancelar=cancelar;self.log=log;self.senha=senha;self.teste=teste
        self.fase='Preparação';self.timeout=10000
        page.set_default_timeout(self.timeout)
    def conferir(self):
        if self.cancelar():raise Interrompido('Parada solicitada; checkpoints preservados.')
        if not self.teste and not pagina_sisbajud(self.page.url):
            raise Conferencia('A aba saiu do Sisbajud ou a sessão exige novo login.')
    def esperar(self,segundos):
        limite=time.monotonic()+segundos
        while time.monotonic()<limite:self.conferir();self.page.wait_for_timeout(min(100,max(1,int((limite-time.monotonic())*1000))))
    def etapa(self,texto):self.fase=texto;self.log(texto);self.conferir()
    def localizar(self,labels,role=None,opcional=False,raiz=None):
        root=raiz or self.page;limite=time.monotonic()+(0 if opcional else 8)
        while True:
            self.conferir()
            for label in labels:
                loc=root.get_by_role(role,name=rx(label)) if role else root.get_by_label(rx(label))
                item=unico(loc)
                if item is not None:return item
            if role is None:
                for label in sorted(labels,key=len,reverse=True):
                    loc=root.get_by_label(label,exact=False)
                    visiveis=[loc.nth(i) for i in range(loc.count()) if loc.nth(i).is_visible()]
                    if len(visiveis)==1:return visiveis[0]
            if time.monotonic()>=limite:
                if opcional:return None
                raise Conferencia('Controle não identificado: '+' / '.join(labels))
            self.esperar(.1)
    def botao(self,*labels,raiz=None,opcional=False):
        limite=time.monotonic()+(0 if opcional else 8)
        while True:
            for role in ('button','link','menuitem'):
                alvo=self.localizar(labels,role,True,raiz)
                if alvo is not None:return alvo
            if time.monotonic()>=limite:
                if opcional:return None
                raise Conferencia('Botão não identificado: '+' / '.join(labels))
            self.esperar(.1)
    def clicar(self,alvo):
        self.conferir()
        if not alvo.is_enabled():raise Conferencia('O controle esperado está desabilitado.')
        alvo.click(timeout=self.timeout)
    def campo(self,labels,valor):
        f=self.localizar(labels);self.conferir();f.fill(str(valor));f.press('Tab')
        recebido=f.input_value().strip();esperado=str(valor).strip()
        confere=digits(recebido)==esperado if esperado.isdigit() else norm(recebido)==norm(esperado)
        if not confere:raise Conferencia('Preenchimento não conferido: '+labels[0])
        return f
    def selecionar(self,labels,valor,codigo=False):
        f=self.localizar(labels,opcional=True) or self.localizar(labels,'combobox')
        tag=f.evaluate('(e)=>e.tagName.toLowerCase()')
        if tag=='select':
            opts=f.locator('option');matches=[]
            for i in range(opts.count()):
                t=opts.nth(i).inner_text()
                if (re.search(r'(?<!\d)'+re.escape(valor)+r'(?!\d)',t) if codigo else norm(t)==norm(valor)):matches.append(opts.nth(i).get_attribute('value'))
            if len(matches)!=1:raise Conferencia('Opção não identificada unicamente: '+labels[0])
            f.select_option(value=matches[0]);return
        self.clicar(f)
        if tag in ('input','textarea'):f.fill(valor)
        elif codigo:
            pesquisa=unico(self.page.locator('[role="listbox"] input, .cdk-overlay-pane input'))
            if pesquisa:pesquisa.fill(valor)
        padrao=re.compile(r'(?<!\d)'+re.escape(valor)+r'(?!\d)',re.I) if codigo else rx(valor)
        op=self.page.get_by_role('option',name=padrao)
        op.first.wait_for(state='visible',timeout=self.timeout)
        self.clicar(unico(op))
        if f.get_attribute('aria-invalid')=='true':raise Conferencia('Seleção inválida: '+labels[0])
    def avisos(self):
        for container in self.page.locator('[role="alert"], [role="alertdialog"], mat-dialog-container, .mat-mdc-snack-bar-container').all():
            if not container.is_visible():continue
            texto=norm(container.inner_text())
            regular='NAO ESTA' in texto and ('REGULAR' in texto or 'ATIVO' in texto) and 'RECEITA' in texto
            impeditivo=('INEXISTENTE' in texto and 'RECEITA' in texto) or ('INVALID' in texto and ('CPF' in texto or 'CNPJ' in texto))
            if impeditivo:raise Conferencia('Documento inválido ou inexistente na Receita Federal; linha não protocolada.')
            if regular or 'ORDEM TRANSFORMADA EM SOLIDARIA' in texto:
                b=self.botao('OK','Fechar','Entendi',raiz=container,opcional=True)
                if b:self.clicar(b)
    def opcao_nao(self,label):
        f=self.localizar([label],opcional=True)
        if f:
            role=f.get_attribute('role');tag=f.evaluate('(e)=>e.tagName.toLowerCase()')
            if role=='checkbox' or f.get_attribute('type')=='checkbox':f.set_checked(False)
            elif tag=='select':self.selecionar([label],'Não')
            else:raise Conferencia('Configuração exige conferência: '+label)
    def linha_executado(self,doc):
        def encontrar():
            alvos=[]
            for row in self.page.locator('tr,mat-row,[role="row"]').all():
                if row.is_visible():
                    texto=row.inner_text()
                    documentos=re.findall(r'(?<!\d)(?:\d[. /-]?){10,13}\d(?!\d)',texto)
                    if any(digits(t)==digits(doc) for t in documentos):alvos.append(row)
            if len(alvos)>1:raise Conferencia('Mais de uma linha para o documento; executado ambíguo.')
            return alvos[0] if alvos else None
        limite=time.monotonic()+10
        while time.monotonic()<limite:
            self.avisos();row=encontrar()
            if row:return row
            self.esperar(.15)
        raise Conferencia('O executado não apareceu na grade após a inclusão.')
    def preencher(self,reg,config):
        v=reg['values'];self.etapa('Abrir nova minuta')
        for role in ('tab','link','button'):
            aba=self.localizar(['Minutas pendentes','Minutas Pendentes'],role,opcional=True)
            if aba is not None:
                if aba.get_attribute('aria-selected')!='true':self.clicar(aba)
                break
        self.clicar(self.botao('Nova','+ Nova','add Nova','addNova','Nova minuta','Nova ordem'))
        f=self.localizar(['Tipo de ordem'],opcional=True)
        if f:self.selecionar(['Tipo de ordem'],'Bloqueio de valores')
        self.etapa('Preencher magistrado, vara e processo')
        self.selecionar(['Juiz solicitante','Magistrado'],v[0])
        self.selecionar(['Vara/Juízo','Vara/Juizo','Vara'],config['vara'],codigo=True)
        self.campo(['Número do processo','Número do Processo','Processo'],digits(v[1]))
        self.selecionar(['Tipo/Natureza da Ação','Tipo/natureza da ação','Natureza da ação'],config['natureza'])
        self.campo(['Nome do autor/exequente da ação','Nome do exequente','Nome do Autor/Exequente da Ação'],v[2])
        for label in ('Agendar protocolo','Repetição programada'):self.opcao_nao(label)
        self.etapa('Incluir documento do executado')
        self.campo(['CPF/CNPJ','Documento do executado','CPF/CNPJ do executado','CPF/CNPJ do Réu/Executado','CPF ou CNPJ'],v[4])
        self.clicar(self.botao('Incluir','Adicionar executado','Incluir executado'))
        row=self.linha_executado(v[4]);cells=row.locator('td,mat-cell,[role="cell"]')
        nome=cells.first.inner_text() if cells.count() else row.inner_text()
        nome=re.sub(r'\d[\d./ -]{8,}\d','',nome)
        esperado=norm(v[3]);observado=norm(nome)
        if esperado not in observado and SequenceMatcher(None,esperado,observado).ratio()<.75:
            raise Conferencia('Nome do executado divergente; nenhuma minuta salva.')
        self.etapa('Preencher e aplicar valor')
        valor=parse_money(v[5]);f=self.localizar(['Valor a bloquear','Valor do bloqueio','Valor da CDA','Valor'])
        f.fill(format(valor,'.2f').replace('.',','));f.press('Tab')
        if parse_money(f.input_value())!=valor:raise Conferencia('Valor digitado não confere com a planilha.')
        self.clicar(self.botao('Aplicar','Aplicar valor','Aplicar a todos'));self.avisos()
        row=self.linha_executado(v[4]);texto=row.inner_text()
        valores=re.findall(r'(?:R\$\s*)?(?:\d{1,3}(?:\.\d{3})+|\d+),\d{2}',texto)
        if not any(parse_money(x)==valor for x in valores):raise Conferencia('Valor aplicado na grade não confirmado.')
        heads=self.page.locator('th,mat-header-cell,[role="columnheader"]')
        nomes=[norm(h.inner_text()) for h in heads.all() if h.is_visible()]
        cells=row.locator('td,mat-cell,[role="cell"]');contagens=[]
        for titulo in ('RELACIONAMENTOS','ATINGIDAS'):
            idx=[i for i,t in enumerate(nomes) if titulo in t]
            if len(idx)!=1 or idx[0]>=cells.count():raise Conferencia('Coluna '+titulo+' não identificada na grade.')
            num=cells.nth(idx[0]).inner_text().strip()
            if not re.fullmatch(r'\d+',num):raise Conferencia('Indicadores da grade ainda não estão numéricos.')
            contagens.append(int(num))
        return 'sem_relacionamento' if contagens==[0,0] else 'com_relacionamento'
    def conferir_processo(self,processo):
        self.conferir()
        # Exige o detalhamento da ordem/minuta e o CNJ no conteúdo, não na URL.
        titulos=self.page.get_by_text(re.compile(r'^\s*Dados da (?:minuta de bloqueio de valores|ordem judicial(?: de bloqueio de valores)?)\s*$',re.I))
        if not any(t.is_visible() for t in titulos.all()):raise Conferencia('O título do detalhamento da minuta/ordem não foi confirmado.')
        if digits(processo) not in digits(self.page.locator('body').inner_text()):raise Conferencia('O detalhamento não confirma o processo da linha.')
    def protocolo(self):
        t=self.page.locator('body').inner_text()
        m=re.search(r'(?:N[úu]mero\s+do\s+protocolo|Protocolo)\s*:?\s*([0-9][0-9./-]{5,30})',t,re.I)
        return m.group(1) if m else ''
    def protocolar(self,reg,diario,key):
        self.conferir_processo(reg['values'][1]);self.etapa('Protocolar a minuta conferida')
        botao=self.botao('Protocolar')
        diario.registrar(key,'PROTOCOLO_PODE_TER_SIDO_ENVIADO',url=self.page.url)
        self.clicar(botao)
        limite=time.monotonic()+8;modal=None
        while time.monotonic()<limite:
            modal=unico(self.page.locator('[role="dialog"],mat-dialog-container'))
            if modal:break
            if self.confirmado():return self.protocolo()
            self.esperar(.15)
        if modal:
            # A abertura do diálogo foi confirmada: a confirmação final ainda não foi enviada.
            diario.registrar(key,'MINUTA_SALVA',url=self.page.url)
            campo=unico(modal.locator('input[type="password"]'))
            if campo and not campo.input_value():
                if not self.senha:raise Conferencia('A senha do diálogo está vazia. Preencha a senha na interface antes de executar.')
                try:campo.fill(self.senha)
                except Exception:raise Conferencia('Não foi possível preencher o campo protegido; confira o diálogo.') from None
            # Não coloca senha em diário, relatório, captura ou mensagem de exceção.
            botao=self.botao('Confirmar',raiz=modal)
            if not botao.is_enabled():raise Conferencia('Confirmar está desabilitado; conferir a senha no diálogo.')
            diario.registrar(key,'PROTOCOLO_PODE_TER_SIDO_ENVIADO',url=self.page.url)
            self.clicar(botao)
        else:raise Conferencia('Janela de confirmação ou protocolo efetivado não identificado.')
        limite=time.monotonic()+20
        while time.monotonic()<limite:
            self.avisos();self.conferir_processo(reg['values'][1])
            if self.confirmado():return self.protocolo()
            self.esperar(.2)
        raise Conferencia('Confirmação enviada; situação efetiva do protocolo não confirmada. Não repetir automaticamente.')
    def confirmado(self):
        t=norm(self.page.locator('body').inner_text())
        return bool(self.protocolo() and re.search(r'PROTOCOLAD[AO]|PROTOCOLIZAD[AO]|PROTOCOLO (?:REALIZADO|EFETIVADO)|AGUARDANDO (?:AS )?RESPOSTAS?',t))
    def baixar_pdf(self,processo,destino,protocolo='',documento='',acao=None):
        self.etapa('Baixar e conferir PDF')
        downloads=[];popups=[];responses=[];context=self.page.context
        def download(d):downloads.append(d)
        def nova(p):
            popups.append(p);p.on('download',download)
        def response(r):
            if 'application/pdf' in r.headers.get('content-type','') and (self.teste or urlsplit(r.url).hostname=='sisbajud.cnj.jus.br'):responses.append(r)
        self.page.on('download',download);context.on('page',nova);self.page.on('response',response)
        tmp=Path(destino).with_suffix('.download.pdf')
        try:
            self.clicar(acao or self.botao('Exportar PDF','Imprimir','Recibo','Comprovante','Salvar PDF'))
            limite=time.monotonic()+15;dados=None
            while time.monotonic()<limite and dados is None:
                self.conferir()
                if downloads:
                    downloads[0].save_as(str(tmp));dados=tmp.read_bytes();break
                for r in responses:
                    try:dados=r.body();break
                    except Exception:continue
                for p in popups:
                    if p.is_closed():continue
                    u=p.url
                    try:
                        if u.startswith('blob:https://sisbajud.cnj.jus.br/') or self.teste and u.startswith('blob:'):
                            b=p.evaluate('async()=>{let a=new Uint8Array(await (await fetch(location.href)).arrayBuffer());let s="";for(let i=0;i<a.length;i++)s+=String.fromCharCode(a[i]);return btoa(s)}')
                            dados=base64.b64decode(b)
                        elif urlsplit(u).scheme=='https' and urlsplit(u).hostname=='sisbajud.cnj.jus.br':
                            resp=context.request.get(u)
                            if 'application/pdf' in resp.headers.get('content-type',''):dados=resp.body()
                    except Exception:continue
                    if dados:break
                if dados is None:self.esperar(.2)
            if dados is None:raise Conferencia('O PDF não foi disponibilizado por download ou nova aba. Protocolo não será repetido.')
            pdf_valido(dados,processo,protocolo,documento)
            destino=Path(destino);destino.parent.mkdir(parents=True,exist_ok=True)
            if destino.exists():
                if destino.read_bytes()!=dados:raise Conferencia('Já existe um PDF diferente com este nome. Arquivo anterior preservado.')
            else:tmp.write_bytes(dados);tmp.replace(destino)
            return str(destino)
        finally:
            tmp.unlink(missing_ok=True)
            self.page.remove_listener('download',download);context.remove_listener('page',nova);self.page.remove_listener('response',response)
            for p in popups:
                if not p.is_closed():p.remove_listener('download',download)
    def mapear(self,destino):
        campos=self.page.locator('input,select,textarea,mat-select,button,[role="button"],[role="combobox"]').evaluate_all('''es=>es.map(e=>({tag:e.tagName,role:e.getAttribute('role'),id:e.id,tipo:e.getAttribute('type'),rotulo:e.getAttribute('aria-label')||Array.from(e.labels||[]).map(l=>l.textContent).join(' '),texto:e.tagName==='BUTTON'?(e.textContent||'').trim():''})).filter(e=>e.tipo!=='password')''')
        Path(destino).write_text(json.dumps(dict(campos=campos),ensure_ascii=False,indent=2),encoding='utf-8')


def processar(portal,reg,config,diario):
    key=chave(reg,config);anterior=diario.atual.get(key,{});estado=anterior.get('estado','')
    processo=reg['values'][1];destino=diario.pasta/(processo+'.pdf')
    if estado=='CONCLUIDO' and Path(anterior.get('pdf','')).is_file():
        pdf_valido(Path(anterior['pdf']).read_bytes(),processo,anterior.get('protocolo',''),anterior.get('documento_certidao',''))
        return dict(resultado='Concluído: já registrado neste histórico',pdf=anterior['pdf'],protocolo=anterior.get('protocolo',''))
    if estado in ('PROTOCOLO_CONFIRMADO','PDF_PENDENTE','CONCLUIDO'):
        url=anterior.get('url','')
        if not portal.teste and not pagina_sisbajud(url):raise Conferencia('Endereço da ordem não disponível; localizar manualmente antes de recuperar o PDF.')
        portal.page.goto(url);portal.conferir_processo(processo)
        doc=anterior.get('documento_certidao','');prot=anterior.get('protocolo','')
        if not doc and (not portal.confirmado() or portal.protocolo()!=prot):raise Conferencia('A ordem anterior não confirma o protocolo esperado. Não será criada outra minuta.')
        destino=diario.pasta/'Sem relacionamento'/(processo+'.pdf') if doc else destino
        arquivo=portal.baixar_pdf(processo,destino,prot,doc)
        diario.registrar(key,'CONCLUIDO',pdf=arquivo)
        return dict(resultado='Concluído: PDF recuperado',pdf=arquivo,protocolo=prot)
    if estado=='MINUTA_SALVA':
        url=anterior.get('url','')
        if not portal.teste and (not pagina_sisbajud(url) or url.rstrip('/')==URL_ORDENS):raise Conferencia('Endereço específico da minuta salva não disponível; confira no site.')
        portal.page.goto(url);portal.conferir_processo(processo)
        return finalizar_protocolo(portal,reg,diario,key,destino)
    if estado in ('MINUTA_PODE_TER_SIDO_SALVA','PROTOCOLO_PODE_TER_SIDO_ENVIADO'):
        raise Conferencia('Há salvamento ou protocolo anterior pendente de conferência. Não repetir a criação desta ordem.')
    # Um processo já salvo com outros dados não pode virar uma segunda ordem por edição da linha.
    if any(digits(r.get('processo',''))==digits(processo) and r.get('estado') not in ('INICIADO','ERRO_ANTES_DE_SALVAR') for k,r in diario.atual.items() if k!=key):
        raise Conferencia('Este processo já possui uma ordem no histórico com dados diferentes; conferir antes de repetir.')
    diario.registrar(key,'INICIADO',processo=processo)
    tipo=portal.preencher(reg,config)
    if tipo=='sem_relacionamento':
        row=portal.linha_executado(reg['values'][4]);portal.clicar(portal.botao('Ações','Mais ações','more_vert',raiz=row))
        acao=portal.botao('Gerar certidão de impossibilidade de protocolo')
        doc=reg['values'][4];destino=diario.pasta/'Sem relacionamento'/(processo+'.pdf')
        # Certidão não cria ordem; em falha pode voltar a conferir a linha.
        destino.parent.mkdir(parents=True,exist_ok=True)
        arquivo=portal.baixar_pdf(processo,destino,documento=doc,acao=acao)
        diario.registrar(key,'CONCLUIDO',pdf=arquivo,documento_certidao=doc,url=portal.page.url)
        return dict(resultado='Concluído: sem relacionamento; certidão salva',pdf=arquivo,protocolo='')
    portal.etapa('Salvar minuta')
    botao=portal.botao('Salvar')
    diario.registrar(key,'MINUTA_PODE_TER_SIDO_SALVA',url=portal.page.url)
    portal.clicar(botao);portal.esperar(.4)
    portal.botao('Protocolar').wait_for(state='visible',timeout=10000)
    portal.conferir_processo(processo)
    diario.registrar(key,'MINUTA_SALVA',url=portal.page.url)
    return finalizar_protocolo(portal,reg,diario,key,destino)


def finalizar_protocolo(portal,reg,diario,key,destino):
    processo=reg['values'][1]
    prot=portal.protocolar(reg,diario,key)
    if not prot:raise Conferencia('O número do protocolo não foi confirmado.')
    diario.registrar(key,'PROTOCOLO_CONFIRMADO',protocolo=prot,url=portal.page.url)
    try:arquivo=portal.baixar_pdf(processo,destino,prot)
    except Exception:
        diario.registrar(key,'PDF_PENDENTE');raise
    diario.registrar(key,'CONCLUIDO',pdf=arquivo)
    return dict(resultado='Concluído: protocolado e PDF salvo',protocolo=prot,pdf=arquivo)
