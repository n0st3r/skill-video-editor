# Edição de impacto: transições, VFX, som e 3D

Use quando pedirem uma edição "explosiva": tremor, glitch, clarão, quebra de logo, explosões, texto gigante, objeto 3D, trilha. Combina com o estilo **Vitrine** ou com a edição livre.

## Ordem de trabalho

1. `preparar.py`, `transcrever.py`; `recortar.py` só nos trechos com texto atrás.
2. **Instruções faladas:** leia a transcrição inteira antes de montar. "Aqui coloca um robô atrás de mim", "corta essa parte", "faz o teto explodir" são pedidos: anote o segundo, execute e tire a frase do vídeo. Na dúvida se a fala é para o editor ou para o público, pergunte ou mantenha e avise.
3. Corte silêncios (`cortes.py`) antes de marcar os tempos dos efeitos: os tempos do `fx.json` são os do vídeo já cortado.
4. `explosao.py` para cada explosão (uma vez; reaproveite com semente diferente).
5. `efeitos.py still` e **olhe a folha**; depois `render`.
6. `som.py` sobre o vídeo renderizado. `sfx` usa os mesmos tempos do `fx.json`.

## efeitos.py

```json
{
  "camera": [[0, 1.3, 0.5, 0.55], [0.6, 1.0, 0.5, 0.5]],
  "legenda": {"destaque": ["grátis", "Claude"], "y": 0.74, "cor": "#D97757"},
  "fx": [
    {"fx": "texto_atras", "t": 1.0, "dur": 1.6, "texto": "GRÁTIS", "y": 0.25},
    {"fx": "tremor", "t": 1.0, "forca": 24},
    {"fx": "clarao", "t": 1.0, "forca": 0.6},
    {"fx": "particulas", "t": 1.0, "x": 0.5, "y": 0.3},
    {"fx": "chicote", "t": 3.0, "dir": 1}
  ]
}
```

`camera` é `[tempo, zoom, x, y]`; entre chaves a curva é suave. `x` e `y` são frações do quadro. `forca`/`tam` em px de 1080×1920.

| fx | O que faz | Campos |
|---|---|---|
| `tremor` | tela treme e amortece | `forca` |
| `clarao` | flash branco de 3 quadros | `forca` 0 a 1 |
| `glitch` | separa RGB, desloca faixas | `dur`, `forca` |
| `chicote` | transição de chicote centrada em `t` | `dir` 1, -1 ou `"v"` |
| `zoom_transicao` | zoom com borrão radial centrado em `t` | |
| `onda` | anel de choque | `x`, `y`, `tam`, `cor` |
| `particulas` | confete e faíscas | `x`, `y`, `qtd`, `vel`, `cores` |
| `riscos` | linhas de velocidade | `x`, `y`, `forca`, `cor` |
| `cacos` | o quadro anterior a `t` quebra e voa | `dur` |
| `logo_quebra` | imagem entra com pop e estilhaça | `imagem` (PNG com transparência na pasta), `quebra` (s), `x`, `y`, `tam` |
| `texto_atras` | palavra gigante atrás da pessoa (precisa de `alpha.mkv`) | `texto`, `y`, `tam`, `cor`, `dur` |
| `neon` | letreiro que liga falhando | `texto`, `y`, `tam`, `cor`, `dur` |
| `notificacao` | cartão que desce do topo | `titulo`, `texto`, `y`, `dur` |
| `digitacao` | caixa de comentário sendo digitada | `texto`, `y`, `dur` |
| `antes_depois` | barra compara o cru com o editado | `dur` |
| `congela` | imagem para, o áudio segue | `dur` |
| `explosao` | volume do `explosao.py`; `y` é o chão | `arquivo` (na pasta), `x`, `y`, `tam`, `vel` |

## som.py

```json
{"trilha": {"ini": 0, "fim": 20, "bpm": 150},
 "sfx": [[1.0, "impacto", 0.8], [3.0, "whoosh", 0.6, -0.3], [5.2, "arranhada", 0.8]]}
```

Sons: `whoosh impacto boom pop clique tecla notificacao vidro explosao riser digital bipe arranhada`. Tudo é sintetizado, sem direitos de terceiros. Para bass drop: `riser` 1,5 s antes, silencie a trilha um instante (`fim` antes do impacto) e `boom` + `impacto` juntos.

## Ritmo e sincronia

- A 150 BPM e 30 fps, um tempo dura 12 quadros (0,4 s). Ponha o impacto **no quadro em que a imagem muda**, não antes. Whoosh e riser começam antes (o pico é que coincide).
- 1 impacto forte a cada 3 a 5 s; elementos menores entre eles. Tudo tremendo o tempo todo perde efeito.
- Confira cada som com a folha densa ao redor do tempo dele.

## Área segura (vertical)

Nada importante abaixo de 80% da altura (y > 1536 em 1920) nem na faixa direita: Reels e TikTok cobrem com nome e botões. Vale principalmente para a chamada final ("comente X").

## Objetos 3D (Blender)

`exemplos/blender/`: `comum.py` (materiais, texto, logo extrudado, câmera casada, luz, render RGBA), `robo.py` (robô montável) e `robo_still.py` (teste).

```powershell
blender -b --factory-startup -P exemplos/blender/robo_still.py
```

Para colocar o objeto **atrás** da pessoa: renderize com fundo transparente e componha vídeo → render → pessoa recortada. Case a câmera (`camera(f, horizonte, altura)`) com a filmagem, estimando o horizonte no quadro. Se a câmera se mexe, estabilize antes ou acompanhe o movimento. Para "montar peça por peça", anime cada peça de fora para a posição final; `aramado()` dá a fase de modelagem.

## Máquina fraca

- Memória é o limite. Renderize em trechos e poucos processos; se der `MemoryError`, refaça só o trecho com menos processos. Emende com `concat` e `-c copy`.
- Whisper e render não ao mesmo tempo.
- Confira por máquina o vídeo final: número de quadros, quadros pretos ou repetidos, LUFS, pico e uma retranscrição da mistura (palavras que sumiram indicam trilha alta demais).

## Limites

Notificações, comentários e telas inventadas são cenário: não use para fingir números, mensagens ou endossos reais. Logos pertencem às marcas; mostre-os só quando citados.
