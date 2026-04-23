import { useState } from 'react'

const s = {
  monoLabel: {
    fontFamily: 'var(--mono)',
    fontSize: 10,
    fontWeight: 500,
    letterSpacing: '0.08em',
    color: 'var(--text-dim)',
    textTransform: 'uppercase',
    marginBottom: 6,
  },
  fieldCard: {
    background: 'var(--panel)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--r)',
    overflow: 'hidden',
  },
}

const starterDescription = `Title: Reference Flange
Drawing No: BM-B-112
Scale: 1:1
Standard: ISO 2768-m
Projection: Third Angle

A standard BM-B-112 industrial flange. It features a main circular body with a central bore.
There are multiple evenly spaced bolt holes around the perimeter.
The flange is used for high-pressure pipe connections.`

const starterMeasurements = `Outer Diameter        | O250 mm  | +/-0.5      | Yes
Inner Bore            | O100 mm  | +/-0.1      | Yes
Thickness             | 25 mm    | +/-0.2      | -
Bolt Hole Diameter    | O20 mm   | +/-0.1      | Yes
Bolt Hole Count       | 8        | N/A         | Yes
Pitch Circle Diameter | O210 mm  | +/-0.2      | Yes
Bottom Profile Radius | R70 REF  | Reference   | -
Chamfer on Boss       | CH 5 mm  | +/-0.2      | -`

