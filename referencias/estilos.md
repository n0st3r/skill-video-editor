# Estilos prontos: vitrine, dossie, painel, air-back

Vitrine, Dossiê e Painel foram medidos quadro a quadro em três vídeos de referência e recriados em `scripts/estilos.py`. O Air-Back é próprio, em `scripts/airback.py`. Saída vertical 1080×1920, 30 fps. O estilo muda paleta, fontes, legenda, transição e componentes; a fala é a mesma.

## Como escolher

| | Vitrine | Dossiê | Painel | Air-Back |
|---|---|---|---|---|
| Sensação | lançamento de produto | documentário, mistério | notícia rápida | a pessoa num estúdio com objetos no ar |
| Bom para | comparação, números, tutorial, tecnologia | história, polêmica, curiosidade, suspense | novidade, lista de fatos, muita imagem de apoio | fala direta, anúncio, divulgação |
| Precisa de | dados ou telas para mostrar | boa narrativa; quase nenhuma mídia | vídeos ou imagens de apoio | recorte da pessoa, rosto rastreado e parede livre ao lado |
| Rosto | cartão arredondado embaixo | tela cheia, em poucos momentos | metade de baixo, fixo | tela cheia o tempo todo |
| Trabalho | maior | médio | menor | menor no roteiro, maior no render |

Sem dados, evite Vitrine. Sem imagens de apoio, evite Painel. Humor leve combina mal com Dossiê.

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

## 4. Air-Back

**Ideia:** a pessoa fala em tela cheia e o que ela cita aparece no ar, atrás dela, como se estivesse na sala.

- **Camadas:** parede → sombra → objeto ou texto → pessoa recortada → legenda. A mão que passa na frente cobre o objeto.
- **Objetos:** gerados por código na placa de vídeo, com metal, plástico e vidro, reflexo de estúdio e sombra. Nenhum modelo ou imagem é baixado.
- **Luz:** cada objeto ilumina o rosto (malha 3D do `track.json`), a roupa e a parede com a própria cor.
- **Câmera:** a pessoa desliza para o lado oposto ao objeto e desce quando entra texto atrás da cabeça.
- **Legenda:** Anton branca com contorno; a palavra falada fica amarela e salta.

| Objeto | Combina com |
|---|---|
| `balao` | saudação, conversa, comentário |
| `claquete` | vídeo, gravação, começo; bate na palavra de `bate` |
| `raio` | rapidez, energia, novidade; solta descargas |
| `engrenagens` | automação, processo, sistema |
| `play` | vídeo, edição, canal |
| `estrela` | qualidade, destaque, nota |
| `ampulheta` | espera, prazo, "em breve" |

```json
{
  "objetos": [
    {"tipo": "claquete", "em": "vídeo", "bate": "teste", "texto": "Vídeo teste"},
    {"tipo": "engrenagens", "em": "automação", "lado": "esquerda"}
  ],
  "destaques": [{"linhas": ["muito", "legal"]}],
  "zooms": [{"em": "automação", "forca": 0.09}]
}
```

- `ini`, `fim`, `trechos`, `cortar` e `efeitos` funcionam como nos outros estilos; sem `ini` e `fim`, usa da primeira à última palavra.
- `em`, `fim` e `bate`: segundo do original ou palavra falada, procurada a partir do item anterior.
- `objetos`: `tipo`, `em`, `fim` (padrão: 2,2 s ou o próximo item), `lado` (`direita` ou `esquerda`), `x`, `y`, `escala`, `luz` (`"#3A8BFF"`), `forca` da luz e `texto` (só na claquete).
- `destaques`: texto gigante atrás da cabeça. Uma ou duas linhas curtas; cada uma entra quando é falada e sai da legenda. Se a palavra falada for outra, use `{"texto": "...", "em": ...}`. `estrelas: false` tira as estrelas.
- `zooms`: `em`, `dura`, `forca`. `legenda: false` desliga a legenda; `quebras` fixa os grupos, com todas as palavras faladas na ordem, menos as dos destaques.

**Antes:** `preparar.py`, `transcrever.py`, `rastrear.py` e `recortar.py` sem intervalo. O render leva mais tempo que o dos outros estilos.

**Evite:** objeto a cada palavra, dois destaques em menos de 5 s, rosto que ocupa a largura toda (o objeto some atrás da cabeça; grave um pouco mais de longe), `lado` sem parede livre no vídeo original (confira no `still`).

---

## Formato do roteiro (Vitrine, Dossiê e Painel)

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

Exemplos: `exemplos/roteiro_vitrine.json`, `roteiro_dossie.json`, `roteiro_painel.json`, `roteiro_air-back.json`. Os tempos deles são fictícios.

## Som

Os efeitos são sintetizados pelo script e abaixam sozinhos sob a fala. São escolha desta skill: a medição das referências não permitiu separar com segurança efeito, música e voz. Vitrine: cliques e sopros. Dossiê: grave, obturador, carimbo. Painel: quase silencioso. Air-Back: um som por objeto.

## Criar outro estilo a partir de uma referência

1. `ffprobe`, folha com 1 quadro por segundo e folhas densas (15 quadros por segundo) nas transições.
2. Transcreva e ligue cada animação à palavra que a dispara.
3. Anote: fundo e cores (medir pixel), fonte, posição da legenda, tempo de entrada, transição, componentes e o motivo de cada um.
4. Descarte o que é da plataforma ou da marca do autor. Reproduza a linguagem visual, não o conteúdo, a logo ou o rosto.
5. Em `estilos.py`: nova entrada em `TEMA` e em `COMP`, função de legenda e transição padrão.
