/**
 * PitStop API client
 * Connects the flow-based UI to the migration backend
 */

const API_BASE = import.meta.env.VITE_PITSTOP_API || 'http://localhost:8000'

export interface MigrationRequest {
  source_code: string
  source_language: 'cobol' | 'fortran' | 'ada'
  target_language: 'python' | 'java' | 'go' | 'rust'
  provider?: 'openai' | 'anthropic' | 'gemini'
  model?: string
  run_tests?: boolean
  run_evals?: boolean
  use_sandbox?: boolean
}

export interface MigrationStatus {
  migration_id: string
  status: 'pending' | 'analyzing' | 'planning' | 'generating' | 'testing' | 'completed' | 'failed'
  progress: number
  current_phase?: string
  message?: string
  created_at: string
  updated_at: string
}

export interface MigrationResult extends MigrationStatus {
  source_code: string
  generated_code?: string
  analysis?: any
  eval_results?: any
  errors?: string[]
  duration_seconds: number
}

export interface HealthResponse {
  status: 'healthy' | 'degraded'
  version: string
  timestamp: string
  services?: Record<string, boolean>
  providers?: Record<string, boolean>
}

export interface StatsResponse {
  total_migrations: number
  successful_migrations: number
  failed_migrations: number
  avg_duration_seconds: number
  migrations_by_language: Record<string, number>
  migrations_by_provider: Record<string, number>
  timestamp: string
}

/**
 * Create a new code migration
 */
export async function createMigration(request: MigrationRequest): Promise<MigrationStatus> {
  const response = await fetch(`${API_BASE}/migrations`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request)
  })

  if (!response.ok) {
    throw new Error(`Migration failed: ${response.statusText}`)
  }

  return response.json()
}

/**
 * Get migration status
 */
export async function getMigrationStatus(migrationId: string): Promise<MigrationStatus> {
  const response = await fetch(`${API_BASE}/migrations/${migrationId}/status`)

  if (!response.ok) {
    throw new Error(`Failed to get status: ${response.statusText}`)
  }

  return response.json()
}

/**
 * Get full migration result
 */
export async function getMigration(migrationId: string): Promise<MigrationResult> {
  const response = await fetch(`${API_BASE}/migrations/${migrationId}`)

  if (!response.ok) {
    throw new Error(`Failed to get migration: ${response.statusText}`)
  }

  return response.json()
}

/**
 * List all migrations
 */
export async function listMigrations(page = 1, pageSize = 10, status?: string): Promise<{
  items: MigrationResult[]
  total: number
  page: number
  page_size: number
}> {
  const params = new URLSearchParams({
    page: page.toString(),
    page_size: pageSize.toString(),
    ...(status && { status })
  })

  const response = await fetch(`${API_BASE}/migrations?${params}`)

  if (!response.ok) {
    throw new Error(`Failed to list migrations: ${response.statusText}`)
  }

  return response.json()
}

/**
 * Get system health
 */
export async function getHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE}/health`)

  if (!response.ok) {
    throw new Error(`Health check failed: ${response.statusText}`)
  }

  return response.json()
}

/**
 * Get statistics
 */
export async function getStats(): Promise<StatsResponse> {
  const response = await fetch(`${API_BASE}/stats`)

  if (!response.ok) {
    throw new Error(`Failed to get stats: ${response.statusText}`)
  }

  return response.json()
}

/**
 * WebSocket connection for real-time migration updates
 */
export function connectMigrationWebSocket(
  migrationId: string,
  onMessage: (data: any) => void,
  onError?: (error: Event) => void
): WebSocket {
  const wsUrl = API_BASE.replace('http://', 'ws://').replace('https://', 'wss://')
  const ws = new WebSocket(`${wsUrl}/ws/${migrationId}`)

  ws.onmessage = (event) => {
    const data = JSON.parse(event.data)
    onMessage(data)
  }

  if (onError) {
    ws.onerror = onError
  }

  return ws
}
