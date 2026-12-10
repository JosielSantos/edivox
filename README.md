Esse é o Edivox, o editor de textos do [Sistema Dosvox][sist_dosvox].

Esse repositório serve para eu modificar e adicionar coisas que eu ache legais ao programa.

O repositório começou com o código fonte original, que inevitavelmente ficará desatualizado conforme o programa original sofrer atualizações.

#### Compilação para Windows de 32 bits

Execute `build.bat` com o FPC no PATH e o alvo `i386-win32` instalado.
O executável é gerado em `build\win32\edivox.exe`.

#### Compilação para Windows de 64 bits

Execute `build-win64.bat` com o FPC no PATH e os alvos `i386-win32` e
`x86_64-win64` instalados. O script gera `edivox.exe` e
`dvsapi32.exe` em `build\win64`.

Mantenha os dois executáveis na mesma pasta. O Edivox inicia o auxiliar
automaticamente para usar as vozes COM dos tipos SAPI 4, 5 e 54, inclusive as
instaladas apenas em 32 bits. A seleção da voz continua sendo feita pelos
mesmos índices. O auxiliar roda sem janela nem console e encerra quando o
editor sai, inclusive em caso de encerramento forçado. A ponte usa APIs
disponíveis a partir do Windows 7. O código e o build do auxiliar ficam no
[dvtradutor](dvtradutor).

Veja como rodar os [testes da ponte SAPI](testes/README.md).

#### Mudanças

* Adicionada opção de configuração para especificar o número de espaços ao apertar a tecla tab-  @JosielSantos
* Removidos arquivos de backup edtela2.pas e edarqnovo.pas - @thgcode
* Removida mensagem de configuração "aguarde, configurando" - @thgcode
* Adicionada opção de configuração para especificar se a tecla tab insere "\t" ou espaços - @thgcode
* Adicionada opção de configuração para determinar codificação ao salvar arquivo - @thgcode
* Adicionada opção de configuração para preservar últimas linhas em branco ao salvar o arquivo - @JosielSantos
* Adicionada opção de configuração para usar fim de linha Unix ou Windows - @JosielSantos
* Remodelado o sistema de troca de textos para ser um formulário, para poder adicionar mais opções facilmente - @thgcode

[sist_dosvox]: http://intervox.nce.ufrj.br/dosvox/
