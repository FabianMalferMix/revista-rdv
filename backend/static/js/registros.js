// La tirada de la portada, apilada: un pliego arriba y los demás debajo, corridos y apenas
// girados, como impresos sobre la mesa (lo decidido, desde «La tirada de registros», está en
// docs/deferidos-y-decisiones.md). Sin este guion, o si falla al montarse, la tirada es una fila
// con imán y todos los pliegos a dos tintas. Se pasa de uno a otro con la hoja de contactos
// (desde 1100 px, un índice al lado de la pila), el teclado o el dedo: sin flechas. Aquí se
// cambian clases y atributos (aria-current, hidden) y se anima el reparto; las posiciones de la
// pila viven en componentes.css (la CSP no admite estilos en línea). Nada avanza solo y no se
// toca la dirección ni el historial.
(() => {
  // Lo común llega antes, en common.js; sin él, la tirada queda como está: la fila con imán.
  const { common } = window;
  if (!common) return;
  // Las curvas y la duración de base son las de la hoja (tokens.css), que lee common.js: la del
  // reparto (--ease-tirada) la comparte el estante.
  const { canAnimate, onSwipe, mountAll, CURVA, SUAVE, DUR_BASE } = common;
  // El reparto dura un poco más que el acomodo de los demás (la transición de `translate` en
  // componentes.css; tests/site/test_tirada.py compara las dos): el que pasa arriba sale de la pila
  // por su lado y vuelve encima, como una carta que se reparte.
  const REPARTO = 700;

  function montar(seccion) {
    const pliegos = [...seccion.querySelectorAll('.pliego')];
    const n = pliegos.length;
    const mesa = seccion.querySelector('.tirada-pista');
    const enlaces = pliegos.map((p) => p.querySelector('.pliego-titulo a'));
    const titulos = pliegos.map((p) => p.dataset.titulo);
    const hoja = seccion.querySelector('.tirada-contactos');
    const contactos = [...seccion.querySelectorAll('.tirada-contacto')];
    const anuncio = seccion.querySelector('[data-anuncio]');
    // Sin algo de lo que usa, la tirada queda como está: la fila con imán.
    if (n < 2 || !mesa || !hoja || !anuncio || enlaces.includes(null) || contactos.length !== n) return;
    // Las escuchas cuelgan de una señal: si el montaje falla, se quitan todas a la vez.
    const escuchas = new AbortController();
    const { signal } = escuchas;
    let actual = -1;

    // Lo que mueve el guion (el reparto, y la vuelta del que se repartía cuando llegó otro paso)
    // lleva la marca `pliego--repartiendo`: le quita las transiciones de `translate` y `rotate`
    // de componentes.css, que le ganarían a la animación. `fly` pone la marca, le pasa a
    // `keyframesFor` el estilo del pliego en su lugar (con la marca, sin transición que lo
    // retrase) y anima lo que devuelve, con el tiempo y la curva de `timing`. La marca se va al
    // terminar el último movimiento del pliego: el aviso de uno anterior, que llega un cuadro
    // después, no se la quita al que sigue.
    const inFlight = new Map();
    function release(p) {
      inFlight.delete(p);
      p.classList.remove('pliego--repartiendo');
    }
    function fly(p, timing, keyframesFor) {
      p.classList.add('pliego--repartiendo');
      const animation = p.animate(keyframesFor(getComputedStyle(p)), timing);
      inFlight.set(p, animation);
      const onEnd = () => { if (inFlight.get(p) === animation) release(p); };
      animation.addEventListener('finish', onEnd);
      animation.addEventListener('cancel', onEnd);
    }

    // El reparto. Cada pliego conserva su altura en la pila hasta el final, así nadie salta por
    // encima de otro mientras se cruzan; el que pasa arriba sale por su lado (por la derecha si
    // viene de los que siguen, por la izquierda si viene de los ya vistos), sube cuando ya no
    // pisa a nadie y vuelve encima: un nivel sobre el más alto de la pila, el que le da la hoja
    // al de arriba. Con pasos seguidos, ese nivel crece uno por paso sin salir de la pila, que es
    // su propio contexto de apilado (componentes.css). Los demás se acomodan con la transición de
    // componentes.css, y el que se repartía cuando llegó este paso va a su lugar nuevo desde
    // donde se veía, en una --dur-base y con la curva de las transiciones del sitio (--ease):
    // llega antes de que suba el que se reparte (a los 0,43 de su reparto), y así no pasa uno
    // sobre otro mientras se tapan.
    function repartir(desde, hacia, antes, flying) {
      const entra = pliegos[hacia];
      const lado = hacia > desde ? 1 : -1;
      const onTop = Math.max(...antes.map((a) => Number(a.z) || 0)) + 1;
      pliegos.forEach((p, j) => {
        if (j !== hacia && getComputedStyle(p).zIndex !== antes[j].z) {
          p.animate([{ zIndex: antes[j].z }, { zIndex: antes[j].z }], { duration: REPARTO });
        }
      });
      pliegos.forEach((p, j) => {
        if (j === hacia || !flying.includes(p)) return;
        fly(p, { duration: DUR_BASE, easing: SUAVE }, (place) => [
          { translate: antes[j].translate, rotate: antes[j].rotate },
          { translate: place.translate, rotate: place.rotate },
        ]);
      });
      fly(entra, { duration: REPARTO, easing: CURVA }, (fin) => {
        const afuera = `calc(${fin.translate.split(' ')[0]} ${lado > 0 ? '+' : '-'} 105%) -3%`;
        const giro = `${lado * 7}deg`;
        return [
          { translate: antes[hacia].translate, rotate: antes[hacia].rotate, zIndex: antes[hacia].z },
          { translate: afuera, rotate: giro, zIndex: antes[hacia].z, offset: 0.42 },
          { translate: afuera, rotate: giro, zIndex: onTop, offset: 0.43 },
          { translate: fin.translate, rotate: fin.rotate, zIndex: onTop },
        ];
      });
    }

    // El pliego de arriba: lo marca aria-current (de ahí cuelgan la pila y las tintas en
    // componentes.css), la hoja de contactos lo señala y la región viva lo anuncia.
    function marcar(i, avisar) {
      if (i === actual) return;
      const previo = actual;
      // Dónde se ve cada pliego antes de tocar nada (su posición, su giro y su altura en la
      // pila), también el que el guion mueve a medias: desde ahí sigue cada uno. Después, lo que
      // movía el guion se termina; las transiciones de componentes.css siguen su curso.
      const antes = pliegos.map((p) => { const e = getComputedStyle(p); return { translate: e.translate, rotate: e.rotate, z: e.zIndex }; });
      const flying = [...inFlight.keys()];
      pliegos.forEach((p) => p.getAnimations().forEach((a) => { if (!(a instanceof CSSTransition)) a.finish(); }));
      actual = i;
      pliegos.forEach((p, j) => (j === i ? p.setAttribute('aria-current', 'true') : p.removeAttribute('aria-current')));
      contactos.forEach((c, j) => (j === i ? c.setAttribute('aria-current', 'true') : c.removeAttribute('aria-current')));
      if (avisar) anuncio.textContent = `Registro ${i + 1} de ${n}: ${titulos[i]}`;
      if (previo >= 0 && canAnimate()) repartir(previo, i, antes, flying);
      else flying.forEach(release);
    }
    function ir(i, avisar = true) {
      marcar(Math.max(0, Math.min(n - 1, i)), avisar);
    }

    try {
      escuchar();
      marcar(0, false);
      // La marca de la que cuelga la pila en componentes.css, y la hoja de contactos, al final:
      // si algo falló antes, la tirada no queda a medias.
      seccion.classList.add('con-js');
      hoja.hidden = false;
    } catch (error) {
      escuchas.abort();
      seccion.classList.remove('con-js');
      hoja.hidden = true;
      [...pliegos, ...contactos].forEach((e) => e.removeAttribute('aria-current'));
      throw error;
    }

    function escuchar() {
      // Elegir en la hoja de contactos lleva el foco al título del registro elegido, que el lector
      // lee al llegar: la región viva no lo repite. Solo anuncia lo que no mueve el foco, como el
      // deslizamiento del dedo.
      contactos.forEach((c) => c.addEventListener('click', () => {
        const i = Number(c.dataset.marcador);
        ir(i, false);
        enlaces[i].focus({ preventScroll: true });
      }, { signal }));
      // El teclado: el foco que llega al título de un pliego de abajo lo sube (sin anunciarlo: ya
      // se lee su título), y las flechas del teclado pasan de un pliego al de al lado.
      seccion.addEventListener('focusin', (e) => {
        const j = enlaces.indexOf(e.target);
        if (j >= 0 && j !== actual && e.target.matches(':focus-visible')) ir(j, false);
      }, { signal });
      seccion.addEventListener('keydown', (e) => {
        const j = enlaces.indexOf(e.target);
        if (j < 0 || e.altKey || e.ctrlKey || e.metaKey) return;
        const k = e.key === 'ArrowRight' ? j + 1 : e.key === 'ArrowLeft' ? j - 1 : -1;
        if (k < 0 || k >= n) return;
        e.preventDefault();
        enlaces[k].focus({ preventScroll: true });
        ir(k, false);
      }, { signal });

      // Deslizar con el dedo (o el lápiz) sobre la pila: hacia la izquierda, el siguiente; hacia
      // la derecha, el anterior. Un deslizamiento no abre la ficha que quedó debajo, en ningún
      // lugar de la tirada.
      onSwipe(mesa, (dx) => ir(actual + (dx < 0 ? 1 : -1)), { clicks: seccion, signal });

      // Pulsar un pliego de abajo lo sube; su título, en cambio, siempre lleva a la ficha.
      seccion.addEventListener('click', (e) => {
        const p = e.target.closest('.pliego');
        if (!p || p.hasAttribute('aria-current') || e.target.closest('a')) return;
        ir(pliegos.indexOf(p));
      }, { signal });
    }
  }

  mountAll('[data-tirada]', montar);
})();
