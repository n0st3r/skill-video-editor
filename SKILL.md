---
name: edicao-video
license: MIT
description: Edita vídeos reais gravados (celular, câmera, tela) de ponta a ponta com FFmpeg e Python locais - legendas dinâmicas palavra por palavra, texto atrás da pessoa, fogo e outros VFX presos à mão com luz no rosto, remoção de fundo, rastreio, correção de cor, cortes de silêncio, zoom, versão vertical, logos e cartões animados, modelos 3D, efeitos sonoros e áudio nivelado. Oferece quatro estilos prontos à escolha - Vitrine (claro, dados animados), Dossiê (escuro, documentário), Painel (notícia em tela dividida) e Soft (simples, limpo e orgânico) - além da edição de impacto com explosões e 3D e de oito modelos de EDIT na batida da música (Sinal, Evolução, Virada, Mono, Brasa, Rampa, Álbum, Letreiro). Use quando pedirem para editar, legendar, cortar, melhorar ou pôr efeitos em um vídeo existente, ou para fazer um edit, velocity, montagem na batida ou vídeo de fotos com música. Para propaganda ou motion design que não seja edit, prefira motion-pop.
---

# Edição de vídeo

Entregue o MP4 pronto e conferido. Preserve o original e trabalhe numa cópia. Rode tudo localmente; não envie o vídeo a serviços externos nem gaste créditos sem o usuário pedir.

## 0. Escolher o estilo

Antes do roteiro, defina o estilo. Se o usuário já indicou um, use-o. Se não indicou, mostre as opções e pergunte uma vez; se ele deixar por sua conta, escolha pelo conteúdo e diga qual foi.

| Estilo | Como é | Melhor para |
|---|---|---|
| **1. Vitrine** | Fundo claro, cartões, gráficos e números animados; um objeto se transforma na próxima cena | comparação, números, tecnologia, tutorial |
| **2. Dossiê** | Quase preto, vermelho e osso; palavras montadas no ritmo da voz, tarjas e desenhos de linha | história, polêmica, curiosidade |
| **3. Painel** | Tela dividida: imagens em cima, rosto embaixo, etiqueta na divisão; corte seco | notícia, novidade, lista de fatos |
| **4. Soft** | A pessoa em tela cheia, legenda em três pesos, poucos cartões brancos e telas claras com o rosto numa bolha; sem música | fala direta, dica, bastidor, pedido de edição "simples", "clean" ou "sem cara de IA" |

**Edit** (montagem na batida, velocity, "faz um edit"): é outro formato, guiado pela música. Veja a seção 0b.

**Edição de impacto** (tremor, glitch, clarão, quebra de logo, explosões, texto gigante, robô ou objeto 3D, trilha e efeitos sonoros): leia [referencias/efeitos.md](referencias/efeitos.md) e use `efeitos.py`, `explosao.py` e `som.py`. Se o usuário fala pedidos dentro do próprio vídeo, siga-os e tire essas frases do corte final.

Também existe a edição **livre** (seções 4 a 8): legenda com contorno, texto atrás da pessoa, fogo e VFX. Use-a quando pedirem esses efeitos.

**Num dos quatro estilos, leia [referencias/estilos.md](referencias/estilos.md) e siga-o.** Ele substitui as seções 4, 5, 5b e 8 no que for diferente: nada de legenda com contorno, tremor, clarão ou texto atrás da pessoa. Corte de silêncio, áudio, conferência e limites continuam valendo.

```powershell
python scripts/estilos.py still pasta vitrine roteiro.json previa.jpg
python scripts/estilos.py render pasta vitrine roteiro.json saida.mp4 4
```

Antes, rode `preparar.py`, `transcrever.py`, `rastrear.py` (para o enquadramento seguir o rosto) e, para tirar pausas, `cortes.py`. Rode `still` e olhe a folha antes de `render`. Trocar de estilo exige outro roteiro, pois cada um tem seus componentes.

## 0b. Edits na batida

Leia [referencias/edits.md](referencias/edits.md): receita de cada modelo, todos os campos e código para copiar.

