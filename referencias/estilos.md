# Estilos prontos: vitrine, dossie, painel, soft

Medidos quadro a quadro em vídeos de referência e recriados em `scripts/estilos.py`. Saída vertical 1080×1920, 30 fps. O estilo muda paleta, fontes, legenda, transição e componentes; a fala é a mesma.

## Como escolher

| | Vitrine | Dossiê | Painel |
|---|---|---|---|
| Sensação | lançamento de produto | documentário, mistério | notícia rápida |
| Bom para | comparação, números, tutorial, tecnologia | história, polêmica, curiosidade, suspense | novidade, lista de fatos, muita imagem de apoio |
| Precisa de | dados ou telas para mostrar | boa narrativa; quase nenhuma mídia | vídeos ou imagens de apoio |
| Rosto | cartão arredondado embaixo | tela cheia, em poucos momentos | metade de baixo, fixo |
| Trabalho | maior | médio | menor |

Sem dados, evite Vitrine. Sem imagens de apoio, evite Painel. Humor leve combina mal com Dossiê.

**Soft** é a quarta opção: fala direta e limpa, com a pessoa em tela cheia. Precisa de boa fala e pouca mídia; é o menos trabalhoso (seção 4).

## O que vale para todos

- **A animação nasce da palavra.** Todo elemento entra quando é citado. Se a fala não o cita, ele não entra.
- **Uma ideia por tela.** Troque o visual a cada 2 a 4 s, sem deixar dois elementos disputarem o olhar.
- **Uma cor de destaque só**, sempre com o mesmo significado (o assunto, o vencedor, o alerta).
- **Movimento curto, leitura longa:** entrada de 0,1 a 0,4 s e depois parado.
- **Área livre embaixo:** nas telas gráficas, nada importante abaixo de 80% da altura.
- **Abertura forte no quadro 0**, sem tela vazia nem vinheta.
- Fala corrida: as referências têm de 170 a 230 palavras por minuto, com pausas de no máximo cerca de 0,45 s.
- Não copie marca d'água, arroba ou encerramento de rede social que apareçam em vídeo baixado: não fazem parte do estilo.

---

## 1. Vitrine

**Ideia:** interface clara e limpa em que os números se mexem como num aplicativo.

- **Cores:** fundo `#F4F4F6`, texto `#17181A`, cartões brancos com sombra suave, azul `#1673C7`, verde `#1E9E5A` no vencedor. Telas pretas só para número gigante.
- **Fonte:** Inter Tight pesada, espaçamento apertado, título à esquerda com subtítulo cinza.
- **Legenda:** a frase inteira aparece em cinza e cada palavra escurece ao ser falada. A frase troca com desfoque vertical curto. Sobre o rosto fica branca.
- **Transição característica:** um objeto vira a próxima cena. `crescer` (botão ou ícone toma a tela, 0,42 s), `encolher` (a tela vira miniatura, 0,38 s), `mascara` (a cena nova aparece dentro do número, que cresce, 0,6 s). Nas demais, `surgir`.

| Componente | Motivo |
|---|---|
| `marcas` | Dois ícones batem e se afastam: mostra disputa antes de explicar |
| `ranking` | A linha sobe enquanto o número conta: o olho entende "ultrapassou" |
| `barras` | Tamanho comparável de imediato; o selo final diz a diferença |
| `numero` | Tela preta e um número: pausa para o dado mais importante |
| `placar` | Cartões viram um a um: cria expectativa pelo resultado |
| `lista` | Itens marcados na palavra: sensação de progresso |
| `janela` | Cursor clica no botão: transforma uma ação falada em ação vista |
| `midia` | Prova visual; `etapas` mostra em que ponto o processo está |
| `pergunta` | Opções e campo de comentário: convida a responder |

**Evite:** cores demais, sombra forte, texto inclinado, número sem fonte. Preencha `fonte` quando o dado vier de alguém.

## 2. Dossiê

**Ideia:** tela quase preta em que as palavras são a imagem.

