import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { MouseEvent, PointerEvent } from 'react'
import './App.css'

type PortSide = 'left' | 'right' | 'top' | 'bottom'
type PortKind = 'input' | 'output'

interface Port {
  id: string
  label?: string
  side: PortSide
  kind: PortKind
}

type NodeType = 'start' | 'guardrail' | 'agent' | 'switch' | 'end'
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

interface Flow {
  id: string
  title: string
  status: 'draft' | 'published'
  nodes: Node[]
  edges: Edge[]
}

interface FlowState {
  nodes: NodeState[]
  edges: Edge[]
}

interface Viewport {
  x: number
  y: number
  scale: number
}

const API_BASE = import.meta.env.VITE_PITSTOP_API ?? ''

const NODE_DIMENSIONS: Record<NodeType, { width: number; height: number }> = {
  start: { width: 56, height: 56 },
  end: { width: 56, height: 56 },
  guardrail: { width: 240, height: 120 },
  agent: { width: 240, height: 76 },
  switch: { width: 280, height: 220 }
}

const GRID_SIZE = 8

const EMPTY_FLOW: Flow = {
  id: 'new_flow',
  title: 'Untitled Flow',
  status: 'draft',
  nodes: [],
  edges: []
}

const initialiseNodes = (nodes: Node[]): NodeState[] =>
  nodes.map(node => ({
    ...node,
    runStatus: 'idle'
  }))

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
    case 'left':
      return { x: 0, y: height * ratio }
    case 'right':
      return { x: width, y: height * ratio }
    case 'top':
      return { x: width * ratio, y: 0 }
    case 'bottom':
    default:
      return { x: width * ratio, y: height }
  }
}

const computeEdgePath = (
  edge: Edge,
  nodes: NodeState[],
  viewport: Viewport,
  isPreview?: boolean,
  pointer?: { x: number; y: number }
) => {
  const sourceNode = nodes.find(n => n.id === edge.from.nodeId)
  const targetNode = nodes.find(n => n.id === edge.to.nodeId)

  if (!sourceNode) return ''

  const sourcePort = sourceNode.ports.find(p => p.id === edge.from.portId)
  if (!sourcePort) return ''

  const sourceOffset = calcPortPosition(sourceNode, sourcePort)

  const startX = (sourceNode.position.x + sourceOffset.x) * viewport.scale + viewport.x
  const startY = (sourceNode.position.y + sourceOffset.y) * viewport.scale + viewport.y

  const endPoint = (() => {
    if (isPreview && pointer) return pointer
    if (!targetNode) return null
    const targetPort = targetNode.ports.find(p => p.id === edge.to.portId)
    if (!targetPort) return null
    const targetOffset = calcPortPosition(targetNode, targetPort)
    return {
      x: (targetNode.position.x + targetOffset.x) * viewport.scale + viewport.x,
      y: (targetNode.position.y + targetOffset.y) * viewport.scale + viewport.y
    }
  })()

  if (!endPoint) return ''

  const deltaX = Math.max(Math.abs(endPoint.x - startX), 60)
  const c1X = startX + deltaX * 0.5
  const c1Y = startY
  const c2X = endPoint.x - deltaX * 0.5
  const c2Y = endPoint.y

  return `M ${startX} ${startY} C ${c1X} ${c1Y} ${c2X} ${c2Y} ${endPoint.x} ${endPoint.y}`
}

const getNodeStatusAccent = (status: RunStatus) => {
  switch (status) {
    case 'running':
      return 'var(--accent)'
    case 'success':
      return 'var(--success)'
    case 'fail':
      return 'var(--danger)'
    case 'idle':
    default:
      return 'var(--muted)'
  }
}

const useKeyboardShortcut = (onShortcut: (event: KeyboardEvent) => void) => {
  useEffect(() => {
    window.addEventListener('keydown', onShortcut)
    return () => window.removeEventListener('keydown', onShortcut)
  }, [onShortcut])
}