| Modelo | Como é | Base pronta |
|---|---|---|
| **Sinal** | painéis de dados, uma cor por batida, logo em degraus | `edit_sinal.json` |
| **Evolução** | páginas editoriais de layout fixo, entrada digital, marca-texto | `edit_evolucao.json` |
| **Virada** | reação com contador, gráfico que dispara, corte para a montagem | `edit_virada.json` |
| **Mono** | preto e branco com grão, logo pequeno no centro | `edit_mono.json` |
| **Brasa** | preto, laranja e creme; palavra gigante, silêncio e drop | `edit_brasa.json` |
| **Rampa** | rápido-lento-rápido no gesto | `edit_rampa.json` |
| **Álbum** | fotos com moldura caindo na batida, túnel e cubo | `edit_album.json` |
| **Letreiro** | uma palavra gigante por batida | `edit_letreiro.json` |

```powershell
python scripts/batida.py pasta/musica.mp3
python scripts/edits.py still pasta pasta/roteiro.json folha.jpg
python scripts/edits.py render pasta pasta/roteiro.json edit.mp4 3
python scripts/edits.py confere pasta pasta/roteiro.json edit.mp4
```

Roteiro mínimo, com durações em batidas (`bat`). Troque `gera:...` por clipes ou fotos do usuário:

```json
{"largura": 1080, "altura": 1920, "bpm": 120, "inicio": 0, "grade": "brasa", "halo": 0.4, "grao": 0.03,
 "cenas": [
  {"src": "gera:tunel", "bat": 1, "palavra": "cria", "reflexo": true},
  {"src": "gera:tunel", "bat": 1, "segue": true},
  {"src": "gera:hiper", "bat": 1, "entra": "radial"},
  {"src": "gera:anel", "bat": 3, "entra": "clarao", "logo_texto": "Seu nome", "logo_fonte": "serif", "logo_tam_px": 170, "sai": "preto"}],
 "sfx": [[2, "whoosh", 0.5], [3, "impacto", 0.8]]}
```

Escolha pelo material: muitos clipes diferentes → Mono ou Brasa; poucos clipes com gesto → Rampa; só fotos → Álbum; só ideia ou texto → Letreiro, Sinal ou Evolução; vídeo com fala engraçada → Virada. Misturar é permitido, com uma paleta só.

## 1. Fluxo

1. **Inspecionar:** confira espaço livre em disco (deixe ao menos 3 GB) e rode `ffprobe` (resolução, fps, VFR, rotação, áudio) e uma folha de quadros. Veja as imagens antes de decidir.
2. **Preparar:** `python scripts/preparar.py video.mp4 trabalho`. Cria `cfr.mp4` (30 fps constantes), `a16.wav` e `folha.jpg`. Quadro n = n/fps em todos os passos.
3. **Transcrever:** a fala é também o roteiro. Procure pedidos falados ("bota fogo aqui") e anote o segundo exato.
4. **Roteirizar:** no estilo escolhido, escreva o `roteiro.json`. Na edição livre, marque 1 clímax a cada 5 a 8 s e um elemento visual a cada 2 a 4 s, cada um ligado à palavra falada. Para cada um: início, fim, âncora, camada (atrás/frente) e som.
5. **Recortar e rastrear** só se algum efeito precisar.
6. **Testar em quadros parados** (início, meio, pico, movimento rápido, fim). Olhe, ajuste, repita. Só então renderize tudo.
7. **Renderizar, conferir, entregar.**

## 2. Instalação (uma vez por projeto)

Requer FFmpeg e Python 3.10+. Crie o ambiente fora da pasta da skill:

```powershell
python -m venv env
env/Scripts/python -m pip install faster-whisper mediapipe opencv-contrib-python onnxruntime scipy pillow numpy resvg-py numba
env/Scripts/python "$env:USERPROFILE/.claude/skills/edicao-video/scripts/modelos.py" trabalho/models
```

`modelos.py` baixa de fontes oficiais: MediaPipe (mão, rosto), Robust Video Matting e as fontes (Anton, Inter Tight, Instrument Serif, JetBrains Mono, Silkscreen). A primeira transcrição também baixa o modelo Whisper.

## 3. Scripts

