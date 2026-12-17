"""Rotinas posteriores à classificação."""
import io
import re
from pathlib import Path
from .grade import classify, read_tables, norm
from .planilha import digits
from .controle import Interrompido, contexto, verificar, marcar

def destino(values, folder):
    verificar()
    d = digits(values[1])
    if len(d) != 20:
        raise ValueError('Número CNJ inválido.')
    return contexto().pasta / folder / f'{d[:7]}-{d[7:9]}.{d[9:13]}.{d[13]}.{d[14:16]}.{d[16:]}.pdf'

def check_pdf(data, values, receipt=False):
    verificar()
    from pypdf import PdfReader
    try:
        if not data.startswith(b'%PDF-'):
            return False
        text = ' '.join((p.extract_text() or '' for p in PdfReader(io.BytesIO(data)).pages))
        if ('recibo de protocolamento de bloqueio de valores' if receipt else 'certidao de impossibilidade de protocolo') not in norm(text):
            return False
        doc = digits(values[4])
        from relacionamento_bancario.sisbajud_core import certidao_corresponde
        confere=certidao_corresponde(('impossibilidade de protocolo ' if receipt else '')+text,doc)
        return len(doc) in (11,14) and confere and (not receipt or re.search('(?<![0-9])' + '[.\\-/\\s]*'.join(map(re.escape, digits(values[1]))) + '(?![0-9])', text) is not None)
    except Interrompido:
        raise
    except Exception:
        return False

def publish_pdf(path, data):
    verificar()
    path.parent.mkdir(parents=True, exist_ok=True)
    created = False
    try:
        with path.open('xb') as f:
            created = True
            f.write(data)
    except Interrompido:
        raise
    except Exception:
        if created:
            path.unlink(missing_ok=True)
        raise

def unique_button(page, label):
    verificar()
    buttons = [b for b in page.get_by_role('button', name=label, exact=True).all() if b.is_visible() and b.is_enabled()]
    return buttons[0] if len(buttons) == 1 else None

def official_guard(page, official):
    verificar()
    if page.is_closed() or not official(page.url):
        raise ValueError('Página oficial não confirmada.')

def confirm_classification(page, values, expected, official):
    verificar()
    official_guard(page, official)
    result, reason = classify(read_tables(page), values[4], values[3],raiz_cnpj=True)
    if result is None or result != expected:
        raise ValueError('Classificação alterada antes da ação.')
    return result

def action_cell_button(page, result):
    verificar()
    return page.evaluate_handle('\n    ([ti,ri,ci])=>{\n        const visible=e=>{const r=e.getBoundingClientRect();return !!(r.width&&r.height)&&getComputedStyle(e).visibility!=="hidden";};\n        const t=Array.from(document.querySelectorAll(\'table,[role=grid],[role=table]\')).filter(visible)[ti];\n        if(!t) return null;\n        const row=Array.from(t.querySelectorAll(\'tr,[role=row]\')).filter(r=>visible(r)&&r.closest(\'table,[role=grid],[role=table]\')===t)[ri];\n        if(!row) return null;\n        const c=Array.from(row.querySelectorAll(\'th,td,[role=columnheader],[role=cell],[role=gridcell]\')).filter(c=>visible(c)&&c.closest(\'tr,[role=row]\')===row)[ci];\n        if(!c) return null;\n        const candidates=Array.from(c.querySelectorAll(\'button,[role=button],a\')).filter(e=>visible(e)&&!e.closest(\'[disabled],[aria-disabled=true]\'));\n        const unique=candidates.filter(e=>!candidates.some(x=>x!==e&&e.contains(x)));\n        return unique.length===1?unique[0]:null;\n    }\n    ', [result['table_index'], result['row_index'], result['actions_index']]).as_element()

