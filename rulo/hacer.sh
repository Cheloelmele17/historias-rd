#!/bin/bash
# Uso, desde la carpeta de trabajo que tiene guion.py, escenas.py y mini.py:
#   hacer.sh preparar | voz | prueba [segundos...] | render | publicar N
set -euo pipefail
T="$(cd "$(dirname "$0")" && pwd)"; REPO="$(dirname "$T")"; export PYTHONPATH="$PWD:$T" PYTHONWARNINGS=ignore
URL=https://github.com/k2-fsa/sherpa-onnx/releases/download
case "$1" in
preparar)
  python3 -c "import skia,piper,sherpa_onnx,soundfile,scipy" 2>/dev/null || pip install --break-system-packages -q skia-python piper-tts sherpa-onnx soundfile scipy
  mkdir -p ~/.rulo-voz/asr
  [ -d ~/.rulo-voz/vits-piper-es_MX-claude-high ] || curl -fsSL $URL/tts-models/vits-piper-es_MX-claude-high.tar.bz2 | tar xj -C ~/.rulo-voz
  [ -d ~/.rulo-voz/asr/sherpa-onnx-whisper-base ] || curl -fsSL $URL/asr-models/sherpa-onnx-whisper-base.tar.bz2 | tar xj -C ~/.rulo-voz/asr
  ls "$T"/fuentes/*.ttf; echo LISTO;;
voz) python3 "$T/voz.py" 2>/dev/null; echo "--- lo que se entiende al escuchar:"; python3 "$T/escuchar.py" 2>/dev/null;;
prueba) shift
  [ $# -gt 0 ] || set -- $(python3 -c "
import json
for o in json.load(open('t.json'))['L']:print(round(o['a']+(o['b']-o['a'])*.8,2))")
  rm -f f_*.png; python3 escenas.py f "$@" 2>/dev/null; python3 mini.py 2>/dev/null
  montage $(for x in "$@"; do echo f_$x.png; done) -tile 8x -geometry 300x533+4+4 prueba.png; echo "mira prueba.png y mini.png";;
render)
  python3 "$T/musica.py"; ffmpeg -v error -y -i mix.wav -af loudnorm=I=-14:TP=-1.5:LRA=9 -ar 48000 mixn.wav
  N=$(python3 -c "import json;print(max(o['s'] for o in json.load(open('t.json'))['L']))"); rm -f s?.mp4 s??.mp4
  seq 1 $N | xargs -P"$(nproc)" -I{} python3 escenas.py r {} 2>/dev/null
  for i in $(seq 1 $N); do echo "file s$i.mp4"; done > l.txt
  ffmpeg -v error -y -f concat -i l.txt -i mixn.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 128k -shortest -movflags +faststart video.mp4
  python3 mini.py 2>/dev/null; convert mini.png -quality 90 mini.jpg
  ffprobe -v error -show_entries format=duration,size -of compact video.mp4
  ffmpeg -v error -y -i video.mp4 -vf "fps=1/4,scale=270:-1,tile=8x3" -frames:v 1 final.png; echo "mira final.png";;
publicar) N=$2; D="$PWD"; G="git -c user.name=robot-rulo -c user.email=robot-rulo@users.noreply.github.com"
  U=${REPO_URL:-https://github.com/Cheloelmele17/historias-rd}
  test -s video.mp4; test -s mini.jpg; grep -q "short-$N.mp4" lista.json; grep -q "mini-$N.jpg" lista.json
  P=$(mktemp -d); git clone -q --depth 1 -b rulo "$U" "$P/r"; cd "$P/r"
  # quedan los 3 mas nuevos, por si un dia no se sube
  python3 - "$D/lista.json" "$T/retirados.txt" <<'PY'
import json,sys,re,pathlib
v=json.loads(pathlib.Path('lista.json').read_text(encoding='utf-8'));n=json.load(open(sys.argv[1],encoding='utf-8'));ya={o['video'] for o in n}
fuera=set(pathlib.Path(sys.argv[2]).read_text().split()) if pathlib.Path(sys.argv[2]).exists() else set()
L=(n+[o for o in v if o['video'] not in ya and int(re.search(r'\d+',o['video']).group())>3 and re.search(r'\d+',o['video']).group() not in fuera])[:3]
pathlib.Path('lista.json').write_text(json.dumps(L,ensure_ascii=False),encoding='utf-8')
q={o[k] for o in L for k in('video','miniatura')}
for f in [*pathlib.Path('.').glob('short-*.mp4'),*pathlib.Path('.').glob('mini-*.jpg')]:
    if f.name not in q:f.unlink()
PY
  cp "$D/video.mp4" short-$N.mp4; cp "$D/mini.jpg" mini-$N.jpg
  ok=; for i in 1 2 3; do
    rm -rf "$P/c"; git clone -q --depth 1 -b celular "$U" "$P/c"; rm -rf "$P/c/rulo"; mkdir -p "$P/c/rulo"
    cp "$REPO"/docs/rulo/* short-*.mp4 mini-*.jpg lista.json "$P/c/rulo/"
    (cd "$P/c" && git add -A rulo && { git diff --cached --quiet || { $G commit -qm "Rulo y Yema: Short $N" && git push -q origin celular; }; }) && ok=1 && break; sleep 20; done
  [ -n "$ok" ]
  # rama rulo sin historial, para que el repositorio no engorde
  rm -rf .git; git init -q -b rulo; git add -A; $G commit -qm "Rulo y Yema: Short $N"; git push -f -q "$U" rulo
  [ -n "${SIN_ESPERA:-}" ] || for i in $(seq 40); do [ "$(curl -s -o /dev/null -w '%{http_code}' "https://cheloelmele17.github.io/historias-rd/rulo/short-$N.mp4?x=$i")" = 200 ] && break; sleep 10; done
  echo PUBLICADO;;
esac
