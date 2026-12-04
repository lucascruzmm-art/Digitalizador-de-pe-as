import sys, time
from pathlib import Path

def ler_arvore_com_ocr_windows(imagem, verificar, tempo=15):
    """OCR local do Windows; a captura temporária não sai da máquina."""
    import base64
    import json
    import os
    import subprocess
    import tempfile
    script = r'''
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime]
$null = [Windows.Storage.FileAccessMode, Windows.Storage, ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.IRandomAccessStream, Windows.Storage.Streams, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrResult, Windows.Foundation, ContentType=WindowsRuntime]
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
} | Select-Object -First 1
function Await($operation, [Type]$resultType) {
    $task = $asTask.MakeGenericMethod($resultType).Invoke($null, @($operation))
    $task.Wait()
    return $task.Result
}
$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($env:SISBAJUD_OCR_IMAGEM)) ([Windows.Storage.StorageFile])
$stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
try {
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
    if ($null -eq $engine) {
        $language = [Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages | Select-Object -First 1
        if ($null -ne $language) { $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($language) }
    }
    if ($null -eq $engine) { throw 'O reconhecimento de texto do Windows não está disponível para os idiomas instalados.' }
    $result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
    $lines = @($result.Lines | ForEach-Object {
        $words = @($_.Words)
        if ($words.Count -gt 0) {
            $left = ($words | ForEach-Object {$_.BoundingRect.X} | Measure-Object -Minimum).Minimum
            $top = ($words | ForEach-Object {$_.BoundingRect.Y} | Measure-Object -Minimum).Minimum
            $right = ($words | ForEach-Object {$_.BoundingRect.X + $_.BoundingRect.Width} | Measure-Object -Maximum).Maximum
            $bottom = ($words | ForEach-Object {$_.BoundingRect.Y + $_.BoundingRect.Height} | Measure-Object -Maximum).Maximum
            $lineText = $_.Text
            $wordBoxes = @($words | ForEach-Object {
                [PSCustomObject]@{text=$_.Text; left=$_.BoundingRect.X; top=$_.BoundingRect.Y; width=$_.BoundingRect.Width; height=$_.BoundingRect.Height}
            })
            [PSCustomObject]@{text=$lineText; left=$left; top=$top; width=($right-$left); height=($bottom-$top); words=$wordBoxes}
        }
    })
    ConvertTo-Json -InputObject $lines -Compress -Depth 6
} finally { $bitmap.Dispose(); $stream.Dispose() }
'''
    if sys.platform != 'win32':
        raise RuntimeError('A leitura da tela requer o reconhecimento de texto local do Windows.')
    verificar()
    escala = min(2., 2000. / max(imagem.size))
    with tempfile.TemporaryDirectory(prefix='sisbajud_ocr_') as pasta:
        caminho = Path(pasta) / 'lista.png'
        imagem.resize((int(imagem.width * escala), int(imagem.height * escala))).save(caminho)
        ambiente = dict(os.environ, SISBAJUD_OCR_IMAGEM=str(caminho))
        comando = ['powershell.exe', '-NoProfile', '-NonInteractive', '-EncodedCommand',
                   base64.b64encode(script.encode('utf-16-le')).decode('ascii')]
        processo = subprocess.Popen(comando, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   env=ambiente, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        limite = time.monotonic() + tempo
        try:
            # communicate drena stdout e stderr enquanto o PowerShell produz JSON.
            # Esperar poll() antes da leitura bloqueia quando a saída enche o pipe.
            while True:
                verificar()
                restante = limite - time.monotonic()
                if restante <= 0:
                    raise RuntimeError('O reconhecimento de texto local excedeu o prazo; nenhuma ação adicional foi enviada ao navegador.')
                try:
                    saida, erro = processo.communicate(timeout=min(.05, restante))
                    break
                except subprocess.TimeoutExpired:
                    continue
            if processo.returncode:
                detalhe = erro.decode('utf-8-sig', errors='replace').strip()
                raise RuntimeError('Falha no reconhecimento local da tela: ' + detalhe[:700])
            linhas = json.loads(saida.decode('utf-8-sig'))
            if not isinstance(linhas, list):
                raise RuntimeError('O reconhecimento da tela não retornou linhas válidas.')
            resultado = []
            for linha in linhas:
                item = dict(text=str(linha['text']), **{k:float(linha[k])/escala for k in ('left','top','width','height')})
                if linha.get('words'):
                    item['words'] = [dict(text=str(p['text']), **{k:float(p[k])/escala for k in ('left','top','width','height')}) for p in linha['words']]
                resultado.append(item)
            return resultado
        finally:
            if processo.poll() is None:
                processo.kill()
                processo.communicate()
