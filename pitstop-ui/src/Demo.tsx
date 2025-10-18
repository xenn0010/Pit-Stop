import { useEffect, useState } from 'react'
import { createMigration, getMigrationStatus, getHealth, getStats, connectMigrationWebSocket } from './api'
import type { MigrationStatus, HealthResponse, StatsResponse } from './api'
import './App.css'

function Demo() {
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [stats, setStats] = useState<StatsResponse | null>(null)
  const [sourceCode, setSourceCode] = useState(`IDENTIFICATION DIVISION.
PROGRAM-ID. HELLO-WORLD.
PROCEDURE DIVISION.
    DISPLAY 'Hello, World!'.
    STOP RUN.`)
  const [migration, setMigration] = useState<MigrationStatus | null>(null)
  const [isRunning, setIsRunning] = useState(false)
  const [wsMessages, setWsMessages] = useState<any[]>([])

  useEffect(() => {
    // Load health and stats on mount
    getHealth().then(setHealth).catch(console.error)
    getStats().then(setStats).catch(console.error)
  }, [])

  const handleMigrate = async () => {
    setIsRunning(true)
    setMigration(null)
    setWsMessages([])

    try {
      // Create migration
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

      // Connect WebSocket for real-time updates
      const ws = connectMigrationWebSocket(
        result.migration_id,
        (data) => {
          setWsMessages(prev => [...prev, data])
          if (data.type === 'status_update') {
            setMigration(prev => prev ? { ...prev, ...data } : null)
          }
        },
        (error) => console.error('WebSocket error:', error)
      )

      // Poll for status updates
      const interval = setInterval(async () => {
        try {
          const status = await getMigrationStatus(result.migration_id)
          setMigration(status)

          if (status.status === 'completed' || status.status === 'failed') {
            clearInterval(interval)
            setIsRunning(false)
            ws.close()
          }
        } catch (error) {
          console.error('Failed to get status:', error)
        }
      }, 2000)

      // Cleanup
      setTimeout(() => {
        clearInterval(interval)
        setIsRunning(false)
        ws.close()
      }, 60000) // 1 minute timeout

    } catch (error) {
      console.error('Migration failed:', error)
      setIsRunning(false)
    }
  }

  return (
    <div className="app-root" style={{ padding: '40px', maxWidth: '1400px', margin: '0 auto' }}>
      <header style={{ marginBottom: '40px' }}>
        <h1 style={{ fontSize: '2.5rem', marginBottom: '8px' }}>🏁 PitStop Migration Demo</h1>
        <p style={{ color: 'var(--muted)', fontSize: '1rem' }}>
          AI-powered legacy code migration with real-time feedback
        </p>
      </header>

      {/* Health & Stats */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px', marginBottom: '32px' }}>
        <div style={{
          background: 'var(--card)',
          border: '1px solid var(--border)',
          borderRadius: '16px',
          padding: '24px'
        }}>
          <h3 style={{ marginTop: 0, marginBottom: '16px' }}>System Health</h3>
          {health ? (
            <div>
              <div style={{ marginBottom: '12px' }}>
                <span style={{
                  display: 'inline-block',
                  padding: '4px 12px',
                  borderRadius: '999px',
                  background: health.status === 'healthy' ? 'rgba(110, 231, 183, 0.2)' : 'rgba(251, 191, 36, 0.2)',
                  color: health.status === 'healthy' ? 'var(--success)' : 'var(--warn)',
                  fontSize: '0.85rem',
                  fontWeight: '600'
                }}>
                  {health.status.toUpperCase()}
                </span>
              </div>
              <div style={{ fontSize: '0.85rem', color: 'var(--muted)' }}>
                Version: {health.version}
              </div>
              {health.services && (
                <div style={{ marginTop: '12px', fontSize: '0.85rem' }}>
                  Services: {Object.entries(health.services).map(([name, status]) => (
                    <span key={name} style={{ marginRight: '8px' }}>
                      {name}: {status ? '✓' : '✗'}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <div style={{ color: 'var(--muted)' }}>Loading...</div>
          )}
        </div>

        <div style={{
          background: 'var(--card)',
          border: '1px solid var(--border)',
          borderRadius: '16px',
          padding: '24px'
        }}>
          <h3 style={{ marginTop: 0, marginBottom: '16px' }}>Statistics</h3>
          {stats ? (
            <div style={{ fontSize: '0.9rem' }}>
              <div style={{ marginBottom: '8px' }}>
                Total Migrations: <strong>{stats.total_migrations}</strong>
              </div>
              <div style={{ marginBottom: '8px' }}>
                Successful: <strong style={{ color: 'var(--success)' }}>{stats.successful_migrations}</strong>
              </div>
              <div style={{ marginBottom: '8px' }}>
                Failed: <strong style={{ color: 'var(--danger)' }}>{stats.failed_migrations}</strong>
              </div>
              <div style={{ marginBottom: '8px', color: 'var(--muted)', fontSize: '0.85rem' }}>
                Avg Duration: {stats.avg_duration_seconds.toFixed(1)}s
              </div>
            </div>
          ) : (
            <div style={{ color: 'var(--muted)' }}>Loading...</div>
          )}
        </div>
      </div>

      {/* Migration Input */}
      <div style={{
        background: 'var(--card)',
        border: '1px solid var(--border)',
        borderRadius: '16px',
        padding: '24px',
        marginBottom: '24px'
      }}>
        <h3 style={{ marginTop: 0, marginBottom: '16px' }}>Source Code (COBOL)</h3>
        <textarea
          value={sourceCode}
          onChange={(e) => setSourceCode(e.target.value)}
          style={{
            width: '100%',
            minHeight: '200px',
            background: 'var(--surface)',
            border: '1px solid var(--border)',
            borderRadius: '12px',
            padding: '16px',
            fontFamily: 'monospace',
            fontSize: '0.9rem',
            color: 'var(--text)',
            resize: 'vertical'
          }}
          placeholder="Paste your COBOL code here..."
        />
        <button
          onClick={handleMigrate}
          disabled={isRunning || !sourceCode.trim()}
          style={{
            marginTop: '16px',
            padding: '12px 24px',
            background: isRunning ? 'var(--muted)' : 'var(--accent-strong)',
            color: isRunning ? 'var(--text)' : '#0d1117',
            border: 'none',
            borderRadius: '12px',
            fontSize: '1rem',
            fontWeight: '600',
            cursor: isRunning ? 'not-allowed' : 'pointer'
          }}
        >
          {isRunning ? '🔄 Migrating...' : '🚀 Migrate to Python'}
        </button>
      </div>

      {/* Migration Status */}
      {migration && (
        <div style={{
          background: 'var(--card)',
          border: '1px solid var(--border)',
          borderRadius: '16px',
          padding: '24px',
          marginBottom: '24px'
        }}>
          <h3 style={{ marginTop: 0, marginBottom: '16px' }}>Migration Status</h3>
          <div style={{ marginBottom: '16px' }}>
            <div style={{ marginBottom: '8px' }}>
              ID: <code style={{ background: 'var(--surface)', padding: '4px 8px', borderRadius: '4px' }}>
                {migration.migration_id}
              </code>
            </div>
            <div style={{ marginBottom: '8px' }}>
              Status: <strong style={{
                color: migration.status === 'completed' ? 'var(--success)' :
                      migration.status === 'failed' ? 'var(--danger)' : 'var(--accent)'
              }}>
                {migration.status.toUpperCase()}
              </strong>
            </div>
            {migration.current_phase && (
              <div style={{ marginBottom: '8px' }}>
                Phase: <strong>{migration.current_phase}</strong>
              </div>
            )}
            <div style={{ marginBottom: '16px' }}>
              Progress: <strong>{(migration.progress * 100).toFixed(0)}%</strong>
              <div style={{
                width: '100%',
                height: '8px',
                background: 'var(--surface)',
                borderRadius: '4px',
                marginTop: '8px',
                overflow: 'hidden'
              }}>
                <div style={{
                  width: `${migration.progress * 100}%`,
                  height: '100%',
                  background: 'var(--accent-strong)',
                  transition: 'width 0.3s ease'
                }} />
              </div>
            </div>
          </div>
        </div>
      )}

      {/* WebSocket Messages */}
      {wsMessages.length > 0 && (
        <div style={{
          background: 'var(--card)',
          border: '1px solid var(--border)',
          borderRadius: '16px',
          padding: '24px'
        }}>
          <h3 style={{ marginTop: 0, marginBottom: '16px' }}>Real-time Updates</h3>
          <div style={{
            maxHeight: '300px',
            overflowY: 'auto',
            fontFamily: 'monospace',
            fontSize: '0.85rem'
          }}>
            {wsMessages.map((msg, i) => (
              <div key={i} style={{
                padding: '8px',
                marginBottom: '4px',
                background: 'var(--surface)',
                borderRadius: '6px',
                borderLeft: '3px solid var(--accent)'
              }}>
                {JSON.stringify(msg, null, 2)}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

export default Demo
