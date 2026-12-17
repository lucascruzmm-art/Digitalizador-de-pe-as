"""Digitação curta com eventos reais e conferência após atualizações do campo."""
def digitar_codigo(page,localizar,valor,verificar,guard):
    for _ in range(3):
        verificar();guard();campo=localizar()
        if campo is None:raise ValueError('Pesquisa da Vara indisponível.')
        campo.evaluate('(e)=>e.focus()');campo.press('Control+a',timeout=2500);campo.press('Backspace',timeout=2500)
        prefixo=''
        for digito in valor:
            verificar();guard();campo=localizar()
            if campo is None or campo.input_value(timeout=2500)!=prefixo:break
            campo.evaluate('(e)=>e.focus()')
            if not campo.evaluate('(e)=>e.isConnected && document.activeElement===e'):break
            page.keyboard.type(digito,delay=20);prefixo+=digito
        for _ in range(6):
            verificar();guard();campo=localizar()
            if campo is not None and campo.input_value(timeout=2500)==valor:return campo
            page.wait_for_timeout(50)
    raise ValueError('Código completo não confirmado após três tentativas.')
