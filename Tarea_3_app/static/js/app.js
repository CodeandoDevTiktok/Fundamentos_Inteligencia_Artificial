/* app.js — Agente Seguidor de Líneas · Tarea 3
   Responsabilidad: interfaz de usuario (controles, actualización de datos en vivo).
   Toda la lógica del agente vive en Python (agent.py / game.py).
*/

'use strict';

// ── Navegación del panel lateral (sub-tabs) ───────────────────────

function cambiarPanelTab(identificador, boton) {
  document.querySelectorAll('.ptab-content').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.ptab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('ptab-' + identificador).classList.add('active');
  boton.classList.add('active');
}

// ── Control del agente ────────────────────────────────────────────

function controlar(accion) {
  fetch('/control', {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify({ action: accion }),
  })
  .then(r => r.json())
  .then(datos => {
    const mensajes = {
      running: ['running', '▶ Ejecutando...'],
      stopped: ['stopped', '⏸ Pausado'],
      reset:   ['stopped', '↺ Nuevo entorno'],
      step:    ['stopped', '⏭ Paso ejecutado'],
    };
    const [clase, msg] = mensajes[datos.status] ?? ['stopped', datos.status];
    establecerEstado(clase, msg);
  });
}

function establecerVelocidad(valorSegundos) {
  document.getElementById('speed-label').textContent =
    parseFloat(valorSegundos).toFixed(2) + 's';
  fetch('/control', {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify({ action: 'speed', value: parseFloat(valorSegundos) }),
  });
}

function establecerEstado(clase, mensaje) {
  const barra = document.getElementById('status-bar');
  barra.className   = clase;
  barra.textContent = 'Estado: ' + mensaje;
}

// ── Tab "Agente" — estado en vivo ────────────────────────────────

function _actualizarTabAgente(datos) {
  const _t = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };

  // Orientación y contacto
  const orientEl = document.getElementById('ag-orient');
  if (orientEl) {
    orientEl.textContent = `${datos.simbolo || '–'} ${datos.orientacion || '–'}`;
    orientEl.style.color = datos.contacto ? 'var(--red)' : 'var(--green)';
  }

  // Posición
  if (datos.pos_actual)
    _t('ag-pos', `(${datos.pos_actual[0]}, ${datos.pos_actual[1]})`);

  // Piso
  const pisoEl = document.getElementById('ag-piso');
  if (pisoEl) {
    pisoEl.textContent = datos.en_linea ? 'Oscuro (línea)' : 'Claro';
    pisoEl.style.color = datos.en_linea ? '#c89000' : 'var(--muted)';
  }

  // Contacto
  const contEl = document.getElementById('ag-cont');
  if (contEl) {
    contEl.textContent = datos.contacto ? '¡CONTACTO!' : 'No contacto';
    contEl.style.color = datos.contacto ? 'var(--red)' : 'var(--green)';
  }

  // Estadísticos
  _t('ag-iter',    datos.num_iteraciones);
  _t('ag-avances', datos.num_avances);
  _t('ag-rots',    datos.num_rotaciones);
  _t('ag-choques', datos.num_choques);
  _t('ag-desemp',  datos.desempeno_pct + '%');
  _t('ag-rules',   datos.reglas_usadas + ' / ' + datos.total_reglas);

  // Campo visual 3×3
  if (datos.campo_visual) {
    const mapaClase = {
      'cam_oscuro': ['cv-cam-oscuro', 'Oscuro'],
      'cam_claro':  ['cv-cam-claro',  'Claro'],
      'cam_borde':  ['cv-cam-borde',  'Borde'],
      'oscuro':     ['cv-desconocido', '?'],
      'claro':      ['cv-desconocido', '?'],
      'exterior':   ['cv-desconocido', '?'],
      'agente':     ['cv-agente',     datos.simbolo || '►'],
    };
    datos.campo_visual.forEach((fila, fi) => {
      fila.forEach((valor, ci) => {
        const celda = document.getElementById(`cv-${fi}${ci}`);
        if (!celda) return;
        const [clase, texto] = mapaClase[valor] || ['cv-claro', '?'];
        celda.className  = `cv-cell ${clase}`;
        celda.textContent = texto;
      });
    });
  }
}

// ── Tab "Log en vivo" ─────────────────────────────────────────────

function actualizarLog() {
  fetch('/log')
    .then(r => r.json())
    .then(datos => _renderizarLogPanel(datos.lines))
    .catch(() => {});
}