export default function App() {
  const [description, setDescription] = useState(starterDescription)
  const [measurements, setMeasurements] = useState(starterMeasurements)
  const [status, setStatus] = useState('idle')
  const [svgContent, setSvgContent] = useState(null)
  const [drawingInfo, setDrawingInfo] = useState(null)
  const [downloads, setDownloads] = useState({ imageUrl: null, dwgUrl: null })
  const [error, setError] = useState('')

  const dimsCount = measurements
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean).length

  async function handleGenerate() {
    setStatus('loading')
    setError('')
    setSvgContent(null)
    setDrawingInfo(null)
    setDownloads({ imageUrl: null, dwgUrl: null })

    try {
      const res = await fetch('/api/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ description, measurements }),
      })

      const contentType = (res.headers.get('content-type') || '').toLowerCase()
      const rawBody = await res.text()
      let data = {}

      if (rawBody && contentType.includes('application/json')) {
        try {
          data = JSON.parse(rawBody)
        } catch {
          data = {}
        }
      }

      if (!res.ok) {
        const fallbackMessage = rawBody
          ? `Server error: ${res.status} ${res.statusText}`
          : 'Backend unavailable. Check API server on 127.0.0.1:8000.'
        throw new Error(data.error || fallbackMessage)
      }

      if (!rawBody) {
        throw new Error('Empty response from backend.')
      }

      setSvgContent(data.svg || null)
      setDrawingInfo(data.info || null)
      setDownloads({
        imageUrl: data.image_url || null,
        dwgUrl: data.dwg_url || null,
      })
      setStatus('done')
    } catch (err) {
      setError(err.message)
      setStatus('error')
    }
  }

  return (
    <div className="app-shell" style={{ minHeight: '100%', display: 'flex', flexDirection: 'column', position: 'relative', zIndex: 1 }}>
      <header
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 10,
          padding: '14px 24px',
          background: 'rgba(255, 255, 255, 0.9)',
          borderBottom: '1px solid var(--border)',
          position: 'sticky',
          top: 0,
          zIndex: 10,
          backdropFilter: 'blur(12px)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'baseline', gap: 10 }}>
          <span
            style={{
              fontFamily: 'var(--brand)',
              fontSize: 24,
              lineHeight: 1,
              fontWeight: 700,
              color: 'var(--accent)',
              letterSpacing: '-0.03em',
              textTransform: 'lowercase',
            }}
          >
            rootent
          </span>
          <span
            style={{
              fontFamily: 'var(--display)',
              fontSize: 13,
              fontWeight: 800,
              color: 'var(--text-mid)',
              letterSpacing: '.12em',
            }}
          >
            PART TO MANUFACTURING
          </span>
        </div>
        <div style={{ marginLeft: 'auto', display: 'flex', gap: 8 }}>
          <span
            style={{
              fontFamily: 'var(--mono)',
              fontSize: 10,
              color: 'var(--text-dim)',
              background: 'var(--surface)',
              border: '1px solid var(--border)',
              padding: '2px 8px',
              borderRadius: 'var(--r-sm)',
            }}
          >
            v1.0 | ISO 2768
          </span>
        </div>
      </header>

      <div
        className="main-grid"
        style={{
          flex: 1,
          display: 'grid',
          gridTemplateColumns: 'minmax(320px, 420px) minmax(0, 1fr)',
          overflow: 'hidden',
        }}
      >
        <div
          className="left-panel"
          style={{
            padding: 20,
            borderRight: '1px solid var(--border)',
            display: 'flex',
            flexDirection: 'column',
            gap: 16,
            overflowY: 'auto',
            minHeight: 0,
          }}
        >
          <div>
            <div style={s.monoLabel}>Part Description</div>
            <div style={s.fieldCard}>
              <textarea
                rows={10}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Describe the part - type, function, material, tolerances, scale, and special notes."
                style={{
                  width: '100%',
                  border: 'none',
                  outline: 'none',
                  background: 'transparent',
                  padding: 12,
                  fontFamily: 'var(--body)',
                  fontSize: 13,
                  color: 'var(--text)',
                  resize: 'vertical',
                  display: 'block',
                }}
              />
            </div>
          </div>

          <div>
            <div style={s.monoLabel}>Measurements</div>
            <div style={s.fieldCard}>
              <textarea
                rows={10}
                value={measurements}
                onChange={(e) => setMeasurements(e.target.value)}
                placeholder="Outer Diameter | O70.50 mm | +/-0.05 | Critical"
                style={{
                  width: '100%',
                  border: 'none',
                  outline: 'none',
                  background: 'transparent',
                  padding: 12,
                  fontFamily: 'var(--mono)',
                  fontSize: 12,
                  color: 'var(--text)',
                  resize: 'vertical',
                  display: 'block',
                  lineHeight: 1.7,
                }}
              />
            </div>
          </div>

          <button
            onClick={handleGenerate}
            disabled={status === 'loading'}
            style={{
              padding: '11px 0',
              background: status === 'loading' ? 'var(--border-hi)' : 'var(--accent)',
              color: '#fff',
              border: 'none',
              borderRadius: 'var(--r)',
              fontFamily: 'var(--display)',
              fontSize: 13,
              fontWeight: 700,
              letterSpacing: '.5px',
              cursor: status === 'loading' ? 'not-allowed' : 'pointer',
              marginTop: 'auto',
              transition: 'background .15s',
            }}
          >
            {status === 'loading' ? 'GENERATING...' : 'GENERATE DRAWING'}
          </button>
        </div>

        <div
          className="right-panel"
          style={{
            padding: 20,
            background: 'var(--panel-hi)',
            display: 'flex',
            flexDirection: 'column',
            gap: 16,
            overflowY: 'auto',
            minHeight: 0,
          }}
        >
          <div>
            <div style={s.monoLabel}>2D Drawing Output</div>
          </div>

          <div
            style={{
              flex: 1,
              background: 'var(--panel)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--r)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              minHeight: 320,
              position: 'relative',
              overflow: 'hidden',
            }}
          >
            <div
              style={{
                position: 'absolute',
                inset: 0,
                backgroundImage: 'radial-gradient(circle, rgba(0,0,0,0.06) 1px, transparent 1px)',
                backgroundSize: '22px 22px',
              }}
            />

            {status === 'idle' && (
              <div style={{ textAlign: 'center', zIndex: 1, animation: 'fadeUp .24s ease-out' }}>
                <div style={{ fontFamily: 'var(--mono)', fontSize: 11, color: 'var(--border-hi)', letterSpacing: '.1em' }}>
                  AWAITING GENERATION
                </div>
                <div style={{ fontFamily: 'var(--mono)', fontSize: 9, color: 'var(--border)', marginTop: 4 }}>
                  Enter description + measurements and generate
                </div>
              </div>
            )}

            {status === 'loading' && (
              <div style={{ textAlign: 'center', zIndex: 1 }}>
                <div style={{ fontFamily: 'var(--mono)', fontSize: 11, color: 'var(--accent)', letterSpacing: '.1em' }}>
                  PROCESSING...
                </div>
              </div>
            )}

            {status === 'done' && svgContent && (
              <div
                style={{
                  width: '100%',
                  height: '100%',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  zIndex: 1,
                  padding: 12,
                  animation: 'fadeUp .24s ease-out',
                }}
                dangerouslySetInnerHTML={{ __html: svgContent }}
              />
            )}

            {status === 'error' && (
              <div style={{ zIndex: 1, padding: 16, textAlign: 'center', maxWidth: 420 }}>
                <div style={{ fontFamily: 'var(--mono)', fontSize: 10, color: 'var(--accent)', marginBottom: 6 }}>
                  PARSE ERROR
                </div>
                <div style={{ fontFamily: 'var(--mono)', fontSize: 10, color: 'var(--text-dim)', lineHeight: 1.6 }}>{error}</div>
              </div>
            )}
          </div>

          {(downloads.imageUrl || downloads.dwgUrl) && (
            <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
              {downloads.imageUrl && (
                <a
                  href={downloads.imageUrl}
                  target="_blank"
                  rel="noreferrer"
                  style={{
                    padding: '9px 12px',
                    borderRadius: 'var(--r-sm)',
                    border: '1px solid var(--border)',
                    background: 'var(--panel)',
                    textDecoration: 'none',
                    fontFamily: 'var(--mono)',
                    fontSize: 11,
                  }}
                >
                  OPEN PNG
                </a>
              )}
              {downloads.dwgUrl && (
                <a
                  href={downloads.dwgUrl}
                  target="_blank"
                  rel="noreferrer"
                  style={{
                    padding: '9px 12px',
                    borderRadius: 'var(--r-sm)',
                    border: '1px solid var(--accent-glow)',
                    background: 'var(--accent-dim)',
                    textDecoration: 'none',
                    fontFamily: 'var(--mono)',
                    fontSize: 11,
                    color: 'var(--accent)',
                  }}
                >
                  DOWNLOAD DWG
                </a>
              )}
            </div>
          )}

          <div
            style={{
              background: 'var(--panel)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--r)',
              padding: 12,
            }}
          >
            <div style={s.monoLabel}>Drawing Info</div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '4px 8px', fontSize: 12 }}>
              {[
                ['DIMS', String(dimsCount)],
                ['PART No', drawingInfo?.drawing_number ?? '-'],
                ['TYPE', drawingInfo?.component_type ?? '-'],
              ].map(([k, v]) => (
                <div key={k} style={{ display: 'contents' }}>
                  <span style={{ color: 'var(--text-dim)' }}>{k}</span>
                  <span style={{ fontFamily: 'var(--mono)', color: 'var(--text-mid)' }}>{v}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