- **Cores:** fundo `#05080B` com vinheta, osso `#DAD8C8`, vermelho `#DE1F2B`. Tela inteira vermelha (`#A50B13`) só para o número de impacto. Os vídeos de referência são mais escuros; aqui a paleta foi clareada para ler bem no celular.
- **Fontes:** Inter Tight média para a fala, **Instrument Serif itálica** para a palavra de emoção, JetBrains Mono em etiquetas, Silkscreen no código embaralhado.
- **Legenda:** não há legenda corrida. A frase é montada palavra por palavra, com borrão horizontal de 0,16 s, e a linha se recentraliza. Sobre o rosto, só tarjas com a palavra-chave.
- **Transição característica:** `obturador`, painel claro que cobre metade da tela por 2 quadros.

| Componente | Motivo |
|---|---|
| `frase` | O espectador lê no ritmo da voz e não consegue se adiantar |
| `frase` com `icone` | Disco vermelho e desenho de linha: resume o assunto sem imagem de banco |
| `frase` com `tarja` | A palavra decisiva vira etiqueta |
| `tarjas` | Adjetivos em escada: cada um pesa mais que o anterior |
| `numero` | Algarismos entram da direita com borrão: susto controlado |
| `multidao` | Bonecos se multiplicam do centro: mostra quantidade sem gráfico |
| `documento` | Marca-texto sobre o trecho real: dá credibilidade |
| `decifrar` | Letras embaralhadas até o nome: revela segredo |
| `fila` | Dois itens trocam de lugar e um recebe carimbo: mostra prioridade invertida |

Ícones: `play pausa pessoa casal tesoura chip rede infinito globo cadeado coracao lampada`.

**Evite:** mais de uma palavra em serifa por linha, vermelho em toda cena, trecho de documento inventado. Use `documento` só com texto verdadeiro e cite a origem em `fonte`.

## 3. Painel

**Ideia:** tela dividida ao meio; em cima a prova, embaixo quem fala.

- **Cores:** fundo `#E7EEF0`, preto `#0B1013`, laranja-queimado `#D9714F` só na palavra que importa.
- **Fonte:** Inter Tight extrapesada, maiúsculas.
- **Legenda:** etiqueta preta sobre a linha que divide a tela. Palavras futuras ficam apagadas; a palavra de `destaques` fica laranja só ao ser falada. Com rosto em tela cheia, a etiqueta é branca e desce para o peito.
- **Gancho:** nos primeiros 2 a 3,4 s, um título de duas linhas substitui a legenda. `*asteriscos*` marcam a parte laranja.
- **Transição característica:** corte seco. O ritmo vem da troca de imagem, a cada 2 a 4 s, e da alternância entre `dividido`, `arte` e `rosto`.

| Componente | Motivo |
|---|---|
| `midia` | Imagem de apoio com zoom lento; várias em `midias` |
| `valor` | Valor antigo riscado e novo contando: contraste em um segundo |
| `escala` | Níveis acendem até o crítico: tensão crescente |
| `acesso` | Cadeado, nomes e estado: explica quem pode usar |
| `cta` | Palavra gigante para comentar: pedido único e claro |

**Evite:** transição enfeitada, cartão cobrindo o rosto, texto pequeno sobre a imagem. Mídia que já tem legenda queimada compete com a etiqueta.


## 4. Soft

**Ideia:** parece que quase não houve edição. A pessoa segura o vídeo; o gráfico só aparece quando ajuda a entender.

- **Cores:** fundo `#F4F3F1` com pontinhos quase invisíveis, texto `#141414`, cartões brancos, um único destaque laranja `#F0551F`. Sobre o vídeo, texto branco com sombra difusa, nunca contorno.
- **Legenda simples:** uma linha centralizada no peito, em minúsculas; cada palavra surge ao ser dita.
- **Legenda de ênfase:** pilha à esquerda em três pesos: linha fina pequena, palavra pesada grande, palavra em **Instrument Serif itálica**. As grandes entram por um **bloco sólido** que cobre o lugar da palavra por 3 quadros e some. Use em uma frase a cada 3 a 5 s, na palavra que carrega o sentido.
- **Telas claras:** entram deslizando da direita em 0,27 s, com o rosto ao vivo numa bolha embaixo à direita. No máximo 3 ou 4 por minuto, de 3 a 8 s.
- **Transição entre dois rostos:** corte seco. `chicote` (borrão lateral) só na virada de assunto, uma vez por vídeo.
- **Câmera:** aproximação lenta de até 5%. Sem tremor, clarão, partícula, glitch ou texto atrás da pessoa.
- **Som:** sem música. Sopro grave nas telas que deslizam, clique em botões, toque bem baixo nos blocos. Os arquivos estão em `sons/`. Impacto, só um, na abertura.
- **Ritmo:** corte recomeços e silêncios acima de 0,3 s, mas deixe cerca de 0,13 s depois de cada frase, para respirar.

