# Edits: montagem na batida

Para "faz um edit", "velocity", "edit de marca", "edit de lançamento", "vídeo na batida". Aqui a **música manda**: os planos são curtos, mudam no tempo dela e a legenda some. Se a pessoa fala e a fala é o conteúdo, use os estilos ou a edição de impacto.

## Fluxo

1. Junte clipes, fotos, logos (PNG transparente) e música numa pasta; copie `models/` (fontes) para ela.
2. `python scripts/batida.py pasta/musica.mp3` dá `bpm`, `inicio` e `drop`. Metade, dobro e meia batida de diferença encaixam igual na conta: faça prévia de 5 s e **peça ao usuário para escutar**.
3. Copie `exemplos/edit_ESTILO.json`, troque textos, arquivos, `bpm` e `inicio`. Sem música, o motor cria uma trilha própria no `bpm`.
4. `edits.py still` (arquivo que falta aparece listrado com o nome), **olhe a folha**, ajuste.
   Clipe de celular pode ir direto: se o fps for variável, o motor usa uma cópia temporária de fps constante (pasta `edits_cfr` do temporário do sistema) para a imagem não deslizar da voz.
5. `edits.py render`, depois `edits.py confere`: todos os cortes certos e no máximo 3 clarões por segundo. O `confere` prova que o corte caiu no quadro calculado, **não** que `bpm` e `inicio` estão certos: isso só a escuta confirma.

```powershell
python scripts/batida.py pasta/musica.mp3
python scripts/edits.py still pasta pasta/roteiro.json folha.jpg
python scripts/edits.py render pasta pasta/roteiro.json edit.mp4 3
python scripts/edits.py confere pasta pasta/roteiro.json edit.mp4
```

## Os oito modelos

Os cinco primeiros foram medidos em edits reais; os três últimos usam as mesmas peças.

| Modelo | Ritmo medido | O que define | Bom para |
|---|---|---|---|
| **Sinal** | 109 BPM, 1 plano por batida, corte seco | painéis densos; **uma cor por plano**; logo que cresce em degraus na abertura; uma virada em negativo por círculo | tecnologia, dados, produto |
| **Evolução** | 90 BPM, 1 página a cada 2 batidas | página editorial de **layout fixo**, só o conteúdo muda; entrada digital de 3 a 4 quadros; caixas em fila e marca-texto; globo, clarão, assinatura | linha do tempo, versões, "antes até hoje" |
| **Virada** | fala livre, depois cortes de cerca de 0,6 s | reação com **contador** que repete, palavra vermelha, gráfico que cobre o rosto e dispara, corte seco para a montagem | humor, resposta, prova |
| **Mono** | 144 BPM, 1 plano por batida; 3 batidas no respiro | preto e branco contrastado com grão; **logo pequeno no centro** troca seco enquanto o fundo funde em 2 a 3 quadros; rodapé minúsculo | marca, portfólio, cinema |
| **Brasa** | 95 BPM, palavra a cada 2 batidas; detalhes em meia batida | tudo em preto, laranja e creme; ciclo **palavra → mesmo plano limpo → outros planos**; risco de luz no corte; comando digitado, silêncio e drop | lançamento, manifesto |
| **Rampa** | 2 batidas por plano | velocidade rápido-lento-rápido, o lento no gesto | esporte, dança, viagem, carro |
| **Álbum** | 1 a 2 batidas por foto | foto com moldura caindo torta, depois rajada em meia batida, túnel e cubo com as fotos | aniversário, retrospectiva |
| **Letreiro** | 1 palavra por batida | texto gigante, fundo chapado, pausa numa imagem real | frase, anúncio, teaser |

### Como cada um funciona

**Sinal.** Abertura de 4 batidas no mesmo plano: só o logo cresce, um degrau por meia batida. Depois, corte seco sem transição; a troca de matiz já é a transição. O mesmo painel volta invertido uma única vez (`negativo` + `entra: circulo`). Movimento dentro do plano é pouco: contadores, giro lento.

**Evolução.** Título, data e corpo ficam nas mesmas coordenadas em todas as páginas; o olho compara. Alterne papel e noite. Cada entrada embaralha linhas, separa RGB e assenta em 4 quadros. Depois da metade, mostre os bastidores (código, linha do tempo com a onda da própria música). Final: zoom no globo → clarão na batida forte → versão nova → assinatura limpa.

