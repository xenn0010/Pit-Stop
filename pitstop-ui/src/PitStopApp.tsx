import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { MouseEvent, PointerEvent } from 'react'
import { createMigration, getMigrationStatus, getHealth, getStats } from './api'
import type { MigrationStatus } from './api'
import './App.css'

type PortSide = 'left' | 'right' | 'top' | 'bottom'
type PortKind = 'input' | 'output'

interface Port {
  id: string
  label?: string
  side: PortSide
  kind: PortKind
}

type NodeType = 'start' | 'agent' | 'end'
type RunStatus = 'idle' | 'running' | 'success' | 'fail'

interface Node {
  id: string
  type: NodeType
  title: string
  subtitle?: string
  icon?: string
  position: { x: number; y: number }
  ports: Port[]
  meta?: Record<string, unknown>
}

interface NodeState extends Node {
  runStatus: RunStatus
}

interface EdgeEndpoint {
  nodeId: string
  portId: string
}

interface Edge {
  id: string
  from: EdgeEndpoint
  to: EdgeEndpoint
  label?: string
}

interface Viewport {
  x: number
  y: number
  scale: number
}

const NODE_DIMENSIONS: Record<NodeType, { width: number; height: number }> = {
  start: { width: 56, height: 56 },
  end: { width: 56, height: 56 },
  agent: { width: 240, height: 100 }
}

const GRID_SIZE = 8

// PitStop migration pipeline visualization
const PITSTOP_FLOW: { nodes: Node[]; edges: Edge[] } = {
  nodes: [
    {
      id: 'n_start',
      type: 'start',
      title: 'Start',
      position: { x: 100, y: 250 },
      ports: [{ id: 'out', side: 'right', kind: 'output' }]
    },
    {
      id: 'n_intake',
      type: 'agent',
      title: 'Intake',
      subtitle: 'Load source code',
      position: { x: 220, y: 225 },
      ports: [
        { id: 'in', side: 'left', kind: 'input' },
        { id: 'out', side: 'right', kind: 'output' }
      ]
    },
    {
      id: 'n_analysis',
      type: 'agent',
      title: 'Analysis',
      subtitle: 'AI analysis',
      position: { x: 500, y: 225 },
      ports: [
        { id: 'in', side: 'left', kind: 'input' },
        { id: 'out', side: 'right', kind: 'output' }
      ]
    },
    {
      id: 'n_planning',
      type: 'agent',
      title: 'Planning',
      subtitle: 'Migration strategy',
      position: { x: 780, y: 225 },
      ports: [
        { id: 'in', side: 'left', kind: 'input' },
        { id: 'out', side: 'right', kind: 'output' }
      ]
    },
    {
      id: 'n_rewrite',
      type: 'agent',
      title: 'Rewrite',
      subtitle: 'Code generation',
      position: { x: 1060, y: 225 },
      ports: [
        { id: 'in', side: 'left', kind: 'input' },
        { id: 'out', side: 'right', kind: 'output' }
      ]
    },
    {
      id: 'n_validation',
      type: 'agent',
      title: 'Validation',
      subtitle: 'Daytona testing',
      position: { x: 1340, y: 225 },
      ports: [
        { id: 'in', side: 'left', kind: 'input' },
        { id: 'out', side: 'right', kind: 'output' }
      ]
    },
    {
      id: 'n_end',
      type: 'end',
      title: 'Complete',
      position: { x: 1620, y: 250 },
      ports: [{ id: 'in', side: 'left', kind: 'input' }]
    }
  ],
  edges: [
    { id: 'e1', from: { nodeId: 'n_start', portId: 'out' }, to: { nodeId: 'n_intake', portId: 'in' } },
    { id: 'e2', from: { nodeId: 'n_intake', portId: 'out' }, to: { nodeId: 'n_analysis', portId: 'in' } },
    { id: 'e3', from: { nodeId: 'n_analysis', portId: 'out' }, to: { nodeId: 'n_planning', portId: 'in' } },
    { id: 'e4', from: { nodeId: 'n_planning', portId: 'out' }, to: { nodeId: 'n_rewrite', portId: 'in' } },
    { id: 'e5', from: { nodeId: 'n_rewrite', portId: 'out' }, to: { nodeId: 'n_validation', portId: 'in' } },
    { id: 'e6', from: { nodeId: 'n_validation', portId: 'out' }, to: { nodeId: 'n_end', portId: 'in' } }
  ]
}