def certificate(page, values, result, official, log, report):
    verificar()
    path = destino(values, 'Sem relacionamento')
    if path.exists():
        raise ValueError('Certidão local já existe; não será repetida.')
    confirm_classification(page, values, result, official)
    menu = action_cell_button(page, result)
    if menu is None:
        raise ValueError('Menu Ações da linha não identificado.')
    verificar()
    menu.click(timeout=5000)
    label = 'gerar certidao de impossibilidade de protocolo'
    option = None
    for _ in range(24):
        verificar()
        official_guard(page, official)
        batch = page.evaluate_handle("\n        (expected)=>{\n            const n=s=>(s||'').normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().replace(/\\s+/g,' ').trim().replace(/(?:\\.{3}|…)$/,'').trim();\n            const match=s=>{const v=n(s);return v===expected||(v.startsWith('gerar certidao de impossibilidade de protoc')&&expected.startsWith(v));};\n            const visible=e=>{const r=e.getBoundingClientRect();return !!(r.width&&r.height)&&getComputedStyle(e).visibility!=='hidden'&&!e.closest('[disabled],[aria-disabled=true]');};\n            const selectors='button,a,[role=menuitem],[role=option],[role=button],li,.ui-menuitem,.p-menuitem,.mat-menu-item,.mat-mdc-menu-item';\n            const found=new Set();\n            for(const e of document.querySelectorAll(selectors)){\n                if(visible(e)&&[e.innerText,e.textContent,e.getAttribute('title'),e.getAttribute('aria-label')].some(match)) found.add(e);\n            }\n            // Custom menu entries sometimes lack an explicit role.\n            for(const e of document.querySelectorAll('span,div')){\n                if(e.children.length||!visible(e)||![e.innerText,e.getAttribute('title'),e.getAttribute('aria-label')].some(match)) continue;\n                const target=e.closest(selectors);\n                if(target&&visible(target)) found.add(target);\n                else {\n                    const parent=e.parentElement;\n                    if(parent&&visible(parent)&&match(parent.innerText)&&getComputedStyle(parent).cursor==='pointer') found.add(parent);\n                }\n            }\n            return Array.from(found).filter(e=>!Array.from(found).some(x=>x!==e&&e.contains(x)));\n        }\n        ", label)
        options = [h.as_element() for k, h in batch.get_properties().items() if k.isdigit() and h.as_element() is not None]
        if len(options) > 1:
            raise ValueError('Opção de certidão ambígua.')
        if len(options) == 1:
            option = options[0]
            break
        page.wait_for_timeout(250)
    if option is None:
        raise ValueError('Opção de certidão não identificada pelo texto completo ou abreviado.')
    log('Certidão: opção reconhecida pelo texto completo ou abreviado.')
    pdf_page, before = capture_pdf(page, values, official, log, option, path)
    report.registrar(values[1], 'certidao')
    log('Relatório: SEM RELACIONAMENTO registrado.')
    close_pdf_tab(page, pdf_page, before, official, log)
    return 'SEM RELACIONAMENTO — certidão e relatório conferidos'

def save_minuta(page, values, result, official, log):
    verificar()
    confirm_classification(page, values, result, official)
    btn = unique_button(page, 'Salvar')
    if btn is None:
        raise ValueError('Botão Salvar não identificado unicamente.')
    process = digits(values[1])
    inputs = page.locator('input,textarea')
    def campos_processo():
        return [x for x in inputs.all() if x.is_visible() and x.evaluate("e=>{const n=s=>(s||'').normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase().replace(/[*:]/g,'').trim();return [e.placeholder,e.getAttribute('aria-label'),e.title,...Array.from(e.labels||[],x=>x.textContent)].some(x=>n(x)==='numero do processo')}")]
    matches=campos_processo()
    if len(matches) != 1 or digits(matches[0].input_value()) != process:
        raise ValueError('Processo do cadastro não conferido antes de Salvar.')
    official_guard(page, official)
    marcar('SALVAMENTO_ENVIADO', page)
    verificar()
    btn.click(timeout=5000)
    log('Salvar: clique único enviado. Não repetir em caso de falha.')
    from .avisos import conferir,ReuNaoParte
    from .recuperacao import confirmar_envio
    for _ in range(60):
        verificar();official_guard(page,official)
        if confirmar_envio(page,contexto().registro,'SALVAMENTO_ENVIADO'):
            log('Minuta salva: detalhamento, processo e botão Protocolar conferidos.')
            return 'MINUTA SALVA'
        try:conferir(page)
        except ReuNaoParte as exc:
            # Só rejeição explícita, cadastro do mesmo processo e Salvar disponível
            # autorizam nova tentativa. Um timeout nunca autoriza reenvio.
            atuais=campos_processo()
            if unique_button(page,'Salvar') is not None and len(atuais)==1 and digits(atuais[0].input_value())==process and unique_button(page,'Protocolar') is None:
                marcar('SALVAMENTO_REJEITADO',page,motivo=str(exc))
            raise
        page.wait_for_timeout(200)
    raise ValueError('Salvamento solicitado; detalhamento não confirmado. Não repetir automaticamente.')