**Virada.** O contraste é a piada: imagem crua e parada contra montagem polida. Tempos do contador são do segundo exato em que a frase é dita (`transcrever.py`). Escreva só o que a pessoa disse de verdade, contando só as vezes em que disse. O gráfico entra translúcido sobre a pessoa e termina opaco; o salto do último ponto pede a cor quente. A música começa **só no corte** (`musica_bat`). Use vídeo próprio ou autorizado; não pegue desconhecido para ridicularizar. Números do gráfico precisam ser reais ou marcados como exemplo.

**Mono.** Qualquer clipe serve, porque a cor única iguala fontes diferentes. Alterne claro e escuro entre planos. Fundo funde, logo não. A cada 4 a 6 planos, um `radial` ou `borrao`; na abertura, um `liquido`. Repita a sequência na segunda metade da música com 1 ou 2 trocas. Evite `liquido` sobre rosto: deforma.

**Brasa.** A palavra entra gigante e creme, encolhe e vira laranja com brilho em 3 a 4 quadros, sobre o plano escurecido em 60%. Na batida seguinte o mesmo plano segue sem texto e aceso. Verbos curtos funcionam melhor. O respiro (comando digitado, quase sem som, 0,5 s de preto) é o que dá força ao drop.

**Rampa.** `"rampa": [0.35, 3.2]` = velocidade no meio e nas pontas. Coloque o gesto no **meio** do trecho: em `ini` + duração consumida / 2. Câmera lenta abaixo de 0,5 só fica lisa com clipe de 60 fps ou mais.

**Álbum.** Fotos em pé e deitadas convivem, porque o fundo é a própria foto borrada. Som de clique em cada queda.

**Letreiro.** Uma palavra por tela, 3 cores no máximo, a mais importante dura 2 batidas. Nada de alternar preto e branco em meia batida.

## Roteiro

Topo: `largura altura fps bpm inicio cenas` e, se quiser, `musica musica_ini musica_bat grade halo grao entra rodape sfx trilha`.

- `inicio`: segundo da primeira batida. `musica_ini`: de onde ler a música. `musica_bat`: batida do edit em que o som entra.
  - Música do começo: use o `inicio` do `batida.py`.
  - Só com `musica_ini`: `inicio` = (inicio da música − `musica_ini`) mod (60/bpm).
  - Com `musica_bat`: `inicio` 0 e `musica_ini` **exatamente numa batida** da música, de preferência o `drop`; assim ela entra casada com o corte.
- `grade`: `mono brasa vivo nenhuma`; vale para tudo ou por plano. `tinta`: `"#FF3EC8"` pinta o plano de uma cor.
- `sfx`: `[[batida, "impacto", 0.7]]`. `riser` **termina** na batida dada. `"trilha": false` deixa só voz e efeitos.

Cada plano em `cenas`:

| Campo | Efeito |
|---|---|
| `src` | vídeo, imagem ou `gera:nome` |
| `bat` | duração em batidas (0.5, 1, 2...) |
| `ini`, `vel`, `rampa` | ponto de entrada (s), velocidade, `[meio, pontas]` |
| `foco` | `[x, y]` do enquadramento; em clipe vertical num quadro deitado use `[0.5, 0.35]` para não cortar a cabeça |
| `zoom`, `zoom_curva`, `pulso`, `tremor` | `[de, até]`, `"rapida"`, batida na escala (.03), px (16) |
| `entra` | `corte fusao radial borrao chicote circulo liquido digital fatias clarao` |
| `sai` | `radial` ou `preto` |
| `segue` | continua o plano anterior no mesmo ponto (para tirar a palavra) |
| `palavra` + `fonte cor y larg brilho escurece` | texto gigante; `fonte`: `serif impacto sans mono` |
| `logo` ou `logo_texto` + `logo_y logo_tam logo_tam_px logo_fonte logo_degraus logo_branco` | marca no centro |
| `contador`, `grafico` | ver `edit_virada.json` |
| `moldura`, `giro` | foto com borda |
| `negativo`, `reflexo`, `audio` | inverte, risco de luz no corte, usa o som do clipe |

