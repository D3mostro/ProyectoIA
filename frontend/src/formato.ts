// Limpia para pantalla lo que la API entrega pensado para consola.

/** Quita el Markdown y las citas [n]: las fuentes se muestran aparte. */
export const textoLimpio = (texto: string) =>
  texto
    .replace(/\s*\[\d+(?:\s*,\s*\d+)*\]/g, '')
    .replace(/\[([^\]]+)\](?:\([^)]*\))?/g, '$1')
    .replace(/\*\*(.+?)\*\*/g, '$1')
    .replace(/^(\s*)[*-]\s+/gm, '$1• ')

/** "originales/x/037_Observatorio_Solaris.txt" -> "Observatorio Solaris" */
export const nombreFuente = (ruta: string) => {
  const nombre = ruta.split('/').pop()!.replace(/\.\w+$/, '').replace(/^\d+_/, '').replace(/_/g, ' ')
  return nombre.charAt(0).toUpperCase() + nombre.slice(1)
}