const initialiseNodes = (nodes: Node[]): NodeState[] =>
  nodes.map(node => ({ ...node, runStatus: 'idle' }))

const snapToGrid = (value: number) => Math.round(value / GRID_SIZE) * GRID_SIZE
const clamp = (value: number, min: number, max: number) => Math.min(Math.max(value, min), max)

const calcPortPosition = (node: Node, port: Port) => {
  const { width, height } = NODE_DIMENSIONS[node.type]
  const portsBySide = node.ports.filter(p => p.side === port.side)
  const index = portsBySide.findIndex(p => p.id === port.id)
  const count = portsBySide.length
  const gap = count > 1 ? 1 / (count + 1) : 0.5
  const ratio = count > 1 ? (index + 1) * gap : 0.5

  switch (port.side) {
    case 'left': return { x: 0, y: height * ratio }
    case 'right': return { x: width, y: height * ratio }
    case 'top': return { x: width * ratio, y: 0 }
    case 'bottom':
    default: return { x: width * ratio, y: height }
  }
}

const computeEdgePath = (edge: Edge, nodes: NodeState[], viewport: Viewport) => {
  const sourceNode = nodes.find(n => n.id === edge.from.nodeId)
  const targetNode = nodes.find(n => n.id === edge.to.nodeId)
  if (!sourceNode || !targetNode) return ''

  const sourcePort = sourceNode.ports.find(p => p.id === edge.from.portId)
  const targetPort = targetNode.ports.find(p => p.id === edge.to.portId)
  if (!sourcePort || !targetPort) return ''

  const sourceOffset = calcPortPosition(sourceNode, sourcePort)
  const targetOffset = calcPortPosition(targetNode, targetPort)

  const startX = (sourceNode.position.x + sourceOffset.x) * viewport.scale + viewport.x
  const startY = (sourceNode.position.y + sourceOffset.y) * viewport.scale + viewport.y
  const endX = (targetNode.position.x + targetOffset.x) * viewport.scale + viewport.x
  const endY = (targetNode.position.y + targetOffset.y) * viewport.scale + viewport.y

  const deltaX = Math.max(Math.abs(endX - startX), 60)
  const c1X = startX + deltaX * 0.5
  const c2X = endX - deltaX * 0.5

  return `M ${startX} ${startY} C ${c1X} ${startY} ${c2X} ${endY} ${endX} ${endY}`
}

const getNodeStatusAccent = (status: RunStatus) => {
  switch (status) {
    case 'running': return 'var(--accent)'
    case 'success': return 'var(--success)'
    case 'fail': return 'var(--danger)'
    case 'idle':
    default: return 'var(--muted)'
  }
}

