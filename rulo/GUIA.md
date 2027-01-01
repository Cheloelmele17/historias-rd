# Rulo y Yema: cómo hacer el Short del día

Canal de YouTube en español para adolescentes y adultos (@RuloyYema). Historias reales y curiosas del mundo de los videojuegos (Roblox primero; también Minecraft, Fortnite, GTA y otros), contadas por **Rulo** (mapache sarcástico, voz R) y **Yema** (huevo nervioso, voz H). Hay un robot (voz B) para chistes.

## Reglas que no se rompen
1. **Datos reales.** Cada cifra y cada hecho sale de al menos 2 fuentes abiertas hoy, una de ellas un medio serio o la empresa. Lo que no está confirmado se dice así en el video ("nadie lo ha confirmado"). Nada de inventar.
2. No acusar a personas. No dar datos privados. Si el creador es menor de edad o anónimo, no decir su nombre ni su usuario.
3. Sin tragedias, abuso, política, apuestas ni temas sexuales. Sin groserías.
4. Dibujos propios: no dibujar personajes, logos ni avatares de Roblox o de otros juegos; se nombran en texto y ya. No copiar guiones ni videos de otros.
5. Tema nuevo: no repetir nada de `temas.json`. Cada video tiene historia, escenas y chistes distintos (YouTube no paga contenido hecho con plantilla). No reciclar escenas de ejemplo tal cual.
6. Dura de 40 a 60 segundos. Se publica solo en la página del celular; **nunca** subir nada a YouTube ni tocar otros archivos del repositorio.

## Fórmula
- Primeros 3 segundos: el dato más raro, con cifra o contraste. Nada de saludos.
- 6 a 8 escenas; cada frase trae un cambio en pantalla. Una interrupción graciosa de Yema cada 10 a 15 s.
- Final: una pregunta fácil de contestar ("Te leo en los comentarios") y un último chiste de Yema.
- Español latino sencillo, frases cortas.

## Pasos
```
REPO=/home/claude/historias-rd; H=$REPO/rulo/hacer.sh
mkdir -p /home/claude/hoy && cp $REPO/rulo/ejemplo/*.py /home/claude/hoy/ && cd /home/claude/hoy
$H preparar
# 1) investigar y escribir guion.py      2) $H voz    (leer lo que se entiende)
# 3) escribir escenas.py y mini.py       4) $H prueba (MIRAR prueba.png y mini.png y corregir)
# 5) $H render (MIRAR final.png)         6) escribir lista.json   7) $H publicar N
# 8) agregar el tema a rulo/temas.json y subirlo a main
```
- **guion.py**: texto hablado y subtítulo por separado. Los números se escriben en letras en el hablado y en cifras en el subtítulo. Los nombres en inglés se escriben como suenan ("Fórnait", "Róblox", "Bruk jéiven"). Después de `voz`, si una frase sale muy distinta de lo escrito, cambia la frase.
- **escenas.py**: una función `sN(c,t,u)` por escena (t = segundo del video, u = segundo dentro de la escena). Las voces cambian de duración cada vez que se generan: usa siempre `cue(escena, linea)` para los momentos, nunca segundos fijos. Termina con `correr({1:s1,...})`.
- Piezas listas en `piezas.py` y `motor.py`: `rulo, yema, bot, joven, zana, pet, corona, carro, casa, fruta, espada, grid, rays, cielo, cloud, ola, tag, bubble, badge, text, rr, ell, shape, tri, pop, ease`. Sombreros de Rulo: pirata, corona, gorro, lentes, detective. Moods: susto, picaro. Dibuja piezas nuevas con `shape` cuando la historia lo pida.
- Lienzo 1080x1920. Personajes con los pies cerca de y=1300. Subtítulos en y 1380-1560 (no poner texto ahí). Nada importante arriba de y=230, abajo de y=1560 ni a la derecha de x=980.
- Revisa que ningún texto se salga de su cartel ni tape caras.
- **mini.py**: miniatura vertical, 2 líneas de 2 a 4 palabras, letra de 160 a 190, Rulo o Yema grande.
- **lista.json** (un solo video, el de hoy):
```
[{"nombre":"Short N - Tema","video":"short-N.mp4","miniatura":"mini-N.jpg","titulo":"... #shorts","descripcion":"...\n#roblox #gaming","publico":"No, no es contenido creado para niños"}]
```
  Título de menos de 80 letras, con el gancho primero y un emoji. Descripción de 1 a 3 frases, sin enlaces.
- N = el mayor de `temas.json` + 1. Si `publicar` falla, arregla la causa y repítelo; el aviso al celular sale solo cuando termina.
- Si no hay una historia buena y verificable, no publiques relleno: usa una historia histórica de los videojuegos bien documentada.

## Robot diario (.github/workflows/rulo.yml)
- 1 Short al dia desde las 8 AM (RD), despertado por "Video diario" (mismo reloj). Maximo 3 intentos fallidos por dia (`fallos.txt`).
- `banco.py`: guiones escritos a mano con fuentes. `robot.py` usa el primero que no este en `temas.json`. Si se acaban, los escribe la IA gratis (Groq) con datos de Wikipedia verificados; salen mas flojos. El aviso de ntfy dice cuando quedan 3 o menos.
- Para probar sin publicar: subir a la rama `rulo-prueba`; el resultado queda en `rulo-prueba-salida`.
- `auto.py` + `iconos.py`: escenas automaticas. Fuentes Anton y Poppins: licencia OFL.
- Tendencias: `tendencia.py` (datos en vivo de Roblox y Steam) + `formatos.py` (formatos escritos a mano: nuevo, adivina, top3, top5, versus, subio). Orden de los dias en `VUELTA`; "banco" = historia escrita. Nunca se acaba: si no hay banco sale otro formato.
- Un Short extra hoy: agregar una linea con la fecha (AAAA-MM-DD) a `rulo/extra.txt` en main y subir.