function _renderizarLogPanel(lineas) {
  const tbody = document.getElementById('sp-log');
  if (!tbody) return;

  tbody.innerHTML = '';
  lineas.forEach(linea => {
    const tr = document.createElement('tr');

    if (linea.startsWith('⚠')) {
      tr.className = 'log-bucle';
      tr.innerHTML = `<td colspan="8">${linea}</td>`;

    } else if (linea.includes(' → ')) {
      const esRepetida = linea.startsWith('↺');
      tr.className = esRepetida ? 'log-rep' : '';

      const [percepParte, accion] = linea.split(' → ');
      const matchIter = percepParte.match(/\[(\d+)\]/);
      const iter = matchIter ? matchIter[1] : '–';
      const sinPrefijo = percepParte.replace(/^[↺ ]\[\d+\]\s*/, '');
      const partes = sinPrefijo.split(' | ');
      const orient   = partes[0] || '–';
      const contacto = partes[1] || '–';
      const piso     = partes[2] || '–';
      const camaras  = (partes[3] || '–, –, –').split(', ');
      const izq    = camaras[0] || '–';
      const centro = camaras[1] || '–';
      const der    = camaras[2] || '–';

      tr.innerHTML =
        `<td class="log-num">${esRepetida ? '↺' : ''}${iter}</td>` +
        `<td class="log-orient">${orient}</td>` +
        `<td class="log-contacto">${contacto}</td>` +
        `<td class="log-piso">${piso}</td>` +
        `<td class="log-cam">${izq}</td>` +
        `<td class="log-cam">${centro}</td>` +
        `<td class="log-cam">${der}</td>` +
        `<td class="log-accion">${accion}</td>`;

    } else {
      tr.className = 'log-init';
      tr.innerHTML = `<td colspan="8">${linea}</td>`;
    }

    tbody.appendChild(tr);
  });

  const wrap = document.getElementById('sp-log-wrap');
  if (wrap) {
    const estabaAbajo = wrap.scrollHeight - wrap.scrollTop - wrap.clientHeight < 60;
    if (estabaAbajo) wrap.scrollTop = wrap.scrollHeight;
  }
}

// ── Tab "Desempeño" ───────────────────────────────────────────────

function _actualizarPanelLateralPerf(datos) {
  const pct     = datos.desempeno_pct;
  const gaugeEl = document.getElementById('sp-gauge-fill');
  if (gaugeEl) gaugeEl.style.width = Math.min(pct, 100) + '%';

  const _t = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
  _t('sp-gauge-pct',   pct + '%');
  _t('sp-iteraciones', datos.num_iteraciones);
  _t('sp-avances',     datos.num_avances);
  _t('sp-rotaciones',  datos.num_rotaciones);
  _t('sp-choques',     datos.num_choques);
  _t('sp-desemp',      pct + '%');
  _t('sp-rules',       datos.reglas_usadas + ' / ' + datos.total_reglas);
  _t('sp-posinit',     `(${datos.pos_inicial[0]},${datos.pos_inicial[1]})`);
  _t('sp-posact',      `(${datos.pos_actual[0]},${datos.pos_actual[1]})`);

  const elRet = document.getElementById('sp-retorna');
  if (elRet) {
    const n = datos.veces_retornado;
    elRet.textContent = n > 0 ? `Sí (${n})` : 'No';
    elRet.style.color = n > 0 ? 'var(--green)' : 'var(--red)';
  }
  const elBu = document.getElementById('sp-bucle');
  if (elBu) {
    elBu.textContent = datos.en_bucle ? '⚠ Sí' : 'No detectado';
    elBu.style.color = datos.en_bucle ? 'var(--red)' : 'var(--green)';
  }

  if (datos.en_bucle) {
    establecerEstado('loop', '⚠ BUCLE INFINITO detectado en it. ' + datos.num_iteraciones);
  }
}

// ── Actualizador central ──────────────────────────────────────────

function actualizarEstadisticos() {
  fetch('/stats')
    .then(r => r.json())
    .then(datos => {
      _actualizarTabAgente(datos);
      _actualizarPanelLateralPerf(datos);
    })
    .catch(() => {});
}

// ── Pollers ───────────────────────────────────────────────────────

setInterval(actualizarEstadisticos, 500);
setInterval(actualizarLog, 400);
actualizarEstadisticos();
actualizarLog();
