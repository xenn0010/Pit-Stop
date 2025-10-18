import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import MigrationApp from './MigrationApp.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <MigrationApp />
  </StrictMode>,
)
