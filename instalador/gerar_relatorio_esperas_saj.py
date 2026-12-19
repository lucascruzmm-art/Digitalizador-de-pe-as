"""Inventário estático das esperas SAJ; não executa automação nem mede processos."""
import ast,sys
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment
b=Path(__file__).resolve().parents[1]
fontes=['robosisbajud_integrado_5func_v1.PY','robo_sisbajud_v9.py','consulta_saj.py','robo_observacao_v12.py','editor_observacao.py','peticoes_sigilosas/robo_retira_sigilo_peticao_v1.py','robo_transicao_fila_v1.py','recuperacao_saj.py','saj_continuidade.py','atalhos_saj.py','peticoes_sigilosas/cadastro_adaptativo.py','limpeza_saj.py']
resumo=[
('Todas','Contagem inicial','Fixa','3 s','Uma vez no início da execução; não a cada processo.'),
('Todas','Digitação do processo nos autos','Por tecla','0,1 s/dígito','20 dígitos correspondem a 2 s de intervalos; mais 0,5 s após Home, 0,5 s após digitar e 0,5 s após Tab.'),
('Abertura pelo Fluxo','Pesquisa para F12','Limite','20 s por espera de resultado','Termina ao confirmar resultado único; verificações a cada 0,2 s. Até 3 tentativas de consulta.'),
('Abertura pelo Fluxo','Retorno do foco para abertura','Limite','20 s','Outras consultas de observação conservam 5 s para retorno do foco.'),
('Abertura pelo Fluxo','Após F12','Mínimo fixo / limite','2 s / 20 s','Abertura usa título e árvore; sem OCR numérico obrigatório. Com Observação, autos são fechados e a próxima linha exige nova abertura. Chamadas internas podem acrescentar tempo.'),
('Autos / sigilo','Árvore disponível','Limite','15 s','Nova verificação a cada até 0,2 s; não é pausa fixa de 15 s.'),
('Autos / sigilo','Preparação do foco da árvore','Limite','2 s','Além da localização da árvore; verificações a cada 0,1 s e pausa de 0,15 s após o clique.'),
('Sigilo de petição','Cadastro parcialmente fora da tela','Limites','3 s para reler dados; 5 s para confirmar fechamento','Rodapé cortado usa Alt+S/Alt+F; estado desconhecido permanece pendente; F5 só após fechar o cadastro.'),
('Sigilo de petição','Clique no Cadastro','Fixa padrão','0,25 s','Pausa de clique da base de petições; algumas chamadas especificam outra pausa.'),
('Sigilo de petição','Conferência dos dados','Limite','0,5 s','Verificações a cada 0,02 s; não inclui inventário/abertura/salvamento.'),
('Sigilo de petição','Após salvar / atualizar lista','Limite','até 15 s em cada conferência','Base tem aguardar_saj_apos_salvar com mínimo de 3 s. Inventário identifica cada ponto; não somar máximos automaticamente.'),
('Sigilo de decisão','Expandir / selecionar / cadeado','Fixas','0,25 s por etapa','Há três pausas de 0,25 s no fluxo direto, além de buscas e rolagem.'),
('Sigilo de decisão','Remover sigilo','Fixa / limites','1 s / 2 s / 5 s','1 s após remover; busca do menu remanescente até 2 s; retorno aos autos até 5 s.'),
('Sigilo de decisão','Localizar alvos','Limites','2 a 3 s por busca explícita','Há buscas genéricas com outros limites; ver inventário.'),
('Juntar PDF','Preencher código','Fixas','0,5 + 0,3 + 1 + 1 s','Clique, F2, colar código e Enter; total explícito de 2,8 s nessa parte.'),
('Juntar PDF','Código / importador','Limites','15 s cada','Espera termina quando o alvo aparece. Importação tem esperas próprias listadas no inventário.'),
('Juntar PDF','Importar / peça aguardando / salvar','Fixas','0,5 + 0,5 + 0,5 s','Três pausas explícitas, além de preencher código e executar importação.'),
('Juntar PDF','Confirmação por Alt+S','Limite','5 s','Apenas quando usada essa alternativa; verifica a cada 0,1 s.'),
('Liberar peças','Clique em Liberar','Fixa','1 s','Quando há peças a liberar.'),
('Liberar peças','spForm transitório','Limite','5 s','Verificação a cada 0,2 s.'),
('Liberar peças','Gravação automática','Limite','15 s','Encerra antes quando o formulário de liberação fecha e os autos estão disponíveis em duas verificações; assinatura tardia é tratada uma vez dentro do mesmo prazo.'),
('Ausência de sigilo/liberação','Avançar para próxima função','Sem pausa adicional intencional','0 s adicional','Conferência e rolagem ainda levam tempo; ausência é resultado normal.'),
('Observação','Consulta','Limites','15 s, até 3 tentativas','Além da pesquisa. Verificação original a cada 0,5 s; rodapé por OCR pode acrescentar processamento.'),
('Observação','Seleção da caixa','Pausas / limites','0,5 s por Espaço; conferência até 1,5 s','Até dois Espaços; último recurso clique com conferência até 5 s. Só observação exige a seleção.'),
('Observação','Botões / editor','Pausas padrão / limites','1 s por clique; fechar até 3 s','Salvar/Fechar podem usar atalhos. O editor possui verificações de foco até 1,5 s e edição até 2 s.'),
('Encerrar pendências / transição','Detecção no integrado','Limite','2 s','Sobrescreve a espera genérica de pendências. Não confundir com TEMPO_PENDENCIAS=15 da base avulsa.'),
('Encerrar pendências / transição','Seleção das caixas','Limites / pausas','até 3 s; pausas de 0,5 s','Os pontos de seleção/confirmar/fechar estão detalhados no inventário.'),
('Funções conjuntas','Juntada → sigilo → liberação','Condicional','sem Fluxo/F12 entre funções','Reutiliza a Digitalização; atualiza a árvore por F5 (rotina de atualização com mínimo de 3 s e limite de 15 s). Só fecha para Observação ou recuperação.'),
('Troca para Observação','Fechar página documental','Limite','5 s','Fechar/Alt+F na Digitalização ou Autos, sem Limpar antes; confirmação da janela nativa.'),
('Próximo processo nos autos e Digitalização','Limpar por clique','Limite','2 s','Se não confirmar, usa Alt+L uma vez.'),
('Próximo processo nos autos e Digitalização','Limpar por Alt+L','Limite','5 s','Limpeza confirmada libera imediatamente o próximo número; intervalo de conferência 0,1 s.'),
('Próximo processo nos autos e Digitalização','Operação de limpeza','Orçamento','15 s','Chamadas internas e o supervisor de recuperação podem impor outros limites.'),
('Recuperação','Ações no mesmo processo','Tentativas','até 3','Até duas repetições por função; não significa repetir gravação incerta.'),
('Recuperação','Reconstruir navegação do mesmo processo','Tentativas / limites por etapa','até 2 recuperações por função','Fecha páginas conhecidas e reabre o caminho; funções independentes continuam após falha. Liberação bloqueada por sigilo pendente. Cadastro até 15 s, fechamento de páginas até 30 s; demais esperas próprias das telas. Sem orçamento global de 10 s.'),
('Recuperação','Conexão SAJ','Limite','até 180 s','Supervisor trata sessão/conexão separadamente; pode exigir pausa técnica.'),
('Buscas genéricas','localizar / localizar_unico','Limites padrão','20 s / 8 s no integrado','Muitas chamadas passam tempo menor; tempo=0 significa uma verificação, não processamento instantâneo.'),
('OCR local','Reconhecer texto','Limites por chamada','15 s padrão; chamadas de 4 e 6 s','Não é mais condição da abertura após F12; pode ocorrer na árvore, rodapé ou recuperação. Chamadas podem ser sequenciais.')]
wb=Workbook();ws=wb.active;ws.title='Resumo';ws.append(['Rotina','Etapa','Tipo','Tempo configurado','Observações'])
for r in resumo:ws.append(r)
inv=wb.create_sheet('Inventário do código');inv.append(['Arquivo','Classe / função','Linha','Tipo','Expressão / valor','Chamada completa'])
const=wb.create_sheet('Constantes');const.append(['Arquivo','Linha','Nome','Valor declarado'])
class Visita(ast.NodeVisitor):
 def __init__(self,arquivo):self.arquivo=arquivo;self.contexto=[]
 def visit_ClassDef(self,n):self.contexto.append(n.name);self.generic_visit(n);self.contexto.pop()
 def visit_FunctionDef(self,n):
  self.contexto.append(n.name)
  for arg,valor in zip(n.args.args[-len(n.args.defaults):] if n.args.defaults else [],n.args.defaults):
   if arg.arg in ('tempo','pausa','timeout','minimo','estabilizar'):self.reg(n,'Padrão de parâmetro',arg.arg+'='+ast.unparse(valor),'assinatura')
  self.generic_visit(n);self.contexto.pop()
 def reg(self,n,t,v,c):inv.append([self.arquivo,'.'.join(self.contexto),n.lineno,t,v,c])
 def visit_Assign(self,n):
  for t in n.targets:
   if isinstance(t,ast.Name) and t.id.startswith(('TEMPO','ESPERA','INTERVALO','PAUSA','MAX_TENTATIVAS')):const.append([self.arquivo,n.lineno,t.id,ast.unparse(n.value)])
  self.generic_visit(n)
 def visit_Call(self,n):
  nome=ast.unparse(n.func);texto=ast.unparse(n)
  if nome.endswith(('.aguardar','.sleep')) and n.args:self.reg(n,'Pausa solicitada',ast.unparse(n.args[0]),texto)
  for k in n.keywords:
   if k.arg in ('tempo','pausa','timeout','interval'):self.reg(n,'Argumento '+k.arg,ast.unparse(k.value),texto)
  self.generic_visit(n)
 def visit_BinOp(self,n):
  if isinstance(n.op,ast.Add) and isinstance(n.left,ast.Call) and ast.unparse(n.left.func).endswith('monotonic'):self.reg(n,'Limite / orçamento',ast.unparse(n.right),ast.unparse(n))
  self.generic_visit(n)
