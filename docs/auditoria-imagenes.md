# Auditoría de imágenes de la ficha de Play · OsoGo

Fecha: 11/12/2026. Alcance: `icono-512.png`, `grafico-1024x500.png`, `captura-01-inicio.png` y `captura-02-partida-local.png`. **No se ha modificado ningún PNG.** Las mediciones se han hecho con Python + Pillow sobre los archivos tal cual están en el repositorio. Las coordenadas son (x, y) en píxeles de la imagen original, con origen arriba a la izquierda.

Lo que ya recoge `MEJORAS-20261211.md` no se repite: tamaños y formatos válidos, icono sin canal alfa (hallazgo 3), solo 2 capturas (hallazgo 4) y el ahorro de compresión sin pérdida (3-4 %).

## Método

- **Contraste:** relación de contraste WCAG 2.x, `(L1 + 0,05) / (L2 + 0,05)` con luminancia relativa sRGB. En cada caja se toma como fondo el color más frecuente y como texto el color más frecuente entre los que se alejan claramente del fondo (es decir, el relleno del glifo y no el borde suavizado). Para cada par se indica el primer píxel donde aparece ese color exacto.
- **Umbrales:** 4,5:1 para texto normal y 3:1 para texto grande (≥ 24 px CSS, o ≥ 18,66 px CSS en negrita) y para elementos gráficos.
- **Tamaño del texto de las capturas en px CSS:** no se puede saber la densidad del dispositivo a partir del PNG. Supongo un ancho lógico de 360 a 412 dp (densidad de 3 a 2,625), que es lo normal en móviles. Con ese supuesto, todos los textos de interfaz que se citan abajo quedan por debajo del umbral de «texto grande». **Supuesto no verificado.**
- **Previsualizaciones** (en `docs/previews/`, hechas con Lanczos): `icono-48.png`, `icono-96.png`, `grafico-320.png`, `captura-01-180.png` y `captura-02-180.png`. Los 180 px de ancho son un orden de magnitud aproximado de una miniatura de captura. No he verificado el tamaño exacto al que la muestra Play.

## Hallazgos

### 1. Las capturas están en inglés y el idioma por defecto de la ficha es es-ES

**Evidencia.** Todo el texto de la interfaz que se ve en las dos capturas está en inglés. En `captura-01-inicio.png` se lee «SOS», «the classic notebook game», «Today's gift», «Day 1 · 20 pencils», «Play the bear», «Local game», «Shop» y «Boards and colors for your notebook». En `captura-02-partida-local.png` se lee «Pass the phone around on each turn. Free and offline.», «PLAYERS / BOARD / MODE», «Classic / Arcade» y «Let's play!». La ficha es-ES habla del juego «OSO» y de «Contra el oso». En las capturas el juego aparece como «SOS».

**Recomendación.** Usar estas dos capturas solo para en-US, donde los textos coinciden con «Play the bear» y «Local game» de la ficha inglesa. Hacer el mismo juego de capturas con la app en español para es-ES. Que Play acepte capturas distintas por idioma no aparece en `MEJORAS-20261211.md`, así que conviene comprobarlo en la ficha traducida de Play Console.

### 2. Las dos capturas tienen una franja negra de 340 px abajo

