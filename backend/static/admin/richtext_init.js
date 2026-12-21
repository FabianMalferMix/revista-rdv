// Inicializa TinyMCE sobre los textarea con clase .richtext en el admin.
// TinyMCE va auto-hospedado en static/vendor/tinymce-<versión>/ (sin CDN, sin API key);
// su cargador resuelve el resto de recursos relativos a tinymce.min.js.
//
// Las etiquetas y atributos que admite el editor llegan en el atributo data-valid-elements de
// cada cuadro (RichTextWidget): son los que deja pasar nh3 al guardar, de la misma lista. Un
// cuadro sin esa lista se queda sin editor y lo dice en la consola: con la suya por defecto,
// TinyMCE enseñaría lo que el servidor después quita.
window.addEventListener("load", () => {
  if (!window.tinymce) return;
  document.querySelectorAll("textarea.richtext").forEach((textarea) => {
    const validElements = textarea.getAttribute("data-valid-elements");
    if (!validElements) {
      console.error(`richtext_init: el cuadro ${textarea.name} no trae data-valid-elements`);
      return;
    }
    window.tinymce.init({
      target: textarea,
      menubar: false,
      plugins: "lists link autolink",
      // Una imagen pegada viaja como data: y la limpieza del HTML la borra al guardar: mejor
      // que no entre. Las imágenes del texto se suben como recurso.
      paste_data_images: false,
      toolbar:
        "undo redo | h2 h3 | bold italic | bullist numlist | blockquote link | removeformat",
      height: 480,
      branding: false,
      // Sus textos están en richtext_es.js.
      language: "es",
      // El cuadro del enlace pide solo lo que se guarda. Abrirlo en otra ventana necesita el
      // atributo target, y enlazar a un título del texto, un id en ese título: validElements no
      // admite ninguno de los dos.
      link_target_list: false,
      typeahead_urls: false,
      // Sin clave de licencia, TinyMCE pide un complemento de licencias que no viene en el
      // paquete y deja el editor deshabilitado. «gpl» declara el uso bajo la GPL v2 o posterior
      // (NOTICE.md), y el editor la acepta sin consultar la red.
      license_key: "gpl",
      valid_elements: validElements,
      // Una dirección del sitio se guarda desde la raíz («/media/…», sin el dominio). Por defecto,
      // TinyMCE la escribe relativa a la ficha del panel donde se edita («../../../../media/…»),
      // que no es la página donde se publica el cuerpo; y la relativa que ya estaba en un cuerpo
      // se lee desde la raíz, como en la página pública, que no tiene tantos niveles.
      document_base_url: `${window.location.origin}/`,
      relative_urls: false,
      remove_script_host: true,
    });
  });
});
