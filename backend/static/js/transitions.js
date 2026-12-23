// Las transiciones de una página a otra. El aspecto está en estados.css («Entre páginas»), que
// las pide con @view-transition y las anima según el tipo de la transición; este guion solo
// pone el tipo y marca el título que viaja:
//
// - «hoja-adelante» y «hoja-atras», si se pulsó el enlace «siguiente» o «anterior» de la página
//   (rel="next" o rel="prev"): la hoja pasa en ese sentido;
// - «titulo-sale» en la página vieja y «titulo-llega» en la nueva, si se pulsó el título de una
//   pieza en una lista (data-titulo-viaja) y la página nueva tiene el suyo (data-titulo-llega):
//   el título viaja hasta ser el de la página;
// - nada más en todo lo demás: el fundido.
//
// La página vieja sabe qué enlace se pulsó; la nueva, que es la que anima, no. Por eso la vieja
// lo anota en sessionStorage al irse (pageswap) y la nueva lo lee y lo borra al mostrarse
// (pagereveal). El destino lo dice el navegador (event.activation); donde no lo dice, como en
// Firefox, sale del último enlace pulsado, así que «atrás» y «adelante» van con el fundido.
//
// Se carga en el <head>, sin defer: pagereveal llega antes de la primera pintura de la página,
// y la escucha tiene que estar puesta. No escribe estilos (la CSP no admite estilos en línea):
// solo pone tipos y marca el título que se pulsó (data-viajando).
(() => {
  "use strict";

  const NOTE_KEY = "page-transition";
  const PIECE_TITLE = "a[href][data-titulo-viaja]";
  const TRAVELLING = "data-viajando";
  const RECEIVER = "[data-titulo-llega]";
  const KINDS = new Set(["hoja-adelante", "hoja-atras", "titulo"]);

  // El último enlace pulsado que lleva a otra página en esta pestaña.
  let lastLink = null;

  // La misma página: el mismo origen, la misma ruta y la misma consulta. El fragmento no cambia
  // de página.
  function samePage(first, second) {
    const a = new URL(first, location.href);
    const b = new URL(second, location.href);
    return a.origin === b.origin && a.pathname === b.pathname && a.search === b.search;
  }

  function onScreen(element) {
    const box = element.getBoundingClientRect();
    return box.width > 0 && box.bottom > 0 && box.top < window.innerHeight;
  }

  // Lo que se va a hacer, con el destino: el sentido de la hoja o el título que viaja. Si se
  // pulsó un enlace hacia ese destino, cuenta ese enlace; si no («atrás» o «adelante»), cualquiera
  // que lleve ahí. El título solo viaja si está en pantalla: desde fuera entraría volando.
  function choose(destination) {
    const clicked = lastLink && samePage(lastLink.href, destination) ? lastLink : null;
    const neighbours = clicked ? [clicked] : document.querySelectorAll('a[rel~="next"], a[rel~="prev"]');
    for (const link of neighbours) {
      if (!samePage(link.href, destination)) continue;
      if (link.relList.contains("next")) return { kind: "hoja-adelante" };
      if (link.relList.contains("prev")) return { kind: "hoja-atras" };
    }
    const titles = clicked ? [clicked].filter((link) => link.matches(PIECE_TITLE)) : document.querySelectorAll(PIECE_TITLE);
    for (const title of titles) {
      if (samePage(title.href, destination) && onScreen(title)) return { kind: "titulo", title };
    }
    return null;
  }

  function writeNote(note) {
    try {
      sessionStorage.setItem(NOTE_KEY, JSON.stringify(note));
    } catch {
      // Sin almacenamiento (bloqueado por la persona o lleno), la página nueva no sabe qué se
      // pulsó y hace el fundido.
    }
  }

  // La nota de la página anterior, que se borra al leerla: sirve una sola vez.
  function takeNote() {
    try {
      const note = JSON.parse(sessionStorage.getItem(NOTE_KEY));
      sessionStorage.removeItem(NOTE_KEY);
      return note;
    } catch {
      return null;
    }
  }

  // Solo los clics en un enlace que llevan a otra página en esta pestaña: con un modificador, a
  // otra pestaña o como descarga, la página no cambia; y del que se ocupa un guion
  // (defaultPrevented), tampoco.
  window.addEventListener("click", (event) => {
    const link = event.target instanceof Element ? event.target.closest("a[href]") : null;
    const anchor = link instanceof HTMLAnchorElement;
    const elsewhere = anchor && ((link.target && link.target !== "_self") || link.hasAttribute("download"));
    const modified = event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey;
    lastLink = anchor && !elsewhere && !modified && !event.defaultPrevented ? link : null;
  });

  window.addEventListener("pageswap", (event) => {
    const transition = event.viewTransition;
    if (!transition) return;
    transition.types.add("pagina");
    const destination = event.activation?.entry?.url ?? lastLink?.href;
    const choice = destination ? choose(destination) : null;
    if (!choice) return;
    if (choice.title) {
      choice.title.setAttribute(TRAVELLING, "");
      transition.types.add("titulo-sale");
    }
    writeNote({ to: destination, kind: choice.kind });
  });

  window.addEventListener("pagereveal", (event) => {
    // Al volver a una página guardada por el navegador, sin restos de cuando se fue.
    lastLink = null;
    for (const title of document.querySelectorAll(`[${TRAVELLING}]`)) title.removeAttribute(TRAVELLING);
    const note = takeNote();
    const transition = event.viewTransition;
    if (!transition) return;
    // También en la hoja (@view-transition), pero no todos los navegadores leen sus tipos.
    transition.types.add("pagina");
    if (!note || !KINDS.has(note.kind) || !samePage(note.to, location.href)) return;
    if (note.kind !== "titulo") transition.types.add(note.kind);
    else if (document.querySelector(RECEIVER)) transition.types.add("titulo-llega");
  });
})();
