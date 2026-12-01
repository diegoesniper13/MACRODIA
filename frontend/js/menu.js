// menu.js
// Dibuja la barra lateral de las páginas de dentro de la app (Inicio, Registrar, Mis platos, Ingredientes, Ajustes),
// comprueba que hay sesión y carga los datos del usuario.
// Cada página indica cuál es con <body data-pagina="inicio"> y tiene un <aside id="lateral">.
//
// Deja preparada la promesa  window.usuarioListo  con los datos del usuario,
// para que el script de cada página pueda esperarla:   const usuario = await usuarioListo;

// Iconos de la barra lateral (dibujos SVG sencillos, con trazo del color del texto)
const ICONOS = {
  inicio: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11l8-7 8 7"/><path d="M6 10v10h12V10"/></svg>',
  registrar: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 8v8M8 12h8"/></svg>',
  platos: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="13" r="7"/><circle cx="12" cy="13" r="3.5"/><path d="M3 4v5M5 4v5M4 9v11M20 4c-1.5 1-2 3-2 5h2v11"/></svg>',
  ingredientes: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 20c0-8 5-14 14-15-1 9-7 14-14 15z"/><path d="M5 20l8-8"/></svg>',
  ajustes: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/></svg>'
};

// Páginas del menú: [clave, texto, dirección]
const PAGINAS = [
  ["inicio", "Inicio", "/inicio.html"],
  ["registrar", "Registrar comida", "/registrar.html"],
  ["platos", "Mis platos", "/platos.html"],
  ["ingredientes", "Ingredientes", "/ingredientes.html"],
  ["ajustes", "Ajustes", "/ajustes.html"]
];

function dibujarMenu() {
  const lateral = document.getElementById("lateral");
  const paginaActual = document.body.dataset.pagina;   // lo que pone en data-pagina

  // Enlaces del menú; el de la página actual lleva la clase "activa"
  let enlaces = "";
  for (const [clave, texto, url] of PAGINAS) {
    const activa = clave === paginaActual ? ' class="activa" aria-current="page"' : "";
    enlaces += `<a href="${url}"${activa}>${ICONOS[clave]}<span>${texto}</span></a>`;
  }

  // Este HTML es fijo (no lleva nada que haya escrito el usuario), por eso se puede usar innerHTML
  lateral.innerHTML = `
    <a class="marca" href="/inicio.html">
      <img src="/img/logo-blanco.svg" alt="">
      <span>MacroDía</span>
    </a>
    <nav class="navegacion" aria-label="Secciones">${enlaces}</nav>
    <div class="lateral-pie">
      <div class="usuario" id="nombre-usuario"></div>
      <button class="enlace" id="cerrar-sesion" type="button">Cerrar sesión</button>
    </div>`;

  // Botón de cerrar sesión: avisa al servidor y vuelve al login
  document.getElementById("cerrar-sesion").addEventListener("click", async () => {
    await pedir("/logout", "POST");
    location.href = "/login.html";
  });
}

// Pide los datos del usuario. Si no hay sesión, pedir() ya nos lleva al login.
// Si no ha hecho el cuestionario, lo mandamos a hacerlo.
async function cargarUsuario() {
  const respuesta = await pedir("/usuario");
  if (!respuesta.ok) return null;

  const usuario = respuesta.datos;
  if (!usuario.cuestionario_hecho) {
    location.href = "/cuestionario.html";
    return null;
  }

  // Pone el nombre debajo del menú (textContent: el nombre lo escribió el usuario)
  document.getElementById("nombre-usuario").textContent = usuario.nombre_usuario;
  return usuario;
}

dibujarMenu();
window.usuarioListo = cargarUsuario();