| Script | Uso | Saída |
|---|---|---|
| `preparar.py` | `video pasta [fps]` | `cfr.mp4`, `a16.wav`, `folha.jpg` |
| `transcrever.py` | `pasta ["vocabulário"]` | `words.json`: `[palavra, início, fim]` |
| `legendas.py` | `pasta saida.mp4 [largura altura]` | vídeo com legenda dinâmica; se houver `track.json`, o corte segue o rosto |
| `recortar.py` | `pasta [ini-fim,ini-fim]` | `alpha.mkv` cinza sem perda; recorta só os trechos pedidos, em segundos |
| `cortes.py` | `pasta ini fim [limiar_dB] [pausa_min]` | `seg.json` com os trechos falados; avisa palavra que ficou quase toda fora |
| `estilos.py` | `still\|render pasta estilo roteiro.json saida` | folha de prévia ou MP4 pronto num dos quatro estilos |
| `efeitos.py` | `still\|render pasta fx.json saida` | transições, VFX, texto atrás, neon, cacos, legendas em pílula |
| `explosao.py` | `saida.npy [semente] [tipo] [quadros]` | explosão volumétrica para o `efeitos.py` (precisa de `numba`) |
| `som.py` | `pasta som.json entrada.mp4 saida.mp4` | voz tratada, trilha própria, efeitos, −14 LUFS |
| `batida.py` | `musica [bpm]` | `bpm`, `inicio` e `drop` da música |
| `edits.py` | `still\|render\|confere pasta roteiro.json saida` | edit de vários clipes, fotos e cenas geradas, com cortes na batida |
| `rastrear.py` | `pasta` | `track.json`: `h` = mãos (21 pontos), `f` = rosto |

`exemplos/roteiro_*.json` mostram o formato de cada estilo, `edit_*.json` são os oito edits prontos para adaptar e `cenas_extra.py` traz cenas geradas para copiar. Os demais arquivos de `exemplos/` vêm de projetos reais. **São referência, não ferramentas prontas:** tempos, textos, resolução (848×478 → 1920×1080) e posições estão fixos. Copie e adapte.
- `dinamico.py` + `dinamico_som.py`: **melhor ponto de partida para vídeo vertical falado.** Cortes, câmera virtual, texto e objetos atrás, cartões, logos, 3D e legendas, tudo em listas (`SEG`, `BIG`, `FRONT`, `BACK`, `EMP`). `info` lista tempos e grava `trechos.txt` para o recorte; `still` testa quadros; `render` gera um trecho.
- `../sons/`: efeitos curtos do Soft (cliques CC0 e sons próprios); podem ser usados em qualquer edição.
- `sim.py`: fogo por simulação de fluido seguindo a mão.
- `comp.py`: composição do projeto do fogo; lê o antigo `alpha.npy`, troque pela leitura de `alpha.mkv` (função `alpha` de `dinamico.py`) (texto atrás, fogo, luz 3D, faíscas, zoom, legendas).
- `wb.py`: estabiliza cor e exposição. `sfx.py`: efeitos sonoros sintetizados.
- `blender/`: cena 3D casada com a filmagem e robô montável.

## 4. Legendas dinâmicas

- Revise a transcrição. Rode de novo os trechos estranhos com vocabulário no segundo argumento e compare. Esse vocabulário induz o modelo: não trate a resposta como prova, e avise o usuário das palavras incertas.
- Una pedaços como `GPT` + `-6` + `.3`. Desconfie de palavra com mais de 0,8 s: compare com a energia do áudio.
- Grupos de 2 a 5 palavras. Escolha as quebras por programação dinâmica (`quebrar`), penalizando palavra sozinha e grupo que termina em "que", "o", "de". A palavra surge ao ser falada, com pop de cerca de 0,17 s; a ativa fica destacada.
- Fonte pesada, contorno escuro, terço inferior, longe do rosto. Em vertical, deixe livres os 20% de baixo e a faixa direita.
- Cor especial só em palavras-chave. Mantenha as palavras da pessoa, sem reescrever a fala.

## 5. Texto atrás da pessoa

