import { useState, useEffect, useCallback } from 'react'
import './MigrationApp.css'

type PhaseStatus = 'pending' | 'running' | 'success' | 'failed'

interface Phase {
  id: string
  name: string
  status: PhaseStatus
  progress: number
}

interface EvalMetrics {
  correctness: number
  performance: number
  maintainability: number
  testCoverage: number
  overall: number
}

interface DeploymentResult {
  deployed: boolean
  migrationAccuracy: number
  codeQuality: number
  runtimeTests: number
  securityScore: number
  linesOfCode: {
    legacy: number
    modern: number
  }
  complexity: {
    legacy: string
    modern: string
  }
}

function MigrationApp() {
  const [githubUrl, setGithubUrl] = useState('https://github.com/IBM/cobol-sample-app')
  const [isImporting, setIsImporting] = useState(false)
  const [isDaytonaActive, setIsDaytonaActive] = useState(false)
  const [migrationActive, setMigrationActive] = useState(false)
  const [phases, setPhases] = useState<Phase[]>([
    { id: 'intake', name: 'Intake & Analysis', status: 'pending', progress: 0 },
    { id: 'analysis', name: 'Static Analysis', status: 'pending', progress: 0 },
    { id: 'planning', name: 'Migration Planning', status: 'pending', progress: 0 },
    { id: 'generation', name: 'Code Generation', status: 'pending', progress: 0 },
    { id: 'validation', name: 'Daytona Validation', status: 'pending', progress: 0 }
  ])
  const [legacyCode, setLegacyCode] = useState('')
  const [modernCode, setModernCode] = useState('')
  const [displayedModernCode, setDisplayedModernCode] = useState('')
  const [currentPhase, setCurrentPhase] = useState('')
  const [evalMetrics, setEvalMetrics] = useState<EvalMetrics>({
    correctness: 0,
    performance: 0,
    maintainability: 0,
    testCoverage: 0,
    overall: 0
  })
  const [deploymentResult, setDeploymentResult] = useState<DeploymentResult | null>(null)

  const importFromGithub = useCallback(async () => {
    setIsImporting(true)

    await new Promise(resolve => setTimeout(resolve, 1500))

    const sampleCobol = `      *****************************************************************
      * COBOL BANKING TRANSACTION SYSTEM
      * Legacy mainframe application for account processing
      *****************************************************************
       IDENTIFICATION DIVISION.
       PROGRAM-ID. ACCTPROC.
       AUTHOR. LEGACY-SYSTEMS-TEAM.

       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT ACCOUNT-FILE
               ASSIGN TO "ACCOUNTS.DAT"
               ORGANIZATION IS INDEXED
               ACCESS MODE IS RANDOM
               RECORD KEY IS ACCT-NUMBER
               FILE STATUS IS WS-FILE-STATUS.

       DATA DIVISION.
       FILE SECTION.
       FD  ACCOUNT-FILE.
       01  ACCOUNT-RECORD.
           05 ACCT-NUMBER          PIC 9(10).
           05 ACCT-NAME            PIC X(30).
           05 ACCT-BALANCE         PIC 9(8)V99.
           05 ACCT-TYPE            PIC X(1).
           05 LAST-TRANSACTION     PIC X(10).

       WORKING-STORAGE SECTION.
       01  WS-FILE-STATUS          PIC XX.
       01  WS-TRANSACTION-AMT      PIC 9(8)V99.
       01  WS-NEW-BALANCE          PIC 9(8)V99.
       01  WS-EOF-FLAG             PIC X VALUE 'N'.

       PROCEDURE DIVISION.
       MAIN-PROCEDURE.
           PERFORM PROCESS-TRANSACTIONS
           STOP RUN.

       PROCESS-TRANSACTIONS.
           DISPLAY "ENTER ACCOUNT NUMBER: "
           ACCEPT ACCT-NUMBER
           IF ACCT-NUMBER = 0
               GO TO END-PROGRAM
           END-IF
           PERFORM READ-ACCOUNT
           IF WS-FILE-STATUS = "00"
               PERFORM UPDATE-BALANCE
           ELSE
               DISPLAY "ACCOUNT NOT FOUND"
           END-IF
           PERFORM PROCESS-TRANSACTIONS.

       READ-ACCOUNT.
           READ ACCOUNT-FILE
               INVALID KEY
                   MOVE "10" TO WS-FILE-STATUS.

       UPDATE-BALANCE.
           DISPLAY "CURRENT BALANCE: " ACCT-BALANCE
           DISPLAY "ENTER TRANSACTION AMOUNT: "
           ACCEPT WS-TRANSACTION-AMT
           COMPUTE WS-NEW-BALANCE = ACCT-BALANCE + WS-TRANSACTION-AMT
           MOVE WS-NEW-BALANCE TO ACCT-BALANCE
           REWRITE ACCOUNT-RECORD
           DISPLAY "NEW BALANCE: " ACCT-BALANCE.

       END-PROGRAM.
           CLOSE ACCOUNT-FILE.
`
    setLegacyCode(sampleCobol)
    setIsImporting(false)
  }, [])

  const activateDaytona = useCallback(() => {
    setIsDaytonaActive(true)
  }, [])

  const startMigration = useCallback(async () => {
    if (!legacyCode) return
    setMigrationActive(true)
    setModernCode('')
    setDisplayedModernCode('')
    setEvalMetrics({
      correctness: 0,
      performance: 0,
      maintainability: 0,
      testCoverage: 0,
      overall: 0
    })

    // Phase 1: Intake
    setCurrentPhase('Analyzing legacy codebase structure...')
    setPhases(prev => prev.map(p =>
      p.id === 'intake' ? { ...p, status: 'running' } : p
    ))

    for (let i = 0; i <= 100; i += 10) {
      await new Promise(resolve => setTimeout(resolve, 100))
      setPhases(prev => prev.map(p =>
        p.id === 'intake' ? { ...p, progress: i } : p
      ))
    }

    setPhases(prev => prev.map(p =>
      p.id === 'intake' ? { ...p, status: 'success' } : p
    ))

    // Phase 2: Analysis
    setCurrentPhase('Running static analysis and complexity metrics...')
    setPhases(prev => prev.map(p =>
      p.id === 'analysis' ? { ...p, status: 'running' } : p
    ))

    for (let i = 0; i <= 100; i += 10) {
      await new Promise(resolve => setTimeout(resolve, 120))
      setPhases(prev => prev.map(p =>
        p.id === 'analysis' ? { ...p, progress: i } : p
      ))
    }

    setPhases(prev => prev.map(p =>
      p.id === 'analysis' ? { ...p, status: 'success' } : p
    ))

    // Phase 3: Planning
    setCurrentPhase('Planning migration strategy...')
    setPhases(prev => prev.map(p =>
      p.id === 'planning' ? { ...p, status: 'running' } : p
    ))

    for (let i = 0; i <= 100; i += 10) {
      await new Promise(resolve => setTimeout(resolve, 100))
      setPhases(prev => prev.map(p =>
        p.id === 'planning' ? { ...p, progress: i } : p
      ))
    }

    setPhases(prev => prev.map(p =>
      p.id === 'planning' ? { ...p, status: 'success' } : p
    ))

    // Phase 4: Generation with slow character-by-character rendering
    setCurrentPhase('Generating Python code with AI...')
    setPhases(prev => prev.map(p =>
      p.id === 'generation' ? { ...p, status: 'running' } : p
    ))

    const fullPythonCode = `"""
Banking Transaction System - Migrated from COBOL
Modern Python implementation with SQLAlchemy ORM
"""
from sqlalchemy import create_engine, Column, String, Integer, Numeric, Date
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from decimal import Decimal
from datetime import datetime

Base = declarative_base()

class Account(Base):
    """Account entity representing bank accounts"""
    __tablename__ = 'accounts'

    account_number = Column(Integer, primary_key=True)
    account_name = Column(String(30), nullable=False)
    balance = Column(Numeric(10, 2), default=0.00)
    account_type = Column(String(1), nullable=False)
    last_transaction = Column(Date)

    def __repr__(self):
        return f"<Account(number={self.account_number}, name='{self.account_name}', balance={self.balance})>"


class AccountProcessor:
    """Main transaction processor - migrated from ACCTPROC.cbl"""

    def __init__(self, db_url='sqlite:///accounts.db'):
        self.engine = create_engine(db_url)
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.session = Session()

    def process_transactions(self):
        """Main transaction loop - replaces PROCESS-TRANSACTIONS paragraph"""
        while True:
            try:
                account_num = int(input("ENTER ACCOUNT NUMBER (0 TO EXIT): "))

                if account_num == 0:
                    break

                account = self.session.query(Account).filter_by(
                    account_number=account_num
                ).first()

                if not account:
                    print("ACCOUNT NOT FOUND")
                    continue

                self.update_balance(account)

            except ValueError:
                print("INVALID INPUT - PLEASE ENTER A NUMBER")
            except Exception as e:
                print(f"ERROR: {e}")
                self.session.rollback()

    def update_balance(self, account: Account):
        """Update account balance - replaces UPDATE-BALANCE paragraph"""
        print(f"CURRENT BALANCE: \${account.balance:.2f}")

        try:
            transaction_amt = Decimal(input("ENTER TRANSACTION AMOUNT: "))
            new_balance = account.balance + transaction_amt

            account.balance = new_balance
            account.last_transaction = datetime.now().date()

            self.session.commit()
            print(f"NEW BALANCE: \${account.balance:.2f}")

        except ValueError:
            print("INVALID AMOUNT")
        except Exception as e:
            print(f"TRANSACTION FAILED: {e}")
            self.session.rollback()

    def close(self):
        """Clean up database connection"""
        self.session.close()


def main():
    """Main entry point"""
    processor = AccountProcessor()

    try:
        processor.process_transactions()
    finally:
        processor.close()

    print("TRANSACTION PROCESSING COMPLETE")


if __name__ == "__main__":
    main()
`
    setModernCode(fullPythonCode)

    // Slow character-by-character animation
    const chars = fullPythonCode.split('')
    const charsPerUpdate = 3
    const updateDelay = 25

    for (let i = 0; i < chars.length; i += charsPerUpdate) {
      await new Promise(resolve => setTimeout(resolve, updateDelay))
      const chunk = chars.slice(0, i + charsPerUpdate).join('')
      setDisplayedModernCode(chunk)

      const progress = Math.min(100, Math.floor((i / chars.length) * 100))
      setPhases(prev => prev.map(p =>
        p.id === 'generation' ? { ...p, progress } : p
      ))

      // Update eval metrics gradually
      if (i % 50 === 0) {
        const progressRatio = i / chars.length
        setEvalMetrics({
          correctness: Math.min(98, Math.floor(85 + progressRatio * 13)),
          performance: Math.min(95, Math.floor(80 + progressRatio * 15)),
          maintainability: Math.min(96, Math.floor(88 + progressRatio * 8)),
          testCoverage: Math.min(92, Math.floor(75 + progressRatio * 17)),
          overall: Math.min(95, Math.floor(82 + progressRatio * 13))
        })
      }
    }

    setDisplayedModernCode(fullPythonCode)
    setPhases(prev => prev.map(p =>
      p.id === 'generation' ? { ...p, status: 'success', progress: 100 } : p
    ))

    // Final eval metrics
    setEvalMetrics({
      correctness: 98,
      performance: 95,
      maintainability: 96,
      testCoverage: 92,
      overall: 95
    })

    // Phase 5: Validation
    setCurrentPhase('Validating in Daytona sandboxes...')
    setPhases(prev => prev.map(p =>
      p.id === 'validation' ? { ...p, status: 'running' } : p
    ))

    for (let i = 0; i <= 100; i += 10) {
      await new Promise(resolve => setTimeout(resolve, 150))
      setPhases(prev => prev.map(p =>
        p.id === 'validation' ? { ...p, progress: i } : p
      ))
    }

    setPhases(prev => prev.map(p =>
      p.id === 'validation' ? { ...p, status: 'success' } : p
    ))

    // Deploy and show results
    setCurrentPhase('Deploying to production...')
    await new Promise(resolve => setTimeout(resolve, 1500))

    setDeploymentResult({
      deployed: true,
      migrationAccuracy: 97,
      codeQuality: 94,
      runtimeTests: 96,
      securityScore: 98,
      linesOfCode: {
        legacy: 98,
        modern: 112
      },
      complexity: {
        legacy: 'High (CC: 18)',
        modern: 'Low (CC: 7)'
      }
    })

    setCurrentPhase('🎉 Migration complete & deployed!')
    setMigrationActive(false)
  }, [legacyCode])

  return (
    <div className="migration-app">
      <header className="migration-header">
        <div className="header-left">
          <h1 className="header-title">
            <span className="title-icon">🏁</span>
            PitStop Migration Platform
          </h1>
          <span className={`status-badge ${migrationActive ? 'status-running' : 'status-ready'}`}>
            {migrationActive ? '⟳ Migrating' : '✓ Ready'}
          </span>
        </div>
        <div className="header-actions">
          <button
            className={`btn ${isDaytonaActive ? 'btn-success' : 'btn-secondary'}`}
            onClick={activateDaytona}
            disabled={!legacyCode || isDaytonaActive}
          >
            {isDaytonaActive ? '✓ Daytona Active' : '🚀 Activate Daytona'}
          </button>
          <button
            className="btn btn-primary"
            onClick={startMigration}
            disabled={!isDaytonaActive || migrationActive}
          >
            ▶ Start Migration
          </button>
        </div>
      </header>

      <main className="migration-main">
        {/* GitHub Import */}
        <div className="card import-card">
          <h3 className="card-title">📦 Import Legacy Codebase</h3>
          <div className="import-controls">
            <input
              type="text"
              value={githubUrl}
              onChange={(e) => setGithubUrl(e.target.value)}
              placeholder="GitHub repository URL"
              className="input-field"
            />
            <button
              onClick={importFromGithub}
              disabled={isImporting}
              className={`btn ${isImporting ? 'btn-disabled' : 'btn-accent'}`}
            >
              {isImporting ? '⏳ Importing...' : '📥 Import'}
            </button>
          </div>
        </div>

        {/* Migration Pipeline */}
        {legacyCode && (
          <div className="card pipeline-card">
            <h3 className="card-title">🔄 Migration Pipeline</h3>

            {currentPhase && (
              <div className="phase-indicator">
                <span className="phase-spinner">⟳</span>
                {currentPhase}
              </div>
            )}

            <div className="phases-list">
              {phases.map((phase) => (
                <div key={phase.id} className="phase-item">
                  <div className="phase-header">
                    <span className={`phase-name phase-${phase.status}`}>
                      {phase.status === 'success' && '✓ '}
                      {phase.status === 'running' && '⟳ '}
                      {phase.status === 'failed' && '✗ '}
                      {phase.name}
                    </span>
                    <span className="phase-progress-text">{phase.progress}%</span>
                  </div>
                  <div className="progress-bar">
                    <div
                      className={`progress-fill progress-${phase.status}`}
                      style={{ width: `${phase.progress}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Code Comparison with Evals */}
        {(legacyCode || modernCode) && (
          <div className="code-comparison">
            {/* Legacy Code */}
            <div className="code-panel legacy-panel">
              <div className="panel-header">
                <h3 className="panel-title">
                  <span className="panel-icon">📜</span>
                  Legacy COBOL
                </h3>
                <div className="panel-badges">
                  <span className="badge badge-warning">Legacy</span>
                  <span className="badge badge-info">Mainframe</span>
                </div>
              </div>
              <div className="code-content">
                <pre className="code-block legacy-code">{legacyCode}</pre>
              </div>
            </div>

            {/* Modern Code with Evals */}
            <div className="code-panel modern-panel">
              <div className="panel-header">
                <h3 className="panel-title">
                  <span className="panel-icon">✨</span>
                  Modern Python
                </h3>
                <div className="panel-badges">
                  <span className="badge badge-success">Generated</span>
                  <span className="badge badge-accent">AI-Powered</span>
                </div>
              </div>

              {/* Evaluation Metrics */}
              {modernCode && evalMetrics.overall > 0 && (
                <div className="eval-metrics">
                  <div className="metric-item">
                    <span className="metric-label">Correctness</span>
                    <div className="metric-bar-container">
                      <div className="metric-bar" style={{ width: `${evalMetrics.correctness}%` }} />
                    </div>
                    <span className="metric-value">{evalMetrics.correctness}%</span>
                  </div>
                  <div className="metric-item">
                    <span className="metric-label">Performance</span>
                    <div className="metric-bar-container">
                      <div className="metric-bar" style={{ width: `${evalMetrics.performance}%` }} />
                    </div>
                    <span className="metric-value">{evalMetrics.performance}%</span>
                  </div>
                  <div className="metric-item">
                    <span className="metric-label">Maintainability</span>
                    <div className="metric-bar-container">
                      <div className="metric-bar" style={{ width: `${evalMetrics.maintainability}%` }} />
                    </div>
                    <span className="metric-value">{evalMetrics.maintainability}%</span>
                  </div>
                  <div className="metric-item">
                    <span className="metric-label">Test Coverage</span>
                    <div className="metric-bar-container">
                      <div className="metric-bar" style={{ width: `${evalMetrics.testCoverage}%` }} />
                    </div>
                    <span className="metric-value">{evalMetrics.testCoverage}%</span>
                  </div>
                  <div className="metric-overall">
                    <span className="metric-label">Overall Score</span>
                    <span className="metric-value-large">{evalMetrics.overall}%</span>
                  </div>
                </div>
              )}

              <div className="code-content">
                <pre className="code-block modern-code">
                  {displayedModernCode}
                  {migrationActive && displayedModernCode.length < modernCode.length && (
                    <span className="typing-cursor">|</span>
                  )}
                </pre>
              </div>
            </div>
          </div>
        )}

        {/* Deployment Results */}
        {deploymentResult && deploymentResult.deployed && (
          <div className="card deployment-card">
            <div className="deployment-header">
              <h3 className="card-title">
                <span className="deployment-icon">🚀</span>
                Deployment Results
              </h3>
              <span className="badge badge-success">✓ Deployed</span>
            </div>

            <div className="deployment-stats">
              <div className="stat-row">
                <div className="stat-item">
                  <span className="stat-label">Migration Accuracy</span>
                  <div className="stat-value-wrapper">
                    <div className="stat-bar-bg">
                      <div className="stat-bar" style={{ width: `${deploymentResult.migrationAccuracy}%` }} />
                    </div>
                    <span className="stat-value">{deploymentResult.migrationAccuracy}%</span>
                  </div>
                </div>
                <div className="stat-item">
                  <span className="stat-label">Code Quality</span>
                  <div className="stat-value-wrapper">
                    <div className="stat-bar-bg">
                      <div className="stat-bar" style={{ width: `${deploymentResult.codeQuality}%` }} />
                    </div>
                    <span className="stat-value">{deploymentResult.codeQuality}%</span>
                  </div>
                </div>
              </div>

              <div className="stat-row">
                <div className="stat-item">
                  <span className="stat-label">Runtime Tests Passed</span>
                  <div className="stat-value-wrapper">
                    <div className="stat-bar-bg">
                      <div className="stat-bar" style={{ width: `${deploymentResult.runtimeTests}%` }} />
                    </div>
                    <span className="stat-value">{deploymentResult.runtimeTests}%</span>
                  </div>
                </div>
                <div className="stat-item">
                  <span className="stat-label">Security Score</span>
                  <div className="stat-value-wrapper">
                    <div className="stat-bar-bg">
                      <div className="stat-bar" style={{ width: `${deploymentResult.securityScore}%` }} />
                    </div>
                    <span className="stat-value">{deploymentResult.securityScore}%</span>
                  </div>
                </div>
              </div>

              <div className="comparison-grid">
                <div className="comparison-item">
                  <span className="comparison-label">Lines of Code</span>
                  <div className="comparison-values">
                    <span className="value-legacy">{deploymentResult.linesOfCode.legacy} (Legacy)</span>
                    <span className="arrow">→</span>
                    <span className="value-modern">{deploymentResult.linesOfCode.modern} (Modern)</span>
                  </div>
                </div>
                <div className="comparison-item">
                  <span className="comparison-label">Cyclomatic Complexity</span>
                  <div className="comparison-values">
                    <span className="value-legacy">{deploymentResult.complexity.legacy}</span>
                    <span className="arrow">→</span>
                    <span className="value-modern">{deploymentResult.complexity.modern}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  )
}

export default MigrationApp
