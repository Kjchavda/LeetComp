import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { AttemptProvider } from './store/attemptStore'
import './styles/globals.css'
import App from './App.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <AttemptProvider>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </AttemptProvider>
  </StrictMode>,
)