def return_to_list(page, official, log, outcome=None):
    verificar()
    official_guard(page, official)
    page.bring_to_front()
    if unique_button(page, 'Nova') is not None:
        return

    def direct_return():
        verificar()
        official_guard(page, official)
        log('Retorno: navegando diretamente para /minuta na sessão atual.')
        page.goto('https://sisbajud.cnj.jus.br/minuta', wait_until='domcontentloaded', timeout=30000)
        from urllib.parse import urlsplit
        for _ in range(60):
            verificar()
            official_guard(page, official)
            if urlsplit(page.url).path.rstrip('/') == '/minuta' and unique_button(page, 'Nova') is not None:
                log('Retorno direto: lista de minutas e botão Nova conferidos.')
                return
            page.wait_for_timeout(250)
        raise ValueError('Retorno direto não confirmado; operação anterior concluída, não repetir.')
    if outcome == 'COM RELACIONAMENTO':
        direct_return()
        return
    pending = page.evaluate_handle("\n    ()=>{\n        const n=s=>(s||'').normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().replace(/\\s+/g,' ').trim();\n        const visible=e=>{const r=e.getBoundingClientRect();return r.width&&r.height&&getComputedStyle(e).visibility!=='hidden'&&!e.closest('[disabled],[aria-disabled=true]');};\n        const controls='button,a,[role=button],[role=link],[role=tab],[role=option]';\n        const found=new Set();\n        for(const e of document.querySelectorAll(controls+',span,div')){\n            if(!visible(e)) continue;\n            if(![e.innerText,e.getAttribute('aria-label'),e.title].some(s=>n(s)==='minutas pendentes')) continue;\n            const target=e.closest(controls)||(getComputedStyle(e).cursor==='pointer'?e:null);\n            if(target&&visible(target)) found.add(target);\n        }\n        return Array.from(found).filter(e=>!Array.from(found).some(x=>x!==e&&e.contains(x)));\n    }\n    ")
    shortcuts = [h.as_element() for k, h in pending.get_properties().items() if k.isdigit() and h.as_element() is not None]
    log('Retorno: candidatos Minutas pendentes = ' + str(len(shortcuts)) + '.')
    if len(shortcuts) == 1:
        official_guard(page, official)
        verificar()
        shortcuts[0].click(timeout=5000)
        log('Retorno: Minutas pendentes clicado.')
        for _ in range(60):
            verificar()
            official_guard(page, official)
            if unique_button(page, 'Nova') is not None:
                log('Retorno à lista de minutas conferido.')
                return
            page.wait_for_timeout(250)
        raise ValueError('Minutas pendentes clicado, mas lista não confirmada; não repetir operação.')
    log('Retorno: atalho indisponível ou ambíguo; usando endereço oficial.')
    direct_return()

def execute(page, values, result, official, log, report, password=None):
    verificar()
    confirm_classification(page, values, result, official)
    from .situacao import situacao
    impedimento,aviso=situacao(result.get('observado',''))
    if aviso:contexto().registro['avisos']=aviso
    if impedimento:
        report.registrar(values[1],'falecido' if 'FALECIDO' in impedimento else 'massa_falida')
        log(impedimento+'; nenhuma minuta ou protocolo enviado.')
        return impedimento
    outcome = result['outcome']
    if outcome == 'NOME DIVERGENTE':
        report.registrar(values[1], 'nome_divergente')
        log('Relatório: NOME DIVERGENTE registrado; sem salvar.')
        return outcome
    if outcome == 'SEM RELACIONAMENTO':
        return certificate(page, values, result, official, log, report)
    if outcome == 'COM RELACIONAMENTO':
        save_minuta(page, values, result, official, log)
        marcar('MINUTA_SALVA', page)
        return protocol_and_receipt(page, values, official, log, report, password)
    raise ValueError('Classificação desconhecida.')

