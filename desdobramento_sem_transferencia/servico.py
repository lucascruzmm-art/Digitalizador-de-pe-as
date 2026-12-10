"""Playwright é criado e utilizado exclusivamente na thread do serviço."""
if __package__:
    from .navegador import verificar_conexao,escolher_pagina
    from .motor import executar_com_pagina
else:
    from navegador import verificar_conexao,escolher_pagina
    from motor import executar_com_pagina


def executar_sessao(endereco,identificador,registros,pasta_base,**kwargs):
    from playwright.sync_api import sync_playwright
    endereco=verificar_conexao(endereco)
    with sync_playwright() as p:
        browser=p.chromium.connect_over_cdp(endereco,timeout=15000)
        page=escolher_pagina(browser,identificador)
        if kwargs.pop('desbloquear_irrisorios',False):
            if __package__:from .desbloqueio import executar_com_pagina as executar_desbloqueio
            else:from desbloqueio import executar_com_pagina as executar_desbloqueio
            return executar_desbloqueio(page,registros,pasta_base,**kwargs)
        return executar_com_pagina(page,registros,pasta_base,**kwargs)
    # Nunca fechar browser/context do usuário ao desconectar.
