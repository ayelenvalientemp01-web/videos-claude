# Estilo de reels de Rabbit (motion graphics)

Aprobado por la clienta con el reel de delivery (`reel_delivery/`). Usar esta línea para los próximos reels.

## Identidad
- Colores: rojo `#e31b23`, negro `#0b0b0b`, blanco; amarillo `#ffd21f` solo como acento.
- Tipografía: Montserrat (900 para títulos, 300 para palabras finas de contraste, 700/800 para bajadas).
- Logo: siempre el conejo original (`icono.png`) y el logo/wordmark original; nunca un conejo inventado.
- Sin emojis en los diseños; los títulos sin recuadros ni "pastillas" (el botón CTA sí puede ser una pastilla roja).

## Animación
- Escenas cortas (2–3 s) con bloques redondeados (radio ~70 px) que entran desde los bordes.
- Transiciones: cortinas/wipes (clip-path inset), apertura en círculo.
- Textos que suben desde una máscara, letras una por una con rebote, pared de palabras finas con la frase clave en rojo y negrita.
- El conejo entra con rebote (ease back) y un leve balanceo; cierre con CTA, @rabbit.posadas, número 376 482-1217 y el logo.
- Formato 1080x1920, 30 fps; respetar zonas seguras (≈250 px arriba y abajo).

## Producción
- `reel.html` con una función `setT(t)` que dibuja cada instante → `render.js` saca los cuadros con Playwright → ffmpeg.
- Música original generada con `musica.py` (beat 120 BPM, whoosh en transiciones, "pop" con el conejo): sin problemas de derechos.

## Datos que no hay que inventar
- No poner "gratis" en el delivery. No inventar fechas, precios, zonas ni horarios que la clienta no haya pasado.
- Horario habitual: lunes a lunes de 19 a 00 hs. Dirección: Lavalle 3288, Posadas.