### Cenas geradas (`gera:`)

`globo` (rotas, raio, cor) · `toro` (tam, cor) · `galaxia` · `anel` (poeira que abre) · `hiper` (riscos, vel, cores) · `fibras` (pulsa na batida) · `grade` · `tunel` e `cubo` (`imagens`: as suas) · `prompt` (texto, dur, apaga) · `codigo` (linhas, titulo) · `editor` (linha do tempo do próprio edit) · `faixas` · `titulo` (tema, sobre, titulo, data, corpo, itens, marca, logo, fundo) · `painel` (titulo, centro, pc, medidas) · `grafico` · `cor`.

Mais três em `exemplos/cenas_extra.py`: `estrada`, `ondas`, `chuva`. Copie para a pasta do projeto como `cenas.py`.

## Código para copiar

**Cena nova** (`cenas.py` na pasta do projeto; use com `"src": "gera:pulso"`):

```python
import math, numpy as np
from edits import vazio, pontos, acende

def g_pulso(R, t, p):
    acc = vazio(R); h, w = acc.shape[:2]          # luz em meia resolução
    a = np.linspace(0, 2 * math.pi, 3000)
    bate = math.exp(-((t / R.bat) % 1) * 4)       # 1 na batida, cai até a próxima
    for i in range(12):
        r = min(w, h) * (.06 + .035 * i) * (1 + .25 * bate)
        pontos(acc, w / 2 + r * np.cos(a), h / 2 + r * np.sin(a), .8 - .05 * i, (1, .6, .35))
    return acende(R, acc)
```

**Ciclo palavra → plano limpo** (Brasa):

```json
{"src": "clipe2.mp4", "ini": 1, "bat": 1, "palavra": "cria", "reflexo": true},
{"src": "clipe2.mp4", "bat": 1, "segue": true, "reflexo": true}
```

**Silêncio e drop:** comando que apaga, clarão na batida, som que sobe até ela:

```json
{"src": "gera:prompt", "bat": 4, "grade": "nenhuma", "p": {"texto": "faça algo incrível", "dur": 1.5, "apaga": 1.95}},
{"src": "gera:anel", "bat": 1, "entra": "clarao"}
```

**Montar o roteiro por código**, um plano por batida:

```python
import json
clipes = ["a.mp4", "b.mp4", "c.mp4"]
cenas = [{"src": clipes[i % 3], "ini": 1 + i // 3 * 2, "bat": 1, "zoom": [1.0, 1.12] if i % 2 else [1.12, 1.0],
          "entra": "radial" if i % 4 == 0 else "corte"} for i in range(16)]
json.dump({"largura": 1080, "altura": 1920, "bpm": 128, "inicio": 0, "grade": "vivo", "cenas": cenas}, open("pasta/roteiro.json", "w"))
```

**Corte sem acumular erro** (se escrever fora do motor): `quadro = round((inicio + batida * 60 / bpm) * fps)`, sempre a partir da batida total. Somar durações arredondadas desliza vários quadros em 30 s.

## Regras que fazem parecer profissional

- Corte **no** quadro da batida; o movimento começa rápido e assenta (4 a 6 quadros).
- Uma gramática por edit: uma paleta, uma ou duas fontes, uma transição principal e uma de destaque.
- Alterne plano cheio e vazio, claro e escuro, e a direção do zoom.
- Dê um respiro antes do momento forte. Sem contraste não há drop.
- Termine em 1 a 3 batidas de assinatura parada e saída em preto.

## Limites

- **Clarões:** acima de 3 por segundo há risco para pessoas fotossensíveis. `confere` avisa; reduza `clarao`, `negativo` e alternância claro/escuro.
- **Música:** use própria, licenciada ou da biblioteca do app onde vai postar. Se o usuário vai pôr a música no app, entregue também a versão com `"trilha": false` e diga o segundo em que a música deve entrar.
- **Clipes e marcas de terceiros:** só com direito de uso; logo não pode sugerir patrocínio. Não copie quadros, marcas-d'água ou textos dos edits de referência: aprenda o ritmo e refaça com material do usuário.
- Pessoa real: nada de distorção ou contador para humilhar.
