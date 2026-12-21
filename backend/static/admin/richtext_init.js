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
  // Un aviso en el editor. Su texto está en richtext_es.js; el que ya se ve no se repite.
  const warn = (editor, text) => editor.notificationManager.open({ type: "error", text });
  // El corrector es el del navegador y usa sus diccionarios: sin español entre sus idiomas,
  // subrayaría casi todo.
  const readsSpanish = navigator.languages.some((language) => language.startsWith("es"));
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
      // Una foto pegada viaja dentro del texto («data:») y la limpieza del HTML la borra al
      // guardar: no entra, y el editor dice dónde se sube. TinyMCE descarta la que se pega sola,
      // sin decirlo, y deja las que vienen con un texto: aquí se quitan todas. Las de otra página
      // («https://…») se quedan: al guardar se copian a Recursos.
      paste_data_images: false,
      paste_preprocess: (editor, paste) => {
        const pasted = new DOMParser().parseFromString(paste.content, "text/html");
        const photos = [...pasted.images].filter((image) => !/^https?:/.test(image.src));
        if (!photos.length) return;
        photos.forEach((photo) => photo.remove());
        paste.content = pasted.body.innerHTML;
        warn(editor, "Pasted photos are not supported");
      },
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
      // TinyMCE le pone «https://» a toda dirección que no dice su protocolo («ejemplo.cl/poema»). Se
      // le quita a la que no empieza por un dominio, que es de este sitio («/textos/»).
      link_assume_external_targets: "https",
      link_attributes_postprocess: (link) => {
        link.href = link.href.replace(/^https:\/\/(?![^/?#]+\.[^/])/, "");
      },
      // Las sugerencias del corrector salen en el menú del botón derecho del navegador: el del
      // editor lo tapa solo sobre un enlace.
      browser_spellcheck: readsSpanish,
      contextmenu: "onlink",
      setup: (editor) => {
        editor.ui.registry.addContextMenu("onlink", {
          update: (element) => (element.closest("a[href]") ? "link unlink openlink" : ""),
        });
        // El texto se escribe en un documento aparte, que nace sin idioma: el corrector de Firefox y
        // los lectores de pantalla lo necesitan.
        editor.on("init", () => {
          editor.getDoc().documentElement.lang = document.documentElement.lang;
        });
        // De un archivo soltado, TinyMCE avisa con el mismo texto; una foto que cae en el texto la
        // descarta sin decirlo.
        editor.on("drop", ({ dataTransfer }) => {
          const files = [...(dataTransfer?.files ?? [])];
          if (files.some((file) => file.type.startsWith("image/"))) {
            warn(editor, "Dropped file type is not supported");
          }
        });
      },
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