function App() {
  const [flowMeta, setFlowMeta] = useState<{ id: string; title: string; status: 'draft' | 'published' }>(
    { id: EMPTY_FLOW.id, title: EMPTY_FLOW.title, status: EMPTY_FLOW.status }
  )
  const [nodes, setNodes] = useState<NodeState[]>(initialiseNodes(EMPTY_FLOW.nodes))
  const [edges, setEdges] = useState<Edge[]>(EMPTY_FLOW.edges)
  const [viewport, setViewport] = useState<Viewport>({ x: 0, y: 0, scale: 0.7 })
  const [selectedNodeIds, setSelectedNodeIds] = useState<Set<string>>(new Set())
  const [selectedEdgeId, setSelectedEdgeId] = useState<string | null>(null)
  const [activeConnection, setActiveConnection] = useState<{
    edge: Edge
    pointer?: { x: number; y: number }
  } | null>(null)
  const [shakePortId, setShakePortId] = useState<string | null>(null)
  const [isSpacePressed, setIsSpacePressed] = useState(false)
  const [isMicActive, setIsMicActive] = useState(false)
  const [model, setModel] = useState('gpt-4.1')
  const [searchEnabled, setSearchEnabled] = useState(false)
  const [prompt, setPrompt] = useState('')
  const [_history, setHistory] = useState<FlowState[]>([])
  const [_redoStack, setRedoStack] = useState<FlowState[]>([])
  const [isFetching, setIsFetching] = useState(false)
  const [statusMessage, setStatusMessage] = useState<string | null>(null)

  const canvasRef = useRef<HTMLDivElement | null>(null)
  const dragRef = useRef<{
    type: 'canvas' | 'node' | 'connection'
    pointerId: number
    origin: { x: number; y: number }
    start: { x: number; y: number }
    nodeId?: string
  } | null>(null)

  const nodeMap = useMemo(() => {
    const map = new Map<string, NodeState>()
    nodes.forEach(node => map.set(node.id, node))
    return map
  }, [nodes])

  const recordHistory = useCallback(
    (nextNodes: NodeState[], nextEdges: Edge[]) => {
      setHistory(prev => [...prev, { nodes: nextNodes.map(n => ({ ...n })), edges: [...nextEdges] }])
      setRedoStack([])
    },
    [setHistory, setRedoStack]
  )

  const handleUndo = useCallback(() => {
    setHistory(prev => {
      if (!prev.length) return prev
      const newHistory = [...prev]
      const snapshot = newHistory.pop()!
      setRedoStack(stack => [...stack, { nodes: nodes.map(n => ({ ...n })), edges: [...edges] }])
      setNodes(snapshot.nodes.map(n => ({ ...n })))
      setEdges([...snapshot.edges])
      return newHistory
    })
  }, [nodes, edges])

  const handleRedo = useCallback(() => {
    setRedoStack(prev => {
      if (!prev.length) return prev
      const newRedo = [...prev]
      const snapshot = newRedo.pop()!
      setHistory(history => [...history, { nodes: nodes.map(n => ({ ...n })), edges: [...edges] }])
      setNodes(snapshot.nodes.map(n => ({ ...n })))
      setEdges([...snapshot.edges])
      return newRedo
    })
  }, [nodes, edges])

  // Load flows from backend API (removed - start with empty canvas)
  useEffect(() => {
    // Production: Users create their own flows
    setIsFetching(false)
  }, [])

  const updateViewport = useCallback((delta: Partial<Viewport>) => {
    setViewport(prev => ({ ...prev, ...delta }))
  }, [])

  const focusCanvas = useCallback(() => canvasRef.current?.focus(), [])

  useKeyboardShortcut(
    useCallback(
      (event: KeyboardEvent) => {
        if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
          event.preventDefault()
          document.getElementById('prompt-input')?.focus()
        }

        if ((event.ctrlKey || event.metaKey) && !event.shiftKey && event.key.toLowerCase() === 'z') {
          event.preventDefault()
          handleUndo()
        }

        if ((event.ctrlKey || event.metaKey) && (event.shiftKey || event.key.toLowerCase() === 'y')) {
          event.preventDefault()
          handleRedo()
        }

        if (event.key === ' ') {
          setIsSpacePressed(true)
        }
      },
      [handleRedo, handleUndo]
    )
  )

  useEffect(() => {
    const handleKeyUp = (event: KeyboardEvent) => {
      if (event.key === ' ') setIsSpacePressed(false)
    }
    window.addEventListener('keyup', handleKeyUp)
    return () => window.removeEventListener('keyup', handleKeyUp)
  }, [])

  const handleCanvasPointerDown = useCallback(
    (event: PointerEvent<HTMLDivElement>) => {
      if (event.button === 1 || isSpacePressed) {
        dragRef.current = {
          type: 'canvas',
          pointerId: event.pointerId,
          origin: { x: event.clientX, y: event.clientY },
          start: { x: viewport.x, y: viewport.y }
        }
        ;(event.currentTarget as HTMLDivElement).setPointerCapture(event.pointerId)
        setSelectedNodeIds(new Set())
        setSelectedEdgeId(null)
      }
    },
    [isSpacePressed, viewport.x, viewport.y]
  )

  const handleCanvasPointerMove = useCallback(
    (event: PointerEvent<HTMLDivElement>) => {
      if (!dragRef.current || dragRef.current.pointerId !== event.pointerId) return

      if (dragRef.current.type === 'canvas') {
        const dx = event.clientX - dragRef.current.origin.x
        const dy = event.clientY - dragRef.current.origin.y
        updateViewport({
          x: dragRef.current.start.x + dx,
          y: dragRef.current.start.y + dy
        })
      }

      if (dragRef.current.type === 'connection' && activeConnection) {
        const pointer = { x: event.clientX, y: event.clientY }
        setActiveConnection(prev =>
          prev
            ? {
                edge: prev.edge,
                pointer
              }
            : null
        )
      }
    },
    [activeConnection, updateViewport]
  )

  const completeConnection = useCallback(
    (targetNodeId: string, targetPortId: string) => {
      if (!activeConnection) return false
      if (
        activeConnection.edge.from.nodeId === targetNodeId &&
        activeConnection.edge.from.portId === targetPortId
      ) {
        return false
      }

      const sourceNode = nodeMap.get(activeConnection.edge.from.nodeId)
      const sourcePort = sourceNode?.ports.find(port => port.id === activeConnection.edge.from.portId)
      const targetNode = nodeMap.get(targetNodeId)
      const targetPort = targetNode?.ports.find(port => port.id === targetPortId)

      if (!sourcePort || !targetPort || sourcePort.kind === targetPort.kind) {
        setShakePortId(targetPortId)
        setTimeout(() => setShakePortId(null), 450)
        return false
      }

      const newEdge: Edge = {
        id: `edge_${Date.now()}`,
        from:
          sourcePort.kind === 'output'
            ? activeConnection.edge.from
            : { nodeId: targetNodeId, portId: targetPortId },
        to:
          sourcePort.kind === 'output'
            ? { nodeId: targetNodeId, portId: targetPortId }
            : activeConnection.edge.from
      }

      setEdges(prev => [...prev, newEdge])
      recordHistory(nodes, [...edges, newEdge])
      return true
    },
    [activeConnection, edges, nodeMap, nodes, recordHistory]
  )

  const handleCanvasPointerUp = useCallback(
    (event: PointerEvent<HTMLDivElement>) => {
      if (dragRef.current?.pointerId === event.pointerId) {
        dragRef.current = null
        ;(event.currentTarget as HTMLDivElement).releasePointerCapture(event.pointerId)
      }
      if (activeConnection) {
        setActiveConnection(null)
      }
    },
    [activeConnection]
  )

  const handleWheel = useCallback(
    (event: React.WheelEvent<HTMLDivElement>) => {
      if (!(event.ctrlKey || event.metaKey)) return
      event.preventDefault()
      const scaleChange = event.deltaY > 0 ? -0.1 : 0.1
      setViewport(prev => {
        const newScale = clamp(prev.scale + scaleChange, 0.4, 1.8)
        return { ...prev, scale: newScale }
      })
    },
    []
  )

  const setSelectedNode = useCallback((id: string, multi?: boolean) => {
    setSelectedNodeIds(prev => {
      const next = new Set(multi ? prev : [])
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
    setSelectedEdgeId(null)
  }, [])

  const handleNodePointerDown = useCallback(
    (event: PointerEvent<HTMLButtonElement>, nodeId: string) => {
      event.stopPropagation()
      const multiSelect = event.shiftKey || event.metaKey || event.ctrlKey
      setSelectedNode(nodeId, multiSelect)

      dragRef.current = {
        type: 'node',
        nodeId,
        pointerId: event.pointerId,
        origin: { x: event.clientX, y: event.clientY },
        start: {
          x: nodes.find(n => n.id === nodeId)!.position.x,
          y: nodes.find(n => n.id === nodeId)!.position.y
        }
      }
      ;(event.currentTarget as HTMLButtonElement).setPointerCapture(event.pointerId)
    },
    [nodes, setSelectedNode]
  )

  const handleNodePointerMove = useCallback(
    (event: PointerEvent<HTMLButtonElement>) => {
      const dragState = dragRef.current
      if (!dragState || dragState.type !== 'node' || dragState.pointerId !== event.pointerId) return
      const deltaX = (event.clientX - dragState.origin.x) / viewport.scale
      const deltaY = (event.clientY - dragState.origin.y) / viewport.scale

      setNodes(prev =>
        prev.map(node => {
          if (!selectedNodeIds.has(node.id)) return node
          const start =
            dragState.nodeId === node.id
              ? dragState.start
              : {
                  x: node.position.x,
                  y: node.position.y
                }
          const nextPos = {
            x: snapToGrid(start.x + deltaX),
            y: snapToGrid(start.y + deltaY)
          }
          return { ...node, position: nextPos }
        })
      )
    },
    [selectedNodeIds, viewport.scale]
  )

  const handleNodePointerUp = useCallback(
    (event: PointerEvent<HTMLButtonElement>) => {
      if (dragRef.current?.pointerId === event.pointerId) {
        dragRef.current = null
        ;(event.currentTarget as HTMLButtonElement).releasePointerCapture(event.pointerId)
        recordHistory(nodes, edges)
      }
    },
    [edges, nodes, recordHistory]
  )

  const handlePortPointerDown = useCallback(
    (event: PointerEvent<HTMLSpanElement>, nodeId: string, portId: string) => {
      event.stopPropagation()
      const node = nodeMap.get(nodeId)
      const port = node?.ports.find(p => p.id === portId)
      if (!node || !port) return

      const edge: Edge = {
        id: `pending-${Date.now()}`,
        from: { nodeId, portId },
        to: { nodeId, portId }
      }

      dragRef.current = {
        type: 'connection',
        pointerId: event.pointerId,
        origin: { x: event.clientX, y: event.clientY },
        start: { x: 0, y: 0 }
      }

      setActiveConnection({
        edge,
        pointer: { x: event.clientX, y: event.clientY }
      })
      ;(event.currentTarget as HTMLSpanElement).setPointerCapture(event.pointerId)
    },
    [nodeMap]
  )

  const handlePortPointerUp = useCallback(
    (event: PointerEvent<HTMLSpanElement>, nodeId: string, portId: string) => {
      if (!activeConnection) return
      const success = completeConnection(nodeId, portId)
      if (!success) {
        setStatusMessage('Invalid connection. Connect outputs to inputs.')
        setTimeout(() => setStatusMessage(null), 2600)
      }
      setActiveConnection(null)
      ;(event.currentTarget as HTMLSpanElement).releasePointerCapture(event.pointerId)
      dragRef.current = null
    },
    [activeConnection, completeConnection]
  )

  const handleCanvasClick = useCallback(() => {
    setSelectedNodeIds(new Set())
    setSelectedEdgeId(null)
  }, [])

  const handleEdgeClick = useCallback((edgeId: string, event: MouseEvent<SVGPathElement>) => {
    event.stopPropagation()
    setSelectedEdgeId(edgeId)
    setSelectedNodeIds(new Set())
  }, [])

  const handleDeleteSelection = useCallback(() => {
    if (!selectedNodeIds.size && !selectedEdgeId) return
    setNodes(prev => prev.filter(node => !selectedNodeIds.has(node.id)))
    setEdges(prev => prev.filter(edge => !selectedEdgeId || edge.id !== selectedEdgeId))
    setSelectedNodeIds(new Set())
    setSelectedEdgeId(null)
  }, [selectedEdgeId, selectedNodeIds])

  const handleKeyDown = useCallback(
    (event: React.KeyboardEvent<HTMLDivElement>) => {
      if (event.key === 'Delete' || event.key === 'Backspace') {
        event.preventDefault()
        handleDeleteSelection()
        return
      }

      if (selectedNodeIds.size) {
        let dx = 0
        let dy = 0
        switch (event.key) {
          case 'ArrowUp':
            dy = -GRID_SIZE
            break
          case 'ArrowDown':
            dy = GRID_SIZE
            break
          case 'ArrowLeft':
            dx = -GRID_SIZE
            break
          case 'ArrowRight':
            dx = GRID_SIZE
            break
        }
        if (dx || dy) {
          event.preventDefault()
          setNodes(prev =>
            prev.map(node =>
              selectedNodeIds.has(node.id)
                ? {
                    ...node,
                    position: { x: node.position.x + dx, y: node.position.y + dy }
                  }
                : node
            )
          )
          recordHistory(nodes, edges)
        }
      }
    },
    [edges, handleDeleteSelection, nodes, recordHistory, selectedNodeIds]
  )

  const setFlowStatus = useCallback((status: 'draft' | 'published') => {
    setFlowMeta(prev => ({ ...prev, status }))
  }, [])

  const handleEvaluate = useCallback(async () => {
    setStatusMessage('Evaluating flow…')
    setNodes(prev =>
      prev.map(node => ({
        ...node,
        runStatus: 'running'
      }))
    )
    try {
      const response = await fetch(`${API_BASE}/api/flows/${flowMeta.id}/evaluate`, {
        method: 'POST'
      })
      if (!response.ok) throw new Error('Evaluation failed')
      const data = (await response.json()) as { results: Record<string, 'success' | 'fail' | 'skipped'> }
      setNodes(prev =>
        prev.map(node => ({
          ...node,
          runStatus:
            data.results[node.id] === 'fail'
              ? 'fail'
              : data.results[node.id] === 'success'
                ? 'success'
                : 'idle'
        }))
      )
      setStatusMessage('Evaluation complete.')
    } catch (error) {
      console.warn(error)
      setNodes(prev =>
        prev.map(node => ({
          ...node,
          runStatus: Math.random() > 0.2 ? 'success' : 'fail'
        }))
      )
      setStatusMessage('Evaluation simulated locally.')
    } finally {
      setTimeout(() => setStatusMessage(null), 2200)
    }
  }, [API_BASE, flowMeta.id])

  const handlePublish = useCallback(async () => {
    setStatusMessage('Publishing flow…')
    try {
      const response = await fetch(`${API_BASE}/api/flows/${flowMeta.id}/publish`, {
        method: 'POST'
      })
      if (!response.ok) throw new Error('Publish failed')
      setStatusMessage('Flow published.')
      setFlowStatus('published')
    } catch (error) {
      console.warn(error)
      setStatusMessage('Publish simulated. Review validation before going live.')
      setFlowStatus('draft')
    } finally {
      setTimeout(() => setStatusMessage(null), 2600)
    }
  }, [API_BASE, flowMeta.id, setFlowStatus])

  const addNode = useCallback((type: NodeType, title: string) => {
    const newNode: Node = {
      id: `n_${Date.now()}`,
      type,
      title,
      subtitle: type === 'agent' ? 'Agent' : undefined,
      position: {
        x: 400 - viewport.x / viewport.scale,
        y: 300 - viewport.y / viewport.scale
      },
      ports: [
        { id: 'in', side: 'left', kind: 'input' },
        { id: 'out', side: 'right', kind: 'output' }
      ]
    }
    setNodes(prev => [...prev, { ...newNode, runStatus: 'idle' }])
    setStatusMessage(`Added ${title} node`)
    setTimeout(() => setStatusMessage(null), 2000)
  }, [viewport])

  const handlePromptSubmit = useCallback(async () => {
    if (!prompt.trim()) return

    const input = prompt.trim().toLowerCase()
    setPrompt('')
    focusCanvas()

    // Simple commands for node creation
    if (input.startsWith('add ') || input.startsWith('create ')) {
      const nodeText = input.replace(/^(add|create)\s+/, '')
      if (nodeText.includes('agent')) {
        addNode('agent', 'New Agent')
      } else if (nodeText.includes('start')) {
        addNode('start', 'Start')
      } else if (nodeText.includes('end')) {
        addNode('end', 'End')
      } else if (nodeText.includes('guardrail')) {
        addNode('guardrail', 'Guardrail')
      } else if (nodeText.includes('switch')) {
        addNode('switch', 'Switch')
      } else {
        addNode('agent', nodeText.charAt(0).toUpperCase() + nodeText.slice(1))
      }
      return
    }

    // Production: Connect to backend chat/AI
    setStatusMessage('Type "add agent" or "create start" to add nodes')
    setTimeout(() => setStatusMessage(null), 3000)
  }, [focusCanvas, prompt, addNode, viewport])

  const zoomIn = useCallback(
    () => setViewport(prev => ({ ...prev, scale: clamp(prev.scale + 0.1, 0.4, 1.8) })),
    []
  )
  const zoomOut = useCallback(
    () => setViewport(prev => ({ ...prev, scale: clamp(prev.scale - 0.1, 0.4, 1.8) })),
    []
  )
  const resetZoom = useCallback(() => setViewport({ x: 0, y: 0, scale: 0.7 }), [])

  const viewportStyle = useMemo(
    () => ({
      transform: `translate(${viewport.x}px, ${viewport.y}px) scale(${viewport.scale})`
    }),
    [viewport.x, viewport.y, viewport.scale]
  )

  return (
    <div className="app-root" onKeyDownCapture={handleKeyDown}>
      <header className="app-header">
        <div className="header-left">
          <button className="breadcrumb" aria-label="Edit flow title">
            <span>{flowMeta.title}</span>
            <svg viewBox="0 0 16 16" aria-hidden="true">
              <path d="M6 3l5 5-5 5" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
            </svg>
          </button>
          <span className={`status-pill status-${flowMeta.status}`}>
            {flowMeta.status === 'draft' ? 'Draft' : 'Published'}
          </span>
          {isFetching && <span className="tiny-label">Syncing…</span>}
        </div>
        <div className="header-right">
          <button className="ghost" type="button" onClick={handleEvaluate} aria-label="Evaluate flow">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path
                d="M5 19h14M5 5h14l-4.5 5 4.5 5H5"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.5"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
            <span>Evaluate</span>
          </button>
          <button className="ghost" type="button" aria-label="View generated code">
            <svg viewBox="0 0 24 24">
              <path
                d="M9 18l-6-6 6-6M15 6l6 6-6 6"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.5"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
            <span>{'</>'} Code</span>
          </button>
          <button className="ghost" type="button" aria-label="Preview flow">
            <svg viewBox="0 0 24 24">
              <path d="M8 5v14l11-7z" fill="currentColor" />
            </svg>
            <span>Preview</span>
          </button>
          <button className="primary" type="button" onClick={handlePublish} aria-label="Publish flow">
            <svg viewBox="0 0 24 24">
              <path d="M12 5v14M5 12h14" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
            <span>Publish</span>
          </button>
          <button className="icon-button" aria-label="More options">
            <span>⋮</span>
          </button>
          <button className="icon-button" aria-label="Settings">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path
                d="M12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5Zm8 2.5a8 8 0 0 0-.09-1l2.11-1.65a.5.5 0 0 0 .12-.63l-2-3.46a.5.5 0 0 0-.6-.22l-2.49 1a8.06 8.06 0 0 0-1.73-1l-.38-2.65A.5.5 0 0 0 14.5 2h-5a.5.5 0 0 0-.5.42l-.38 2.65a8.06 8.06 0 0 0-1.73 1l-2.49-1a.5.5 0 0 0-.6.22l-2 3.46a.5.5 0 0 0 .12.63L4.1 11A8 8 0 0 0 4 12a8 8 0 0 0 .09 1l-2.11 1.65a.5.5 0 0 0-.12.63l2 3.46a.5.5 0 0 0 .6.22l2.49-1a8.06 8.06 0 0 0 1.73 1l.38 2.65a.5.5 0 0 0 .5.42h5a.5.5 0 0 0 .5-.42l.38-2.65a8.06 8.06 0 0 0 1.73-1l2.49 1a.5.5 0 0 0 .6-.22l2-3.46a.5.5 0 0 0-.12-.63L19.9 13a8 8 0 0 0 .1-1Z"
                fill="currentColor"
              />
            </svg>
          </button>
        </div>
      </header>

      <main className="main-layout">
        <div
          className="canvas-shell"
          ref={canvasRef}
          tabIndex={0}
          role="application"
          aria-label="Agent workflow canvas"
          onPointerDown={handleCanvasPointerDown}
          onPointerMove={handleCanvasPointerMove}
          onPointerUp={handleCanvasPointerUp}
          onClick={handleCanvasClick}
          onWheel={handleWheel}
        >
          <div className="dot-grid" style={viewportStyle}>
            <svg className="connection-layer" aria-hidden="true">
              <defs>
                <marker
                  id="arrowhead"
                  markerWidth="8"
                  markerHeight="8"
                  refX="8"
                  refY="4"
                  orient="auto"
                  markerUnits="strokeWidth"
                >
                  <path d="M0 0 L8 4 L0 8 z" fill="var(--accent)" />
                </marker>
                <marker
                  id="arrowhead-muted"
                  markerWidth="8"
                  markerHeight="8"
                  refX="8"
                  refY="4"
                  orient="auto"
                  markerUnits="strokeWidth"
                >
                  <path d="M0 0 L8 4 L0 8 z" fill="var(--muted)" />
                </marker>
              </defs>
              {edges.map(edge => {
                const path = computeEdgePath(edge, nodes, viewport)
                if (!path) return null
                const isSelected = selectedEdgeId === edge.id
                return (
                  <Fragment key={edge.id}>
                    <path
                      d={path}
                      className={`edge-path${isSelected ? ' selected' : ''}`}
                      markerEnd={`url(#${isSelected ? 'arrowhead' : 'arrowhead-muted'})`}
                      onClick={event => handleEdgeClick(edge.id, event)}
                    />
                  </Fragment>
                )
              })}
              {activeConnection && (
                <path
                  d={computeEdgePath(activeConnection.edge, nodes, viewport, true, activeConnection.pointer)}
                  className="edge-path preview"
                  markerEnd="url(#arrowhead)"
                />
              )}
            </svg>

            {nodes.map(node => {
              const { width, height } = NODE_DIMENSIONS[node.type]
              const isSelected = selectedNodeIds.has(node.id)
              return (
                <button
                  key={node.id}
                  className={`flow-node node-${node.type}${isSelected ? ' selected' : ''}`}
                  style={{
                    left: node.position.x,
                    top: node.position.y,
                    width,
                    height
                  }}
                  onPointerDown={event => handleNodePointerDown(event, node.id)}
                  onPointerMove={handleNodePointerMove}
                  onPointerUp={handleNodePointerUp}
                  onClick={event => event.stopPropagation()}
                  aria-label={`${node.title} node`}
                >
                  <span className="node-run" style={{ background: getNodeStatusAccent(node.runStatus) }} />
                  <div className="node-header">
                    <span className="node-icon" />
                    <span className="node-copy">
                      <strong>{node.title}</strong>
                      {node.subtitle && <small>{node.subtitle}</small>}
                    </span>
                  </div>
                  {node.type === 'switch' && (
                    <ul className="branch-list">
                      {node.ports
                        .filter(port => port.kind === 'output')
                        .map(port => (
                          <li key={port.id}>{port.label ?? port.id}</li>
                        ))}
                    </ul>
                  )}
                  {node.type === 'guardrail' && (
                    <div className="badge-row">
                      {node.ports
                        .filter(port => port.kind === 'output')
                        .map(port => (
                          <span key={port.id} className="badge">
                            {port.label ?? port.id}
                          </span>
                        ))}
                    </div>
                  )}
                  {node.ports.map(port => {
                    const portClass = `port port-${port.side} port-${port.kind}`
                    const isShaking = shakePortId === port.id
                    return (
                      <span
                        key={port.id}
                        className={`${portClass}${isShaking ? ' shake' : ''}`}
                        onPointerDown={event => handlePortPointerDown(event, node.id, port.id)}
                        onPointerUp={event => handlePortPointerUp(event, node.id, port.id)}
                        role="presentation"
                        aria-label={`${port.kind} port ${port.label ?? port.id}`}
                      >
                        <span className="port-anchor" />
                        {port.label && <span className="port-label">{port.label}</span>}
                      </span>
                    )
                  })}
                </button>
              )
            })}
          </div>

          <div className="zoom-toolbar" aria-label="Zoom controls">
            <button type="button" onClick={zoomOut} aria-label="Zoom out">
              –
            </button>
            <button type="button" onClick={resetZoom} aria-label="Reset zoom">
              •
            </button>
            <button type="button" onClick={zoomIn} aria-label="Zoom in">
              +
            </button>
          </div>

          <div className="history-toolbar" aria-label="History controls">
            <button type="button" onClick={handleUndo} aria-label="Undo">
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path
                  d="M12 5L5 12l7 7m-7-7h12"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.6"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </button>
            <button type="button" onClick={handleRedo} aria-label="Redo">
              <svg viewBox="0 0 24 24">
                <path
                  d="M12 5l7 7-7 7m7-7H7"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.6"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </button>
          </div>

          <div className="mini-map" aria-hidden="true">
            {nodes.map(node => (
              <span
                key={node.id}
                style={{
                  left: node.position.x / 10,
                  top: node.position.y / 10,
                  width: NODE_DIMENSIONS[node.type].width / 10,
                  height: NODE_DIMENSIONS[node.type].height / 10
                }}
              />
            ))}
          </div>
        </div>
      </main>

      <div className="prompt-dock" role="group" aria-label="Prompt composer">
        <div className="prompt-controls">
          <label className="model-select">
            <span className="sr-only">Choose model</span>
            <select value={model} onChange={event => setModel(event.target.value)} aria-label="Choose model">
              <option value="gpt-4.1">GPT-4.1</option>
              <option value="gpt-4.1-mini">GPT-4.1 Mini</option>
              <option value="claude-3.5">Claude 3.5</option>
              <option value="gemini-2.0">Gemini 2.0</option>
            </select>
            <svg viewBox="0 0 16 16">
              <path d="M4 6l4 4 4-4" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </label>
          <button
            type="button"
            className={`search-toggle${searchEnabled ? ' active' : ''}`}
            onClick={() => setSearchEnabled(prev => !prev)}
            aria-pressed={searchEnabled}
            aria-label="Toggle search"
          >
            <svg viewBox="0 0 16 16">
              <path d="M7 3a4 4 0 1 1-2.83 6.83L1.5 12.5" fill="none" stroke="currentColor" strokeWidth="1.2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            Search
          </button>
        </div>
        <form
          className="prompt-form"
          onSubmit={event => {
            event.preventDefault()
            handlePromptSubmit()
          }}
        >
          <textarea
            id="prompt-input"
            placeholder="Type 'add agent' or 'create start' to build your flow..."
            value={prompt}
            onChange={event => setPrompt(event.target.value)}
            onKeyDown={event => {
              if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault()
                handlePromptSubmit()
              }
              if (event.key === 'Escape') {
                event.currentTarget.blur()
              }
            }}
            rows={1}
            aria-label="Prompt input"
          />
          <div className="prompt-actions">
            <label className="icon-button attach" aria-label="Attach file">
              <input
                type="file"
                multiple
                onChange={event => {
                  const fileCount = event.target.files?.length ?? 0
                  if (fileCount) {
                    setStatusMessage(`${fileCount} file${fileCount > 1 ? 's' : ''} ready to send.`)
                    setTimeout(() => setStatusMessage(null), 2200)
                  }
                }}
              />
              <svg viewBox="0 0 24 24">
                <path
                  d="M12.5 6.5l-6 6a3 3 0 1 0 4.24 4.24l6-6a4 4 0 0 0-5.66-5.66l-6.6 6.6"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.6"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </label>
            <button
              type="button"
              className={`icon-button mic${isMicActive ? ' active' : ''}`}
              aria-label={isMicActive ? 'Stop recording' : 'Start recording'}
              onClick={() => setIsMicActive(prev => !prev)}
            >
              <svg viewBox="0 0 24 24">
                <path
                  d="M12 3a3 3 0 0 1 3 3v6a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3Zm-7 9a7 7 0 0 0 14 0M12 19v3m-4 0h8"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.6"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </button>
            <button type="submit" className="icon-button send" aria-label="Send message">
              <svg viewBox="0 0 24 24">
                <path d="M4 4l16 8-16 8 4-8-4-8Z" fill="currentColor" />
              </svg>
            </button>
          </div>
        </form>
      </div>

      <footer className="status-bar" aria-live="polite">
        {statusMessage}
      </footer>
    </div>
  )
}

export default App
