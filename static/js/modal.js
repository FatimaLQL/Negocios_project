(function () {
  var modal = document.getElementById('modal');
  var contenido = document.getElementById('modal-contenido');
  if (!modal) return;

  function abrir(url) {
    fetch(url, { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
      .then(function (r) { return r.text(); })
      .then(function (html) {
        contenido.innerHTML = html;
        if (!modal.open) { modal.showModal(); }
      });
  }

  document.addEventListener('click', function (e) {
    var enlace = e.target.closest('[data-modal]');
    if (enlace) {
      e.preventDefault();
      abrir(enlace.getAttribute('href'));
      return;
    }
    if (e.target.closest('[data-cerrar]') && modal.open) {
      e.preventDefault();
      modal.close();
      return;
    }
    if (e.target === modal) modal.close();
  });

  document.addEventListener('submit', function (e) {
    var form = e.target.closest('[data-modal-form]');
    if (!form) return;
    e.preventDefault();
    fetch(form.action, {
      method: 'POST',
      body: new FormData(form),
      headers: { 'X-Requested-With': 'XMLHttpRequest' }
    })
      .then(function (r) {
        var tipo = r.headers.get('Content-Type') || '';
        if (tipo.indexOf('application/json') !== -1) {
          window.location.reload();
          return null;
        }
        return r.text();
      })
      .then(function (html) {
        if (html !== null) contenido.innerHTML = html;
      });
  });
})();