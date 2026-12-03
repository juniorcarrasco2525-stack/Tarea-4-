// Cliente HTTP minimo hacia el backend (/api). Lanza Error con el mensaje del servidor.
const api = (() => {
  async function pedir(metodo, url, cuerpo) {
    let res;
    try {
      res = await fetch('api/index.php?ruta=' + url, {
        method: metodo,
        credentials: 'same-origin',
        headers: cuerpo !== undefined ? { 'Content-Type': 'application/json' } : {},
        body: cuerpo !== undefined ? JSON.stringify(cuerpo) : undefined
      });
    } catch {
      throw new Error('No se pudo conectar con el servidor.');
    }
    let datos = null;
    try { datos = await res.json(); } catch { /* respuesta sin cuerpo */ }
    if (!res.ok) {
      if (res.status === 401 && url !== '/auth/login') document.dispatchEvent(new CustomEvent('sesion-expirada'));
      const sinJson = !(datos && datos.error);
      const err = new Error(sinJson
        ? `El servidor respondio con el error ${res.status}. Abra http://localhost/autobus-web/ con Apache y MySQL iniciados en XAMPP y revise que la carpeta se llame autobus-web.`
        : datos.error);
      err.status = res.status;
      throw err;
    }
    return datos;
  }
  return {
    get: (url) => pedir('GET', url),
    post: (url, cuerpo = {}) => pedir('POST', url, cuerpo),
    put: (url, cuerpo) => pedir('PUT', url, cuerpo),
    del: (url) => pedir('DELETE', url)
  };
})();