**Evidencia.** En las dos capturas, todas las filas de y = 1820 a y = 2159 son negras (máximo de canal < 10): 340 px, el 15,7 % de la altura. Encima, de y ≈ 1752 a 1819, hay una franja gris clara (#fafafa) con la barra de gestos del sistema. Se ve con claridad en `docs/previews/captura-0*-180.png`: a tamaño de miniatura, una sexta parte de la imagen es negra. Todo apunta a que la pantalla real mide 1080×1820 y se ha rellenado hasta 2160.

**Recomendación.** Volver a capturar en un dispositivo o emulador cuya pantalla mida 1080×2160, o recortar a 1080×1820 (proporción 1,69, dentro del máximo de 2,3 que recoge MEJORAS) y, si se puede, quitar también la barra de gestos. Hay que hacerlo en archivos nuevos, sin tocar los actuales hasta que se decida.

### 3. Ninguna captura muestra una partida: no hay ni un tablero en juego

**Evidencia.** La captura 1 es el menú de inicio. La captura 2 es el diálogo de configuración de la partida local: de y ≈ 577 hacia arriba se ve el mismo inicio de la captura 1, oscurecido por un velo (el fondo pasa de #fcfaf0 a #a4a39c). La ficha describe estos modos y funciones (`ficha-play.md`, apartado MODOS):

| Lo que dice la ficha | ¿Se ve en las capturas? |
|---|---|
| Contra el oso: IA con 10 niveles, mesas con entrada en lápices, práctica gratis | Solo el botón «Play the bear» del menú |
| Partida local de 2 a 6 jugadores; tableros de 8×8, 16×16 y 32×32 | Solo el diálogo de opciones, no el tablero |
| Clásico o arcade (casillas doradas, minas, letras sorpresa, rachas, tormentas) | Solo los botones «Classic/Arcade» |
| Regalo diario y reto de lápices | Solo la tarjeta «Today's gift · Day 1 · 20 pencils» |
| Personaliza la libreta (tableros, colores, miel) | Solo el botón «Shop» |

**Recomendación: lista de capturas.** Con las 2 actuales, añadir entre 4 y 6 da un total de 6 a 8 (el máximo que recoge MEJORAS es 8). No he visto estas pantallas: la lista sale de lo que dice la ficha y hay que comprobarla en la app.

| # | Qué capturar | Pie es-ES | Pie en-US |
|---|---|---|---|
| A | Partida contra el oso en curso, con algún OSO ya marcado y el marcador visible | Pon una O o una S y completa OSO | Place an S or an O and complete SOS |
| B | Pantalla de mesas o niveles contra el oso | 10 niveles: de la libreta del cole a la cátedra | 10 levels: from school notebook to the professor's chair |
| C | Partida arcade con casillas doradas o minas a la vista | Modo arcade: casillas doradas, minas y sorpresas | Arcade mode: golden squares, mines and surprises |
| D | Partida local en curso con 3-6 jugadores en un tablero grande (16×16 o 32×32) | De 2 a 6 jugadores en el mismo móvil | 2 to 6 players on the same phone |
| E | Tienda con tableros (cuadriculado, papel rosa, pergamino, pizarra) y colores | Personaliza tu libreta con la miel que ganas | Make your notebook yours with honey |
| F | Regalo diario o reto de lápices | Un regalo cada día | A gift every day |

Propuesta de orden: A como primera captura (es la que explica el juego), luego D, C, E, B y F, y por último las dos actuales o sus versiones corregidas.

### 4. Varios textos de las capturas no llegan al contraste WCAG AA

**Evidencia** (fondo y texto muestreados en la imagen original):

| Captura | Texto | Caja muestreada | Fondo @ píxel | Texto @ píxel | Contraste | AA texto normal (4,5) |
|---|---|---|---|---|---|---|
| 01 | «the classic notebook game» | (335,335)-(835,375) | #fcfaf0 @ (335,335) | #7e7d78 @ (504,338) | **3,94** | No |
| 01 | «Play the bear» | (372,1078)-(612,1118) | #007aff @ (372,1078) | #d9ebff @ (378,1083) | **3,30** | No |
| 01 | «Play for the pot against the robot bear» | (372,1128)-(826,1212) | #007aff @ (372,1128) | #d9ebff @ (705,1132) | **3,30** | No |
| 01 | «PLAY» (título) | (375,990)-(575,1055) | #007aff @ (375,990) | #ffffff @ (401,990) | 4,02 | No (sí como texto grande) |
| 01 | «+» junto a la miel | (495,40)-(525,75) | #fff7e0 @ (495,40) | #c98a00 @ (508,48) | **2,76** | No (tampoco 3:1) |
| 01 | Icono de ajustes (engranaje) | (940,30)-(1010,85) | #ffffff @ (940,30) | #007aff @ (972,30) | 4,02 | — (gráfico: cumple 3:1) |
| 02 | «Pass the phone around… offline.» | (110,765)-(970,860) | #ffffff @ (110,765) | #7f7f7f @ (117,771) | **4,00** | No |
| 02 | «PLAYERS», «BOARD», «MODE» | p. ej. (88,888)-(260,922) | #ffffff @ (88,888) | #8c8c8c @ (94,893) | **3,36** | No |
| 02 | «2», «8×8», «Classic», «Let's play!» (seleccionados) | p. ej. (420,1570)-(665,1620) | #007aff @ (420,1570) | #ffffff @ (426,1579) | 4,02 | No |
| 02 | «the classic notebook game» bajo el velo | (335,335)-(835,375) | #a4a39c @ (335,335) | #52514e @ (504,338) | 3,14 | (decorativo, detrás del diálogo) |

Cumplen holgadamente: el texto oscuro #1c1c1e sobre blanco o crema (de 15,3 a 17,0), «Day 1 · 20 pencils» (#3e3c37 sobre #fff3c4: 9,90) y los subtítulos de las tarjetas blancas (#3e3e40 sobre #ffffff: 10,67). El logotipo «SOS» (rojo #ff3b30 a 3,39 y azul #007aff a 3,84 sobre #fcfaf0) es texto grande y cumple 3:1.

Alturas de tinta medidas: «PLAYERS», 24 px de mayúscula; «Pass…», 28 px; «Play the bear», 35 px de ascendente a descendente; «Let's play!», 43 px. Con el supuesto de densidad del apartado Método, eso equivale a unos 13-17 px CSS. Es texto normal, así que se le aplica el umbral de 4,5:1.

**Recomendación.** Esto es de la app, no de la ficha. WCAG no figura entre los requisitos de Play que recoge MEJORAS, así que no impide publicar. Arreglos posibles en la app: subtítulos grises a #6b6b6b o más oscuros (5,33:1 sobre blanco, 5,09:1 sobre el papel #fcfaf0); el texto secundario de la tarjeta azul en blanco puro en lugar de #d9ebff, o el azul de fondo un poco más oscuro (≥ 4,5:1 con blanco); el «+» de la miel más oscuro. Si se cambia antes de hacer las capturas nuevas, las capturas lo reflejarán.

### 5. En miniatura, el texto secundario de las capturas no se lee

**Evidencia.** En `docs/previews/captura-01-180.png` y `captura-02-180.png` (180 px de ancho, escala 1:6) solo se distinguen «SOS», los títulos de las tarjetas, los números y «Let's play!». Los subtítulos («Day 1 · 20 pencils», «Offline, on the same phone», «Pass the phone around…») quedan con 5-6 px de alto y no se leen. Además, la franja negra del hallazgo 2 ocupa 57 de los 360 px de alto.

**Recomendación.** Si se añaden pies o marcos promocionales a las capturas nuevas, que el texto tenga al menos el tamaño de los títulos de tarjeta (unos 50 px de tinta a 1080 de ancho) y alto contraste. No confiar en el texto secundario de la interfaz para explicar la captura.

### 6. Gráfico de funciones: el icono está pegado como un recuadro, con una costura visible, y ocupa poco

**Evidencia.**
- El centro del gráfico es el icono reducido a 340×340 px y pegado en (340,80). Comparado píxel a píxel con `icono-512.png` reducido a 340 px, el error medio es de 0,36 niveles sobre 255. Las esquinas del recuadro están recortadas en escalón; se ve ampliando la zona (320,60)-(480,180).
- Hay dos cuadrículas de paso distinto que no coinciden: fuera del recuadro, una línea cada 40 px (x = 0, 40, 80…); dentro, una cada ~21,3 px (x = 360, 382, 403…). Además hay dos líneas de margen rojas: una en x ≈ 90 y otra dentro del recuadro, en x ≈ 389. En `docs/previews/grafico-320.png` se ve como un cuadrado de papel más fino encima del papel de fondo.
- El logotipo (anillo y letras) ocupa la caja (357,171)-(662,328): el 9,4 % del área. Las letras «OSO» miden 95 px de alto (de y = 208 a y = 302). A 320 px de ancho se quedan en unos 30 px. El resto del gráfico es papel cuadriculado vacío.
- No aparece el nombre «OsoGo», ni el oso, ni nada de la partida.

**Recomendación.** Rehacer el gráfico sobre una sola cuadrícula continua, sin pegar el icono como recuadro. Poner el logotipo más grande, el nombre «OsoGo» y el oso que sale en la app, y quizá un trozo de tablero con un OSO marcado. Con eso se entiende de un vistazo qué es el juego.

### 7. Icono: legible a 48 px; zona segura y máscara sin verificar

**Evidencia.**
- Contraste de las letras sobre el papel (#fdf8ec): «O» roja #ed2133 de 4,07 (muestras: fondo @ (100,220), color @ (133,220)) y «S» azul #1278f5 de 3,94 (@ (263,239) y (225,235)). Son letras muy grandes, así que cumplen 3:1. El anillo naranja #ff9900 tiene 2,02 sobre el papel (@ (59,194)): no llega a 3:1, pero es decorativo, porque las letras se entienden sin él.
- En `docs/previews/icono-48.png`, «OSO» y el anillo se siguen reconociendo. La cuadrícula azul se convierte en una textura beige uniforme y la sombra gris de las letras las ensucia un poco. Se distingue la línea roja del margen a la izquierda (x = 74-75 en el original).
- Hasta dónde llega el contenido: anillo, letras y sombra ocupan x = 25-486 e y = 137-374. El anillo queda a 25 px de los lados izquierdo y derecho. El píxel de color más alejado del centro está a 231 px (en (485,228)), dentro de un círculo de 256 px de radio. En las esquinas solo hay cuadrícula.

**Recomendación (no verificada).** `MEJORAS-20261211.md` no dice nada de la máscara ni del recorte que Play aplica al icono. Por eso esta recomendación no está verificada: aun así, con esquinas redondeadas o una máscara circular inscrita no se cortaría nada importante. Si se rehace el icono para añadir el canal alfa (hallazgo 3 de MEJORAS), se puede dejar más margen al anillo y aligerar la sombra para ganar nitidez a 48 px.

### 8. Colores y marca no coinciden del todo entre el icono y el gráfico, por un lado, y la app, por otro

**Evidencia.** Colores dominantes (cuantización a 10 colores más los colores saturados exactos más frecuentes):

| | Papel | Rojo | Azul | Acento |
|---|---|---|---|---|
| Icono y gráfico | #fdf8ec / #fcf8ee | #ed2133 | #1278f5 | naranja #ff9900 (anillo) |
| App (capturas) | #fcfaf0 | #ff3b30 | #007aff | dorado #b8860b (borde de «Today's gift»), crema #fff3c4 |

- El rojo y el azul son de la misma familia, pero no son el mismo valor. El naranja del anillo no aparece en la app.
- Logotipo: el icono y el gráfico dicen «OSO» dentro de un anillo; la app (en inglés) dice «SOS» sin anillo.
- El oso es el personaje central de la app (aparece en varias ilustraciones de la captura 1: la mascota, el oso astronauta y los dos oseznos de «Local game») y la ficha lo presenta como mascota («con un oso como mascota»). No sale ni en el icono ni en el gráfico.

**Recomendación.** Fijar una paleta única (por ejemplo, la de la app) y usarla en el icono y en el gráfico. Decidir si el oso debe estar en el gráfico de funciones, y valorar si también en el icono.

### 9. En la captura 1 se lee «Play for the pot»

**Evidencia.** `captura-01-inicio.png`, (372,1128)-(826,1212): «Play for the pot against the robot bear». En el apartado 5, punto 1, de `respuestas-play-console.md` sigue abierta la duda «Mesas con bote en lápices ↔ cuestionario IARC (azar simulado)». La ficha en español habla de «mesas con entrada en lápices».

**Recomendación.** Que Legal tenga en cuenta que la palabra «pot» (bote) aparece en una imagen de la tienda, y no solo en la app, al decidir esa respuesta del cuestionario. Si se cambia el texto en la app, conviene que las capturas nuevas ya lo lleven.

## Cómo regenerar las previsualizaciones

```bash
python3 -c "
from PIL import Image; L=Image.LANCZOS
Image.open('icono-512.png').convert('RGB').resize((48,48),L).save('docs/previews/icono-48.png')
Image.open('icono-512.png').convert('RGB').resize((96,96),L).save('docs/previews/icono-96.png')
Image.open('grafico-1024x500.png').convert('RGB').resize((320,156),L).save('docs/previews/grafico-320.png')
Image.open('captura-01-inicio.png').convert('RGB').resize((180,360),L).save('docs/previews/captura-01-180.png')
Image.open('captura-02-partida-local.png').convert('RGB').resize((180,360),L).save('docs/previews/captura-02-180.png')
"
```
