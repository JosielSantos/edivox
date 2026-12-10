# Testes da ponte SAPI

Execute na raiz do Edivox, em um Windows de 64 bits com Python 3.8 ou posterior,
FPC com os alvos i386-win32 e x86_64-win64 e ao menos uma voz SAPI 5 de 32 bits:

```powershell
python testes/sapi.py
```

O script compila o editor e o auxiliar e testa a enumeração, a seleção, a fala
assíncrona, a interrupção e a rejeição de um índice inválido. Também verifica
que o auxiliar encerra quando seu criador morre ou já terminou antes da
inicialização, mesmo enquanto o pipe continua aberto.

Use `--models 4 5 54` para incluir o SAPI 4 em uma máquina que tenha uma voz
desse tipo. Use `--voice NOME` para selecionar uma voz específica nos modos
5 e 54 pelo nome ou por parte dele.

Para testar a janela do editor, informe o diretório de uma instalação do Dosvox
e o índice de uma voz SAPI 5 de 32 bits. O exemplo abaixo usa a voz de índice 6.

```powershell
python testes/sapi.py --models 4 5 54 --voice eSpeak-pt+thiago --winvox D:\winvox --editor-voice 6
```

O teste da janela verifica que o auxiliar fica invisível e sai junto com o
editor por Esc, pelo fechamento da janela ou por término forçado. Ele
cria um `Dosvox.ini` temporário no perfil do usuário e só roda quando esse
arquivo ainda não existe.
