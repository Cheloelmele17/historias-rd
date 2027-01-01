# (escena, quien, texto HABLADO, SUBTITULO, pausa despues). R=Rulo, H=Yema (huevo), B=robot
L=[
(1,'R','Un muchacho de dieciséis años hizo un juego en unos días. Y le rompió el récord a Fórnait.','Un muchacho de 16 AÑOS hizo un juego en unos días. Y le rompió el récord a FORTNITE',.12),
(1,'H','¿Con armas?','¿Con armas?',.12),
(1,'R','No. Con zanahorias.','No. Con ZANAHORIAS.',.3),
(2,'R','Se llama Gróu a Gárden. Salió en marzo de dos mil veinticinco.','Se llama GROW A GARDEN. Salió en marzo de 2025',.1),
(2,'R','Siembras, cosechas, y vendes. Ya. Ese es el juego.','Siembras, cosechas, y vendes. YA. Ese es el juego',.3),
(3,'R','En abril lo jugaban unas mil personas a la vez. Un estudio lo vio, y compró una parte.','En abril lo jugaban unas MIL personas a la vez. Un estudio lo vio, y COMPRÓ una parte',.3),
(4,'R','Cuatro meses después, veintidós millones de personas al mismo tiempo. Sembrando.','Cuatro meses después, 22 MILLONES de personas al mismo tiempo. SEMBRANDO',.12),
(4,'R','El récord de Fórnait era de quince.','El récord de Fortnite era de 15',.12),
(4,'H','Y a mí se me murió un cactus.','Y a mí se me murió un cactus.',.3),
(5,'R','¿Y el muchacho? Se dice que se quedó con la mitad del juego.','¿Y el muchacho? Se dice que se quedó con LA MITAD del juego',.1),
(5,'R','¿Cuánto ganó? No se sabe. Nunca ha dicho su nombre.','¿Cuánto ganó? NO SE SABE. Nunca ha dicho su nombre',.12),
(5,'H','O sea, puede ser tu vecino.','O sea, puede ser TU VECINO.',.3),
(6,'R','Moraleja: no siempre gana el juego más complicado. A veces gana una zanahoria.','Moraleja: no siempre gana el juego más complicado. A veces gana UNA ZANAHORIA',.3),
(7,'R','¿Qué juego harías tú en tres días? Te leo en los comentarios.','¿Qué juego harías TÚ en 3 días? Te leo en los comentarios',.12),
(7,'H','Uno donde nadie se robe los huevos.','Uno donde nadie se robe los huevos.',.8),
]
# efectos: (tipo, numero de linea desde 0, segundos despues del inicio de esa linea). Tipos: ding, pop, golpe, subida, caida
FX=[('ding',0,2.9),('golpe',0,3.6),('pop',2,.35),('pop',2,.43),('pop',4,0),('pop',4,.72),('pop',4,1.44),('ding',5,3.9),('subida',6,.8),('ding',6,2.8),('caida',8,.3),('ding',12,2.95),('pop',13,.5)]
SILENCIO=8 # numero de la linea donde la musica se calla para el chiste (o None)
TEMA='menor' # 'menor' (misterio) o 'alegre'