Camadas: vídeo → texto → pessoa recortada (`saida = texto_sobre_video*(1-a) + video*a`).
- Aqueça o RVM repetindo o primeiro quadro umas 8 vezes, senão o começo sai falho.
- Endureça levemente a borda: `smoothstep((a-.06)/.86)`.
- Mão borrada ou sobre luz forte some do recorte. Reforce o alfa com o contorno dos pontos da mão, dilatado e suavizado, ou mova o texto para outra área.
- O texto precisa ficar parcialmente coberto e ainda legível. Segure cerca de 1,5 s.
- **Clímax completo:** fundo escurecido (cerca de 55%) e menos saturado, contorno luminoso na pessoa, texto entrando de lado, zoom de impacto, tremor curto, clarão de 2 a 3 quadros, partículas e grave.
- **Altura:** ancore no rosto suavizado. A cabeça deve cobrir só a parte de baixo das letras centrais; texto no centro do rosto perde 2 ou 3 letras. Em vertical, use duas linhas: a menor acima da cabeça, a maior atrás dela.
- Só 5 a 8 clímax por minuto. Palavra repetida na fala não precisa de texto toda vez.
- Também funcionam atrás: logo gigante girando como auréola, logos subindo, interrogações, modelo 3D orbitando.

## 5b. Imagens, logos e cartões

- Logos em SVG: `https://cdn.jsdelivr.net/npm/@lobehub/icons-static-svg@latest/icons/NOME.svg` (`claude-color`, `openai`, `anthropic`) e `https://cdn.jsdelivr.net/npm/simple-icons@latest/icons/NOME.svg` (`blender` e outras marcas). Troque `currentColor` e converta com `resvg-py`; o FFmpeg pode não ler SVG.
- Use a logo no instante em que a marca é citada, sem deformar nem insinuar patrocínio.
- Cartões: canto arredondado, sombra suave, entrada com pop de 0,24 s e leve giro. Ideias: chat digitando no ritmo da fala, "feito" com check, gráfico subindo, relógio, barra de progresso, duelo A × B.
- Cada cartão é uma imagem própria: fatiar uma imagem única deixa restos na borda.
- Teste a posição no quadro com maior zoom. Cartão no topo não pode cobrir cabelo ou olhos.
- Opinião de terceiros precisa de rótulo na tela ("o que estão falando"), para não virar fato. Não invente números.
- 3D sem abrir o Blender: malha paramétrica no NumPy, faces ordenadas por profundidade, aramado virando sólido. Use malha fina para não parecer quadriculada.

## 6. Fogo e VFX presos ao corpo

- **Âncora:** centro da palma (pontos 0, 5, 9, 13, 17). Escolha a mão por continuidade, nunca por índice, pois a ordem muda. Interpole falhas e suavize com sigma de cerca de 1 quadro.
- **Fogo:** simule fluido 2D (empuxo, vorticidade, turbulência, expansão, resfriamento). Sem expansão, a chama fica fina demais. Emissor em movimento gera rastro natural.
- **Cor:** vermelho → laranja → amarelo → quase branco. Só `screen` lava o fogo em fundo claro e o esverdeia em fundo verde/azul: escureça o fundo sob a chama e depois some a emissão.
- **Profundidade:** dedos cobrem parte da chama. Some brilho em 3 raios de desfoque.
- **Fim:** aumente o resfriamento e deixe faíscas; nunca corte seco.
- **Outros:** raio (linha fractal + brilho + clarão), energia (partículas orbitando), fumaça (mesmo fluido, sem emissão), portal (anel + distorção), objeto na mão (escala e giro pelos pontos 0, 5 e 17).

## 7. Luz do efeito no rosto

Não use filtro laranja uniforme.
1. Normais do rosto pela malha 3D do MediaPipe, suavizadas; corpo pelo alfa desfocado.
2. Luz no centro da chama, com queda por distância e termo difuso com envoltória (cerca de 0,4) para evitar sombra dura.
3. Multiplique os pixels originais em espaço linear (`rgb**2.2`), preservando a textura.
4. Intensidade igual à energia da chama naquele quadro, para luz e fogo oscilarem juntos.
5. Reduza o ambiente cerca de 50% durante o efeito. Reflexo mais fraco em pescoço, roupa e parede.
6. Comprima altas-luzes pelo canal máximo, não canal a canal, para não amarelar a pele.

Defeitos comuns: traços do rosto sumindo (ganho alto), buraco preto no nariz (normais duras), contorno claro no cabelo (luz na borda do alfa).

## 8. Cortes, ritmo e enquadramento

