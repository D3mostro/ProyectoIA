// node --test formato.test.ts
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { nombreFuente, textoLimpio } from './src/formato.ts'

test('quita viñetas, corchetes y citas', () => {
  assert.equal(
    textoLimpio('Aceptan:\n\n* [Observatorio Solaris] [1]\n* **Collasuyo** [3].'),
    'Aceptan:\n\n• Observatorio Solaris\n• Collasuyo.',
  )
})

test('convierte la ruta en un nombre', () => {
  assert.equal(nombreFuente('originales/oferentes_cielos_chile/037_Observatorio_Solaris.txt'), 'Observatorio Solaris')
  assert.equal(nombreFuente('reserva_observatorio.md'), 'Reserva observatorio')
})