| Componente | Onde | Motivo |
|---|---|---|
| `cartao` | sobre o rosto | dá nome a algo citado; o botão muda de estado na palavra (`clica`, `feito`) |
| `comentar` | sobre o rosto | mostra exatamente o que escrever |
| `icones` | sobre o rosto | curtir, seguir, estrela: um por palavra |
| `carrossel` | tela clara | vários exemplos de uma vez; `foco` contorna um deles |
| `linha` | tela clara | prévia com linha do tempo que enche de etiquetas |
| `alternar` | tela clara | contraste entre duas opções; `"midia": "rosto"` mostra o próprio vídeo |
| `lista` | tela clara | condições ou passos marcados na fala |

**Legendas no roteiro:** `"legendas": ["~uma edição|*mais|_simples,"]`. `|` separa linhas; `~` fina, `*` pesada, `_` serifada. O texto precisa bater com as palavras faladas, na ordem. O que não estiver na lista vira legenda simples sozinho. A legenda desce sozinha se o queixo estiver baixo (precisa de `track.json`).

**Evite:** pilha de ênfase em toda frase, mais de um cartão por vez, ícone sem função, texto sobre o rosto.

---

## Formato do roteiro

```json
{
  "destaques": ["skill", "graça"],
  "gancho": {"dura": 2.5, "linhas": ["TE COBRAM PRA ENSINAR,", "EU VOU *DAR DE GRAÇA*"]},
  "cortar": true,
  "cenas": [
    {"ini": 20.3, "fim": 22.3, "layout": "dividido", "tipo": "midia", "midia": "apoio.mp4@12.5"},
    {"ini": 22.3, "fim": 25.2, "layout": "dividido", "tipo": "valor", "em": "não",
     "antes": {"texto": "R$ 97", "valor": 97, "sub": "para aprender"},
     "depois": {"texto": "R$ 0", "valor": 0, "pre": "R$ ", "sub": "minha skill"}}
  ]
}
```

- `ini` e `fim`: segundos do vídeo **original**, sem buraco entre cenas. O primeiro `ini` e o último `fim` definem o corte.
- `layout`: `arte` (gráfico em tela cheia, padrão), `dividido`, `rosto`.
- `em`, `bate`, `clica`, `troca`: segundo do original **ou palavra falada na cena** (`"em": "de graça"`). Palavra não encontrada gera erro com a cena.
- `cortar: true` usa `seg.json` do `cortes.py`; ou passe `trechos: [[a,b],...]`.
- `entrada`: troca a transição. `crescer` e `encolher` aceitam `origem: [x0,y0,x1,y1]`; `mascara` exige um `numero` antes.
- Mídia: caminho relativo ao roteiro. `arq.mp4@12.5` começa em 12,5 s; `"#cor1,#cor2"` gera textura.
- `cores`: substitui a paleta, por exemplo `{"ac": "#7A3CFF"}`. `efeitos`: volume dos sons (padrão 1, `0` desliga).

