import { CloudMoon, Banknote, PawPrint, Ticket } from 'lucide-react'
import { useState } from 'react'
import { AIInputWithSuggestions } from '@/components/ui/ai-input-with-suggestions'
import { Button } from '@/components/ui/button'
import GravityStars from '@/components/ui/gravity-stars'
import { nombreFuente, textoLimpio } from '@/formato'

type Datos = Record<string, any>

const LUGARES = ['Vicuña', 'Pisco Elqui', 'Combarbalá', 'Ovalle', 'San Pedro de Atacama']
const EJEMPLOS = [
  { text: '¿Qué observatorio de Vicuña acepta mascotas?', icon: PawPrint },
  { text: '¿Qué necesito para reservar una visita a un observatorio?', icon: Ticket },
  { text: '¿Cuánto cuesta el tour astronómico de Space en San Pedro de Atacama?', icon: Banknote },
]
const ESTADOS: Record<string, string> = {
  reconoce_limite: 'El contexto no alcanza',
  sin_cita: 'Sin cita (revisar)',
  bloqueada: 'Bloqueada',
  sin_contexto: 'Sin contexto confiable',
}
const TARJETA = 'rounded-2xl border border-white/10 bg-slate-900/70 p-5 backdrop-blur'

// toISOString usa UTC y de noche en Chile daría el día siguiente; 'sv-SE' formatea AAAA-MM-DD local.
const hoy = () => new Date().toLocaleDateString('sv-SE')

async function pedir(url: string): Promise<Datos> {
  try {
    return await (await fetch(url)).json()
  } catch {
    return { codigo: 'sin_conexion', mensaje: 'No se pudo contactar al servicio. ¿Está corriendo docker compose?' }
  }
}

function Aviso({ datos }: { datos: Datos }) {
  return (
    <p role="alert" className="text-amber-300">
      {datos.mensaje ?? 'Respuesta inesperada del servicio.'}
    </p>
  )
}

export default function App() {
  const [respuesta, setRespuesta] = useState<Datos | null>(null)
  const [noche, setNoche] = useState<Datos | null>(null)
  const [lugar, setLugar] = useState(LUGARES[0])
  const [fecha, setFecha] = useState(hoy)
  const [cargando, setCargando] = useState({ pregunta: false, noche: false })

  async function preguntar(texto: string) {
    setCargando((c) => ({ ...c, pregunta: true }))
    setRespuesta(await pedir('/preguntar?texto=' + encodeURIComponent(texto)))
    setCargando((c) => ({ ...c, pregunta: false }))
  }

  async function verNoche() {
    setCargando((c) => ({ ...c, noche: true }))
    setNoche(await pedir('/noche?' + new URLSearchParams({ lugar, fecha })))
    setCargando((c) => ({ ...c, noche: false }))
  }

  return (
    <div className="relative min-h-svh bg-slate-950 text-slate-100">
      <GravityStars className="!fixed inset-0" count={220} />
      <main className="relative z-10 mx-auto max-w-2xl space-y-6 px-4 py-10">
        <header className="text-center">
          <h1 className="text-4xl font-semibold tracking-tight">Planificador de astroturismo</h1>
          <p className="mt-2 text-slate-400">Observatorios y cielo nocturno del norte de Chile</p>
        </header>

        <section className={TARJETA}>
          <h2 className="text-lg font-medium">Pregunta</h2>
          <AIInputWithSuggestions
            placeholder="Escribe tu pregunta y presiona Enter"
            actions={EJEMPLOS}
            onSubmit={preguntar}
            disabled={cargando.pregunta}
          />
          <div aria-live="polite">
            {cargando.pregunta ? (
              <p className="text-slate-400">Consultando…</p>
            ) : respuesta?.respuesta ? (
              <div className="space-y-3">
                <p className="whitespace-pre-wrap">{textoLimpio(respuesta.respuesta)}</p>
                {respuesta.fuentes.length > 0 && (
                  <ul className="flex flex-wrap gap-2 text-xs">
                    {[...new Set<string>(respuesta.fuentes.map(nombreFuente))].map((f) => (
                      <li key={f} className="rounded-full border border-sky-400/40 px-3 py-1 text-sky-300">{f}</li>
                    ))}
                  </ul>
                )}
                {respuesta.estado !== 'ok' && (
                  <p className="text-xs text-amber-300">{ESTADOS[respuesta.estado] ?? respuesta.estado}</p>
                )}
              </div>
            ) : (
              respuesta && <Aviso datos={respuesta} />
            )}
          </div>
        </section>

        <section className={TARJETA}>
          <h2 className="text-lg font-medium">La noche</h2>
          <form
            className="my-3 flex flex-wrap gap-2"
            onSubmit={(e) => {
              e.preventDefault()
              verNoche()
            }}
          >
            <select
              aria-label="Lugar"
              value={lugar}
              onChange={(e) => setLugar(e.target.value)}
              className="rounded-lg border border-white/10 bg-slate-900 px-3"
            >
              {LUGARES.map((l) => <option key={l}>{l}</option>)}
            </select>
            <input
              aria-label="Fecha"
              type="date"
              required
              value={fecha}
              onChange={(e) => setFecha(e.target.value)}
              className="rounded-lg border border-white/10 bg-slate-900 px-3"
            />
            <Button type="submit" disabled={cargando.noche}>
              <CloudMoon /> {cargando.noche ? 'Consultando…' : 'Ver Luna y nubes'}
            </Button>
          </form>
          <div aria-live="polite">
            {noche?.luna ? (
              <div className="grid gap-3 sm:grid-cols-2">
                <Dato titulo="Luna" datos={noche.luna} valor={noche.luna.porcentaje_iluminado}
                  detalle={`iluminada, ${noche.luna.fase}`} />
                <Dato titulo="Nubes" datos={noche.nubes} valor={noche.nubes.nubosidad}
                  detalle="entre las 21:00 y las 23:59" />
              </div>
            ) : (
              noche && <Aviso datos={noche} />
            )}
          </div>
        </section>

        {/* La licencia CC BY 4.0 de Open-Meteo pide atribución con enlace. */}
        <footer className="text-center text-xs text-slate-600">
          Pronóstico del tiempo: <a href="https://open-meteo.com/" className="underline">Open-Meteo</a>
        </footer>
      </main>
    </div>
  )
}

function Dato({ titulo, datos, valor, detalle }: { titulo: string; datos: Datos; valor?: number; detalle: string }) {
  return (
    <div className="rounded-xl border border-white/10 p-4">
      <h3 className="text-sm text-slate-400">{titulo}</h3>
      {valor === undefined ? (
        <Aviso datos={datos} />
      ) : (
        <>
          <p className="text-3xl font-semibold">{valor} %</p>
          <p className="text-sm">{detalle}</p>
        </>
      )}
    </div>
  )
}
