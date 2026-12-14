"""Registro individual durável e relatórios periódicos do relacionamento."""
import copy
import hashlib
import json
import os
import threading
import time
from collections import Counter, defaultdict
from pathlib import Path
if __package__:
    from . import sisbajud_core as core
    from .planilhas import exportar_excel, SUCESSOS
else:
    import sisbajud_core as core
    from planilhas import exportar_excel, SUCESSOS

REGISTRO = 'REGISTRO_RELACIONAMENTO.jsonl'
METADADOS = 'EXECUCAO_RELACIONAMENTO.json'
INTERVALO_PROCESSOS = 20
INTERVALO_SEGUNDOS = 60


def assinatura(registros):
    entrada = [[r['linha'], r['processo'], r['documento'], r.get('apto_consulta', True)] for r in registros]
    return hashlib.sha256(json.dumps(entrada, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def ler_registro(caminho):
    """Não altera o histórico; ignora somente um último evento incompleto."""
    with Path(caminho).open('rb') as arquivo:
        primeira = arquivo.readline()
        if not primeira.endswith(b'\n'):
            raise ValueError('Cabeçalho incompleto no registro de relacionamento.')
        cabecalho = json.loads(primeira)
        if not isinstance(cabecalho,dict) or cabecalho.get('tipo') != 'relacionamento' or cabecalho.get('schema') != 1:
            raise ValueError('Formato de registro de relacionamento desconhecido.')
        resultados = {r['processo']:r for r in cabecalho.get('anteriores', [])}; seq = 0
        for linha in arquivo:
            if not linha.endswith(b'\n'):
                break
            evento = json.loads(linha)
            if evento.get('seq') != seq+1:
                raise ValueError('Sequência inconsistente no registro de relacionamento.')
            valores = evento.get('valores')
            if not isinstance(valores, list) or len(valores) != 4:
                raise ValueError('Resultado inválido no registro de relacionamento.')
            processo = core.formatar_cnj(evento['processo'])
            if not isinstance(evento['documento'], str):
                raise ValueError('Documento inválido no registro de relacionamento.')
            resultados[processo] = dict(processo=processo, documento=evento['documento'], valores=valores)
            seq += 1
    return cabecalho, resultados


def recuperar_execucao(pasta_base, registros):
    """Oferece a última execução pendente do mesmo conjunto de linhas."""
    if not str(pasta_base).strip():
        return None
    fingerprint = assinatura(registros)
    candidatos = sorted(Path(pasta_base).glob('Execucao_*/'+METADADOS),
                        key=lambda p: p.stat().st_mtime_ns, reverse=True)
    for caminho in candidatos:
        try:meta = json.loads(caminho.read_text(encoding='utf-8'))
        except (OSError,ValueError):continue
        if not isinstance(meta,dict):continue
        if meta.get('assinatura') != fingerprint:
            continue
        if meta.get('situacao') == 'CONCLUIDO' and not meta.get('relatorio_pendente'):
            return None
        if not isinstance(meta.get('processos'),list) or any(not isinstance(p,str) for p in meta['processos']):
            raise ValueError('Controle de retomada inválido; histórico preservado.')
        registro = caminho.parent/REGISTRO
        cabecalho, resultados = ler_registro(registro)
        if cabecalho.get('assinatura') != fingerprint:
            raise ValueError('Registro e planilha não correspondem; histórico preservado.')
        for r in registros:
            salvo = resultados.get(r['processo'])
            if salvo and r.get('apto_consulta', True):
                if salvo['documento'] != r['documento']:
                    raise ValueError('Documento do histórico difere da planilha.')
                status, qtd, detalhe, data = salvo['valores']
                r.update(resultado=status, quantidade=qtd, detalhe=detalhe, data_hora=data)
        return dict(pasta=str(caminho.parent.resolve()), registro=str(registro.resolve()),
                    processos=meta['processos'], resultados=len(resultados))
    return None


class Armazenamento:
    def __init__(self, dados, entrada, extras, evento, log, *, intervalo_processos=INTERVALO_PROCESSOS,
                 intervalo_segundos=INTERVALO_SEGUNDOS, preservar_resultados_anteriores=False,
                 desconsiderar_anteriores=()):
        self.dados = dados; self.entrada = entrada; self.extras = extras
        self.evento = evento; self.log = log
        self.intervalo_processos = intervalo_processos; self.intervalo_segundos = intervalo_segundos
        self.lock = threading.RLock(); self.io_lock = threading.Lock(); self.parar_timer = threading.Event()
        self.seq = 0; self.seq_salva = -1; self.gravacoes = 0
        self.ultima_gravacao = time.monotonic(); self.ultima_tentativa = self.ultima_gravacao
        self.erro_relatorio = ''; self.erros_iniciais = []
        self.entrada_pendente = False
        self.indice = defaultdict(list)
        for r in dados:
            if r.get('apto_consulta', True):
                self.indice[r['processo']].append(r)
        self.assinatura = assinatura(dados)
        selecionados={r['processo'] for r in entrada}
        desconsiderados={core.formatar_cnj(p) for p in desconsiderar_anteriores}
        self.anteriores={r['processo']:dict(processo=r['processo'],documento=r['documento'],
                        valores=[r['resultado'],r.get('quantidade',''),r.get('detalhe',''),r.get('data_hora','')])
                        for r in dados if (r['processo'] not in selecionados or preservar_resultados_anteriores)
                        and r.get('apto_consulta',True) and r['resultado']!='PENDENTE' and r['processo'] not in desconsiderados}
        self.preservar_anteriores=preservar_resultados_anteriores
        self.resultados = {}; self.docs = {}; self.motivo = 'EM ANDAMENTO'; self.timer = None

    def _meta(self, situacao):
        return dict(schema=1, tipo='relacionamento', assinatura=self.assinatura,
                    processos=list(dict.fromkeys(r['processo'] for r in self.entrada)),
                    situacao=situacao, registrados=self.seq, gravacoes_excel=self.gravacoes,
                    relatorio_pendente=bool(self.erro_relatorio or self.erros_iniciais or self.entrada_pendente))

    def _salvar_meta(self, situacao):
        caminho = self.pasta/METADADOS; tmp = caminho.with_suffix('.tmp')
        with tmp.open('w', encoding='utf-8') as f:
            json.dump(self._meta(situacao), f, ensure_ascii=False, indent=2)
            f.flush(); os.fsync(f.fileno())
        os.replace(tmp, caminho)

    def iniciar(self, pasta, resultados, docs):
        self.pasta = Path(pasta); self.docs = dict(docs)
        self.docs.update({r['processo']:r['documento'] for r in self.entrada})
        self.resultados = dict(resultados, **self.extras)
        if self.preservar_anteriores:
            self.resultados.update({p:r['valores'] for p,r in self.anteriores.items() if p in self.resultados})
        for processo, valores in self.resultados.items():
            self._aplicar(processo, valores)
        self.caminho = self.pasta/REGISTRO
        cabecalho = dict(schema=1, tipo='relacionamento', assinatura=self.assinatura, anteriores=list(self.anteriores.values()))
        self.arquivo = None
        try:
            self.arquivo = self.caminho.open('xb')
            self.arquivo.write((json.dumps(cabecalho)+'\n').encode())
            self.arquivo.flush(); os.fsync(self.arquivo.fileno())
        except OSError as exc:
            if self.arquivo is not None:self.arquivo.close()
            raise core.FalhaRegistro('Não foi possível criar o registro individual: '+str(exc)) from exc
        self.evento('pasta', str(self.pasta.resolve()))
        self.evento('registro', str(self.caminho.resolve()))
        self.entrada_inicial = copy.deepcopy(self.entrada)
        try:
            exportar_excel(self.pasta/'ENTRADA_CONSULTADA.xlsx', self.entrada_inicial)
        except Exception as exc:
            self.entrada_pendente = True; self.log('Entrada consultada pendente: '+str(exc))
        self.evento('linhas', copy.deepcopy(self.dados))
        self.gravar(forcar=True)
        self.timer = threading.Thread(target=self._temporizador, daemon=True, name='relatorios-relacionamento')
        self.timer.start()

    def _aplicar(self, processo, valores):
        status, qtd, detalhe, data = valores
        mudancas = self.indice.get(processo, [])
        for r in mudancas:
            r.update(resultado=status, quantidade=qtd, detalhe=detalhe, data_hora=data)
        return mudancas

    def registrar(self, processo, valores):
        with self.lock:
            evento = dict(seq=self.seq+1, processo=processo, documento=self.docs.get(processo, ''), valores=list(valores))
            try:
                self.arquivo.write((json.dumps(evento, ensure_ascii=False)+'\n').encode())
                self.arquivo.flush(); os.fsync(self.arquivo.fileno())
            except OSError as exc:
                raise core.FalhaRegistro('Falha ao registrar resultado de '+processo+': '+str(exc)) from exc
            self.seq += 1; self.resultados[processo] = list(valores)
            mudancas = copy.deepcopy(self._aplicar(processo, valores))
            salvar_agora = self.seq-self.seq_salva >= self.intervalo_processos
        self.evento('linhas_alteradas', mudancas)
        if salvar_agora:
            self.gravar()

    def _temporizador(self):
        while not self.parar_timer.wait(min(1, self.intervalo_segundos)):
            with self.lock:
                devido = (self.seq != self.seq_salva or bool(self.erro_relatorio)) and time.monotonic()-self.ultima_tentativa >= self.intervalo_segundos
            if devido:
                self.gravar()

    def gravar(self, forcar=False):
        with self.io_lock:
            with self.lock:
                if not forcar and self.seq == self.seq_salva and not self.erro_relatorio:
                    return
                seq = self.seq; dados = copy.deepcopy(self.dados)
                resultados = copy.deepcopy(self.resultados); docs = dict(self.docs)
                self.ultima_tentativa = time.monotonic()
            try:
                if self.entrada_pendente:
                    exportar_excel(self.pasta/'ENTRADA_CONSULTADA.xlsx', self.entrada_inicial)
                    self.entrada_pendente = False
                geral = [[p,*v,docs.get(p,'')] for p,v in resultados.items()]
                geral.extend([r['processo'],r['resultado'],'',r['detalhe'],r['data_hora'],r['documento_original']]
                             for r in self.entrada if not r.get('apto_consulta', True))
                core._xlsx_atomico(self.pasta/'RESULTADO_GERAL.xlsx',
                    ['PROCESSO','STATUS','RELACIONAMENTOS','DETALHE','DATA_HORA','DOCUMENTO'], geral)
                core._xlsx_atomico(self.pasta/'SEM_RELACIONAMENTO.xlsx', ['PROCESSO','STATUS'],
                    ([p,v[0]] for p,v in resultados.items() if v[0]=='SEM RELACIONAMENTO'))
                core._xlsx_atomico(self.pasta/'Processos_pendentes.xlsx', ['processo','cpf_cnpj'],
                    ([p,docs.get(p,'')] for p,v in resultados.items() if v[0] not in SUCESSOS))
                exportar_excel(self.pasta/'RESULTADO.xlsx', dados)
                with self.lock:
                    anterior = self.erro_relatorio; self.erro_relatorio = ''
                    self.seq_salva = seq; self.gravacoes += 1; self.ultima_gravacao = time.monotonic()
                    self._salvar_meta(self.motivo)
                if anterior:
                    self.log('Relatórios atualizados; registro individual preservado.')
            except Exception as exc:
                mensagem = 'Relatório pendente de atualização; resultados preservados no registro individual. '+str(exc)
                with self.lock:
                    avisar = not self.erro_relatorio; self.erro_relatorio = mensagem
                if avisar:
                    self.log(mensagem); self.evento('mensagem', mensagem)

    def finalizar(self, motivo):
        self.parar_timer.set()
        if self.timer:
            self.timer.join()
        contagens = Counter(r['resultado'] for r in self.entrada)
        pendencias = any(s not in SUCESSOS for s in contagens)
        self.motivo = 'CONCLUIDO COM PENDENCIAS' if motivo=='CONCLUIDO' and pendencias else motivo
        try:
            self.gravar(forcar=True)
            try:
                self._salvar_meta(self.motivo)
            except OSError as exc:
                self.erros_iniciais.append('Controle da retomada: '+str(exc)); self.log(self.erros_iniciais[-1])
            self.evento('linhas', copy.deepcopy(self.dados))
        finally:
            self.arquivo.close()

    def resumo(self):
        return dict(registro_individual=self.caminho, gravacoes_excel=self.gravacoes,
                    relatorio_pendente=bool(self.erro_relatorio or self.erros_iniciais or self.entrada_pendente))
