// Los textos del editor del panel, en castellano. TinyMCE los trae en inglés, y su paquete de npm
// no incluye otros idiomas. Se carga después de tinymce.min.js (RichTextWidget), y
// richtext_init.js pide este idioma.
//
// Están los que una persona puede ver, u oír con un lector de pantalla, con los botones y los
// complementos que pide richtext_init.js: el que falte sale en inglés. La prueba de humo
// (tools/ux/browser-smoke.js) abre el editor y falla si a la lista le falta uno o le sobra.
window.tinymce?.addI18n("es", {
  // La barra de botones.
  "Undo": "Deshacer",
  "Redo": "Rehacer",
  "Heading 2": "Título 2",
  "Heading 3": "Título 3",
  "Bold": "Negrita",
  "Italic": "Cursiva",
  "Bullet list": "Lista con viñetas",
  "Numbered list": "Lista numerada",
  "Blockquote": "Cita",
  "Insert/edit link": "Insertar o editar un enlace",
  "Clear formatting": "Quitar el formato",
  "Reveal or hide additional toolbar items": "Más botones",

  // El cuadro donde se escribe y su pie.
  "Rich Text Area": "Texto con formato",
  "Element Path": "Etiquetas donde está el cursor",
  "Select the {0} element": "Seleccionar la etiqueta {0}",
  "Resize": "Cambiar el alto",
  "Press the Up and Down arrow keys to resize the editor.":
    "Las flechas arriba y abajo cambian el alto del editor.",
  "Editor's height: {0} pixels": "Alto del editor: {0} píxeles",

  // El cuadro del enlace. Su botón dice «Aceptar»: «Guardar» es el de la ficha.
  "URL": "Dirección",
  "Text to display": "Texto del enlace",
  "Title": "Texto al pasar el cursor",
  "Save": "Aceptar",
  "Cancel": "Cancelar",
  "Close": "Cerrar",
  "The URL you entered seems to be an email address. Do you want to add the required mailto: prefix?":
    "Parece un correo. ¿Añadirle «mailto:» al principio, para que el enlace funcione?",
  "The URL you entered seems to be an external link. Do you want to add the required https:// prefix?":
    "Parece la dirección de otro sitio. ¿Añadirle «https://» al principio, para que el enlace funcione?",
  "Yes": "Sí",
  "No": "No",

  // El menú del botón derecho.
  "Link...": "Enlace…",
  "Remove link": "Quitar el enlace",
  "Open link": "Abrir el enlace",

  // El aviso al soltar un archivo en el editor.
  "Dropped file type is not supported":
    "Aquí no se puede soltar un archivo. Las fotos se suben en Recursos.",
});
