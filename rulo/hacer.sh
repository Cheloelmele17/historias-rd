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
  ls /usr/share/fonts/truetype/google-fonts/ofl/anton/*.ttf; echo LISTO;;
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
  U=https://github.com/Cheloelmele17/historias-rd
  test -s video.mp4; test -s mini.jpg; python3 -m json.tool lista.json >/dev/null; grep -q "short-$N.mp4" lista.json; grep -q "mini-$N.jpg" lista.json
  P=$(mktemp -d); git clone -q --depth 1 -b rulo $U "$P/r"; cd "$P/r"; rm -f short-*.mp4 mini-*.jpg
  cp "$D/video.mp4" short-$N.mp4; cp "$D/mini.jpg" mini-$N.jpg; cp "$D/lista.json" lista.json
  for i in 1 2 3; do
    rm -rf "$P/c"; git clone -q --depth 1 -b celular $U "$P/c"; mkdir -p "$P/c/rulo"; rm -f "$P"/c/rulo/short-*.mp4 "$P"/c/rulo/mini-*.jpg
    cp "$REPO"/docs/rulo/* short-$N.mp4 mini-$N.jpg "$P/c/rulo/"; (cd "$P/c" && git add -A rulo && { git diff --cached --quiet || { $G commit -qm "Rulo y Yema: Short $N" && git push -q origin celular; }; }) && break; sleep 20; done
  # la pagina primero; el aviso de ntfy sale al subir la rama rulo
  for i in $(seq 30); do [ "$(curl -s -o /dev/null -w '%{http_code}' "https://cheloelmele17.github.io/historias-rd/rulo/short-$N.mp4?x=$i")" = 200 ] && break; sleep 10; done
  git add -A; git diff --cached --quiet || $G commit -qm "Rulo y Yema: Short $N"; git push -q origin rulo; echo PUBLICADO;;
esac