function PitStopApp() {
  const [nodes, setNodes] = useState<NodeState[]>(initialiseNodes(PITSTOP_FLOW.nodes))
  const [edges] = useState<Edge[]>(PITSTOP_FLOW.edges)
  const [viewport, setViewport] = useState<Viewport>({ x: 0, y: 0, scale: 0.6 })
  const [migration, setMigration] = useState<MigrationStatus | null>(null)
  const [isRunning, setIsRunning] = useState(false)
  const [health, setHealth] = useState<any>(null)
  const [stats, setStats] = useState<any>(null)
  const [sourceCode, setSourceCode] = useState(`IDENTIFICATION DIVISION.
PROGRAM-ID. HELLO-WORLD.
PROCEDURE DIVISION.
    DISPLAY 'Hello, World!'.
    STOP RUN.`)
  const [isSpacePressed, setIsSpacePressed] = useState(false)

  const canvasRef = useRef<HTMLDivElement | null>(null)
  const dragRef = useRef<{
    type: 'canvas'
    pointerId: number
    origin: { x: number; y: number }
    start: { x: number; y: number }
  } | null>(null)

  useEffect(() => {
    getHealth().then(setHealth).catch(console.error)
    getStats().then(setStats).catch(console.error)
  }, [])

  const updateViewport = useCallback((delta: Partial<Viewport>) => {
    setViewport(prev => ({ ...prev, ...delta }))
  }, [])

  const handleCanvasPointerDown = useCallback((event: PointerEvent<HTMLDivElement>) => {
    if (event.button === 1 || isSpacePressed) {
      dragRef.current = {
        type: 'canvas',
        pointerId: event.pointerId,
        origin: { x: event.clientX, y: event.clientY },
        start: { x: viewport.x, y: viewport.y }
      }
      ;(event.currentTarget as HTMLDivElement).setPointerCapture(event.pointerId)
    }
  }, [isSpacePressed, viewport.x, viewport.y])

  const handleCanvasPointerMove = useCallback((event: PointerEvent<HTMLDivElement>) => {
    if (!dragRef.current || dragRef.current.pointerId !== event.pointerId) return
    const dx = event.clientX - dragRef.current.origin.x
    const dy = event.clientY - dragRef.current.origin.y
    updateViewport({ x: dragRef.current.start.x + dx, y: dragRef.current.start.y + dy })
  }, [updateViewport])

  const handleCanvasPointerUp = useCallback((event: PointerEvent<HTMLDivElement>) => {
    if (dragRef.current?.pointerId === event.pointerId) {
      dragRef.current = null
      ;(event.currentTarget as HTMLDivElement).releasePointerCapture(event.pointerId)
    }
  }, [])

  const handleWheel = useCallback((event: React.WheelEvent<HTMLDivElement>) => {
    if (!(event.ctrlKey || event.metaKey)) return
    event.preventDefault()
    const scaleChange = event.deltaY > 0 ? -0.1 : 0.1
    setViewport(prev => {
      const newScale = clamp(prev.scale + scaleChange, 0.4, 1.8)
      return { ...prev, scale: newScale }
    })
  }, [])

  const zoomIn = useCallback(() => setViewport(prev => ({ ...prev, scale: clamp(prev.scale + 0.1, 0.4, 1.8) })), [])
  const zoomOut = useCallback(() => setViewport(prev => ({ ...prev, scale: clamp(prev.scale - 0.1, 0.4, 1.8) })), [])
  const resetZoom = useCallback(() => setViewport({ x: 0, y: 0, scale: 0.6 }), [])

  const handleMigrate = async () => {
    setIsRunning(true)
    setNodes(prev => prev.map(n => ({ ...n, runStatus: 'idle' })))

    try {
      const result = await createMigration({
        source_code: sourceCode,
        source_language: 'cobol',
        target_language: 'python',
        provider: 'anthropic',
        run_tests: true,
        run_evals: true,
        use_sandbox: true
      })

      setMigration(result)

      // Simulate phase progression
      const phaseNodes = ['n_intake', 'n_analysis', 'n_planning', 'n_rewrite', 'n_validation', 'n_end']

      for (let i = 0; i < phaseNodes.length; i++) {
        setNodes(prev => prev.map(n => ({
          ...n,
          runStatus: n.id === phaseNodes[i] ? 'running' :
                     phaseNodes.indexOf(n.id) < i ? 'success' : 'idle'
        })))

        await new Promise(resolve => setTimeout(resolve, 2000))

        const status = await getMigrationStatus(result.migration_id)
        setMigration(status)

        if (status.status === 'completed' || status.status === 'failed') {
          setNodes(prev => prev.map(n => ({ ...n, runStatus: status.status === 'completed' ? 'success' : 'fail' })))
          break
        }
      }
    } catch (error) {
      console.error('Migration failed:', error)
      setNodes(prev => prev.map(n => ({ ...n, runStatus: 'fail' })))
    } finally {
      setIsRunning(false)
    }
  }

  const viewportStyle = useMemo(() => ({
    transform: `translate(${viewport.x}px, ${viewport.y}px) scale(${viewport.scale})`
  }), [viewport.x, viewport.y, viewport.scale])

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => { if (e.key === ' ') setIsSpacePressed(true) }
    const handleKeyUp = (e: KeyboardEvent) => { if (e.key === ' ') setIsSpacePressed(false) }
    window.addEventListener('keydown', handleKeyDown)
    window.addEventListener('keyup', handleKeyUp)
    return () => {
      window.removeEventListener('keydown', handleKeyDown)
      window.removeEventListener('keyup', handleKeyUp)
    }
  }, [])

  return (
    <div className="app-root">
      <header className="app-header">
        <div className="header-left">
          <button className="breadcrumb">
            <span>🏁 PitStop Migration</span>
          </button>
          {health && (
            <span className={`status-pill ${health.status === 'healthy' ? 'status-published' : ''}`}>
              {health.status}
            </span>
          )}
        </div>
        <div className="header-right">
          <button className="ghost" type="button">
            <span>📊 Stats: {stats?.total_migrations || 0} migrations</span>
          </button>
          <button className="primary" type="button" onClick={handleMigrate} disabled={isRunning}>
            <span>{isRunning ? '🔄 Running...' : '🚀 Migrate'}</span>
          </button>
        </div>
      </header>

      <main className="main-layout">
        <div
          className="canvas-shell"
          ref={canvasRef}
          tabIndex={0}
          onPointerDown={handleCanvasPointerDown}
          onPointerMove={handleCanvasPointerMove}
          onPointerUp={handleCanvasPointerUp}
          onWheel={handleWheel}
        >
          <div className="dot-grid" style={viewportStyle}>
            <svg className="connection-layer">
              {edges.map(edge => {
                const path = computeEdgePath(edge, nodes, viewport)
                if (!path) return null
                return (
                  <path
                    key={edge.id}
                    d={path}
                    className="edge-path"
                    fill="none"
                    stroke="rgba(255, 255, 255, 0.35)"
                    strokeWidth="2px"
                  />
                )
              })}
            </svg>

            {nodes.map(node => {
              const { width, height } = NODE_DIMENSIONS[node.type]
              return (
                <div
                  key={node.id}
                  className={`flow-node node-${node.type}`}
                  style={{
                    position: 'absolute',
                    left: node.position.x,
                    top: node.position.y,
                    width,
                    height
                  }}
                >
                  <span className="node-run" style={{ background: getNodeStatusAccent(node.runStatus) }} />
                  <div className="node-header">
                    <span className="node-icon" />
                    <span className="node-copy">
                      <strong>{node.title}</strong>
                      {node.subtitle && <small>{node.subtitle}</small>}
                    </span>
                  </div>
                </div>
              )
            })}
          </div>

          <div className="zoom-toolbar">
            <button type="button" onClick={zoomOut}>–</button>
            <button type="button" onClick={resetZoom}>•</button>
            <button type="button" onClick={zoomIn}>+</button>
          </div>
        </div>
      </main>

      <div className="prompt-dock">
        <div style={{ marginBottom: '12px', fontSize: '0.9rem', color: 'var(--muted)' }}>
          <strong>Source Code (COBOL)</strong>
          {migration && (
            <span style={{ marginLeft: '16px' }}>
              Status: <strong style={{ color: 'var(--accent)' }}>{migration.status}</strong>
              {' '} Progress: <strong>{(migration.progress * 100).toFixed(0)}%</strong>
            </span>
          )}
        </div>
        <textarea
          value={sourceCode}
          onChange={(e) => setSourceCode(e.target.value)}
          style={{
            width: '100%',
            minHeight: '120px',
            background: 'var(--surface)',
            border: '1px solid var(--border)',
            borderRadius: '14px',
            padding: '12px',
            fontFamily: 'monospace',
            fontSize: '0.85rem',
            color: 'var(--text)',
            resize: 'vertical'
          }}
          placeholder="Paste COBOL code here..."
        />
      </div>
    </div>
  )
}

export default PitStopApp