- Achar silêncios: `ffmpeg -i in.mp4 -af silencedetect=n=-35dB:d=0.45 -f null -`. Deixe 0,08 a 0,15 s de folga e corte áudio e vídeo juntos.
- Pedido de edição dinâmica inclui cortar pausas longas e recomeços ("foi um... foi um"). Avise o que saiu. Nos demais casos, preserve a duração. Não mude o sentido da fala.
- Mantenha os eventos em tempo de origem e converta com `to(t)`, que considera os cortes. Durações ficam em tempo de saída.
- O Whisper estica a primeira palavra para dentro do silêncio: meça a energia (limiar = percentil 5 + 9 dB) e prenda o início ao trecho.
- **Câmera virtual:** escala diferente a cada corte (1,00 a 1,24), avanço lento de 3%, ênfase de 5 a 20% e rosto na mesma altura da tela.
- Transição curta: separação RGB e desfoque vertical por 3 a 5 quadros, com whoosh.
- Jump cut: alterne escala entre 1,00 e 1,08. Zoom de ênfase: 4 a 8%, com curva suave.
- Vertical: recorte 9:16 seguindo o centro do rosto com suavização forte (sigma de 15 a 25 quadros).
- Transições só onde há mudança de assunto. B-roll entra na palavra que o cita.
- Velocidade: `setpts=PTS/1.1` com `atempo=1.1`. Câmera lenta convincente exige fps alto de origem.
- Tremor: `vidstabdetect` e depois `vidstabtransform=smoothing=20`.

## 9. Imagem

- Estabilize balanço de branco e exposição medindo uma área neutra sem a pessoa; corrija parcialmente (cerca de 85% da cor e 55% do brilho).
- Ordem: cor → efeitos → nitidez leve → texto. Ruído: `hqdn3d=2:1.5:4:4`.
- Ampliar de 480p para 1080p deixa textos nítidos, mas não cria detalhe real. Diga isso se importar.
- Selfies podem estar espelhadas: confira letras na roupa e só inverta se pedirem.

## 10. Áudio

- `afftdn` atrasa a voz cerca de 30 ms: compense medindo a correlação com o áudio original (`estilos.py` já faz isso).
- Voz: `highpass=f=75,afftdn=nr=8,acompressor=threshold=-20dB:ratio=2.5,loudnorm=I=-14:TP=-2`.
- Efeitos discretos: whoosh em textos, grave em impactos, estalos seguindo a energia do fogo. Música uns 18 a 22 dB abaixo da voz, com `sidechaincompress`.
- Use som próprio, sintetizado ou licenciado. Alvo: −14 LUFS e pico abaixo de −1 dBTP (`ebur128=peak=true`).

## 11. Renderização

- O recorte em `.npy` ocupa largura × altura × quadros bytes (1,8 GB para 66 s em 720p) e pode lotar o disco ou a memória. Use `alpha.mkv` e só os trechos necessários.
- Apague apenas temporários criados por você.
- Envie quadros crus ao FFmpeg por pipe; divida em 4 a 6 processos com `cv2.setNumThreads(1)`. Dê trechos menores às partes com efeito.
- Emende com `concat` e `-c copy`; adicione o áudio no fim. Sementes fixas evitam saltos nas emendas.
- Saída: H.264, `yuv420p`, CRF 16 a 20, AAC 192k, `+faststart`.
- Gere também uma cópia abaixo de 30 MB quando o usuário puder abrir pelo celular.

## 12. Conferir e entregar

- [ ] Número de quadros, duração, resolução e início de áudio e vídeo iguais ao esperado
- [ ] Folha de quadros do vídeo todo e outra densa nos efeitos
- [ ] Início, movimento rápido, emendas e fim de cada efeito
- [ ] Acentos, grafia e legenda fora do rosto
- [ ] LUFS e pico medidos

Diga o que foi conferido por quadros e o que não foi assistido ou ouvido. Não afirme que ficou perfeito.

## 13. Limites

- Não altere de forma realista rosto, corpo ou atos de uma pessoa real, nem edite para humilhar. Cor, luz, fundo e VFX claramente fantasiosos são aceitáveis.
- Não troque a roupa de quem pode ser menor de 18 anos.
- Nada de conteúdo sexual nem de fazer a pessoa parecer dizer o que não disse.
- Se uma parte do pedido não puder ser feita, avise logo e entregue o restante.