def capture_pdf(page, values, official, log, option, path, receipt=False):
    verificar()
    ctx = page.context
    before = list(ctx.pages)
    downloads = []
    responses = []
    attached = []

    def attach(p):
        p.on('download', on_download)
        attached.append(p)

    def on_download(d):
        if official(d.url):
            downloads.append(d)

    def on_response(r):
        try:
            if official(r.url) and r.status == 200 and ('application/pdf' in r.headers.get('content-type', '').lower()):
                owner = r.request.frame.page
                if owner is page or owner not in before:
                    responses.append((r, owner))
        except Interrompido:
            raise
        except Exception:
            pass
    attach(page)
    ctx.on('page', attach)
    ctx.on('response', on_response)
    data = None
    pdf_page = None
    try:
        official_guard(page, official)
        verificar()
        if not receipt:marcar('CERTIDAO_SOLICITADA',page)
        option.click(timeout=5000)
        log('PDF: geração solicitada uma única vez.')
        for _ in range(40):
            verificar()
            if page.is_closed():
                raise ValueError('Aba original fechada; confira a geração manualmente.')
            page.wait_for_timeout(250)
            if downloads or responses:
                break
        candidates = []
        for d in downloads:
            verificar()
            try:
                f = Path(d.path())
                if f.stat().st_size <= 30 * 1024 * 1024:
                    raw = f.read_bytes()
                    if check_pdf(raw, values, receipt):
                        candidates.append((raw, None))
            except Interrompido:
                raise
            except Exception:
                continue
        for response, owner in responses:
            verificar()
            try:
                size = int(response.headers.get('content-length', '0') or '0')
                if size > 30 * 1024 * 1024:
                    continue
                raw = response.body()
                if len(raw) <= 30 * 1024 * 1024 and check_pdf(raw, values, receipt):
                    candidates.append((raw, owner))
            except Interrompido:
                raise
            except Exception:
                continue
        distinct = {raw for raw, _ in candidates}
        if len(distinct) > 1:
            raise ValueError('Mais de uma certidão compatível; confira manualmente.')
        if len(distinct) == 1:
            data = next(iter(distinct))
            owners = [p for raw, p in candidates if raw == data and p is not None and (p not in before)]
            if len(set(owners)) == 1:
                pdf_page = owners[0]
    finally:
        ctx.remove_listener('page', attach)
        ctx.remove_listener('response', on_response)
        for p in attached:
            try:
                p.remove_listener('download', on_download)
            except Interrompido:
                raise
            except Exception:
                pass
    if data is None:
        log('PDF: PDF automático não confirmado; não repetir geração.')
        raise ValueError('PDF automático não confirmado; confira localmente, sem repetir geração.')
    if not check_pdf(data, values, receipt):
        raise ValueError('Tipo ou CPF/CNPJ do PDF não conferido.')
    publish_pdf(path, data)
    log('PDF: tipo e CPF/CNPJ conferidos; arquivo local gravado.')
    return (pdf_page, before)

