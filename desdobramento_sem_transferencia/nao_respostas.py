"""Cancela apenas a resposta atual (98) Não-Resposta nos painéis da ordem."""
import os,re
from pathlib import Path

OPERACAO='cancelamento_nao_respostas'

def listar(page):
 return page.evaluate(r'''()=>{
  const norm=s=>(s||'').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toUpperCase().replace(/[^A-Z0-9]/g,'');
  const saida=[],vistos=new Set(),painel='mat-expansion-panel,.mat-expansion-panel';
  for(const t of document.querySelectorAll('table,mat-table,[role="table"]')){
   const linhas=[...t.querySelectorAll('tbody tr,mat-row,[role="row"]')].filter(l=>l.querySelector('td,mat-cell,[role="cell"],[role="gridcell"]'));
   if(!linhas.length)continue;
   const h=[...t.querySelectorAll('thead th,thead td,mat-header-cell,[role="columnheader"]')].map(e=>norm(e.textContent));const i=h.indexOf('RESULTADO');
   if(i<0)continue;
   const c=linhas.at(-1).querySelectorAll('td,mat-cell,[role="cell"],[role="gridcell"]')[i];
   if(!c||!['98NAORESPOSTA','NAORESPOSTA'].includes(norm(c.textContent)))continue;
   const p=t.closest(painel);if(!p)throw Error('Não-resposta sem painel bancário');
   const header=[...p.children].find(e=>e.matches('mat-expansion-panel-header,.mat-expansion-panel-header'));
   const id=p.id||header?.getAttribute('aria-controls')||p.querySelector(':scope > .mat-expansion-panel-content[id],:scope > [role="region"][id]')?.id;if(!id)throw Error('Não-resposta sem identidade estável');
   if(vistos.has(id))throw Error('Mais de uma tabela não-resposta no mesmo painel');vistos.add(id);
   let dono=p.parentElement,executado='';
   while(dono){if(dono.matches(painel)){const eh=[...dono.children].find(e=>e.matches('mat-expansion-panel-header,.mat-expansion-panel-header'));if(eh){executado=(eh.textContent||'').trim();break}}dono=dono.parentElement}
   saida.push({id,banco:(header?.textContent||'').trim().replace(/\s+/g,' '),executado:executado.replace(/\s+/g,' ')});
  }
  return saida;
 }''')

def selecionar(page,plano,cancelar,etapa):
 if __package__:from . import desbloqueio as d
 else:import desbloqueio as d
 for c in plano.get('nao_respostas',[]):
  atuais={c['id']:c for c in listar(page)}
  d.consulta.conferir_parada(cancelar)
  if c['id'] not in atuais or atuais[c['id']]!=c:raise d.ConferenciaNecessaria('Não-respostas mudaram antes de selecionar Cancelar.')
  painel=d.painel_por_id(page,c['id']);acao=d.campo_acao(painel);acao.scroll_into_view_if_needed(timeout=10000)
  etapa('Cancelar Não-Resposta no campo Ação: '+c['banco'])
  if acao.evaluate('e=>e.tagName.toLowerCase()')=='select':
   acao.select_option(label='Cancelar',timeout=10000);texto=acao.locator('option:checked').inner_text()
  else:
   acao.click(timeout=10000);d.consulta.unico(page.get_by_role('option',name='Cancelar',exact=True),'Cancelar Não-Resposta').click(timeout=10000);texto=acao.inner_text()
  if d.normalizar(texto)!='CANCELAR':raise d.ConferenciaNecessaria('Cancelar Não-Resposta não confirmado no campo Ação.')

def destino_recibo(destino):return Path(destino).parent/'recibos_cancelamento'/Path(destino).name

def aplicar_resultado(ordem,plano,recibo,destino):
 if __package__:from . import motor as consulta
 else:import motor as consulta
 if not plano.get('pdf_resultado'):
  ordem.update(pdf=recibo,pdf_cancelamento=recibo,cancelamentos_sem_valor=True);return
 origem=Path(plano['pdf_resultado']);dados=origem.read_bytes();consulta.validar_pdf(dados,plano['processo'],plano['protocolo'])
 destino=Path(destino);destino.parent.mkdir(parents=True,exist_ok=True)
 if origem.resolve()!=destino.resolve():
  if destino.exists() and destino.read_bytes()!=dados:raise RuntimeError('PDF de resultado existente diferente; não sobrescrever.')
  if not destino.exists():
   tmp=destino.with_suffix('.copiando.pdf')
   try:
    with tmp.open('xb') as f:f.write(dados);f.flush();os.fsync(f.fileno())
    os.replace(tmp,destino)
   finally:tmp.unlink(missing_ok=True)
 ordem.update(pdf=str(destino.resolve()),pdf_resultado=str(destino.resolve()),pdf_cancelamento=recibo,cancelamentos_sem_valor=True)
 plano['pdf_resultado']=str(destino.resolve())
