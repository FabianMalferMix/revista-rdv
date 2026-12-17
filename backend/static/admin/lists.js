'use strict';
// Las listas del panel caben en su caja, con admin/lists.css, que llega antes que este guion.
//
// En una ventana estrecha, el menú empieza cerrado, y la tabla gana su ancho. Qué ventana es
// estrecha lo dice la hoja, que en ellas da --ventana-estrecha. Django abre el menú si en este
// navegador no se eligió nada, y guarda lo que se elige con la flecha doble
// (admin/js/nav_sidebar.js, diferido: corre después de este guion, que no lo es). Sin nada
// elegido, este guion le deja dicho «cerrado» y lo borra en cuanto Django lo leyó, al terminar de
// leerse la página (los guiones diferidos corren antes de DOMContentLoaded). Así lo guardado sigue
// siendo solo lo que se elige con la flecha: quien abre el menú lo encuentra abierto la vez
// siguiente, y en una ventana ancha, sin nada elegido, empieza abierto.
//
// Django pinta en una línea los títulos de las columnas, las fechas y los nombres de lo que la
// fila enlaza. Si así la tabla no cabe en su caja, la lista lleva .no-cabe, con la que la hoja
// los parte. Se mide con la tabla sin partir, al cargar la página y cada vez que cambia el ancho
// de la caja: al cambiar el de la ventana y al abrir o cerrar el menú.
{
  const CHOICE = 'django.admin.navSidebarIsOpen';
  const narrow =
    getComputedStyle(document.documentElement).getPropertyValue('--ventana-estrecha').trim() === '1';
  const unchosen = narrow && localStorage.getItem(CHOICE) === null;
  if (unchosen) localStorage.setItem(CHOICE, 'false');

  document.addEventListener('DOMContentLoaded', () => {
    if (unchosen) localStorage.removeItem(CHOICE);
    const list = document.getElementById('changelist');
    const box = list?.querySelector('.results');
    if (!box) return;
    const fit = () => {
      list.classList.remove('no-cabe');
      list.classList.toggle('no-cabe', box.scrollWidth > box.clientWidth);
    };
    fit();
    window.addEventListener('resize', fit);
    document.getElementById('toggle-nav-sidebar')?.addEventListener('click', fit);
  });
}