| Tipo | Campos além de `titulo`, `sub`, `fonte` |
|---|---|
| vitrine `marcas` | `a`, `b` (`nome`, `icone` ou `texto`+`cor`+`tinta`, `em`), `bate`, `junta` |
| `ranking` | `linhas` [[nome, valor, arte?]], `sobe`, `de`, `em`, `dura` |
| `barras` | `itens` (`nome`, `valor`, `arte`, `em`), `max`, `pre`, `suf`, `casas`, `dif` (`texto`, `em`) |
| `numero` | `valor`, `de`, `pre`, `suf`, `casas`, `em`, `sub` |
| `placar` | `a`, `b` (`nome`, `arte`, `img`), `itens` (`nome`, `sub`, `valor`, `lado`, `em`) |
| `lista` | `itens` (texto ou `texto`, `em`, `risca`) |
| `janela` | `midia`, `botao`, `clica` |
| `midia` | `midia`, `prop`, `rotulo`, `etapas` (`texto`, `em`) |
| `pergunta` | `opcoes`, `campo`, `em` |
| dossie `frase` | `texto` (vazio = usa a fala), `enfase`, `icone`, `tarja` (`texto`, `verm`, `em`), `tam` |
| `tarjas` | `texto`, `itens` (`texto`, `verm`, `risca`, `em`) |
| `numero` | `valor`, `pre`, `suf`, `linhas` |
| `multidao` | `texto`, `enfase`, `tarja`, `escala`, `dura` |
| `documento` | `trecho`, `marca` (palavras exatas), `em`, `enfase` |
| `decifrar` | `texto`, `etiquetas`, `em` |
| `fila` | `itens` (2), `troca`, `carimbo`, `em`, `enfase` |
| rosto no dossiê | `tarjas` (`texto`, `em`, `fim`, `verm`, `risca`, `y`) |
| painel `midia` | `midia` ou `midias` (`midia`, `em`), `prop`, `credito` |
| `valor` | `antes`, `depois` (`texto`, `valor`, `pre`, `suf`, `casas`, `sub`), `em` |
| `escala` | `niveis`, `ativo` (começa em 0), `nota`, `em` |
| `acesso` | `itens`, `estado` (`texto`, `em`) |
| `cta` | `acao`, `palavra`, `sub`, `em` |
| soft (todos) | `layout` `rosto` ou `arte`; `bolha: false` tira o rosto da tela clara; `zoom`, `alvo` (altura do rosto); `entrada`: `corte`, `deslizar`, `chicote` |
| `cartao` | `cartao` (título), `sub`, `icone`, `em`, `some`, `botao`, `clica`, `feito` |
| `comentar` | `campo`, `em` (começa a digitar), `entra`, `some`, `dica` |
| `icones` | `itens` (`icone`, `texto`, `em`) |
| `carrossel` | `itens` (`midia`, `texto`), `foco`, `em` |
| `linha` | `titulo`, `icone`, `midia`, `itens` (`texto`, `em`) |
| `alternar` | `opcoes` (2: `texto`, `midia`; a segunda com `em`) |
| `lista` | `titulo`, `icone`, `itens` (`texto`, `sub`, `em`, `icone`, `alerta`) |
| soft, na raiz | `legendas`, `proprios` (nomes que mantêm maiúscula), `escurecer` (s no fim), `sons` ([{`em` em segundos do original, `som`}]) |

Ícones do Soft: `comentar curtir seguir estrela certo cadeado enviar mensagem pasta tocar brilho`, ou um PNG da pasta do roteiro.
Exemplos: `exemplos/roteiro_vitrine.json`, `roteiro_dossie.json`, `roteiro_painel.json`, `roteiro_soft.json`. Os tempos deles são fictícios.

## Som

Os efeitos são sintetizados pelo script e abaixam sozinhos sob a fala. São escolha desta skill: a medição das referências não permitiu separar com segurança efeito, música e voz. Vitrine: cliques e sopros. Dossiê: grave, obturador, carimbo. Painel: quase silencioso. Soft: usa os arquivos de `sons/`; os cliques foram escolhidos e os sopros criados por medição de espectro e duração na referência.

## Criar um novo estilo a partir de uma referência

1. `ffprobe`, folha com 1 quadro por segundo e folhas densas (15 quadros por segundo) nas transições.
2. Transcreva e ligue cada animação à palavra que a dispara.
3. Anote: fundo e cores (medir pixel), fonte, posição da legenda, tempo de entrada, transição, componentes e o motivo de cada um.
4. Descarte o que é da plataforma ou da marca do autor. Reproduza a linguagem visual, não o conteúdo, a logo ou o rosto.
5. Em `estilos.py`: nova entrada em `TEMA` e em `COMP`, função de legenda e transição padrão.