for arquivo in fontes:Visita(arquivo).visit(ast.parse((b/arquivo).read_text(encoding='utf-8-sig')))
notas=wb.create_sheet('Como ler');notas.append(['Nota']);
for s in ['Versão de referência: 1.4.32. Levantamento estático do código, não medição de execução real.','Pausa fixa é uma espera solicitada; limite termina antes quando a condição é satisfeita.','Não somar todos os limites para estimar tempo por processo: há alternativas, laços e caminhos não executados.','O inventário inclui métodos de módulos-base e rotinas avulsas; uma sobrescrita do integrado pode substituí-los. O Resumo identifica as diferenças principais.','Tempo=0 ainda realiza localização/captura; esse custo não aparece como pausa fixa.','Digitação, captura, OCR, latência da máquina virtual e resposta do SAJ acrescentam tempo.','Esperas podem ser interrompidas pelo mecanismo de pausa; retomadas e falhas possuem caminhos próprios.','Fontes e linhas permitem conferir cada chamada. O relatório não altera tempos nem executa operações judiciais.']:notas.append([s])
for sh in wb:
 sh.freeze_panes='A2';sh.auto_filter.ref=sh.dimensions
 for c in sh[1]:c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='07376E')
 for row in sh.iter_rows(min_row=2):
  for c in row:c.alignment=Alignment(vertical='top',wrap_text=True)
 for col in sh.columns:
  letra=col[0].column_letter;sh.column_dimensions[letra].width=min(75,max(18,max(len(str(c.value or '')) for c in list(col)[:40])*.65))
 sh.sheet_view.zoomScale=85
saida=Path(sys.argv[1]) if len(sys.argv)>1 else b/'dist/instalador/RELATORIO_ESPERAS_SAJ_1.4.32.xlsx';saida.parent.mkdir(parents=True,exist_ok=True);wb.save(saida)
print(f'Relatório: {len(resumo)} itens de resumo; {inv.max_row-1} pontos inventariados.')
