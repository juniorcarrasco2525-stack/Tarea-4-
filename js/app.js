// Capa de presentacion web.
(() => {
  'use strict';

  // Utilidades
  const $ = (sel) => document.querySelector(sel);

  //Crea elementos DOM.
  function h(tag, attrs = {}, ...hijos) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v === false || v === null || v === undefined) continue;
      if (k === 'class') el.className = v;
      else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v === true ? '' : v);
    }
    el.append(...hijos.flat().filter((x) => x !== null && x !== undefined && x !== false));
    return el;
  }

  const fechaCorta = (iso) => (iso ? `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}` : '');
  const fechaHora = (s) => (s ? `${fechaCorta(s)} ${s.slice(11, 16)}` : '');
  const mayuscula = (t) => t.charAt(0).toUpperCase() + t.slice(1);

  function avisar(texto, tipo = 'ok') {
    const el = h('div', { class: `aviso aviso-${tipo}` }, texto);
    $('#avisos').append(el);
    setTimeout(() => el.remove(), tipo === 'ok' ? 3500 : 6500);
  }

  function confirmar(mensaje) {
    const dlg = $('#dlg-confirmar');
    $('#dlg-mensaje').textContent = mensaje;
    dlg.returnValue = '';
    return new Promise((resolve) => {
      dlg.addEventListener('close', () => resolve(dlg.returnValue === 'si'), { once: true });
      dlg.showModal();
    });
  }

  // Tabla seleccionable (JTable)
  function crearTabla({ titulo, columnas, vacio, alSeleccionar }) {
    const tbody = h('tbody');
    const tabla = h('table', { class: 'tabla' },
      h('caption', { class: 'sr-only' }, titulo),
      h('thead', {}, h('tr', {}, ...columnas.map((c) => h('th', { scope: 'col' }, c.label)))),
      tbody);
    const el = h('div', { class: 'card tabla-card' }, h('div', { class: 'tabla-scroll' }, tabla));

    function pintar(filas, idKey, idSeleccionado) {
      tbody.replaceChildren();
      if (!filas.length) {
        tbody.append(h('tr', {}, h('td', { class: 'vacio', colspan: columnas.length }, vacio)));
        return;
      }
      for (const fila of filas) {
        const activa = fila[idKey] === idSeleccionado;
        const tr = h('tr', { tabindex: 0, class: activa ? 'sel' : null, 'aria-current': activa ? 'true' : null },
          ...columnas.map((c) => h('td', {}, c.valor(fila))));
        tr.addEventListener('click', () => alSeleccionar(fila));
        tr.addEventListener('keydown', (e) => {
          if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); alSeleccionar(fila); }
        });
        tbody.append(tr);
      }
    }
    return { el, pintar };
  }

  // Modulos CRUD: Choferes, Autobuses y Rutas (solo ADMIN)
  const anioMax = new Date().getFullYear() + 1;
  const hoy = new Date().toISOString().slice(0, 10);

  const ENTIDADES = [
    {
      clave: 'choferes', tab: 'Choferes', titulo: 'Registro de Chofer', endpoint: '/choferes',
      idKey: 'id_chofer', sing: 'chofer', plural: 'choferes', g: 'o',
      campos: [
        { name: 'nombre', label: 'Nombre', max: 50 },
        { name: 'apellido', label: 'Apellido', max: 50 },
        { name: 'fecha_nacimiento', label: 'Fecha de nacimiento', type: 'date', limite: hoy },
        { name: 'cedula', label: 'Cedula (000-0000000-0)', max: 13, placeholder: '000-0000000-0', inputmode: 'numeric' }
      ],
      columnas: [
        { label: 'ID', key: 'id_chofer' }, { label: 'Nombre', key: 'nombre' }, { label: 'Apellido', key: 'apellido' },
        { label: 'Fecha nac.', key: 'fecha_nacimiento', fmt: fechaCorta }, { label: 'Cedula', key: 'cedula' }
      ]
    },
    {
      clave: 'autobuses', tab: 'Autobuses', titulo: 'Registro de Autobus', endpoint: '/autobuses',
      idKey: 'id_autobus', sing: 'autobus', plural: 'autobuses', g: 'o',
      campos: [
        { name: 'marca', label: 'Marca', max: 50 },
        { name: 'modelo', label: 'Modelo', max: 50 },
        { name: 'placa', label: 'Placa', max: 20 },
        { name: 'color', label: 'Color', max: 30 },
        { name: 'anio', label: 'Año', type: 'number', min: 1980, limite: anioMax }
      ],
      columnas: [
        { label: 'ID', key: 'id_autobus' }, { label: 'Marca', key: 'marca' }, { label: 'Modelo', key: 'modelo' },
        { label: 'Placa', key: 'placa' }, { label: 'Color', key: 'color' }, { label: 'Año', key: 'anio' }
      ]
    },
    {
      clave: 'rutas', tab: 'Rutas', titulo: 'Registro de Ruta', endpoint: '/rutas',
      idKey: 'id_ruta', sing: 'ruta', plural: 'rutas', g: 'a',
      campos: [
        { name: 'nombre_ruta', label: 'Nombre de la ruta', max: 100 },
        { name: 'descripcion', label: 'Descripcion', max: 200, opcional: true }
      ],
      columnas: [
        { label: 'ID', key: 'id_ruta' }, { label: 'Ruta', key: 'nombre_ruta' }, { label: 'Descripción', key: 'descripcion' }
      ]
    }
  ];

  function crearPanelCrud(cfg) {
    const Sing = mayuscula(cfg.sing);
    const g = cfg.g;
    const este = g === 'o' ? 'este' : 'esta';
    let filas = [];
    let seleccionado = null;
    let ocupado = false;
    const inputs = {};

    const campos = cfg.campos.map((c) => {
      const id = `${cfg.clave}-${c.name}`;
      const input = h('input', {
        id, name: c.name, type: c.type || 'text', maxlength: c.max, placeholder: c.placeholder,
        inputmode: c.inputmode, min: c.min, max: c.limite, autocomplete: 'off', required: !c.opcional
      });
      inputs[c.name] = input;
      return h('div', { class: 'campo' }, h('label', { for: id }, c.label), input);
    });

    const btnGuardar = h('button', { type: 'submit', class: 'btn btn-primario' }, 'Guardar');
    const btnActualizar = h('button', { type: 'button', class: 'btn btn-secundario', onclick: actualizar }, 'Actualizar');
    const btnEliminar = h('button', { type: 'button', class: 'btn btn-peligro', onclick: eliminar }, 'Eliminar');
    const btnLimpiar = h('button', { type: 'button', class: 'btn btn-secundario', onclick: limpiar }, 'Limpiar');

    const form = h('form', {
      class: 'card form-card', novalidate: true,
      onsubmit: (e) => { e.preventDefault(); guardar(); }
    },
    h('h2', {}, cfg.titulo),
    h('p', { class: 'ayuda' }, 'Para actualizar o eliminar, seleccione una fila de la tabla.'),
    ...campos,
    h('div', { class: 'acciones' }, btnGuardar, btnActualizar, btnEliminar, btnLimpiar));

    const tabla = crearTabla({
      titulo: `Lista de ${cfg.plural}`,
      vacio: `Aun no hay ${cfg.plural} registrad${g === 'o' ? 'os' : 'as'}.`,
      columnas: cfg.columnas.map((c) => ({
        label: c.label,
        valor: (f) => (c.fmt ? c.fmt(f[c.key]) : (f[c.key] ?? ''))
      })),
      alSeleccionar: seleccionar
    });

    function repintar() {
      tabla.pintar(filas, cfg.idKey, seleccionado);
      btnGuardar.disabled = ocupado;
      btnActualizar.disabled = btnEliminar.disabled = ocupado || seleccionado === null;
    }

    function seleccionar(fila) {
      seleccionado = fila[cfg.idKey];
      for (const c of cfg.campos) inputs[c.name].value = fila[c.name] ?? '';
      repintar();
    }

    function limpiar() {
      seleccionado = null;
      for (const c of cfg.campos) inputs[c.name].value = '';
      repintar();
    }

    function valores() {
      const v = {};
      for (const c of cfg.campos) v[c.name] = inputs[c.name].value.trim();
      return v;
    }

    async function cargar() {
      try {
        filas = await api.get(cfg.endpoint);
        if (!filas.some((f) => f[cfg.idKey] === seleccionado)) seleccionado = null;
      } catch (e) {
        avisar(`No se pudo cargar la lista de ${cfg.plural}: ${e.message}`, 'warn');
      }
      repintar();
    }

    async function ejecutar(accion, mensajeExito) {
      if (ocupado) return;
      ocupado = true;
      repintar();
      try {
        await accion();
        avisar(mensajeExito);
        limpiar();
        ocupado = false;
        await cargar();
      } catch (e) {
        avisar(e.message, 'warn');
      } finally {
        ocupado = false;
        repintar();
      }
    }

    function guardar() {
      ejecutar(() => api.post(cfg.endpoint, valores()), `${Sing} registrad${g} correctamente.`);
    }

    function actualizar() {
      if (seleccionado === null) return;
      const id = seleccionado;
      ejecutar(() => api.put(`${cfg.endpoint}/${id}`, valores()), `${Sing} actualizad${g} correctamente.`);
    }

    async function eliminar() {
      if (seleccionado === null) return;
      const id = seleccionado;
      if (!(await confirmar(`¿Desea eliminar ${este} ${cfg.sing}?`))) return;
      ejecutar(() => api.del(`${cfg.endpoint}/${id}`), `${Sing} eliminad${g} correctamente.`);
    }

    repintar();
    return { el: h('div', { class: 'panel' }, form, tabla.el), recargar: cargar };
  }

  // ---------------------------------------------------------------
  // Módulo de Asignaciones (ADMIN y USUARIO)
  // ---------------------------------------------------------------
  function crearPanelAsignaciones() {
    let filas = [];
    let seleccionada = null; // fila completa
    let ocupado = false;

    const selChofer = h('select', { id: 'asig-chofer' });
    const selAutobus = h('select', { id: 'asig-autobus' });
    const selRuta = h('select', { id: 'asig-ruta' });

    const btnAsignar = h('button', { type: 'submit', class: 'btn btn-primario' }, 'Asignar');
    const btnRefrescar = h('button', { type: 'button', class: 'btn btn-secundario', onclick: () => recargar() }, 'Refrescar disponibilidad');
    const btnFinalizar = h('button', { type: 'button', class: 'btn btn-secundario', onclick: finalizar }, 'Finalizar asignación seleccionada');
    const btnEliminar = h('button', { type: 'button', class: 'btn btn-peligro', onclick: eliminar }, 'Eliminar asignación seleccionada');

    const campoSelect = (id, etiqueta, sel) => h('div', { class: 'campo' }, h('label', { for: id }, etiqueta), sel);

    const form = h('form', {
      class: 'card form-card', novalidate: true,
      onsubmit: (e) => { e.preventDefault(); asignar(); }
    },
    h('h2', {}, 'Nueva Asignacion'),
    h('p', { class: 'ayuda' }, 'Solo se listan choferes, autobuses y rutas disponibles.'),
    campoSelect('asig-chofer', 'Chofer disponible', selChofer),
    campoSelect('asig-autobus', 'Autobus disponible', selAutobus),
    campoSelect('asig-ruta', 'Ruta disponible', selRuta),
    h('div', { class: 'acciones' }, btnAsignar),
    h('div', { class: 'acciones acciones-sep' }, btnRefrescar, btnFinalizar, btnEliminar));

    const tabla = crearTabla({
      titulo: 'Lista de asignaciones',
      vacio: 'Aún no hay asignaciones. Cree la primera con el formulario.',
      columnas: [
        { label: 'ID', valor: (f) => f.id_asignacion },
        { label: 'Chofer', valor: (f) => f.chofer },
        { label: 'Autobus', valor: (f) => f.autobus },
        { label: 'Ruta', valor: (f) => f.ruta },
        { label: 'Fecha', valor: (f) => fechaHora(f.fecha_asignacion) },
        { label: 'Estado', valor: (f) => h('span', { class: `badge badge-${f.estado.toLowerCase()}` }, f.estado) }
      ],
      alSeleccionar: (fila) => { seleccionada = fila; repintar(); }
    });

    function repintar() {
      tabla.pintar(filas, 'id_asignacion', seleccionada && seleccionada.id_asignacion);
      btnAsignar.disabled = ocupado;
      btnFinalizar.disabled = ocupado || !seleccionada || seleccionada.estado !== 'ACTIVA';
      btnEliminar.disabled = ocupado || !seleccionada;
    }

    function llenar(sel, items, idKey, etiqueta) {
      sel.replaceChildren();
      if (!items.length) {
        sel.append(h('option', { value: '', disabled: true, selected: true }, 'No hay disponibles'));
        return;
      }
      for (const it of items) sel.append(h('option', { value: it[idKey] }, etiqueta(it)));
    }

    async function cargarDisponibles() {
      try {
        const [choferes, autobuses, rutas] = await Promise.all([
          api.get('/choferes/disponibles'), api.get('/autobuses/disponibles'), api.get('/rutas/disponibles')
        ]);
        llenar(selChofer, choferes, 'id_chofer', (c) => `${c.nombre} ${c.apellido} - ${c.cedula}`);
        llenar(selAutobus, autobuses, 'id_autobus', (a) => `${a.marca} ${a.modelo} (${a.placa})`);
        llenar(selRuta, rutas, 'id_ruta', (r) => r.nombre_ruta);
      } catch (e) {
        avisar(`No se pudo cargar la disponibilidad: ${e.message}`, 'warn');
      }
    }

    async function cargarAsignaciones() {
      try {
        filas = await api.get('/asignaciones');
        seleccionada = seleccionada && filas.find((f) => f.id_asignacion === seleccionada.id_asignacion) || null;
      } catch (e) {
        avisar(`No se pudo cargar la lista de asignaciones: ${e.message}`, 'warn');
      }
      repintar();
    }

    const recargar = () => Promise.all([cargarDisponibles(), cargarAsignaciones()]);

    async function ejecutar(accion, mensajeExito) {
      if (ocupado) return;
      ocupado = true;
      repintar();
      try {
        await accion();
        avisar(mensajeExito);
        seleccionada = null;
        ocupado = false;
        await recargar();
      } catch (e) {
        avisar(e.message, 'warn');
      } finally {
        ocupado = false;
        repintar();
      }
    }

    function asignar() {
      const cuerpo = { id_chofer: selChofer.value, id_autobus: selAutobus.value, id_ruta: selRuta.value };
      if (!cuerpo.id_chofer || !cuerpo.id_autobus || !cuerpo.id_ruta) {
        avisar('Debe existir al menos un chofer, un autobus y una ruta disponibles.', 'warn');
        return;
      }
      ejecutar(() => api.post('/asignaciones', cuerpo), 'Asignacion creada correctamente.');
    }

    function finalizar() {
      if (!seleccionada) return;
      const id = seleccionada.id_asignacion;
      ejecutar(() => api.post(`/asignaciones/${id}/finalizar`),
        'Asignacion finalizada. Chofer, autobus y ruta vuelven a estar disponibles.');
    }

    async function eliminar() {
      if (!seleccionada) return;
      const id = seleccionada.id_asignacion;
      if (!(await confirmar('¿Desea eliminar esta asignacion?'))) return;
      ejecutar(() => api.del(`/asignaciones/${id}`), 'Asignacion eliminada correctamente.');
    }

    repintar();
    return { el: h('div', { class: 'panel panel-asig' }, form, tabla.el), recargar };
  }

  // Pestañas por rol (MainFrame)
  const paneles = new Map(); // clave -> { panel, seccion, boton }
  const TITULO = 'Sistema de Control de Autobuses';

  function activar(clave, enfocar = false) {
    for (const [k, p] of paneles) {
      const activo = k === clave;
      p.boton.setAttribute('aria-selected', String(activo));
      p.boton.tabIndex = activo ? 0 : -1;
      p.seccion.hidden = !activo;
      if (activo) {
        p.panel.recargar(); // refresca datos al entrar al modulo
        if (enfocar) p.boton.focus();
      }
    }
  }

  function mostrarApp(usuario) {
    $('#usuario-actual').textContent = `${usuario.nombre_completo}  ·  ${usuario.rol}`;
    const tabs = $('#tabs');
    const contenido = $('#contenido');
    tabs.replaceChildren();
    contenido.replaceChildren();
    paneles.clear();

    const modulos = [];
    if (usuario.rol === 'ADMIN') {
      for (const e of ENTIDADES) modulos.push({ clave: e.clave, titulo: e.tab, crear: () => crearPanelCrud(e) });
    }
    modulos.push({ clave: 'asignaciones', titulo: 'Asignaciones', crear: crearPanelAsignaciones });

    for (const m of modulos) {
      const boton = h('button', {
        type: 'button', class: 'tab', role: 'tab', id: `tab-${m.clave}`,
        'aria-controls': `panel-${m.clave}`, 'aria-selected': 'false', tabindex: -1,
        onclick: () => activar(m.clave)
      }, m.titulo);
      const panel = m.crear();
      const seccion = h('section', { role: 'tabpanel', id: `panel-${m.clave}`, 'aria-labelledby': `tab-${m.clave}`, hidden: true }, panel.el);
      tabs.append(boton);
      contenido.append(seccion);
      paneles.set(m.clave, { panel, seccion, boton });
    }

    $('#vista-login').hidden = true;
    $('#vista-app').hidden = false;
    document.title = TITULO;
    activar(modulos[0].clave);
  }

  $('#tabs').addEventListener('keydown', (e) => {
    const claves = [...paneles.keys()];
    const actual = claves.findIndex((k) => paneles.get(k).boton.getAttribute('aria-selected') === 'true');
    let destino = null;
    if (e.key === 'ArrowRight') destino = (actual + 1) % claves.length;
    else if (e.key === 'ArrowLeft') destino = (actual - 1 + claves.length) % claves.length;
    else if (e.key === 'Home') destino = 0;
    else if (e.key === 'End') destino = claves.length - 1;
    if (destino !== null) { e.preventDefault(); activar(claves[destino], true); }
  });

  // Login / sesion (LoginFrame + SessionManager)
  function mostrarLogin(mensaje = '') {
    paneles.clear();
    $('#tabs').replaceChildren();
    $('#contenido').replaceChildren(); // no dejar datos del usuario anterior en el DOM
    $('#usuario-actual').textContent = '';
    $('#vista-app').hidden = true;
    $('#vista-login').hidden = false;
    $('#login-password').value = '';
    $('#login-error').textContent = mensaje;
    document.title = `${TITULO} - Iniciar sesion`;
    $('#login-usuario').focus();
  }

  $('#btn-ojo').addEventListener('click', () => {
    const campo = $('#login-password');
    const oculto = campo.type === 'password';
    campo.type = oculto ? 'text' : 'password';
    const boton = $('#btn-ojo');
    boton.textContent = oculto ? ' ' : '👁';
    boton.setAttribute('aria-pressed', String(oculto));
    boton.setAttribute('aria-label', oculto ? 'Ocultar contraseña' : 'Mostrar contraseña');
  });

  $('#form-login').addEventListener('submit', async (e) => {
    e.preventDefault();
    const error = $('#login-error');
    const boton = $('#btn-login');
    const username = $('#login-usuario').value;
    const password = $('#login-password').value;
    error.textContent = '';
    if (!username.trim() || !password.trim()) {
      error.textContent = 'Usuario y contraseña son obligatorios.';
      return;
    }
    boton.disabled = true;
    try {
      const usuario = await api.post('/auth/login', { username, password });
      $('#login-password').value = '';
      mostrarApp(usuario);
    } catch (ex) {
      error.textContent = ex.message;
    } finally {
      boton.disabled = false;
    }
  });

  $('#btn-salir').addEventListener('click', async () => {
    try { await api.post('/auth/logout'); } catch { /* si falla, igual se vuelve al login */ }
    mostrarLogin();
  });

  document.addEventListener('sesion-expirada', () => {
    if (!$('#vista-app').hidden) mostrarLogin('Su sesion expiro. Inicie sesion nuevamente.');
  });

  // Arranque: si ya hay sesion activa en el servidor, entra directo.
  (async () => {
    try { mostrarApp(await api.get('/auth/me')); } catch { mostrarLogin(); }
  })();
})();
