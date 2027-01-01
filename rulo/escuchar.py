import sherpa_onnx,soundfile as sf,json,subprocess
D=__import__("os").path.expanduser("~/.rulo-voz/asr/sherpa-onnx-whisper-base/base-")
r=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=D+'encoder.int8.onnx',decoder=D+'decoder.int8.onnx',tokens=D+'tokens.txt',language='es')
subprocess.run('ffmpeg -v error -y -i voz.wav -ar 16000 v16.wav',shell=True)
x,sr=sf.read('v16.wav',dtype='float32')
for o in json.load(open('t.json'))['L']:
    s=r.create_stream();s.accept_waveform(sr,x[int(o['a']*sr):int(o['b']*sr)]);r.decode_stream(s);print(o['w'],s.result.text)