def protocol_and_receipt(page, values, official, log, report, password):
    verificar()
    official_guard(page, official)
    processo=digits(values[1])
    padrao=r'(?<![0-9])'+r'[.\-/\s]*'.join(map(re.escape,processo))+r'(?![0-9])'
    if not re.search(padrao,page.locator('body').inner_text()):raise ValueError('Processo da minuta não confirmado antes de protocolar.')
    path = destino(values, 'Com relacionamento')
    if path.exists():
        raise ValueError('Recibo existente; não repetir protocolo.')
    btn = unique_button(page, 'Protocolar')
    if btn is None:
        raise ValueError('Protocolar não identificado.')
    verificar()
    btn.click(timeout=5000)
    for _ in range(30):
        verificar()
        official_guard(page, official)
        controls = page.evaluate_handle("\n        () => {\n            const n=s=>(s||'').normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().replace(/\\s+/g,' ').trim();\n            const visible=e=>{const r=e.getBoundingClientRect();return r.width&&r.height&&getComputedStyle(e).visibility!=='hidden';};\n            const fields=Array.from(document.querySelectorAll('input[type=password]')).filter(visible);\n            if(fields.length!==1) return null;\n            let p=fields[0].parentElement;\n            for(let i=0;p&&i<9;i++,p=p.parentElement){\n                if(p===document.body) break;\n                if(!n(p.innerText).includes('digite sua senha para confirmar a protocolizacao')) continue;\n                const bs=Array.from(p.querySelectorAll('button,[role=button]')).filter(visible);\n                const confirm=bs.filter(e=>n(e.innerText)==='confirmar');\n                const cancel=bs.filter(e=>n(e.innerText)==='cancelar');\n                if(confirm.length===1&&cancel.length===1) return {field:fields[0],confirm:confirm[0]};\n            }\n            return null;\n        }\n        ")
        props = controls.get_properties()
        if 'field' in props and 'confirm' in props:
            field = props['field'].as_element()
            confirm = props['confirm'].as_element()
            break
        page.wait_for_timeout(250)
    else:
        raise ValueError('Diálogo protegido de protocolo não identificado.')
    if not field.is_editable():
        raise ValueError('Campo de senha indisponível.')
    if password:
        verificar();field.fill(password,timeout=5000)
    elif not field.input_value():
        raise ValueError('Informe a senha de protocolo na interface para continuar esta minuta.')
    for _ in range(20):
        verificar()
        official_guard(page, official)
        if confirm.is_enabled():
            break
        page.wait_for_timeout(200)
    else:
        raise ValueError('Confirmar não habilitado.')
    if not field.evaluate("(e)=>e.isConnected && e.type==='password'") or not confirm.evaluate('(e)=>e.isConnected'):
        raise ValueError('Diálogo alterado.')
    marcar('PROTOCOLO_ENVIADO', page)
    verificar()
    confirm.click(timeout=5000)
    log('Protocolo: confirmação enviada uma única vez; não repetir.')
    process = digits(values[1])
    pattern = '(?<![0-9])' + '[.\\-/\\s]*'.join(map(re.escape, process)) + '(?![0-9])'
    for _ in range(60):
        verificar()
        official_guard(page, official)
        heading = page.get_by_text('Dados da Ordem Judicial de Bloqueio de Valores', exact=True)
        body = page.locator('body').inner_text()
        receipt = unique_button(page, 'Gerar Recibo')
        if sum((x.is_visible() for x in heading.all())) == 1 and re.search(pattern, body) and ('numero do protocolo' in norm(body)) and ('data/hora do protocolamento' in norm(body)) and (receipt is not None):
            break
        page.wait_for_timeout(300)
    else:
        raise ValueError('Protocolo enviado, ordem não confirmada; não repetir.')
    marcar('PROTOCOLO_CONFIRMADO', page)
    pdf_page, before = capture_pdf(page, values, official, log, receipt, path, True)
    report.registrar(values[1], 'confirmacao_enviada')
    close_pdf_tab(page, pdf_page, before, official, log)
    return 'COM RELACIONAMENTO — protocolo e recibo conferidos'

def close_pdf_tab(page, pdf_page, before, official, log):
    verificar()
    page.wait_for_timeout(600)
    fresh = [p for p in page.context.pages if p not in before and (not p.is_closed())]
    if pdf_page is not None and pdf_page in fresh:
        target = pdf_page
    else:
        candidates = []
        for p in fresh:
            verificar()
            try:
                url = p.url
                linked = p.opener() is page
                blob = url.startswith('blob:https://sisbajud.cnj.jus.br/')
                viewer = official(url) and p.evaluate('()=>document.contentType===\'application/pdf\'||!!document.querySelector(\'embed[type="application/pdf"],pdf-viewer\')')
                if linked and (blob or viewer):
                    candidates.append(p)
            except Interrompido:
                raise
            except Exception:
                continue
        target = candidates[0] if len(candidates) == 1 else None
    if target is not None:
        target.close()
        log('Aba nova do PDF fechada.')
    if any((p not in before and (not p.is_closed()) for p in page.context.pages)):
        raise ValueError('Documento salvo; aba nova não identificada com segurança. Não repetir a operação.')
    official_guard(page, official)
    page.bring_to_front()
    log('Aba original do SISBAJUD restaurada.')
