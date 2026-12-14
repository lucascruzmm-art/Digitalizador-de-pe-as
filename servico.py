import copy,time
from pathlib import Path
from playwright.sync_api import sync_playwright
from dados import Diario,chave
from motor import Portal,processar,Interrompido
from navegador import verificar_conexao,escolher_pagina,URL_ORDENS,pagina_sisbajud
from tempos import MetricasExecucao,exportar


def executar(registros,config,senha,cancelar,pausar,evento,retomar=False,metricas=None):
    dados=copy.deepcopy(registros);metricas=metricas or MetricasExecucao()
    if retomar:metricas.retomar(time.monotonic())
    else:metricas.iniciar(time.monotonic())
    pasta=Path(config['pasta']);pasta.mkdir(parents=True,exist_ok=True)
    diario=Diario(pasta)
    ultima_exportacao=[0.]
    def salvar(forcar=False,indice=None):
        if indice is not None:evento('linha',dict(indice=indice,registro=copy.deepcopy(dados[indice])))
        if not forcar and time.monotonic()-ultima_exportacao[0]<2:return
        ultima_exportacao[0]=time.monotonic()
        cab=['Linha','Magistrado','Número do processo','Nome do exequente','Nome do executado','Documento do executado','Valor da CDA','Resultado','Protocolo','PDF']
        linhas=[[r['linha'],*r['values'],r['resultado'],r.get('protocolo',''),r.get('pdf','')] for r in dados]
        exportar(pasta/'RESULTADO.xlsx',cab,linhas,metricas.resumo(time.monotonic()),['Minutar — Playwright avulso'])
        if forcar:evento('linhas',copy.deepcopy(dados))
    try:
        endereco=verificar_conexao(config['endereco'])
        with sync_playwright() as pw:
            browser=pw.chromium.connect_over_cdp(endereco,timeout=15000)
            page=escolher_pagina(browser)
            portal=Portal(page,cancelar,lambda t:evento('log',t),senha)
            for i,r in enumerate(dados):
                if cancelar():raise Interrompido('Interrompido pelo operador.')
                if pausar():
                    metricas.registrar('fim',dict(motivo='PAUSA'),time.monotonic());salvar(True);return 'PAUSADO',dados,metricas
                if r.get('erro'):
                    r['resultado']='Erro: não apto para consulta — '+r['erro'];metricas.registrar('linha',(r['linha'],r['resultado']),time.monotonic());salvar(indice=i);continue
                if retomar and r['resultado'].startswith('Concluído'):continue
                evento('atual',f'{i+1}/{len(dados)} — {r["values"][1]}')
                try:
                    anterior=diario.atual.get(chave(r,config),{})
                    if anterior.get('estado') not in ('PROTOCOLO_CONFIRMADO','PDF_PENDENTE','CONCLUIDO'):
                        page.goto(URL_ORDENS,wait_until='domcontentloaded')
                    resultado=processar(portal,r,config,diario);r.update(resultado)
                except Interrompido:
                    r['resultado']='Interrompido: conferir última etapa no histórico';raise
                except Exception as exc:
                    mensagem=str(exc)
                    if senha:mensagem=mensagem.replace(senha,'[senha protegida]')
                    # A mensagem curta evita anexar Call log de dados de preenchimento.
                    mensagem=mensagem.split('Call log:')[0].splitlines()[0][:350]
                    r['resultado']='Erro: '+portal.fase+' — '+mensagem
                    evento('log',r['resultado'])
                    try:portal.mapear(pasta/'mapa_ultimo_erro.json')
                    except Exception:evento('log','Mapeamento auxiliar indisponível; resultado do erro preservado.')
                metricas.registrar('linha',(r['linha'],r['resultado']),time.monotonic());salvar(indice=i)
            metricas.registrar('fase','Execução encerrada: lista finalizada',time.monotonic())
            metricas.registrar('fim',{},time.monotonic());salvar(True);return 'CONCLUIDO',dados,metricas
        # Não fechar o navegador nem a sessão autenticada ao desconectar.
    except Interrompido:
        metricas.registrar('fim',dict(motivo='MANUAL'),time.monotonic());salvar(True);return 'INTERROMPIDO',dados,metricas
    except Exception:
        metricas.registrar('fim',dict(motivo='SAJ'),time.monotonic());salvar(True);raise
